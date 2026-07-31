"""
db.py
-----
Camada de persistência em SQLite. Carrega os dados tratados (ERP, Banco)
e o resultado da conciliação em um banco local, permitindo rodar as
consultas SQL de `sql/queries.sql` e servindo de base de dados para o
agente de IA (src/ia_agente.py) responder perguntas em linguagem natural.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import pandas as pd

logger = logging.getLogger("reconciliation.db")

DB_PATH = Path("output/reconciliation.db")


def conectar(caminho: str | Path = DB_PATH) -> sqlite3.Connection:
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(caminho)


def carregar_schema(conn: sqlite3.Connection, schema_path: str | Path = "sql/schema.sql") -> None:
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()


def salvar_dataframes(
    conn: sqlite3.Connection,
    df_erp: pd.DataFrame,
    df_banco: pd.DataFrame,
    df_conciliacao: pd.DataFrame,
) -> None:
    df_erp.to_sql("lancamentos_erp", conn, if_exists="replace", index=False)
    df_banco.to_sql("lancamentos_banco", conn, if_exists="replace", index=False)

    df_conc = df_conciliacao.copy()
    for col in df_conc.select_dtypes(include=["datetime64[ns]"]).columns:
        df_conc[col] = df_conc[col].dt.strftime("%Y-%m-%d")
    df_conc.to_sql("conciliacao", conn, if_exists="replace", index=False)

    conn.commit()
    logger.info("Dados carregados no SQLite: %s", DB_PATH)


def rodar_query(conn: sqlite3.Connection, sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, conn)


def montar_banco(df_erp: pd.DataFrame, df_banco: pd.DataFrame, df_conciliacao: pd.DataFrame) -> sqlite3.Connection:
    """Atalho usado pelo main.py: cria o .db do zero a cada execução."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = conectar()
    carregar_schema(conn)
    salvar_dataframes(conn, df_erp, df_banco, df_conciliacao)
    return conn
