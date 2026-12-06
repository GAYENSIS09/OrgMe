"""Conversation persistence independent from the agent runtime."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.enums import MessageRole
from app.db.models.conversation import Conversation
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.resource_repository import ResourceRepository
from app.schemas.conversation import (
    ConversationCreate,
    ConversationRead,
    MessageAttachment,
    MessageRead,
)


class ConversationService:
    """User-scoped conversation operations exposed through the API."""

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        self.session = session
        self.user_id = user_id
        self.conversations = ConversationRepository(session, user_id)
        self.resources = ResourceRepository(session, user_id)

    def _message_read(self, message) -> MessageRead:
        metadata = dict(message.metadata_ or {})
        attachments = [
            MessageAttachment.model_validate(item)
            for item in metadata.get("attachments", [])
            if isinstance(item, dict) and item.get("resource_id")
        ]
        return MessageRead(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            metadata=metadata,
            attachments=attachments,
        )

    async def _resolve_attachments(
        self, attachments: list[MessageAttachment]
    ) -> list[dict]:
        if not attachments:
            return []
        seen: set[str] = set()
        resolved: list[dict] = []
        for attachment in attachments:
            resource_id = attachment.resource_id
            if resource_id in seen:
                continue
            resource = await self.resources.get(resource_id)
            if resource is None:
                raise NotFoundError(f"Resource not found: {resource_id}")
            seen.add(resource_id)
            resolved.append(
                {
                    "resource_id": resource.id,
                    "kind": attachment.kind or resource.kind.value,
                    "filename": attachment.filename or resource.original_filename,
                    "media_type": resource.media_type,
                }
            )
        return resolved

    async def create(self, payload: ConversationCreate) -> ConversationRead:
        """Create or reuse the conversation for a thread id."""

        conversation = await self.conversations.ensure(
            payload.thread_id, payload.title
        )
        await self.session.commit()
        return ConversationRead.model_validate(conversation)

    async def get(self, thread_id: str) -> ConversationRead:
        """Return one conversation by thread id."""

        conversation = await self.conversations.get_by_thread(thread_id)
        if conversation is None:
            raise NotFoundError("Conversation not found")
        return ConversationRead.model_validate(conversation)

    async def list(self, *, limit: int = 100) -> list[ConversationRead]:
        """List conversations, most recently updated first."""

        return [
            ConversationRead.model_validate(conversation)
            for conversation in await self.conversations.list(
                limit=limit, order_by=Conversation.created_at.desc()
            )
        ]

    async def add_message(
        self,
        thread_id: str,
        content: str,
        *,
        role: MessageRole = MessageRole.USER,
        attachments: list[MessageAttachment] | None = None,
    ) -> MessageRead:
        """Append a message to a conversation."""

        conversation = await self.conversations.get_by_thread(thread_id)
        if conversation is None:
            raise NotFoundError("Conversation not found")
        metadata = {}
        resolved = await self._resolve_attachments(attachments or [])
        if resolved:
            metadata["attachments"] = resolved
        message = await self.conversations.add_message(
            conversation, content, role=role, metadata=metadata
        )
        await self.session.commit()
        return self._message_read(message)

    async def delete(self, thread_id: str) -> None:
        """Delete a conversation; its messages cascade and runs keep history."""

        conversation = await self.conversations.get_by_thread(thread_id)
        if conversation is None:
            raise NotFoundError("Conversation not found")
        await self.conversations.delete(conversation)
        await self.session.commit()

    async def messages(self, thread_id: str) -> list[MessageRead]:
        """Return the ordered messages of a conversation."""

        conversation = await self.conversations.get_by_thread(thread_id)
        if conversation is None:
            raise NotFoundError("Conversation not found")
        return [
            self._message_read(message)
            for message in await self.conversations.list_messages(conversation)
        ]
