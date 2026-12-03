"""Conversation threads and messages."""

from __future__ import annotations

from sqlalchemy import ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, IdMixin, TimestampMixin, UserOwnedMixin
from app.db.enums import ConversationStatus, MessageRole, sa_enum


class Conversation(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("user_id", "thread_id", name="uq_conversations_user_id_thread_id"),
    )

    thread_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[ConversationStatus] = mapped_column(
        sa_enum(ConversationStatus), default=ConversationStatus.ACTIVE, nullable=False
    )


class Message(Base, IdMixin, UserOwnedMixin, TimestampMixin):
    __tablename__ = "messages"

    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[MessageRole] = mapped_column(
        sa_enum(MessageRole), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
