"""Fonctions de sécurité : hachage des mots de passe et protection CSRF."""
import hmac
import secrets

from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    # Werkzeug utilise scrypt par défaut sur les versions récentes.
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return check_password_hash(password_hash, password)
    except (ValueError, TypeError):
        return False


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def csrf_tokens_match(expected: str, provided: str) -> bool:
    if not expected or not provided:
        return False
    return hmac.compare_digest(expected, provided)
