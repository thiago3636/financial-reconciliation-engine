"""
faker_lite.py
-------------
Gerador simples de nomes de empresas e históricos fictícios para popular a
massa de dados de demonstração, sem depender da biblioteca externa `Faker`
(mantém o projeto com o mínimo de dependências possível).
"""

import random

PREFIXOS = [
    "Alfa", "Beta", "Nova", "Prime", "Global", "Master", "Rio", "Sul",
    "Norte", "Central", "Union", "Vetor", "Ápice", "Zenith", "Horizonte",
]

SUFIXOS = [
    "Distribuidora", "Comércio", "Indústria", "Logística", "Serviços",
    "Transportes", "Materiais", "Tecnologia", "Alimentos", "Embalagens",
]

FORMAS = ["Ltda", "S.A.", "ME", "EIRELI"]


def fake_empresa_nome() -> str:
    return f"{random.choice(PREFIXOS)} {random.choice(SUFIXOS)} {random.choice(FORMAS)}"


_TEMPLATES = {
    "Recebimento de Cliente": "Recebimento ref. NF de venda - {empresa}",
    "Pagamento de Fornecedor": "Pagamento de fornecedor - {empresa}",
    "Tarifa Bancária": "Tarifa de manutenção de conta - {empresa}",
    "Estorno": "Estorno de lançamento anterior - {empresa}",
    "Transferência entre Contas": "TED entre contas próprias - {empresa}",
    "Pagamento de Imposto": "Pagamento de guia de imposto - {empresa}",
    "Folha de Pagamento": "Pagamento de folha - {empresa}",
    "Recebimento de Cartão": "Liquidação de cartão de crédito - {empresa}",
    "Pagamento de Frete": "Pagamento de frete/transportadora - {empresa}",
}


def fake_historico(categoria: str, empresa: str) -> str:
    template = _TEMPLATES.get(categoria, "Lançamento diverso - {empresa}")
    return template.format(empresa=empresa)
