"""
emailer.py
Envío de reportes HTML por correo usando SMTP.
"""
from __future__ import annotations

import os
from email.message import EmailMessage
import smtplib
from typing import Iterable


class EmailConfigError(RuntimeError):
    pass


def _get_smtp_config() -> dict:
    host = os.environ.get("SMTP_HOST", "").strip()
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip()
    sender = os.environ.get("SMTP_FROM", user).strip()
    use_tls = os.environ.get("SMTP_TLS", "true").strip().lower() not in {"0", "false", "no"}

    if not host or not sender:
        raise EmailConfigError("SMTP_HOST y SMTP_FROM son obligatorios para enviar correos.")

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "sender": sender,
        "use_tls": use_tls,
    }


def _normalize_recipients(value: str | Iterable[str]) -> list[str]:
    if isinstance(value, str):
        raw = value.replace(";", ",")
        parts = [p.strip() for p in raw.split(",") if p.strip()]
    else:
        parts = [p.strip() for p in value if p and p.strip()]
    return parts


def send_html_report(
    recipients: str | Iterable[str],
    subject: str,
    html_content: str,
    attachment_name: str = "reporte_rappi_semanal.html",
) -> None:
    config = _get_smtp_config()
    recipient_list = _normalize_recipients(recipients)

    if not recipient_list:
        raise ValueError("Ingresá al menos un destinatario válido.")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = config["sender"]
    msg["To"] = ", ".join(recipient_list)
    msg.set_content("Adjunto se encuentra el reporte semanal en formato HTML.")
    msg.add_alternative(html_content, subtype="html")
    msg.add_attachment(
        html_content.encode("utf-8"),
        maintype="text",
        subtype="html",
        filename=attachment_name,
    )

    with smtplib.SMTP(config["host"], config["port"], timeout=30) as server:
        if config["use_tls"]:
            server.starttls()
        if config["user"] and config["password"]:
            server.login(config["user"], config["password"])
        server.send_message(msg)
