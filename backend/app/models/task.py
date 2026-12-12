"""Tâches, dépendances et affectations."""
from ..extensions import db
from .base import TimestampMixin, UUIDPrimaryKeyMixin, iso, num, utcnow


class Task(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "tasks"

    phase_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("phases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    entry_criteria = db.Column(db.Text)
    activities = db.Column(db.Text)
    outputs = db.Column(db.Text)
    responsibility_notes = db.Column(db.Text)
    blocked_reason = db.Column(db.Text)
    status = db.Column(db.String(30), nullable=False, default="todo", index=True)
    priority = db.Column(db.String(20), nullable=False, default="medium")
    progress = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    planned_start = db.Column(db.Date)
    planned_end = db.Column(db.Date, index=True)
    actual_start = db.Column(db.Date)
    actual_end = db.Column(db.Date)
    estimated_duration_days = db.Column(db.Integer)
    planned_cost = db.Column(db.Numeric(12, 2))
    actual_cost = db.Column(db.Numeric(12, 2))

    assignments = db.relationship(
        "TaskAssignment", backref="task", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        db.CheckConstraint("progress >= 0 AND progress <= 100", name="ck_tasks_progress_range"),
        db.CheckConstraint(
            "estimated_duration_days IS NULL OR estimated_duration_days >= 0",
            name="ck_tasks_duration_positive",
        ),
        db.CheckConstraint(
            "planned_cost IS NULL OR planned_cost >= 0", name="ck_tasks_planned_cost_positive"
        ),
        db.CheckConstraint(
            "actual_cost IS NULL OR actual_cost >= 0", name="ck_tasks_actual_cost_positive"
        ),
    )

    def project(self):
        return self.phase.project if self.phase else None

    def to_dict(self):
        return {
            "id": str(self.id),
            "phase_id": str(self.phase_id),
            "project_id": str(self.phase.project_id) if self.phase else None,
            "phase_name": self.phase.name if self.phase else None,
            "title": self.title,
            "description": self.description,
            "entry_criteria": self.entry_criteria,
            "activities": self.activities,
            "outputs": self.outputs,
            "responsibility_notes": self.responsibility_notes,
            "blocked_reason": self.blocked_reason,
            "status": self.status,
            "priority": self.priority,
            "progress": num(self.progress),
            "planned_start": iso(self.planned_start),
            "planned_end": iso(self.planned_end),
            "actual_start": iso(self.actual_start),
            "actual_end": iso(self.actual_end),
            "estimated_duration_days": self.estimated_duration_days,
            "planned_cost": num(self.planned_cost),
            "actual_cost": num(self.actual_cost),
            "assignees": [
                {
                    "assignment_id": str(a.id),
                    "user_id": str(a.user_id),
                    "full_name": a.user.full_name if a.user else None,
                    "allocation_percent": num(a.allocation_percent),
                }
                for a in self.assignments
            ],
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }


class TaskDependency(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        db.UniqueConstraint("predecessor_task_id", "successor_task_id", name="uq_dependency_pair"),
        db.CheckConstraint("predecessor_task_id <> successor_task_id", name="ck_dependency_not_self"),
    )

    predecessor_task_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    successor_task_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dependency_type = db.Column(db.String(2), nullable=False, default="FS")
    lag_days = db.Column(db.Integer, nullable=False, default=0)

    predecessor = db.relationship("Task", foreign_keys=[predecessor_task_id], lazy="joined")
    successor = db.relationship("Task", foreign_keys=[successor_task_id], lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "predecessor_task_id": str(self.predecessor_task_id),
            "successor_task_id": str(self.successor_task_id),
            "dependency_type": self.dependency_type,
            "lag_days": self.lag_days,
        }


class TaskAssignment(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "task_assignments"
    __table_args__ = (
        db.UniqueConstraint("task_id", "user_id", name="uq_task_assignment"),
        db.CheckConstraint(
            "allocation_percent >= 0 AND allocation_percent <= 100",
            name="ck_assignment_allocation_range",
        ),
    )

    task_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    allocation_percent = db.Column(db.Numeric(5, 2), nullable=False, default=100)
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "task_id": str(self.task_id),
            "user_id": str(self.user_id),
            "allocation_percent": num(self.allocation_percent),
            "assigned_at": iso(self.assigned_at),
        }
