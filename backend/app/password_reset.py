"""Single-use password recovery using a verified transactional email provider.

Set RESEND_API_KEY, RESET_FROM_EMAIL and APP_PUBLIC_URL on the backend.
No secret, token or patient information is ever logged.
"""
import hashlib
import json
import os
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from urllib.parse import quote

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import AppUser, PasswordResetToken


GENERIC_MESSAGE = "If an account exists for this address, a recovery link will be sent."
RESET_LIFETIME_MINUTES = 20


def email_configured() -> bool:
    return bool(os.getenv("RESEND_API_KEY") and os.getenv("RESET_FROM_EMAIL"))


def _send_email(recipient: str, reset_url: str) -> None:
    """Send via HTTPS rather than SMTP (which many cloud hosts block)."""
    sender = os.getenv("RESET_FROM_EMAIL", "")
    api_key = os.getenv("RESEND_API_KEY", "")
    if not (sender and api_key):
        raise RuntimeError("Password recovery email is not configured.")

    payload = json.dumps({
        "from": sender,
        "to": [recipient],
        "subject": "Reset your DocHealth AI password",
        "text": (
            "A password reset was requested for your DocHealth AI account.\n\n"
            f"Open this link to set a new password (expires in {RESET_LIFETIME_MINUTES} minutes):\n"
            f"{reset_url}\n\n"
            "If you didn't request this, ignore this email. Never share this link."
        ),
    }).encode("utf-8")
    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError("Email provider did not accept the message.")


def request_reset(db: Session, email: str) -> dict:
    if not email_configured():
        raise HTTPException(
            status_code=503,
            detail="Password recovery email is not configured yet. Contact the administrator.",
        )

    user = db.query(AppUser).filter(AppUser.email == email).first()
    if user is None:
        return {"message": GENERIC_MESSAGE}

    now = datetime.utcnow()
    most_recent = db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
    ).order_by(PasswordResetToken.created_at.desc()).first()
    if most_recent and most_recent.created_at > now - timedelta(seconds=60):
        return {"message": GENERIC_MESSAGE}

    raw_token = secrets.token_urlsafe(32)
    record = PasswordResetToken(
        user_id=user.id,
        token_digest=hashlib.sha256(raw_token.encode("ascii")).hexdigest(),
        expires_at=now + timedelta(minutes=RESET_LIFETIME_MINUTES),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    website = os.getenv("APP_PUBLIC_URL", "https://dochealthai.vercel.app").rstrip("/")
    # A URL fragment is not sent to the site web server in HTTP requests.
    reset_url = website + "/#reset-password=" + quote(raw_token, safe="")
    try:
        _send_email(email, reset_url)
    except (urllib.error.URLError, OSError, RuntimeError, TimeoutError, ValueError):
        db.delete(record)
        db.commit()
        # No token, URL, email address or provider response is printed.
        raise HTTPException(
            status_code=503,
            detail="Password recovery email could not be delivered. Please try again later.",
        )
    return {"message": GENERIC_MESSAGE}


def consume_reset(db: Session, token: str, new_password: str) -> dict:
    if not token or len(token) > 256:
        raise HTTPException(400, "Invalid or expired reset link.")
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.utcnow()
    # Perform a conditional update so simultaneous submissions cannot both use it.
    from sqlalchemy import update
    update_result = db.execute(
        update(PasswordResetToken).where(
            PasswordResetToken.token_digest == digest,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        ).values(used_at=now)
    )
    if update_result.rowcount != 1:
        db.rollback()
        raise HTTPException(400, "Invalid or expired reset link.")

    reset = db.query(PasswordResetToken).filter(PasswordResetToken.token_digest == digest).first()
    user = db.query(AppUser).filter(AppUser.id == reset.user_id).first()
    if user is None:
        db.rollback()
        raise HTTPException(400, "Invalid or expired reset link.")

    user.password_hash = hash_password(new_password)
    # Invalidate all other pending reset links for this user.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now}, synchronize_session=False)
    db.commit()
    return {"message": "Password updated. You can now sign in with your new password."}
