# SPDX-License-Identifier: Apache-2.0
"""Credential-delivery seam: real SMTP when configured, console fallback when not.

Configuration is environment-driven (the deployment settings module is not the
place for secrets): `SOMA_SMTP_HOST` · `SOMA_SMTP_PORT` · `SOMA_SMTP_USER` ·
`SOMA_SMTP_PASSWORD` · `SOMA_SMTP_FROM` · `SOMA_SMTP_STARTTLS`.

Honest delivery contract (docs/34 gap 7, OI-1):
* SMTP **unconfigured** → the invite is printed to the console (operator
  hand-off). This is a documented fallback, and the UI/report says exactly that.
* SMTP **configured but failing** → FAIL CLOSED: delivery is reported as
  failed with the real error. Success is never faked, and the temporary
  credential is never printed to the console on this path.

Privacy (SEC-SFT-05): nothing in this module writes to the audit trail —
callers audit the delivery MODE only, never the credential itself.
"""
from __future__ import annotations

import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr


class MailDeliveryError(RuntimeError):
    """SMTP delivery failed — fail closed, never fake success."""


@dataclass(frozen=True)
class MailConfig:
    """One resolved SMTP configuration (from SOMA_SMTP_* env)."""

    host: str
    port: int
    from_addr: str
    user: str = ""
    secret: str = ""
    starttls: bool = True


@dataclass(frozen=True)
class InviteDelivery:
    """Outcome of one credential hand-off — what the report shows the operator.

    ``password`` is the temporary credential only so the console hand-off (and
    operator re-issuance tooling) can pass it on; it is NEVER stored in audit
    payloads or logs."""

    mode: str  # "sent" | "console" | "failed"
    detail: str
    to: str = ""
    error: str = ""
    password: str = ""


def load_mail_config() -> MailConfig | None:
    """Resolve SMTP config from the environment; ``None`` when unconfigured."""
    import os

    host = (os.environ.get("SOMA_SMTP_HOST") or "").strip()
    if not host:
        return None
    port_raw = (os.environ.get("SOMA_SMTP_PORT") or "").strip() or "587"
    try:
        port = int(port_raw)
    except ValueError:
        port = 587
    starttls = (os.environ.get("SOMA_SMTP_STARTTLS") or "1").strip().lower() not in (
        "0",
        "false",
        "no",
    )
    return MailConfig(
        host=host,
        port=port,
        from_addr=(os.environ.get("SOMA_SMTP_FROM") or "").strip(),
        user=(os.environ.get("SOMA_SMTP_USER") or "").strip(),
        secret=os.environ.get("SOMA_SMTP_PASSWORD") or "",
        starttls=starttls,
    )


def send_message(*, to: str, subject: str, body: str, config: MailConfig) -> None:
    """Send one plain-text message over real SMTP.

    Raises MailDeliveryError on ANY transport/auth failure (fail closed)."""
    if not config.from_addr:
        raise MailDeliveryError("SOMA_SMTP_FROM is not set — refusing to send without a sender")
    if not to:
        raise MailDeliveryError("no recipient — refusing to send")
    message = EmailMessage()
    message["From"] = formataddr(("SomaFoodTracking", config.from_addr))
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(config.host, config.port, timeout=15) as client:
            if config.starttls:
                client.starttls(context=ssl.create_default_context())
            if config.user:
                client.login(config.user, config.secret)
            client.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise MailDeliveryError(f"SMTP delivery to {to} failed: {exc}") from exc


def _invite_body(*, username: str, temporary_password: str, headline: str) -> str:
    return (
        f"{headline}\n\n"
        f"Your SomaFoodTracking account is ready.\n\n"
        f"  username: {username}\n"
        f"  temporary password: {temporary_password}\n\n"
        "Sign in and change this credential at first use.\n"
    )


def deliver_invite(
    *,
    to: str,
    username: str,
    temporary_password: str,
    config: MailConfig | None,
    subject: str = "Your SomaFoodTracking account",
    headline: str = "Welcome to SomaFoodTracking.",
    echo=print,
) -> InviteDelivery:
    """Hand over one user's first credential — honestly.

    SMTP unconfigured → console fallback (documented, OI-1): the invite is
    printed for the operator to hand over and the delivery says so. SMTP
    configured → real send; failure FAILS CLOSED (mode "failed", real error).
    """
    if config is None:
        body = _invite_body(
            username=username, temporary_password=temporary_password, headline=headline
        )
        echo(
            "[invite] console fallback — SMTP is not configured "
            "(SOMA_SMTP_HOST unset). The invite is printed here for the operator "
            "to hand over:\n"
            f"  to: {to}\n"
            f"  username: {username}\n"
            f"  temporary password: {temporary_password}\n"
            f"---\n{body}--- end invite (console) ---"
        )
        return InviteDelivery(
            mode="console",
            detail=(
                "SMTP is not configured (SOMA_SMTP_HOST unset) — the invite was printed "
                "to the console for the operator to hand over (documented fallback, OI-1)"
            ),
            to=to,
            password=temporary_password,
        )
    body = _invite_body(username=username, temporary_password=temporary_password, headline=headline)
    try:
        send_message(to=to, subject=subject, body=body, config=config)
    except MailDeliveryError as exc:
        return InviteDelivery(
            mode="failed",
            detail=(
                f"SMTP is configured ({config.host}:{config.port}) but delivery FAILED — "
                "no credential was handed over. Re-send the invite once the mail relay "
                "is reachable (fail closed, never faked)."
            ),
            to=to,
            error=str(exc),
            password=temporary_password,
        )
    return InviteDelivery(
        mode="sent",
        detail=f"invite sent by SMTP ({config.host}:{config.port}) to {to}",
        to=to,
        password=temporary_password,
    )
