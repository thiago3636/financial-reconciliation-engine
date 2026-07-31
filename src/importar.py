"""
importar.py
-----------
Camada de ingestão de dados. Responsável por ler os arquivos de origem
(ERP e Banco) e devolver DataFrames pandas já padronizados, prontos para
a etapa de tratamento.

Em um cenário real, este módulo poderia ser trocado por conectores de
banco de dados, APIs de ERP (SAP, TOTVS, Oracle) ou leitura de arquivos
OFX/CNAB do banco, sem que o restante do pipeline precisasse mudar.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger("reconciliation.importar")

COLUNAS_ESPERADAS = [
    "Documento", "Data", "Categoria", "Valor", "Contraparte", "Histórico", "Centro de Custo",
]


class ArquivoOrigemInvalido(Exception):
    """Levantada quando o arquivo de origem não tem o formato esperado."""


def _validar_colunas(df: pd.DataFrame, origem: str) -> None:
    faltando = [c for c in COLUNAS_ESPERADAS if c not in df.columns]
    if faltando:
        raise ArquivoOrigemInvalido(
            f"Arquivo '{origem}' está sem as colunas obrigatórias: {faltando}"
        )


def importar_planilha(caminho: str | Path, origem: str) -> pd.DataFrame:
    """
    Lê uma planilha .xlsx e devolve um DataFrame padronizado.

    Parameters
    ----------
    caminho: caminho do arquivo .xlsx
    origem: rótulo da origem dos dados ("ERP" ou "Banco"), gravado numa
            coluna auxiliar para rastreabilidade ao longo do pipeline.
    """
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    logger.info("Importando %s de %s", origem, caminho)
    df = pd.read_excel(caminho, engine="openpyxl")
    _validar_colunas(df, str(caminho))

    df = df.rename(columns={
        "Documento": "documento",
        "Data": "data",
        "Categoria": "categoria",
        "Valor": "valor",
        "Contraparte": "contraparte",
        "Histórico": "historico",
        "Centro de Custo": "centro_custo",
    })
    df["origem"] = origem
    logger.info("%s: %d lançamentos importados", origem, len(df))
    return df


def importar_erp_e_banco(caminho_erp: str | Path, caminho_banco: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Atalho para importar os dois arquivos de origem de uma vez."""
    df_erp = importar_planilha(caminho_erp, origem="ERP")
    df_banco = importar_planilha(caminho_banco, origem="Banco")
    return df_erp, df_banco
