"""
============================================
Audit Log Repository
============================================
Provides persistence for system security audits and user actions.
============================================
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.audit_log import AuditLog
from app.database.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    """Repository managing audit records."""

    def __init__(self, session: AsyncSession):
        super().__init__(AuditLog, session)

    async def log_action(
        self,
        action: str,
        resource: str,
        user_id: int | None = None,
        status: str = "success",
        ip_address: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Records an audit log entry."""
        log_entry = AuditLog(
            action=action,
            resource=resource,
            user_id=user_id,
            status=status,
            ip_address=ip_address,
            details=details or {},
        )
        self.session.add(log_entry)
        await self.session.flush()
        return log_entry

    async def get_by_user(
        self,
        user_id: int,
        limit: int = 50,
    ) -> list[AuditLog]:
        """Retrieves audit entries associated with a specific user."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.user_id == user_id)
            .order_by(AuditLog.id.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
