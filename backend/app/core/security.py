"""Password hashing and login tokens (standard library + cryptography)."""
import base64
import hashlib
import hmac
import secrets
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken

from backend.app.core.config import settings

_N, _R, _P = 2**14, 8, 1
# A separate key, derived from ENCRYPTION_KEY, so tokens and stored secrets don't share one.
_token_box = Fernet(base64.urlsafe_b64encode(
    hashlib.sha256(b"auth-token:" + settings.encryption_key.encode()).digest()))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=_N, r=_R, p=_P)
        return hmac.compare_digest(actual, bytes.fromhex(digest))
    except ValueError:
        return False


def create_token(user_id: UUID) -> str:
    return _token_box.encrypt(str(user_id).encode()).decode()


def read_token(token: str) -> UUID | None:
    try:
        ttl = settings.token_hours * 3600
        return UUID(_token_box.decrypt(token.encode(), ttl=ttl).decode())
    except (InvalidToken, ValueError):
        return None
