"""
notificacao.py
---------------
Envio automático de e-mail com o resumo da conciliação ao final do
pipeline. Usa SMTP padrão (smtplib), configurável por variáveis de
ambiente — não depende de nenhum serviço pago.

Se as variáveis de ambiente não estiverem configuradas, o envio é
simplesmente pulado (com aviso no log) para não quebrar o pipeline em
ambientes de desenvolvimento/demonstração.

Variáveis de ambiente esperadas:
  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, EMAIL_DESTINATARIO
"""

from __future__ import annotations

import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from indicadores import KPIs

logger = logging.getLogger("reconciliation.notificacao")


def _corpo_email(kpis: KPIs) -> str:
    return f"""\
<html>
<body style="font-family: Arial, sans-serif; color: #2A2F36;">
  <h2 style="color:#1F4E78;">Financial Reconciliation Engine — Resumo</h2>
  <p>A conciliação financeira foi executada com sucesso. Resumo abaixo:</p>
  <table cellpadding="8" style="border-collapse: collapse; width: 100%;">
    <tr style="background:#1F4E78; color:white;">
      <th align="left">Indicador</th><th align="left">Valor</th>
    </tr>
    <tr style="background:#f5f7fa;"><td>Total de Lançamentos</td><td>{kpis.total_lancamentos}</td></tr>
    <tr><td>Taxa de Conciliação</td><td>{kpis.taxa_conciliacao_pct}%</td></tr>
    <tr style="background:#f5f7fa;"><td>Divergências de Valor</td><td>{kpis.total_divergencia_valor}</td></tr>
    <tr><td>Divergências de Data</td><td>{kpis.total_divergencia_data}</td></tr>
    <tr style="background:#f5f7fa;"><td>Somente no ERP</td><td>{kpis.total_somente_erp}</td></tr>
    <tr><td>Somente no Banco</td><td>{kpis.total_somente_banco}</td></tr>
    <tr style="background:#f5f7fa;"><td>Maior Divergência de Valor</td><td>R$ {kpis.maior_divergencia_valor:,.2f}</td></tr>
  </table>
  <p style="margin-top:16px; font-size:12px; color:#889;">
    Relatório completo em anexo / disponível em output/divergencias.xlsx e output/dashboard.html
  </p>
</body>
</html>
"""


def enviar_email_resumo(kpis: KPIs, anexos: list[str] | None = None) -> bool:
    host = os.environ.get("SMTP_HOST")
    porta = os.environ.get("SMTP_PORT", "587")
    usuario = os.environ.get("SMTP_USER")
    senha = os.environ.get("SMTP_PASSWORD")
    destinatario = os.environ.get("EMAIL_DESTINATARIO")

    if not all([host, usuario, senha, destinatario]):
        logger.warning(
            "Variáveis de ambiente de SMTP não configuradas — envio de e-mail "
            "pulado (isso é esperado em ambiente de demonstração)."
        )
        return False

    msg = MIMEMultipart("mixed")
    msg["Subject"] = f"[Financial Reconciliation Engine] Taxa de conciliação: {kpis.taxa_conciliacao_pct}%"
    msg["From"] = usuario
    msg["To"] = destinatario
    msg.attach(MIMEText(_corpo_email(kpis), "html"))

    for caminho in anexos or []:
        try:
            with open(caminho, "rb") as f:
                parte = MIMEText(f.read(), "base64")
                parte.add_header("Content-Disposition", "attachment", filename=caminho.split("/")[-1])
                msg.attach(parte)
        except FileNotFoundError:
            logger.warning("Anexo não encontrado: %s", caminho)

    with smtplib.SMTP(host, int(porta)) as server:
        server.starttls()
        server.login(usuario, senha)
        server.send_message(msg)

    logger.info("E-mail de resumo enviado para %s", destinatario)
    return True
