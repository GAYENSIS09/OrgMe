"""Base repository enforcing user isolation at the query layer.

Every user-owned table exposes ``user_id``. All reads start from
``_base_query()`` and every write goes through ``new()``/``add()``, which reject
rows belonging to another user. Services therefore never need to remember to
add a user filter.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from app.core.exceptions import PermissionDeniedError
from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class UserScopedRepository(Generic[ModelT]):
    model: type[Any]

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        if not user_id:
            raise PermissionDeniedError("A user_id is required")
        self.session = session
        self.user_id = user_id

    def _base_query(self) -> Select:
        return select(self.model).where(self.model.user_id == self.user_id)

    def new(self, **values: Any) -> ModelT:
        supplied_owner = values.get("user_id", self.user_id)
        if supplied_owner != self.user_id:
            raise PermissionDeniedError("Cannot create a row for another user")
        return self.model(user_id=self.user_id, **values)

    def _assert_owner(self, instance: Any) -> None:
        owner = getattr(instance, "user_id", None)
        if owner != self.user_id:
            raise PermissionDeniedError("Row does not belong to this user")

    async def add(self, instance: ModelT) -> ModelT:
        self._assert_owner(instance)
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def get(self, object_id: str) -> ModelT | None:
        result = await self.session.execute(
            self._base_query().where(self.model.id == object_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        order_by: Any | None = None,
    ) -> list[ModelT]:
        statement = self._base_query()
        if order_by is not None:
            statement = statement.order_by(order_by)
        statement = statement.limit(limit).offset(offset)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def delete(self, instance: ModelT) -> None:
        self._assert_owner(instance)
        await self.session.delete(instance)
        await self.session.flush()
