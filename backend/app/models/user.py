"""Utilisateurs, rôles et appartenance aux projets."""
from ..extensions import db
from .base import TimestampMixin, UUIDPrimaryKeyMixin, iso, utcnow


class Role(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "roles"

    name = db.Column(db.String(40), unique=True, nullable=False)
    description = db.Column(db.Text)

    def to_dict(self):
        return {"id": str(self.id), "name": self.name, "description": self.description}


user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Uuid(as_uuid=True), db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("role_id", db.Uuid(as_uuid=True), db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)


class User(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    job_title = db.Column(db.String(120))
    password_hash = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    roles = db.relationship("Role", secondary=user_roles, lazy="selectin")

    def role_names(self):
        return sorted(role.name for role in self.roles)

    def has_role(self, name):
        return any(role.name == name for role in self.roles)

    def to_dict(self, with_roles=True):
        data = {
            "id": str(self.id),
            "full_name": self.full_name,
            "email": self.email,
            "job_title": self.job_title,
            "is_active": self.is_active,
            "created_at": iso(self.created_at),
        }
        if with_roles:
            data["roles"] = self.role_names()
        return data


class ProjectMember(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "project_members"
    __table_args__ = (db.UniqueConstraint("project_id", "user_id", name="uq_project_member"),)

    project_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Uuid(as_uuid=True), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    project_role = db.Column(db.String(40), nullable=False, default="contributor")
    joined_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", lazy="joined")

    def to_dict(self):
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "project_role": self.project_role,
            "joined_at": iso(self.joined_at),
            "user": self.user.to_dict(with_roles=False) if self.user else None,
        }
