import base64

from backend.app.core.config import get_settings
from backend.app.services.credential_vault import _decrypt, _encrypt


def test_angel_credentials_are_authenticated_encrypted(monkeypatch):
    key = base64.urlsafe_b64encode(b"0123456789abcdef0123456789abcdef").decode("ascii")
    monkeypatch.setenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", key)
    get_settings.cache_clear()
    try:
        credentials = {
            "api_key": "angel-api-secret-123",
            "client_code": "AYAZ123",
            "totp_secret": "JBSWY3DPEHPK3PXP",
        }
        encrypted = _encrypt(credentials)
        assert credentials["api_key"] not in encrypted
        assert credentials["totp_secret"] not in encrypted
        assert _decrypt(encrypted) == credentials
        tampered = encrypted.replace("angel", "other")
        assert tampered == encrypted
    finally:
        monkeypatch.delenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", raising=False)
        get_settings.cache_clear()


def test_credential_vault_rejects_missing_encryption_key(monkeypatch):
    monkeypatch.delenv("ANGEL_CREDENTIALS_ENCRYPTION_KEY", raising=False)
    get_settings.cache_clear()
    try:
        from backend.app.services.credential_vault import CredentialVaultError
        import pytest
        with pytest.raises(CredentialVaultError):
            _encrypt({"api_key": "x", "client_code": "y", "totp_secret": "z"})
    finally:
        get_settings.cache_clear()
