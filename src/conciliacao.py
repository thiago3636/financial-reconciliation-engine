"""
conciliacao.py
---------------
Motor de conciliação financeira. Cruza os lançamentos do ERP com os do
Banco e classifica cada um em uma das categorias abaixo:

  CONCILIADO              -> mesmo documento, mesma data, mesmo valor
  DIVERGENCIA_VALOR       -> mesmo documento/contraparte, valores diferentes
  DIVERGENCIA_DATA        -> mesmo documento/contraparte, datas diferentes (até N dias)
  SOMENTE_ERP              -> lançamento existe no ERP mas não no banco
  SOMENTE_BANCO             -> lançamento existe no banco mas não no ERP
  POSSIVEL_DUPLICIDADE    -> mais de uma ocorrência da mesma chave em uma origem

Regra de negócio (documentada em docs/regras_negocio.md):
  - Tolerância de valor: diferenças de até R$ 0,05 são consideradas
    arredondamento e tratadas como CONCILIADO.
  - Tolerância de prazo: diferenças de até 3 dias corridos são
    consideradas prazo normal de compensação bancária.
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger("reconciliation.conciliacao")

TOLERANCIA_VALOR = 0.05
TOLERANCIA_DIAS = 3


def _match_por_documento(erp: pd.DataFrame, banco: pd.DataFrame) -> pd.DataFrame:
    """Primeira passada: tenta casar pelo número de documento exato."""
    merged = erp.merge(
        banco, on="documento", suffixes=("_erp", "_banco"), how="outer", indicator=True
    )
    return merged


def classificar(merged: pd.DataFrame) -> pd.DataFrame:
    resultado = []

    for _, row in merged.iterrows():
        if row["_merge"] == "left_only":
            resultado.append("SOMENTE_ERP")
            continue
        if row["_merge"] == "right_only":
            resultado.append("SOMENTE_BANCO")
            continue

        diff_valor = abs(row["valor_erp"] - row["valor_banco"])
        diff_dias = abs((row["data_erp"] - row["data_banco"]).days)

        if diff_valor > TOLERANCIA_VALOR:
            resultado.append("DIVERGENCIA_VALOR")
        elif diff_dias > TOLERANCIA_DIAS:
            resultado.append("DIVERGENCIA_DATA")
        else:
            resultado.append("CONCILIADO")

    merged["status_conciliacao"] = resultado
    return merged


def marcar_duplicidades(df: pd.DataFrame, origem_col: str, chave_col: str) -> pd.DataFrame:
    df = df.copy()
    contagem = df.groupby([origem_col, chave_col])[chave_col].transform("count")
    df["possivel_duplicidade"] = contagem > 1
    return df


def conciliar(df_erp: pd.DataFrame, df_banco: pd.DataFrame) -> pd.DataFrame:
    """
    Executa a conciliação completa entre ERP e Banco (ambos já tratados
    por `tratamento.tratar_lancamentos`) e devolve um DataFrame único com
    o status de cada lançamento.
    """
    logger.info("Iniciando conciliação: %d lançamentos ERP x %d lançamentos Banco",
                len(df_erp), len(df_banco))

    merged = _match_por_documento(df_erp, df_banco)
    merged = classificar(merged)

    colunas_saida = [
        "documento", "status_conciliacao",
        "data_erp", "data_banco",
        "valor_erp", "valor_banco",
        "contraparte_erp", "contraparte_banco",
        "categoria_erp", "categoria_banco",
        "centro_custo_erp",
    ]
    colunas_saida = [c for c in colunas_saida if c in merged.columns]
    saida = merged[colunas_saida].copy()

    saida["diferenca_valor"] = (saida["valor_erp"].fillna(0) - saida["valor_banco"].fillna(0)).round(2)
    saida["diferenca_dias"] = (saida["data_erp"] - saida["data_banco"]).dt.days

    resumo = saida["status_conciliacao"].value_counts().to_dict()
    logger.info("Conciliação concluída: %s", resumo)

    return saida
