"""
tratamento.py
-------------
Camada de limpeza e padronização de dados. Aplica as regras de negócio
que precisam ser garantidas ANTES da conciliação: tipos de dados corretos,
remoção de duplicidades exatas, normalização de texto e criação de uma
chave de comparação (chave_conciliacao) usada pelo motor de conciliação.
"""

from __future__ import annotations

import logging
import unicodedata

import pandas as pd

logger = logging.getLogger("reconciliation.tratamento")


def _remover_acentos(texto: str) -> str:
    if not isinstance(texto, str):
        return texto
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def padronizar_texto(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in colunas:
        df[col] = (
            df[col]
            .astype(str)
            .str.strip()
            .str.upper()
            .map(_remover_acentos)
        )
    return df


def tratar_lancamentos(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica o pipeline completo de tratamento a um DataFrame de lançamentos
    (ERP ou Banco):

      1. Garante tipos corretos (data como datetime, valor como float)
      2. Remove linhas totalmente vazias
      3. Remove duplicidades exatas (mesmo documento + valor + data)
      4. Padroniza texto (maiúsculas, sem acento) para comparação
      5. Cria a chave de conciliação (contraparte + valor absoluto + categoria)
    """
    df = df.copy()

    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce").round(2)

    antes = len(df)
    df = df.dropna(subset=["data", "valor"])
    removidos = antes - len(df)
    if removidos:
        logger.warning("%d linha(s) removida(s) por data/valor inválido", removidos)

    antes = len(df)
    df = df.drop_duplicates(subset=["documento", "data", "valor"], keep="first")
    duplicadas = antes - len(df)
    if duplicadas:
        logger.info("%d duplicidade(s) exata(s) removida(s)", duplicadas)

    df = padronizar_texto(df, ["contraparte", "categoria", "historico", "centro_custo"])

    df["valor_abs"] = df["valor"].abs()
    df["chave_conciliacao"] = (
        df["contraparte"].str[:20] + "|" +
        df["valor_abs"].round(2).astype(str) + "|" +
        df["categoria"]
    )

    df = df.reset_index(drop=True)
    return df
