"""Repository for the user resource library."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ResourceKind
from app.db.models.resource import Resource, ResourceSegment
from app.repositories.base import UserScopedRepository


class ResourceRepository(UserScopedRepository[Resource]):
    model = Resource

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)
        self.segments = UserScopedRepository(session, user_id)
        self.segments.model = ResourceSegment

    async def get_by_sha256(self, digest: str) -> Resource | None:
        result = await self.session.execute(
            self._base_query().where(Resource.sha256 == digest)
        )
        return result.scalar_one_or_none()

    async def list_by_kind(
        self, kind: ResourceKind, *, limit: int = 100
    ) -> list[Resource]:
        result = await self.session.execute(
            self._base_query()
            .where(Resource.kind == kind)
            .order_by(Resource.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update_metadata(self, resource: Resource, metadata: dict) -> Resource:
        self._assert_owner(resource)
        resource.metadata_ = metadata
        await self.session.flush()
        return resource

    async def add_segment(self, **values: object) -> ResourceSegment:
        return await self.segments.add(self.segments.new(**values))

    async def list_segments(self, resource_id: str) -> list[ResourceSegment]:
        result = await self.session.execute(
            select(ResourceSegment)
            .where(ResourceSegment.user_id == self.user_id)
            .where(ResourceSegment.resource_id == resource_id)
            .order_by(ResourceSegment.start_page, ResourceSegment.start_second)
        )
        return list(result.scalars().all())
