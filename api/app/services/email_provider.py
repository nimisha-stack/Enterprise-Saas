"""
app/services/email_provider.py — pluggable email delivery.

EmailProvider is the contract; swap SMTP for Postmark/SES by writing one class.
ConsoleProvider prints instead of sending, so the whole worker pipeline runs
offline in tests and demos.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol


@dataclass
class SentResult:
    provider_message_id: str
    ok: bool = True


class EmailProvider(Protocol):
    def send(self, to: str, subject: str, body_html: str) -> SentResult: ...


class ConsoleProvider:
    """Dev/offline: capture sent mail instead of delivering it."""
    def __init__(self):
        self.outbox: list[dict] = []

    def send(self, to: str, subject: str, body_html: str) -> SentResult:
        self.outbox.append({"to": to, "subject": subject, "body_html": body_html})
        return SentResult(provider_message_id=f"console-{len(self.outbox)}")


class SMTPProvider:
    def __init__(self, host: str, port: int, username: str, password: str,
                 from_addr: str, use_tls: bool = True):
        self._cfg = dict(host=host, port=port, username=username,
                         password=password, from_addr=from_addr, use_tls=use_tls)

    def send(self, to: str, subject: str, body_html: str) -> SentResult:
        import smtplib, uuid
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        c = self._cfg
        msg = MIMEMultipart("alternative")
        msg["Subject"], msg["From"], msg["To"] = subject, c["from_addr"], to
        msg.attach(MIMEText(body_html, "html"))
        with smtplib.SMTP(c["host"], c["port"]) as s:
            if c["use_tls"]:
                s.starttls()
            if c["username"]:
                s.login(c["username"], c["password"])
            s.sendmail(c["from_addr"], [to], msg.as_string())
        return SentResult(provider_message_id=str(uuid.uuid4()))
