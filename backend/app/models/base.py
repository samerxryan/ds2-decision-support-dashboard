"""Socle commun des modèles SQLAlchemy."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from ..extensions import db


def utcnow():
    return datetime.now(timezone.utc)


def new_uuid():
    return uuid.uuid4()


def iso(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value.isoformat()


def num(value):
    """Convertit un Decimal en float pour la sérialisation JSON."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    return value


class UUIDPrimaryKeyMixin:
    id = db.Column(db.Uuid(as_uuid=True), primary_key=True, default=new_uuid)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
