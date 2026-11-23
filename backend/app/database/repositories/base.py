"""
============================================
Base Generic Repository
============================================
Implements standard CRUD operations using SQLAlchemy 2.0
async select, insert, update, and delete statements.
============================================
"""

from typing import Any, Generic, TypeVar

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Abstract base repository providing common data access logic.
    Decouples business logic from SQLAlchemy queries.
    """

    def __init__(self, model: type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get_by_id(self, id_: int | str) -> ModelType | None:
        """Fetches a single entity by its primary key ID."""
        return await self.session.get(self.model, id_)

    async def list(
        self,
        skip: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> list[ModelType]:
        """Lists records with optional pagination and exact field filters."""
        stmt = select(self.model).offset(skip).limit(limit)
        for attr, value in filters.items():
            if hasattr(self.model, attr) and value is not None:
                stmt = stmt.where(getattr(self.model, attr) == value)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, **attributes: Any) -> ModelType:
        """Instantiates and registers a new model entity."""
        instance = self.model(**attributes)
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def update(self, instance: ModelType, **attributes: Any) -> ModelType:
        """Updates attributes on an existing entity."""
        for key, value in attributes.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        await self.session.flush()
        return instance

    async def delete(self, instance: ModelType) -> None:
        """Deletes an entity from the database."""
        await self.session.delete(instance)
        await self.session.flush()

    async def delete_by_id(self, id_: int | str) -> bool:
        """Deletes a record matching the primary key."""
        stmt = delete(self.model).where(self.model.id == id_)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return bool(result.rowcount and result.rowcount > 0)

    async def count(self, **filters: Any) -> int:
        """Counts total records matching criteria."""
        stmt = select(func.count()).select_from(self.model)
        for attr, value in filters.items():
            if hasattr(self.model, attr) and value is not None:
                stmt = stmt.where(getattr(self.model, attr) == value)
        result = await self.session.execute(stmt)
        return result.scalar() or 0
