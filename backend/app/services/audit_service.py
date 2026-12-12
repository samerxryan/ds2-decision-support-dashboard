"""Journal d'audit des événements métier importants."""
from ..extensions import db
from ..models import AuditLog
from .permissions import current_user


def log_action(action, entity_type, entity_id=None, project_id=None, metadata=None):
    actor = current_user()
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        project_id=project_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        meta=metadata or {},
    )
    db.session.add(entry)
    return entry
