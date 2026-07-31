"""
ia_agente.py
------------
Agente de IA para responder perguntas em linguagem natural sobre o
resultado da conciliação, usando a API da Anthropic (Claude).

Como funciona:
  1. O usuário faz uma pergunta em português (ex: "quais as 5 maiores
     divergências de valor?").
  2. O agente pede ao Claude para traduzir a pergunta em uma consulta SQL
     sobre o banco `output/reconciliation.db` (schema em sql/schema.sql).
  3. A consulta é executada localmente via sqlite3 (o agente NUNCA executa
     SQL vindo do modelo sem validação básica — ver `_validar_sql`).
  4. O resultado é devolvido ao Claude, que formula uma resposta em
     linguagem natural para o usuário.

Requer a variável de ambiente ANTHROPIC_API_KEY configurada.
Uso:
    python src/ia_agente.py "Quais as 5 maiores divergências de valor?"
    python src/ia_agente.py            # abre um modo interativo (chat)
"""

from __future__ import annotations

import os
import re
import sqlite3
import sys
from pathlib import Path

import anthropic
import pandas as pd

MODEL = "claude-sonnet-4-6"
DB_PATH = Path("output/reconciliation.db")
SCHEMA_PATH = Path("sql/schema.sql")

PALAVRAS_PROIBIDAS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|ATTACH|PRAGMA|VACUUM)\b", re.IGNORECASE
)

SYSTEM_PROMPT = """\
Você é um analista financeiro sênior especializado em conciliação bancária.
Você tem acesso a um banco SQLite com o resultado de uma conciliação entre
o ERP e o extrato bancário de uma empresa. O schema é:

{schema}

Status possíveis em `conciliacao.status_conciliacao`:
  - CONCILIADO: lançamento bate perfeitamente entre ERP e Banco
  - DIVERGENCIA_VALOR: mesmo documento, valores diferentes
  - DIVERGENCIA_DATA: mesmo documento, datas diferentes (fora da tolerância de 3 dias)
  - SOMENTE_ERP: existe no ERP mas não foi encontrado no banco
  - SOMENTE_BANCO: existe no banco mas não foi encontrado no ERP

Quando o usuário fizer uma pergunta, responda SEMPRE usando a ferramenta
`consultar_banco` para buscar os dados reais antes de responder. Nunca
invente números. Depois de receber o resultado da consulta, responda em
português, de forma objetiva, como um analista explicando para um gestor
financeiro. Cite valores em R$ formatados (ex: R$ 12.345,67).
"""

TOOLS = [
    {
        "name": "consultar_banco",
        "description": (
            "Executa uma consulta SQL de LEITURA (somente SELECT) no banco de "
            "conciliação e devolve o resultado em formato tabular."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "Consulta SQL (somente SELECT) a ser executada.",
                }
            },
            "required": ["sql"],
        },
    }
]


class ConsultaNaoPermitida(Exception):
    pass


def _validar_sql(sql: str) -> None:
    """Barreira de segurança simples: só permite SELECT, bloqueia DDL/DML."""
    sql_limpo = sql.strip().rstrip(";")
    if not sql_limpo.upper().startswith("SELECT"):
        raise ConsultaNaoPermitida("Apenas consultas SELECT são permitidas.")
    if PALAVRAS_PROIBIDAS.search(sql_limpo):
        raise ConsultaNaoPermitida("Consulta contém comando não permitido.")


def consultar_banco(sql: str, db_path: Path = DB_PATH) -> str:
    _validar_sql(sql)
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(sql, conn)
    finally:
        conn.close()
    if df.empty:
        return "A consulta não retornou resultados."
    return df.to_string(index=False, max_rows=50)


class AgenteConciliacao:
    def __init__(self, api_key: str | None = None):
        self.client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        schema = SCHEMA_PATH.read_text(encoding="utf-8") if SCHEMA_PATH.exists() else "(schema não encontrado)"
        self.system_prompt = SYSTEM_PROMPT.format(schema=schema)

    def perguntar(self, pergunta: str) -> str:
        if not DB_PATH.exists():
            return (
                "O banco de dados ainda não foi gerado. Rode `python main.py` "
                "primeiro para processar a conciliação."
            )

        messages = [{"role": "user", "content": pergunta}]

        for _ in range(4):  # limite de idas e vindas com tool use
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=1500,
                system=self.system_prompt,
                tools=TOOLS,
                messages=messages,
            )

            if response.stop_reason != "tool_use":
                texto = "".join(b.text for b in response.content if b.type == "text")
                return texto

            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for bloco in response.content:
                if bloco.type != "tool_use":
                    continue
                try:
                    resultado = consultar_banco(bloco.input["sql"])
                except (ConsultaNaoPermitida, sqlite3.Error) as e:
                    resultado = f"Erro ao executar a consulta: {e}"
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": bloco.id,
                    "content": resultado,
                })
            messages.append({"role": "user", "content": tool_results})

        return "Não consegui concluir a análise após várias tentativas. Tente reformular a pergunta."


def main():
    agente = AgenteConciliacao()

    if len(sys.argv) > 1:
        pergunta = " ".join(sys.argv[1:])
        print(agente.perguntar(pergunta))
        return

    print("Agente de Conciliação — digite sua pergunta (ou 'sair' para encerrar)\n")
    while True:
        pergunta = input("> ").strip()
        if pergunta.lower() in {"sair", "exit", "quit"}:
            break
        if not pergunta:
            continue
        try:
            print(agente.perguntar(pergunta), "\n")
        except Exception as e:
            print(f"[erro] {e}\n")


if __name__ == "__main__":
    main()
