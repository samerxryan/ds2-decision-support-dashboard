"""Suivi : coûts, qualité, risques, décisions et journal d'audit."""
from ..extensions import db
from .base import TimestampMixin, UUIDPrimaryKeyMixin, iso, num, utcnow


class CostEntry(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "cost_entries"

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="SET NULL"))
    label = db.Column(db.String(180), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    entry_date = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(60))
    created_by = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    creator = db.relationship("User", lazy="joined")
    task = db.relationship("Task", lazy="joined")

    __table_args__ = (
        db.CheckConstraint("amount >= 0", name="ck_cost_entries_amount_positive"),
    )

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "task_id": str(self.task_id) if self.task_id else None,
            "task_title": self.task.title if self.task else None,
            "label": self.label,
            "amount": num(self.amount),
            "entry_date": iso(self.entry_date),
            "category": self.category,
            "created_by": str(self.created_by),
            "created_by_name": self.creator.full_name if self.creator else None,
            "created_at": iso(self.created_at),
        }


class QualityCheck(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "quality_checks"

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    task_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="SET NULL"))
    title = db.Column(db.String(180), nullable=False)
    criteria = db.Column(db.Text)
    result = db.Column(db.String(20), nullable=False, default="pending")
    checked_at = db.Column(db.DateTime(timezone=True))
    checked_by = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id"))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    task = db.relationship("Task", lazy="joined")
    checker = db.relationship("User", lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "task_id": str(self.task_id) if self.task_id else None,
            "task_title": self.task.title if self.task else None,
            "title": self.title,
            "criteria": self.criteria,
            "result": self.result,
            "checked_at": iso(self.checked_at),
            "checked_by": str(self.checked_by) if self.checked_by else None,
            "checked_by_name": self.checker.full_name if self.checker else None,
            "notes": self.notes,
            "created_at": iso(self.created_at),
        }


class Risk(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "risks"

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    probability = db.Column(db.SmallInteger)
    impact = db.Column(db.SmallInteger)
    mitigation_plan = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, default="open")
    owner_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    owner = db.relationship("User", lazy="joined")

    __table_args__ = (
        db.CheckConstraint(
            "probability IS NULL OR (probability >= 1 AND probability <= 5)",
            name="ck_risk_probability_range",
        ),
        db.CheckConstraint(
            "impact IS NULL OR (impact >= 1 AND impact <= 5)", name="ck_risk_impact_range"
        ),
    )

    def severity(self):
        if self.probability is None or self.impact is None:
            return None
        return self.probability * self.impact

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "title": self.title,
            "description": self.description,
            "probability": self.probability,
            "impact": self.impact,
            "severity": self.severity(),
            "mitigation_plan": self.mitigation_plan,
            "status": self.status,
            "owner_id": str(self.owner_id) if self.owner_id else None,
            "owner_name": self.owner.full_name if self.owner else None,
            "created_at": iso(self.created_at),
        }


class Decision(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "decisions"

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    related_task_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="SET NULL"))
    title = db.Column(db.String(180), nullable=False)
    context = db.Column(db.Text)
    decision_text = db.Column(db.Text, nullable=False)
    rationale = db.Column(db.Text)
    action_plan = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, default="proposed")
    decided_by = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id"), nullable=False)
    decided_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    decider = db.relationship("User", lazy="joined")
    task = db.relationship("Task", lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "related_task_id": str(self.related_task_id) if self.related_task_id else None,
            "related_task_title": self.task.title if self.task else None,
            "title": self.title,
            "context": self.context,
            "decision_text": self.decision_text,
            "rationale": self.rationale,
            "action_plan": self.action_plan,
            "status": self.status,
            "decided_by": str(self.decided_by),
            "decided_by_name": self.decider.full_name if self.decider else None,
            "decided_at": iso(self.decided_at),
        }


class AuditLog(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "audit_logs"

    actor_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id", ondelete="SET NULL"))
    project_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="SET NULL"))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.Uuid(as_uuid=True))
    meta = db.Column("metadata", db.JSON, nullable=False, default=dict)

    actor = db.relationship("User", lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "actor_id": str(self.actor_id) if self.actor_id else None,
            "actor_name": self.actor.full_name if self.actor else None,
            "project_id": str(self.project_id) if self.project_id else None,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": str(self.entity_id) if self.entity_id else None,
            "metadata": self.meta,
            "created_at": iso(self.created_at),
        }
