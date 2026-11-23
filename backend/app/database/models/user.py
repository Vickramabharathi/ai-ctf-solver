"""
============================================
User ORM Model
============================================
Represents user accounts in the CTF Solver platform.
Supports authentication, active status, roles, and audit relations.
============================================
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.audit_log import AuditLog
    from app.database.models.role import Role
    from app.database.models.user_role import UserRole


class User(Base, TimestampMixin):
    """
    User entity representing students, analysts, or administrators.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    user_roles: Mapped[list["UserRole"]] = relationship(
        "UserRole",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @property
    def roles(self) -> list["Role"]:
        """Convenience property returning a list of assigned Role instances."""
        return [ur.role for ur in self.user_roles if ur.role]

    @property
    def role_names(self) -> list[str]:
        """Convenience property returning role name strings."""
        return [ur.role.name for ur in self.user_roles if ur.role]

    def has_role(self, role_name: str) -> bool:
        """Checks if user has a specific role assigned."""
        return role_name.lower() in [r.lower() for r in self.role_names]

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
