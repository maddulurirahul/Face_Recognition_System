import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


def get_encryption_service() -> Fernet:
    key = os.getenv("BIOMETRIC_ENCRYPTION_KEY")

    if not key:
        raise RuntimeError(
            "BIOMETRIC_ENCRYPTION_KEY is missing from .env"
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "BIOMETRIC_ENCRYPTION_KEY is invalid."
        ) from exc


def encrypt_embedding(embedding: bytes) -> bytes:
    if not isinstance(embedding, bytes) or not embedding:
        raise ValueError("Embedding must be non-empty bytes.")

    return get_encryption_service().encrypt(embedding)


def decrypt_embedding(encrypted_embedding: bytes) -> bytes:
    if not isinstance(encrypted_embedding, bytes) or not encrypted_embedding:
        raise ValueError("Encrypted embedding must be non-empty bytes.")

    try:
        return get_encryption_service().decrypt(encrypted_embedding)
    except InvalidToken as exc:
        raise ValueError(
            "Embedding could not be decrypted. Data may be corrupted "
            "or the encryption key may be incorrect."
        ) from exc
