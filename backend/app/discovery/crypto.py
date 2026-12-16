"""Cifra de tokens de repositório (INV-9). A chave vem do ambiente, nunca do banco."""
from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


class SecretError(Exception):
    pass


def _fernet() -> Fernet:
    key = get_settings().secret_key
    if not key:
        raise SecretError("secret_key_missing")
    try:
        return Fernet(key.encode())
    except ValueError as exc:
        raise SecretError("secret_key_invalid") from exc


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise SecretError("secret_key_invalid") from exc
