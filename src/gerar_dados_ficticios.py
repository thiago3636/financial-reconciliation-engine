"""
gerar_dados_ficticios.py
-------------------------
Gera as planilhas de origem (ERP.xlsx e Banco.xlsx) usadas como INPUT do
projeto. Simula 90 dias de lançamentos financeiros de uma empresa fictícia
(ACME Distribuidora Ltda), incluindo divergências propositais para que o
motor de conciliação tenha o que encontrar:

  - Lançamentos que existem no ERP mas não no banco (pendentes / não compensados)
  - Lançamentos que existem no banco mas não no ERP (não escriturados)
  - Lançamentos com valores divergentes (erro de digitação / taxa)
  - Lançamentos com datas divergentes (D+1, D+2 - prazo de compensação)
  - Duplicidades propositais

Este script não faz parte do pipeline de conciliação em si — ele só cria
a massa de dados fictícia para demonstrar o projeto. Em um cenário real,
esses arquivos viriam do ERP (SAP, TOTVS, Oracle) e do extrato bancário (OFX/CSV).
"""

import random
from datetime import datetime, timedelta

import openpyxl
from openpyxl.styles import Font, PatternFill
from faker_lite import fake_empresa_nome, fake_historico  # helper local, sem dependência externa

random.seed(42)

N_LANCAMENTOS = 420
DATA_INICIO = datetime(2025, 5, 1)
DATA_FIM = datetime(2025, 7, 30)

CATEGORIAS = [
    "Recebimento de Cliente", "Pagamento de Fornecedor", "Tarifa Bancária",
    "Estorno", "Transferência entre Contas", "Pagamento de Imposto",
    "Folha de Pagamento", "Recebimento de Cartão", "Pagamento de Frete",
]

CENTROS_CUSTO = ["Comercial", "Logística", "Financeiro", "Administrativo", "RH", "TI"]


def data_aleatoria():
    delta = (DATA_FIM - DATA_INICIO).days
    return DATA_INICIO + timedelta(days=random.randint(0, delta))


def gerar_base():
    registros = []
    for i in range(1, N_LANCAMENTOS + 1):
        doc_id = f"DOC-{10000 + i}"
        data = data_aleatoria()
        categoria = random.choice(CATEGORIAS)
        sinal = 1 if "Recebimento" in categoria else -1
        valor = round(random.uniform(150, 48000) * sinal, 2)
        empresa = fake_empresa_nome()
        historico = fake_historico(categoria, empresa)
        centro_custo = random.choice(CENTROS_CUSTO)
        registros.append({
            "doc_id": doc_id,
            "data": data,
            "categoria": categoria,
            "valor": valor,
            "contraparte": empresa,
            "historico": historico,
            "centro_custo": centro_custo,
        })
    return registros


def montar_erp_e_banco(base):
    erp = []
    banco = []

    for r in base:
        cenario = random.random()

        # 78% concilia perfeitamente (mesma data, mesmo valor)
        if cenario < 0.78:
            erp.append(r)
            banco.append(dict(r))

        # 6% só existe no ERP (ainda não compensado no banco)
        elif cenario < 0.84:
            erp.append(r)

        # 6% só existe no banco (lançamento não escriturado no ERP - ex: tarifa)
        elif cenario < 0.90:
            banco.append(r)

        # 5% valor divergente (erro de digitação, taxa, IOF não contabilizado)
        elif cenario < 0.95:
            erp.append(r)
            r2 = dict(r)
            ajuste = round(random.uniform(0.5, 45.90), 2) * (1 if r["valor"] > 0 else -1)
            r2["valor"] = round(r["valor"] - ajuste, 2)
            banco.append(r2)

        # 3% data divergente (prazo de compensação D+1 / D+2)
        elif cenario < 0.98:
            erp.append(r)
            r2 = dict(r)
            r2["data"] = r["data"] + timedelta(days=random.choice([4, 5, 6, 8, 10]))
            banco.append(r2)

        # 2% duplicidade no banco
        else:
            erp.append(r)
            banco.append(dict(r))
            dup = dict(r)
            dup["doc_id"] = r["doc_id"] + "-DUP"
            banco.append(dup)

    random.shuffle(erp)
    random.shuffle(banco)
    return erp, banco


def salvar_planilha(registros, caminho, titulo, cor_cabecalho):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = titulo

    colunas = ["Documento", "Data", "Categoria", "Valor", "Contraparte", "Histórico", "Centro de Custo"]
    ws.append(colunas)
    for cel in ws[1]:
        cel.font = Font(name="Arial", bold=True, color="FFFFFF")
        cel.fill = PatternFill("solid", fgColor=cor_cabecalho)

    for r in registros:
        ws.append([
            r["doc_id"], r["data"], r["categoria"], r["valor"],
            r["contraparte"], r["historico"], r["centro_custo"],
        ])

    for row in ws.iter_rows(min_row=2, min_col=2, max_col=2):
        for cel in row:
            cel.number_format = "DD/MM/YYYY"
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=4):
        for cel in row:
            cel.number_format = "#,##0.00;(#,##0.00)"

    larguras = [16, 12, 24, 14, 26, 40, 16]
    for idx, largura in enumerate(larguras, start=1):
        ws.column_dimensions[chr(64 + idx)].width = largura
    for cel in ws[1]:
        cel.font = Font(name="Arial", bold=True, color="FFFFFF")

    for row in ws.iter_rows(min_row=2):
        for cel in row:
            cel.font = Font(name="Arial", size=10)

    wb.save(caminho)


if __name__ == "__main__":
    base = gerar_base()
    erp, banco = montar_erp_e_banco(base)

    salvar_planilha(erp, "data/ERP.xlsx", "ERP", "1F4E78")
    salvar_planilha(banco, "data/Banco.xlsx", "Banco", "2E7D32")

    print(f"ERP.xlsx gerado com {len(erp)} lançamentos.")
    print(f"Banco.xlsx gerado com {len(banco)} lançamentos.")
