"""
dashboard_html.py
------------------
Gera um dashboard HTML 100% autocontido (output/dashboard.html) a partir
do resultado da conciliação. O Chart.js é embutido diretamente no HTML
(a partir de src/vendor/chart.umd.min.js) em vez de carregado por CDN —
assim o arquivo funciona offline, sem depender de internet, proxy
corporativo ou de o navegador liberar scripts externos. Pode ser aberto
direto no navegador ou hospedado em GitHub Pages.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

from indicadores import KPIs, por_categoria

logger = logging.getLogger("reconciliation.dashboard_html")

CHARTJS_VENDOR_PATH = Path(__file__).parent / "vendor" / "chart.umd.min.js"


def _ler_chartjs() -> str:
    if not CHARTJS_VENDOR_PATH.exists():
        raise FileNotFoundError(
            f"Chart.js não encontrado em {CHARTJS_VENDOR_PATH}. "
            "Baixe chart.umd.min.js (v4.4.4) e coloque em src/vendor/."
        )
    return CHARTJS_VENDOR_PATH.read_text(encoding="utf-8")

TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Financial Reconciliation Engine — Dashboard</title>
<script>
/* Chart.js v4.4.4 — embutido inline (não depende de CDN/internet) */
{chartjs_lib}
</script>
<style>
  :root {{
    --azul: #1F4E78;
    --verde: #2E7D32;
    --vermelho: #C00000;
    --amarelo: #BF8F00;
    --bg: #F5F7FA;
    --card: #FFFFFF;
    --texto: #2A2F36;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    background: var(--bg);
    color: var(--texto);
    margin: 0;
    padding: 32px;
  }}
  header {{ margin-bottom: 24px; }}
  header h1 {{ margin: 0; color: var(--azul); font-size: 26px; }}
  header p {{ margin: 4px 0 0; color: #667; font-size: 13px; }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 28px;
  }}
  .card {{
    background: var(--card);
    border-radius: 10px;
    padding: 18px 20px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    border-left: 4px solid var(--azul);
  }}
  .card.verde {{ border-left-color: var(--verde); }}
  .card.vermelho {{ border-left-color: var(--vermelho); }}
  .card.amarelo {{ border-left-color: var(--amarelo); }}
  .card .label {{ font-size: 12px; color: #778; text-transform: uppercase; letter-spacing: .05em; }}
  .card .valor {{ font-size: 28px; font-weight: 700; margin-top: 6px; }}
  .charts {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 28px;
  }}
  .chart-box {{
    background: var(--card);
    border-radius: 10px;
    padding: 18px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  }}
  .chart-box h3 {{ margin: 0 0 12px; font-size: 14px; color: #445; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    background: var(--card);
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  }}
  thead th {{
    background: var(--azul);
    color: white;
    text-align: left;
    padding: 10px 12px;
    font-size: 12px;
  }}
  tbody td {{ padding: 8px 12px; font-size: 13px; border-bottom: 1px solid #eee; }}
  tbody tr:hover {{ background: #fafbfc; }}
  .badge {{ padding: 3px 8px; border-radius: 12px; font-size: 11px; font-weight: 600; }}
  .badge.CONCILIADO {{ background: #C6EFCE; color: #256029; }}
  .badge.DIVERGENCIA_VALOR {{ background: #FFC7CE; color: #9C0006; }}
  .badge.DIVERGENCIA_DATA {{ background: #FFEB9C; color: #7F6000; }}
  .badge.SOMENTE_ERP {{ background: #FFEB9C; color: #7F6000; }}
  .badge.SOMENTE_BANCO {{ background: #FFEB9C; color: #7F6000; }}
  footer {{ margin-top: 24px; font-size: 11px; color: #99a; text-align: center; }}
  .section-title {{ font-size: 15px; margin: 28px 0 12px; color: var(--azul); }}
  input[type=text] {{
    padding: 8px 12px; border: 1px solid #ddd; border-radius: 6px;
    width: 260px; margin-bottom: 12px; font-size: 13px;
  }}
</style>
</head>
<body>

<header>
  <h1>Financial Reconciliation Engine</h1>
  <p>Dashboard gerado em {gerado_em} · {total_lancamentos} lançamentos analisados</p>
</header>

<div class="kpis">
  <div class="card verde">
    <div class="label">Taxa de Conciliação</div>
    <div class="valor">{taxa_conciliacao_pct}%</div>
  </div>
  <div class="card">
    <div class="label">Total de Lançamentos</div>
    <div class="valor">{total_lancamentos}</div>
  </div>
  <div class="card vermelho">
    <div class="label">Divergências de Valor</div>
    <div class="valor">{total_divergencia_valor}</div>
  </div>
  <div class="card amarelo">
    <div class="label">Pendentes (ERP + Banco)</div>
    <div class="valor">{total_pendentes}</div>
  </div>
</div>

<div class="charts">
  <div class="chart-box">
    <h3>Distribuição por Status</h3>
    <canvas id="chartStatus"></canvas>
  </div>
  <div class="chart-box">
    <h3>Divergências por Categoria</h3>
    <canvas id="chartCategoria"></canvas>
  </div>
</div>

<div class="section-title">Detalhe das Divergências</div>
<input type="text" id="filtro" placeholder="Filtrar por documento ou contraparte..." onkeyup="filtrar()" />
<table id="tabela">
  <thead>
    <tr>
      <th>Documento</th><th>Status</th><th>Data ERP</th><th>Data Banco</th>
      <th>Valor ERP</th><th>Valor Banco</th><th>Diferença</th><th>Contraparte</th>
    </tr>
  </thead>
  <tbody>
    {linhas_tabela}
  </tbody>
</table>

<footer>Financial Reconciliation Engine · Business Analyst Toolkit · gerado automaticamente, sem intervenção manual</footer>

<script>
const dadosStatus = {dados_status_json};
const dadosCategoria = {dados_categoria_json};

new Chart(document.getElementById('chartStatus'), {{
  type: 'doughnut',
  data: {{
    labels: dadosStatus.labels,
    datasets: [{{ data: dadosStatus.valores, backgroundColor: ['#2E7D32','#C00000','#BF8F00','#5B8FB9','#8E7CC3'] }}]
  }},
  options: {{ plugins: {{ legend: {{ position: 'bottom', labels: {{ font: {{ size: 11 }} }} }} }} }}
}});

new Chart(document.getElementById('chartCategoria'), {{
  type: 'bar',
  data: {{
    labels: dadosCategoria.labels,
    datasets: [{{ label: 'Divergências', data: dadosCategoria.valores, backgroundColor: '#C00000' }}]
  }},
  options: {{
    indexAxis: 'y',
    plugins: {{ legend: {{ display: false }} }},
    scales: {{ x: {{ beginAtZero: true }} }}
  }}
}});

function filtrar() {{
  const termo = document.getElementById('filtro').value.toUpperCase();
  const linhas = document.querySelectorAll('#tabela tbody tr');
  linhas.forEach(l => {{
    l.style.display = l.textContent.toUpperCase().includes(termo) ? '' : 'none';
  }});
}}
</script>

</body>
</html>
"""

ROW_TEMPLATE = """<tr>
  <td>{documento}</td>
  <td><span class="badge {status}">{status_label}</span></td>
  <td>{data_erp}</td>
  <td>{data_banco}</td>
  <td>{valor_erp}</td>
  <td>{valor_banco}</td>
  <td>{diferenca}</td>
  <td>{contraparte}</td>
</tr>"""

STATUS_LABELS = {
    "DIVERGENCIA_VALOR": "Divergência de Valor",
    "DIVERGENCIA_DATA": "Divergência de Data",
    "SOMENTE_ERP": "Somente ERP",
    "SOMENTE_BANCO": "Somente Banco",
    "CONCILIADO": "Conciliado",
}


def _fmt_data(v) -> str:
    if pd.isna(v):
        return "—"
    return pd.Timestamp(v).strftime("%d/%m/%Y")


def _fmt_valor(v) -> str:
    if pd.isna(v):
        return "—"
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_dashboard_html(
    caminho_saida: str | Path,
    kpis: KPIs,
    df_conciliacao: pd.DataFrame,
) -> None:
    divergentes = df_conciliacao[df_conciliacao["status_conciliacao"] != "CONCILIADO"].copy()
    divergentes = divergentes.sort_values("diferenca_valor", key=abs, ascending=False).head(200)

    linhas = []
    for _, row in divergentes.iterrows():
        linhas.append(ROW_TEMPLATE.format(
            documento=row["documento"],
            status=row["status_conciliacao"],
            status_label=STATUS_LABELS.get(row["status_conciliacao"], row["status_conciliacao"]),
            data_erp=_fmt_data(row.get("data_erp")),
            data_banco=_fmt_data(row.get("data_banco")),
            valor_erp=_fmt_valor(row.get("valor_erp")),
            valor_banco=_fmt_valor(row.get("valor_banco")),
            diferenca=_fmt_valor(row.get("diferenca_valor")),
            contraparte=row.get("contraparte_erp") or row.get("contraparte_banco") or "—",
        ))

    status_counts = df_conciliacao["status_conciliacao"].value_counts()
    dados_status = {
        "labels": [STATUS_LABELS.get(s, s) for s in status_counts.index],
        "valores": [int(v) for v in status_counts.values],
    }

    cat = por_categoria(df_conciliacao)
    cat_divergente = cat[cat["status_conciliacao"] != "CONCILIADO"]
    cat_agg = cat_divergente.groupby("categoria")["quantidade"].sum().sort_values(ascending=False).head(8)
    dados_categoria = {
        "labels": list(cat_agg.index),
        "valores": [int(v) for v in cat_agg.values],
    }

    html = TEMPLATE.format(
        chartjs_lib=_ler_chartjs(),
        gerado_em=datetime.now().strftime("%d/%m/%Y %H:%M"),
        total_lancamentos=kpis.total_lancamentos,
        taxa_conciliacao_pct=kpis.taxa_conciliacao_pct,
        total_divergencia_valor=kpis.total_divergencia_valor,
        total_pendentes=kpis.total_somente_erp + kpis.total_somente_banco,
        linhas_tabela="\n".join(linhas),
        dados_status_json=json.dumps(dados_status, ensure_ascii=False),
        dados_categoria_json=json.dumps(dados_categoria, ensure_ascii=False),
    )

    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_saida.write_text(html, encoding="utf-8")
    logger.info("Dashboard HTML salvo em %s", caminho_saida)
