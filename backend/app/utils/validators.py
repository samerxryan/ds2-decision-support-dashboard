"""Validation des entrées API.

Chaque fonction lève une ApiError avec un détail par champ afin que le frontend
puisse afficher un message proche du champ concerné.
"""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from .errors import ApiError

DATE_FORMATS = ("%Y-%m-%d",)


class ValidationBag:
    """Collecte les erreurs de plusieurs champs avant de lever une exception."""

    def __init__(self):
        self.errors = {}

    def add(self, field, message):
        self.errors.setdefault(field, message)

    def raise_if_any(self):
        if self.errors:
            raise ApiError(
                "VALIDATION_ERROR",
                "Certaines données sont invalides.",
                422,
                self.errors,
            )


def get_payload(data):
    if data is None:
        raise ApiError("VALIDATION_ERROR", "Corps JSON requis.", 400)
    if not isinstance(data, dict):
        raise ApiError("VALIDATION_ERROR", "Le corps de la requête doit être un objet JSON.", 400)
    return data


def parse_date(value, field, bag, required=False):
    if value in (None, ""):
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        bag.add(field, "Format de date attendu : AAAA-MM-JJ.")
        return None
    try:
        return datetime.strptime(value.strip(), DATE_FORMATS[0]).date()
    except ValueError:
        bag.add(field, "Format de date attendu : AAAA-MM-JJ.")
        return None


def parse_decimal(value, field, bag, required=False, minimum=None, maximum=None):
    if value in (None, ""):
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        bag.add(field, "Valeur numérique attendue.")
        return None
    if not number.is_finite():
        bag.add(field, "Valeur numérique attendue.")
        return None
    if minimum is not None and number < Decimal(str(minimum)):
        bag.add(field, f"La valeur doit être supérieure ou égale à {minimum}.")
        return None
    if maximum is not None and number > Decimal(str(maximum)):
        bag.add(field, f"La valeur doit être inférieure ou égale à {maximum}.")
        return None
    return number


def parse_int(value, field, bag, required=False, minimum=None, maximum=None):
    if value in (None, ""):
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if isinstance(value, bool):
        bag.add(field, "Nombre entier attendu.")
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        bag.add(field, "Nombre entier attendu.")
        return None
    if minimum is not None and number < minimum:
        bag.add(field, f"La valeur doit être supérieure ou égale à {minimum}.")
        return None
    if maximum is not None and number > maximum:
        bag.add(field, f"La valeur doit être inférieure ou égale à {maximum}.")
        return None
    return number


def parse_string(value, field, bag, required=False, max_length=255, allow_blank=False):
    if value is None:
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if not isinstance(value, str):
        bag.add(field, "Texte attendu.")
        return None
    cleaned = value.strip()
    if not cleaned and not allow_blank:
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if len(cleaned) > max_length:
        bag.add(field, f"Maximum {max_length} caractères.")
        return None
    return cleaned


def parse_choice(value, field, bag, allowed, required=True):
    if value in (None, ""):
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if value not in allowed:
        bag.add(field, "Valeur non autorisée.")
        return None
    return value


def parse_uuid(value, field, bag, required=True):
    if value in (None, ""):
        if required:
            bag.add(field, "Identifiant obligatoire.")
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        bag.add(field, "Identifiant invalide.")
        return None


def parse_bool(value, field, bag):
    if isinstance(value, bool):
        return value
    if value in ("true", "false"):
        return value == "true"
    if value in (0, 1):
        return bool(value)
    bag.add(field, "Valeur booléenne attendue.")
    return None


def parse_datetime(value, field, bag, required=False):
    """Accepte une date simple ou une date-heure ISO ; stocke en UTC."""
    if value in (None, ""):
        if required:
            bag.add(field, "Ce champ est obligatoire.")
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if not isinstance(value, str):
        bag.add(field, "Format de date-heure attendu.")
        return None
    cleaned = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError:
        bag.add(field, "Format de date-heure attendu (AAAA-MM-JJ ou ISO 8601).")
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed
