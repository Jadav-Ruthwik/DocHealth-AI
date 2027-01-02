"""Small dependency-free signed bearer-token authentication.

For a production healthcare deployment, use a managed identity provider,
server-side sessions, and a formally reviewed security architecture.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import defaultdict, deque
from binascii import Error as Base64Error
from threading import Lock

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppUser

_TOKEN_SECRET = os.getenv("DOCHEALTH_SECRET_KEY", "")
if not _TOKEN_SECRET:
    _TOKEN_SECRET = secrets.token_urlsafe(48)
    print("WARNING: DOCHEALTH_SECRET_KEY is not configured; sessions will reset when the server restarts.")

bearer = HTTPBearer(auto_error=False)
_attempts = defaultdict(deque)
_attempt_lock = Lock()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 450000)
    return "pbkdf2_sha256$450000$" + salt.hex() + "$" + digest.hex()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations, salt, expected = password_hash.split("$")
        if algorithm != "pbkdf2_sha256" or not 100000 <= int(iterations) <= 1000000:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_token(user_id: int) -> str:
    payload = _b64_encode(json.dumps({"sub": user_id, "exp": int(time.time()) + 3600 * 12}, separators=(",", ":")).encode())
    signature = _b64_encode(hmac.new(_TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).digest())
    return payload + "." + signature


def decode_token(token: str):
    try:
        payload, signature = token.split(".", 1)
        expected = _b64_encode(hmac.new(_TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        data = json.loads(_b64_decode(payload))
        if int(data["exp"]) < int(time.time()) or not isinstance(data["sub"], int):
            return None
        return data["sub"]
    except (ValueError, KeyError, TypeError, UnicodeDecodeError, Base64Error):
        return None


def limit_auth_attempts(request: Request):
    # Basic defense in depth. For multiple replicas, replace with Redis/rate-limit proxy.
    address = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with _attempt_lock:
        entries = _attempts[address]
        while entries and now - entries[0] > 300:
            entries.popleft()
        if len(entries) >= 20:
            raise HTTPException(status_code=429, detail="Too many authentication attempts. Try again later.")
        entries.append(now)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> AppUser:
    user_id = decode_token(credentials.credentials) if credentials and credentials.scheme.lower() == "bearer" else None
    if user_id is None:
        raise HTTPException(status_code=401, detail="Please sign in to continue.", headers={"WWW-Authenticate": "Bearer"})
    user = db.query(AppUser).filter(AppUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Session has expired.", headers={"WWW-Authenticate": "Bearer"})
    return user
