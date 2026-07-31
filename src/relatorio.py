"""
relatorio.py
------------
Gera o relatório final em Excel (output/divergencias.xlsx), com:

  - Aba "Resumo"        -> KPIs e gráficos (usando FÓRMULAS, não valores fixos)
  - Aba "Conciliação"   -> detalhe linha a linha de todos os lançamentos
  - Aba "Divergências"  -> filtro apenas dos itens que precisam de ação
  - Aba "Log de Auditoria" -> timestamp de execução e parâmetros usados

Segue as convenções do time financeiro: fonte Arial, números como
`#,##0.00;(#,##0.00)`, percentuais como fração formatada em `%`, e cores
padrão (vermelho para divergência, verde para conciliado, azul para
pendente).
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from indicadores import KPIs

logger = logging.getLogger("reconciliation.relatorio")

COR_HEADER = "1F4E78"
COR_CONCILIADO = "C6EFCE"
COR_DIVERGENCIA = "FFC7CE"
COR_PENDENTE = "FFEB9C"

FONTE_PADRAO = Font(name="Arial", size=10)
FONTE_HEADER = Font(name="Arial", size=11, bold=True, color="FFFFFF")
FONTE_TITULO = Font(name="Arial", size=14, bold=True, color=COR_HEADER)

BORDA_FINA = Border(*(Side(style="thin", color="D9D9D9"),) * 4)

STATUS_COR = {
    "CONCILIADO": COR_CONCILIADO,
    "DIVERGENCIA_VALOR": COR_DIVERGENCIA,
    "DIVERGENCIA_DATA": COR_PENDENTE,
    "SOMENTE_ERP": COR_PENDENTE,
    "SOMENTE_BANCO": COR_PENDENTE,
}


def _estilizar_cabecalho(ws: Worksheet, linha: int = 1) -> None:
    for cel in ws[linha]:
        cel.font = FONTE_HEADER
        cel.fill = PatternFill("solid", fgColor=COR_HEADER)
        cel.alignment = Alignment(horizontal="center", vertical="center")
        cel.border = BORDA_FINA


def _autofit(ws: Worksheet, larguras: dict[str, int]) -> None:
    for col, largura in larguras.items():
        ws.column_dimensions[col].width = largura


def _aba_resumo(wb: Workbook, kpis: KPIs) -> None:
    ws = wb.create_sheet("Resumo", 0)
    ws.sheet_view.showGridLines = False

    ws["B2"] = "Financial Reconciliation Engine"
    ws["B2"].font = FONTE_TITULO
    ws["B3"] = "Resumo Executivo da Conciliação"
    ws["B3"].font = Font(name="Arial", size=11, italic=True, color="666666")
    ws["B4"] = f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    ws["B4"].font = Font(name="Arial", size=9, color="999999")

    # Tabela de suporte (linhas 7-13) -> os KPIs de cima vão referenciar essas células
    linha0 = 7
    dados = [
        ("Total de Lançamentos", kpis.total_lancamentos),
        ("Conciliados", kpis.total_conciliado),
        ("Divergência de Valor", kpis.total_divergencia_valor),
        ("Divergência de Data", kpis.total_divergencia_data),
        ("Somente no ERP", kpis.total_somente_erp),
        ("Somente no Banco", kpis.total_somente_banco),
    ]
    ws[f"B{linha0}"] = "Status"
    ws[f"C{linha0}"] = "Quantidade"
    _estilizar_cabecalho(ws, linha0)
    for i, (label, valor) in enumerate(dados, start=1):
        ws[f"B{linha0 + i}"] = label
        ws[f"C{linha0 + i}"] = valor
        ws[f"B{linha0 + i}"].font = FONTE_PADRAO
        ws[f"C{linha0 + i}"].font = FONTE_PADRAO

    ultima_linha = linha0 + len(dados)

    # KPIs em destaque (cartões), usando FÓRMULAS que apontam para a tabela acima
    cartoes = [
        ("Total de Lançamentos", f"=C{linha0 + 1}", "#,##0", "2E7D32"),
        ("Taxa de Conciliação", f"=C{linha0 + 2}/C{linha0 + 1}", "0.0%", "2E7D32"),
        ("Divergências de Valor", f"=C{linha0 + 3}", "#,##0", "C00000"),
        ("Pendentes (ERP + Banco)", f"=C{linha0 + 5}+C{linha0 + 6}", "#,##0", "BF8F00"),
    ]
    col_ini = 2  # coluna B
    for idx, (label, formula, num_fmt, cor) in enumerate(cartoes):
        col = get_column_letter(col_ini + idx * 2)
        ws[f"{col}16"] = label
        ws[f"{col}16"].font = Font(name="Arial", size=9, color="666666")
        ws[f"{col}17"] = formula
        ws[f"{col}17"].font = Font(name="Arial", size=18, bold=True, color=cor)
        ws[f"{col}17"].number_format = num_fmt

    ws["B20"] = "Valor Total ERP"
    ws["C20"] = kpis.valor_total_erp
    ws["C20"].number_format = "#,##0.00;(#,##0.00)"
    ws["B21"] = "Valor Total Banco"
    ws["C21"] = kpis.valor_total_banco
    ws["C21"].number_format = "#,##0.00;(#,##0.00)"
    ws["B22"] = "Diferença (ERP - Banco)"
    ws["C22"] = "=C20-C21"
    ws["C22"].number_format = "#,##0.00;(#,##0.00)"
    ws["B23"] = "Maior Divergência de Valor Única"
    ws["C23"] = kpis.maior_divergencia_valor
    ws["C23"].number_format = "#,##0.00;(#,##0.00)"
    ws["B24"] = "Prazo Médio de Compensação (dias)"
    ws["C24"] = kpis.dias_medio_atraso_compensacao

    for r in range(20, 25):
        ws[f"B{r}"].font = FONTE_PADRAO
        ws[f"C{r}"].font = Font(name="Arial", size=10, bold=True)

    # Gráfico de pizza (distribuição por status)
    pie = PieChart()
    pie.title = "Distribuição de Lançamentos por Status"
    data = Reference(ws, min_col=3, min_row=linha0, max_row=ultima_linha)
    labels = Reference(ws, min_col=2, min_row=linha0 + 1, max_row=ultima_linha)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.height, pie.width = 8, 12
    ws.add_chart(pie, "F7")

    # Gráfico de barras (mesma base, outra visão)
    bar = BarChart()
    bar.type = "col"
    bar.title = "Quantidade de Lançamentos por Status"
    bar.y_axis.title = "Quantidade"
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(labels)
    bar.height, bar.width = 8, 12
    ws.add_chart(bar, "F22")

    _autofit(ws, {"A": 3, "B": 26, "C": 16, "D": 4, "E": 16, "F": 4})


def _aba_dataframe(wb: Workbook, nome: str, df: pd.DataFrame, colorir_status: bool = True) -> None:
    ws = wb.create_sheet(nome)
    ws.sheet_view.showGridLines = False

    colunas = list(df.columns)
    ws.append(colunas)
    _estilizar_cabecalho(ws)

    col_status_idx = colunas.index("status_conciliacao") + 1 if "status_conciliacao" in colunas else None

    for _, row in df.iterrows():
        valores = []
        for c in colunas:
            v = row[c]
            if pd.isna(v):
                v = None
            elif isinstance(v, pd.Timestamp):
                v = v.to_pydatetime()
            valores.append(v)
        ws.append(valores)

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cel in row:
            cel.font = FONTE_PADRAO
            cel.border = BORDA_FINA
        if colorir_status and col_status_idx:
            status_val = row[col_status_idx - 1].value
            cor = STATUS_COR.get(status_val)
            if cor:
                for cel in row:
                    cel.fill = PatternFill("solid", fgColor=cor)

    for idx, col in enumerate(colunas, start=1):
        letra = get_column_letter(idx)
        if "data" in col:
            for cel in ws[letra][1:]:
                cel.number_format = "DD/MM/YYYY"
        if "valor" in col or "diferenca_valor" in col:
            for cel in ws[letra][1:]:
                cel.number_format = "#,##0.00;(#,##0.00)"
        ws.column_dimensions[letra].width = max(14, len(col) + 4)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _aba_log_auditoria(wb: Workbook, parametros: dict) -> None:
    ws = wb.create_sheet("Log de Auditoria")
    ws["B2"] = "Log de Execução"
    ws["B2"].font = FONTE_TITULO
    linha = 4
    ws[f"B{linha}"] = "Parâmetro"
    ws[f"C{linha}"] = "Valor"
    _estilizar_cabecalho(ws, linha)
    for i, (k, v) in enumerate(parametros.items(), start=1):
        ws[f"B{linha + i}"] = k
        ws[f"C{linha + i}"] = str(v)
        ws[f"B{linha + i}"].font = FONTE_PADRAO
        ws[f"C{linha + i}"].font = FONTE_PADRAO
    ws.column_dimensions["B"].width = 34
    ws.column_dimensions["C"].width = 46


def gerar_relatorio_excel(
    caminho_saida: str | Path,
    kpis: KPIs,
    df_conciliacao: pd.DataFrame,
    parametros: dict,
) -> None:
    wb = Workbook()
    wb.remove(wb.active)  # remove a aba default "Sheet"

    _aba_resumo(wb, kpis)
    _aba_dataframe(wb, "Conciliação Completa", df_conciliacao)

    divergentes = df_conciliacao[df_conciliacao["status_conciliacao"] != "CONCILIADO"]
    _aba_dataframe(wb, "Divergências", divergentes)

    _aba_log_auditoria(wb, parametros)

    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho_saida)
    logger.info("Relatório Excel salvo em %s", caminho_saida)
