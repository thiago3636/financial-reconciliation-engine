"""
test_conciliacao.py
--------------------
Testes automatizados do núcleo do pipeline: tratamento, conciliação e
cálculo de KPIs. Rodar com:

    pytest tests/ -v
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tratamento import tratar_lancamentos      # noqa: E402
from conciliacao import conciliar               # noqa: E402
from indicadores import calcular_kpis           # noqa: E402


def _linha(documento, data, valor, contraparte="EMPRESA TESTE", categoria="Recebimento de Cliente",
           historico="teste", centro_custo="Comercial", origem="ERP"):
    return {
        "documento": documento, "data": data, "categoria": categoria, "valor": valor,
        "contraparte": contraparte, "historico": historico, "centro_custo": centro_custo,
        "origem": origem,
    }


@pytest.fixture
def base_erp():
    return pd.DataFrame([
        _linha("DOC-1", "2025-05-01", 1000.00),
        _linha("DOC-2", "2025-05-02", 2500.50),
        _linha("DOC-3", "2025-05-03", 300.00),   # só existe no ERP
        _linha("DOC-4", "2025-05-04", 750.00),   # divergência de valor no banco
        _linha("DOC-5", "2025-05-05", 400.00),   # divergência de data no banco
    ])


@pytest.fixture
def base_banco():
    return pd.DataFrame([
        _linha("DOC-1", "2025-05-01", 1000.00, origem="Banco"),
        _linha("DOC-2", "2025-05-02", 2500.50, origem="Banco"),
        _linha("DOC-4", "2025-05-04", 700.00, origem="Banco"),   # diferença de R$ 50
        _linha("DOC-5", "2025-05-09", 400.00, origem="Banco"),   # 4 dias de diferença
        _linha("DOC-6", "2025-05-06", 900.00, origem="Banco"),   # só existe no Banco
    ])


class TestTratamento:
    def test_tipos_convertidos_corretamente(self, base_erp):
        tratado = tratar_lancamentos(base_erp)
        assert pd.api.types.is_datetime64_any_dtype(tratado["data"])
        assert pd.api.types.is_float_dtype(tratado["valor"])

    def test_texto_padronizado_maiuscula_sem_acento(self):
        df = pd.DataFrame([_linha("DOC-1", "2025-05-01", 100, contraparte="José & Cia Ltda")])
        tratado = tratar_lancamentos(df)
        assert tratado.loc[0, "contraparte"] == "JOSE & CIA LTDA"

    def test_remove_duplicidade_exata(self):
        df = pd.DataFrame([
            _linha("DOC-1", "2025-05-01", 100),
            _linha("DOC-1", "2025-05-01", 100),
        ])
        tratado = tratar_lancamentos(df)
        assert len(tratado) == 1

    def test_remove_linha_com_valor_invalido(self):
        df = pd.DataFrame([
            _linha("DOC-1", "2025-05-01", 100),
            _linha("DOC-2", "2025-05-01", None),
        ])
        tratado = tratar_lancamentos(df)
        assert len(tratado) == 1


class TestConciliacao:
    def test_lancamento_identico_e_conciliado(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        status_doc1 = resultado.loc[resultado["documento"] == "DOC-1", "status_conciliacao"].iloc[0]
        assert status_doc1 == "CONCILIADO"

    def test_divergencia_de_valor_detectada(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        status_doc4 = resultado.loc[resultado["documento"] == "DOC-4", "status_conciliacao"].iloc[0]
        assert status_doc4 == "DIVERGENCIA_VALOR"

    def test_divergencia_de_data_fora_da_tolerancia(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        status_doc5 = resultado.loc[resultado["documento"] == "DOC-5", "status_conciliacao"].iloc[0]
        assert status_doc5 == "DIVERGENCIA_DATA"

    def test_lancamento_somente_no_erp(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        status_doc3 = resultado.loc[resultado["documento"] == "DOC-3", "status_conciliacao"].iloc[0]
        assert status_doc3 == "SOMENTE_ERP"

    def test_lancamento_somente_no_banco(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        status_doc6 = resultado.loc[resultado["documento"] == "DOC-6", "status_conciliacao"].iloc[0]
        assert status_doc6 == "SOMENTE_BANCO"

    def test_total_de_linhas_preservado(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        # 6 documentos distintos no total (DOC-1 a DOC-6)
        assert resultado["documento"].nunique() == 6


class TestIndicadores:
    def test_taxa_conciliacao_calculada_corretamente(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        kpis = calcular_kpis(resultado)
        # 2 conciliados (DOC-1, DOC-2) em 6 lançamentos = 33.33%
        assert kpis.total_conciliado == 2
        assert kpis.taxa_conciliacao_pct == pytest.approx(33.33, abs=0.1)

    def test_maior_divergencia_de_valor(self, base_erp, base_banco):
        erp = tratar_lancamentos(base_erp)
        banco = tratar_lancamentos(base_banco)
        resultado = conciliar(erp, banco)
        kpis = calcular_kpis(resultado)
        assert kpis.maior_divergencia_valor == pytest.approx(50.00, abs=0.01)
