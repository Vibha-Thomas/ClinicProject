import os
import base64
from flask import current_app
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

def _get_fernet_instance():
    # Retrieve secret key from env or config
    secret = os.environ.get("SECRET_KEY") or current_app.config.get("SECRET_KEY", "maruthi-dental-local-secret-key-2024")
    # Derive a secure 32-byte key from the secret
    salt = b"MaruthiDentalClinicTokenSalt2026"
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000
    )
    key = base64.urlsafe_b64encode(kdf.derive(secret.encode()))
    return Fernet(key)

def encrypt_token(plain_text: str | None) -> str | None:
    if not plain_text:
        return None
    try:
        f = _get_fernet_instance()
        return f.encrypt(plain_text.encode("utf-8")).decode("utf-8")
    except Exception as e:
        current_app.logger.error("Token encryption failed: %s", str(e))
        return None

def decrypt_token(cipher_text: str | None) -> str | None:
    if not cipher_text:
        return None
    try:
        f = _get_fernet_instance()
        return f.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except Exception as e:
        current_app.logger.error("Token decryption failed: %s", str(e))
        return None
