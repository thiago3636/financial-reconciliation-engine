"""
Dashboard interativo do Financial Reconciliation Engine.

Rode localmente com:
    streamlit run app/streamlit_app.py

Reaproveita o mesmo pipeline do main.py (importar -> tratar -> conciliar ->
KPIs -> relatório Excel), permitindo ajustar as tolerâncias e enviar
planilhas próprias no layout do projeto.
"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import conciliacao  # noqa: E402
from conciliacao import conciliar  # noqa: E402
from importar import ArquivoOrigemInvalido, COLUNAS_ESPERADAS, importar_planilha  # noqa: E402
from indicadores import calcular_kpis, por_categoria  # noqa: E402
from relatorio import gerar_relatorio_excel  # noqa: E402
from tratamento import tratar_lancamentos  # noqa: E402

st.set_page_config(page_title="Conciliação Financeira", page_icon="💰", layout="wide")

STATUS_CORES = {
    "CONCILIADO": "#2E7D32",
    "DIVERGENCIA_VALOR": "#D64545",
    "DIVERGENCIA_DATA": "#F5A623",
    "SOMENTE_ERP": "#1B2A41",
    "SOMENTE_BANCO": "#8A94A6",
}
STATUS_LABEL = {
    "CONCILIADO": "Conciliado",
    "DIVERGENCIA_VALOR": "Divergência de valor",
    "DIVERGENCIA_DATA": "Divergência de data",
    "SOMENTE_ERP": "Somente no ERP",
    "SOMENTE_BANCO": "Somente no Banco",
}
SAMPLE_ERP = ROOT / "data" / "ERP.xlsx"
SAMPLE_BANCO = ROOT / "data" / "Banco.xlsx"


def brl(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar_upload(arquivo, nome: str) -> Path:
    destino = Path(tempfile.gettempdir()) / f"{nome}_{datetime.now():%H%M%S%f}.xlsx"
    destino.write_bytes(arquivo.getvalue())
    return destino


@st.cache_data(show_spinner=False)
def executar_pipeline(caminho_erp: str, caminho_banco: str, tol_valor: float, tol_dias: int):
    conciliacao.TOLERANCIA_VALOR = tol_valor
    conciliacao.TOLERANCIA_DIAS = tol_dias
    erp = tratar_lancamentos(importar_planilha(caminho_erp, origem="ERP"))
    banco = tratar_lancamentos(importar_planilha(caminho_banco, origem="Banco"))
    resultado = conciliar(erp, banco)
    return erp, banco, resultado


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Parâmetros")
    fonte = st.radio("Base de dados", ["Exemplo (empresa fictícia)", "Enviar minhas planilhas"])
    up_erp = up_banco = None
    if fonte == "Enviar minhas planilhas":
        up_erp = st.file_uploader("Planilha do ERP (.xlsx)", type="xlsx")
        up_banco = st.file_uploader("Extrato do Banco (.xlsx)", type="xlsx")
        st.caption("Colunas obrigatórias: " + ", ".join(COLUNAS_ESPERADAS))
        st.download_button("⬇️ Baixar modelo (ERP)", SAMPLE_ERP.read_bytes(), "modelo_ERP.xlsx")

    st.subheader("Regras de tolerância")
    tol_valor = st.number_input("Tolerância de valor (R$)", 0.0, 100.0, 0.05, 0.01,
                                help="Diferenças até este valor são tratadas como arredondamento.")
    tol_dias = st.slider("Tolerância de prazo (dias)", 0, 10, 3,
                         help="Diferenças de data até este limite são prazo normal de compensação.")

# ---------------------------------------------------------------- dados
if fonte == "Enviar minhas planilhas":
    if not (up_erp and up_banco):
        st.title("💰 Conciliação Financeira ERP × Banco")
        st.info("Envie as duas planilhas na barra lateral ou volte para a base de exemplo.")
        st.stop()
    caminho_erp, caminho_banco = str(salvar_upload(up_erp, "erp")), str(salvar_upload(up_banco, "banco"))
else:
    caminho_erp, caminho_banco = str(SAMPLE_ERP), str(SAMPLE_BANCO)

try:
    erp, banco, res = executar_pipeline(caminho_erp, caminho_banco, tol_valor, tol_dias)
except ArquivoOrigemInvalido as e:
    st.error(f"Arquivo fora do layout esperado: {e}")
    st.stop()

kpis = calcular_kpis(res)

# ---------------------------------------------------------------- cabeçalho
st.title("💰 Conciliação Financeira ERP × Banco")
st.caption("Empresa fictícia · dados 100% sintéticos · motor de conciliação com regras de tolerância parametrizáveis")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Taxa de conciliação", f"{kpis.taxa_conciliacao_pct:.1f}%".replace(".", ","))
c2.metric("Lançamentos analisados", f"{kpis.total_lancamentos:,}".replace(",", "."))
c3.metric("Itens com pendência", f"{kpis.total_lancamentos - kpis.total_conciliado:,}".replace(",", "."))
c4.metric("Divergência de valor", brl(kpis.valor_total_divergente))
c5.metric("Atraso médio de compensação", f"{kpis.dias_medio_atraso_compensacao:.1f} dias".replace(".", ","))

aba1, aba2, aba3 = st.tabs(["📊 Visão geral", "🔎 Exceções", "📥 Relatório"])

with aba1:
    g1, g2 = st.columns([1, 1.4])
    status = res["status_conciliacao"].value_counts().rename_axis("status").reset_index(name="qtd")
    status["rotulo"] = status["status"].map(STATUS_LABEL)
    g1.subheader("Status da conciliação")
    g1.plotly_chart(
        px.pie(status, names="rotulo", values="qtd", hole=0.55, color="rotulo",
               color_discrete_map={STATUS_LABEL[k]: v for k, v in STATUS_CORES.items()})
        .update_layout(legend_title_text="", margin=dict(t=10, b=10)),
        width="stretch",
    )

    cat = por_categoria(res)
    cat["status"] = cat["status_conciliacao"].map(STATUS_LABEL)
    g2.subheader("Status por categoria de lançamento")
    g2.plotly_chart(
        px.bar(cat, x="quantidade", y="categoria", color="status_conciliacao", orientation="h",
               color_discrete_map=STATUS_CORES, labels={"quantidade": "Lançamentos", "categoria": ""})
        .for_each_trace(lambda t: t.update(name=STATUS_LABEL.get(t.name, t.name)))
        .update_layout(legend_title_text="", margin=dict(t=10, b=10), barmode="stack"),
        width="stretch",
    )

    st.subheader("Regras aplicadas")
    st.markdown(
        f"""
| Classificação | Regra |
|---|---|
| ✅ Conciliado | Mesmo documento, diferença de valor ≤ **{brl(tol_valor)}** e de data ≤ **{tol_dias} dias** |
| 🔴 Divergência de valor | Mesmo documento, diferença de valor acima da tolerância |
| 🟠 Divergência de data | Mesmo documento e valor, compensação fora do prazo |
| 🔵 Somente no ERP | Lançado no ERP e não encontrado no extrato |
| ⚪ Somente no Banco | Movimento no extrato sem registro no ERP |
"""
    )

with aba2:
    excecoes = res[res["status_conciliacao"] != "CONCILIADO"].copy()
    f1, f2 = st.columns(2)
    tipos = f1.multiselect("Tipo de exceção", sorted(excecoes["status_conciliacao"].unique()),
                           format_func=lambda s: STATUS_LABEL.get(s, s))
    busca = f2.text_input("Buscar documento ou contraparte")
    if tipos:
        excecoes = excecoes[excecoes["status_conciliacao"].isin(tipos)]
    if busca:
        b = busca.upper()
        excecoes = excecoes[
            excecoes["documento"].astype(str).str.upper().str.contains(b, regex=False)
            | excecoes["contraparte_erp"].astype(str).str.contains(b, regex=False)
            | excecoes["contraparte_banco"].astype(str).str.contains(b, regex=False)
        ]
    excecoes["status_conciliacao"] = excecoes["status_conciliacao"].map(STATUS_LABEL)
    st.caption(f"{len(excecoes)} exceção(ões) — ordenadas pela maior diferença de valor")
    st.dataframe(
        excecoes.sort_values("diferenca_valor", key=lambda s: s.abs(), ascending=False),
        width="stretch", hide_index=True,
        column_config={
            "valor_erp": st.column_config.NumberColumn("Valor ERP", format="R$ %.2f"),
            "valor_banco": st.column_config.NumberColumn("Valor Banco", format="R$ %.2f"),
            "diferenca_valor": st.column_config.NumberColumn("Dif. valor", format="R$ %.2f"),
            "data_erp": st.column_config.DateColumn("Data ERP", format="DD/MM/YYYY"),
            "data_banco": st.column_config.DateColumn("Data Banco", format="DD/MM/YYYY"),
        },
    )

with aba3:
    st.subheader("Relatório de divergências em Excel")
    st.markdown("Abas **Resumo** (com fórmulas), **Conciliação**, **Divergências** e **Log de Auditoria** com os parâmetros desta execução.")
    if st.button("Gerar relatório"):
        destino = Path(tempfile.gettempdir()) / f"divergencias_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        gerar_relatorio_excel(str(destino), kpis, res, {
            "Origem dos dados": "Exemplo" if fonte.startswith("Exemplo") else "Upload do usuário",
            "Tolerância de valor (R$)": tol_valor,
            "Tolerância de prazo (dias)": tol_dias,
            "Total de lançamentos ERP": len(erp),
            "Total de lançamentos Banco": len(banco),
        })
        st.download_button("⬇️ Baixar divergencias.xlsx", destino.read_bytes(), "divergencias.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
