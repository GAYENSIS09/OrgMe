"""Repository for conversations and their messages."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import utcnow
from app.db.enums import MessageRole
from app.db.models.conversation import Conversation, Message
from app.repositories.base import UserScopedRepository


class ConversationRepository(UserScopedRepository[Conversation]):
    model = Conversation

    def __init__(self, session: AsyncSession, user_id: str) -> None:
        super().__init__(session, user_id)
        self.messages = UserScopedRepository(session, user_id)
        self.messages.model = Message

    async def get_by_thread(self, thread_id: str) -> Conversation | None:
        result = await self.session.execute(
            self._base_query().where(Conversation.thread_id == thread_id)
        )
        return result.scalar_one_or_none()

    async def ensure(self, thread_id: str, title: str | None = None) -> Conversation:
        conversation = await self.get_by_thread(thread_id)
        if conversation is not None:
            return conversation
        return await self.add(self.new(thread_id=thread_id, title=title))

    async def add_message(
        self,
        conversation: Conversation,
        content: str,
        *,
        role: MessageRole = MessageRole.USER,
        metadata: dict | None = None,
    ) -> Message:
        self._assert_owner(conversation)
        return await self.messages.add(
            self.messages.new(
                conversation_id=conversation.id,
                role=role,
                content=content,
                metadata_=metadata or {},
                created_at=utcnow(),
            )
        )

    async def list_messages(
        self, conversation: Conversation, *, limit: int = 200
    ) -> list[Message]:
        self._assert_owner(conversation)
        result = await self.session.execute(
            select(Message)
            .where(Message.user_id == self.user_id)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_recent_messages(
        self, conversation: Conversation, *, limit: int = 200
    ) -> list[Message]:
        """Return the newest messages in their original chronological order."""

        self._assert_owner(conversation)
        result = await self.session.execute(
            select(Message)
            .where(Message.user_id == self.user_id)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return list(reversed(result.scalars().all()))
