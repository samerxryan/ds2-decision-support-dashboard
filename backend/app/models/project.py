"""Projets et phases."""
from ..extensions import db
from .base import TimestampMixin, UUIDPrimaryKeyMixin, iso, num, utcnow


class Project(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "projects"

    name = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    objective = db.Column(db.Text)
    success_criteria = db.Column(db.Text)
    methodology = db.Column(db.String(40))
    status = db.Column(db.String(30), nullable=False, default="planned", index=True)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    budget = db.Column(db.Numeric(12, 2))
    currency = db.Column(db.String(3), nullable=False, default="TND")
    owner_id = db.Column(db.Uuid(as_uuid=True), db.ForeignKey("users.id"), nullable=False, index=True)
    archived_at = db.Column(db.DateTime(timezone=True))

    owner = db.relationship("User", lazy="joined")
    members = db.relationship(
        "ProjectMember", backref="project", cascade="all, delete-orphan", lazy="selectin"
    )
    phases = db.relationship(
        "Phase",
        backref="project",
        cascade="all, delete-orphan",
        order_by="Phase.sequence_order",
        lazy="selectin",
    )

    __table_args__ = (
        db.CheckConstraint("budget IS NULL OR budget >= 0", name="ck_projects_budget_positive"),
        db.CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="ck_projects_dates_order",
        ),
    )

    def to_dict(self, with_counts=False):
        data = {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "objective": self.objective,
            "success_criteria": self.success_criteria,
            "methodology": self.methodology,
            "status": self.status,
            "start_date": iso(self.start_date),
            "end_date": iso(self.end_date),
            "budget": num(self.budget),
            "currency": self.currency,
            "owner_id": str(self.owner_id),
            "owner": self.owner.to_dict(with_roles=False) if self.owner else None,
            "archived_at": iso(self.archived_at),
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if with_counts:
            data["phase_count"] = len(self.phases)
            data["task_count"] = sum(len(phase.tasks) for phase in self.phases)
            data["member_count"] = len(self.members)
        return data


class Phase(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "phases"
    __table_args__ = (
        db.UniqueConstraint("project_id", "sequence_order", name="uq_phase_sequence"),
    )

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    sequence_order = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(30), nullable=False, default="planned")

    tasks = db.relationship(
        "Task",
        backref="phase",
        cascade="all, delete-orphan",
        order_by="Task.created_at",
        lazy="selectin",
    )

    def to_dict(self, with_tasks=False):
        data = {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "name": self.name,
            "description": self.description,
            "sequence_order": self.sequence_order,
            "start_date": iso(self.start_date),
            "end_date": iso(self.end_date),
            "status": self.status,
            "task_count": len(self.tasks),
        }
        if with_tasks:
            data["tasks"] = [task.to_dict() for task in self.tasks]
        return data
