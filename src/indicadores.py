"""
indicadores.py
--------------
Calcula os KPIs de negócio a partir do resultado da conciliação. Estes são
os indicadores que alimentam o dashboard (Excel e HTML) e que, em um
cenário real, seriam acompanhados semanalmente pela área financeira.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

import pandas as pd


@dataclass
class KPIs:
    total_lancamentos: int
    total_conciliado: int
    total_divergencia_valor: int
    total_divergencia_data: int
    total_somente_erp: int
    total_somente_banco: int
    taxa_conciliacao_pct: float
    valor_total_erp: float
    valor_total_banco: float
    valor_total_divergente: float
    maior_divergencia_valor: float
    dias_medio_atraso_compensacao: float

    def to_dict(self) -> dict:
        return asdict(self)


def calcular_kpis(saida_conciliacao: pd.DataFrame) -> KPIs:
    df = saida_conciliacao
    contagem = df["status_conciliacao"].value_counts()
    total = len(df)
    conciliado = int(contagem.get("CONCILIADO", 0))

    valor_total_erp = float(df["valor_erp"].fillna(0).sum())
    valor_total_banco = float(df["valor_banco"].fillna(0).sum())

    divergentes = df[df["status_conciliacao"] == "DIVERGENCIA_VALOR"]
    valor_total_divergente = float(divergentes["diferenca_valor"].abs().sum())
    maior_divergencia = float(divergentes["diferenca_valor"].abs().max()) if not divergentes.empty else 0.0

    atrasos = df[df["status_conciliacao"] == "DIVERGENCIA_DATA"]
    dias_medio = float(atrasos["diferenca_dias"].abs().mean()) if not atrasos.empty else 0.0

    kpis = KPIs(
        total_lancamentos=total,
        total_conciliado=conciliado,
        total_divergencia_valor=int(contagem.get("DIVERGENCIA_VALOR", 0)),
        total_divergencia_data=int(contagem.get("DIVERGENCIA_DATA", 0)),
        total_somente_erp=int(contagem.get("SOMENTE_ERP", 0)),
        total_somente_banco=int(contagem.get("SOMENTE_BANCO", 0)),
        taxa_conciliacao_pct=round((conciliado / total * 100) if total else 0.0, 2),
        valor_total_erp=round(valor_total_erp, 2),
        valor_total_banco=round(valor_total_banco, 2),
        valor_total_divergente=round(valor_total_divergente, 2),
        maior_divergencia_valor=round(maior_divergencia, 2),
        dias_medio_atraso_compensacao=round(dias_medio, 1),
    )
    return kpis


def por_categoria(saida_conciliacao: pd.DataFrame) -> pd.DataFrame:
    """Quebra a conciliação por categoria (útil para gráficos)."""
    col_categoria = "categoria_erp" if "categoria_erp" in saida_conciliacao.columns else "categoria_banco"
    tabela = (
        saida_conciliacao
        .assign(categoria=saida_conciliacao[col_categoria].fillna(saida_conciliacao.get("categoria_banco")))
        .groupby(["categoria", "status_conciliacao"])
        .size()
        .reset_index(name="quantidade")
    )
    return tabela


def por_centro_custo(saida_conciliacao: pd.DataFrame) -> pd.DataFrame:
    if "centro_custo_erp" not in saida_conciliacao.columns:
        return pd.DataFrame(columns=["centro_custo_erp", "status_conciliacao", "quantidade"])
    tabela = (
        saida_conciliacao
        .groupby(["centro_custo_erp", "status_conciliacao"])
        .size()
        .reset_index(name="quantidade")
    )
    return tabela
