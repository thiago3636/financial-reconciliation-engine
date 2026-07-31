"""
main.py
-------
Ponto de entrada do Financial Reconciliation Engine.

Executa o pipeline completo, ponta a ponta:

    Importar (ERP + Banco)
        -> Tratar (limpeza e padronização)
        -> Conciliar (cruzar ERP x Banco)
        -> Calcular KPIs
        -> Persistir em SQLite (para SQL e para o agente de IA)
        -> Gerar relatório Excel (output/divergencias.xlsx)
        -> Gerar dashboard HTML (output/dashboard.html)
        -> Enviar e-mail de resumo (se configurado)

Uso:
    python main.py
    python main.py --erp data/ERP.xlsx --banco data/Banco.xlsx
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from importar import importar_erp_e_banco          # noqa: E402
from tratamento import tratar_lancamentos            # noqa: E402
from conciliacao import conciliar                    # noqa: E402
from indicadores import calcular_kpis                # noqa: E402
from relatorio import gerar_relatorio_excel           # noqa: E402
from dashboard_html import gerar_dashboard_html       # noqa: E402
from db import montar_banco                           # noqa: E402
from notificacao import enviar_email_resumo            # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("output/pipeline.log", mode="w", encoding="utf-8"),
    ],
)
logger = logging.getLogger("reconciliation.main")


def parse_args():
    parser = argparse.ArgumentParser(description="Financial Reconciliation Engine")
    parser.add_argument("--erp", default="data/ERP.xlsx", help="Caminho do arquivo do ERP")
    parser.add_argument("--banco", default="data/Banco.xlsx", help="Caminho do arquivo do Banco")
    parser.add_argument("--enviar-email", action="store_true", help="Envia e-mail de resumo ao final")
    return parser.parse_args()


def main():
    args = parse_args()
    Path("output").mkdir(exist_ok=True)
    inicio = time.time()

    logger.info("=" * 70)
    logger.info("FINANCIAL RECONCILIATION ENGINE — início da execução")
    logger.info("=" * 70)

    # 1. Importação
    df_erp, df_banco = importar_erp_e_banco(args.erp, args.banco)

    # 2. Tratamento
    df_erp_tratado = tratar_lancamentos(df_erp)
    df_banco_tratado = tratar_lancamentos(df_banco)

    # 3. Conciliação
    df_conciliacao = conciliar(df_erp_tratado, df_banco_tratado)

    # 4. KPIs
    kpis = calcular_kpis(df_conciliacao)
    logger.info("KPIs calculados: %s", kpis.to_dict())

    # 5. Persistência em SQLite (alimenta sql/queries.sql e o agente de IA)
    montar_banco(df_erp_tratado, df_banco_tratado, df_conciliacao)

    # 6. Relatório Excel
    parametros_execucao = {
        "Arquivo ERP": args.erp,
        "Arquivo Banco": args.banco,
        "Tempo de execução (s)": round(time.time() - inicio, 2),
        "Total de lançamentos ERP": len(df_erp_tratado),
        "Total de lançamentos Banco": len(df_banco_tratado),
    }
    gerar_relatorio_excel("output/divergencias.xlsx", kpis, df_conciliacao, parametros_execucao)

    # 7. Dashboard HTML
    gerar_dashboard_html("output/dashboard.html", kpis, df_conciliacao)

    # 8. E-mail (opcional)
    if args.enviar_email:
        enviar_email_resumo(kpis, anexos=["output/divergencias.xlsx"])

    duracao = round(time.time() - inicio, 2)
    logger.info("=" * 70)
    logger.info("Pipeline concluído em %ss", duracao)
    logger.info("Taxa de conciliação: %s%%", kpis.taxa_conciliacao_pct)
    logger.info("Relatório: output/divergencias.xlsx")
    logger.info("Dashboard: output/dashboard.html")
    logger.info("Banco de dados: output/reconciliation.db")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()
