"""AES-GCM encrypted storage for the personal Angel One credentials."""
from __future__ import annotations

import base64
import json
from datetime import datetime, timezone

from Crypto.Cipher import AES
from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.db.session import SessionLocal
from backend.app.models.entities import AppConfiguration


class CredentialVaultError(RuntimeError):
    """Raised when secure credential storage is unavailable or invalid."""


def _encryption_key() -> bytes:
    encoded = get_settings().angel_credentials_encryption_key.strip()
    if not encoded:
        raise CredentialVaultError(
            "Credential encryption is not configured. Set ANGEL_CREDENTIALS_ENCRYPTION_KEY in the backend environment."
        )
    try:
        key = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
    except Exception as exc:
        raise CredentialVaultError("ANGEL_CREDENTIALS_ENCRYPTION_KEY must be a URL-safe base64 encoded 32-byte key.") from exc
    if len(key) != 32:
        raise CredentialVaultError("ANGEL_CREDENTIALS_ENCRYPTION_KEY must decode to exactly 32 bytes.")
    return key


def _encrypt(payload: dict[str, str]) -> str:
    cipher = AES.new(_encryption_key(), AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return json.dumps({
        "nonce": base64.b64encode(cipher.nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "tag": base64.b64encode(tag).decode("ascii"),
    }, separators=(",", ":"))


def _decrypt(value: str) -> dict[str, str]:
    try:
        envelope = json.loads(value)
        cipher = AES.new(_encryption_key(), AES.MODE_GCM, nonce=base64.b64decode(envelope["nonce"]))
        plaintext = cipher.decrypt_and_verify(base64.b64decode(envelope["ciphertext"]), base64.b64decode(envelope["tag"]))
        result = json.loads(plaintext.decode("utf-8"))
        if not all(isinstance(result.get(name), str) and result[name] for name in ("api_key", "client_code", "totp_secret")):
            raise ValueError("Stored credential fields are incomplete.")
        return result
    except CredentialVaultError:
        raise
    except Exception as exc:
        raise CredentialVaultError("Saved Angel One credentials could not be decrypted. Check the encryption key and database backup.") from exc


def get_saved_credentials() -> dict[str, str] | None:
    with SessionLocal() as db:
        row = db.scalar(select(AppConfiguration).where(AppConfiguration.id == 1))
        return _decrypt(row.encrypted_payload) if row else None


def save_credentials(payload: dict[str, str]) -> datetime:
    encrypted = _encrypt(payload)
    now = datetime.now(timezone.utc)
    with SessionLocal.begin() as db:
        row = db.get(AppConfiguration, 1)
        if row is None:
            db.add(AppConfiguration(id=1, encrypted_payload=encrypted, updated_at=now))
        else:
            row.encrypted_payload = encrypted
            row.updated_at = now
    return now
