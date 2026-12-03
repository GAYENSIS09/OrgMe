"""Long-term memory service, strictly scoped to one user."""

from __future__ import annotations

import builtins

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import MemoryCreate, MemoryRead


class MemoryService:
    def __init__(
        self, session: AsyncSession, user_id: str, repository: MemoryRepository | None = None
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.memories = repository or MemoryRepository(session, user_id)

    async def add(self, payload: MemoryCreate) -> MemoryRead:
        from app.schemas.memory import _MEMORY_KINDS  # pylint: disable=import-outside-toplevel

        if payload.kind not in _MEMORY_KINDS:
            raise ValidationError(f"Invalid memory kind: {payload.kind}")
        entry = await self.memories.add(
            self.memories.new(
                kind=payload.kind,
                content=payload.content.strip(),
                source_type=payload.source_type,
                source_id=payload.source_id,
                tags=[tag.strip() for tag in payload.tags if tag.strip()],
                importance=payload.importance,
            )
        )
        await self.session.commit()
        return MemoryRead.model_validate(entry)

    async def list(self, *, limit: int = 50) -> builtins.list[MemoryRead]:
        return [
            MemoryRead.model_validate(entry)
            for entry in await self.memories.list_recent(limit=limit)
        ]

    async def search(self, query: str, *, limit: int = 20) -> builtins.list[MemoryRead]:
        if not query.strip():
            raise ValidationError("Memory search query must not be empty")
        return [
            MemoryRead.model_validate(entry)
            for entry in await self.memories.search(query, limit=limit)
        ]

    async def delete(self, memory_id: str) -> None:
        entry = await self.memories.get(memory_id)
        if entry is None:
            raise NotFoundError("Memory entry not found")
        await self.memories.delete(entry)
        await self.session.commit()

    async def context(self, query: str | None = None, *, limit: int = 10) -> str:
        """Compact textual context suitable for an agent system prompt."""

        entries = (
            await self.memories.search(query, limit=limit)
            if query and query.strip()
            else await self.memories.list_recent(limit=limit)
        )
        if not entries:
            return ""
        lines = [f"- [{entry.kind}] {entry.content}" for entry in entries]
        return "Mémoire à long terme de l'utilisateur :\n" + "\n".join(lines)


__all__ = ["MemoryService"]
