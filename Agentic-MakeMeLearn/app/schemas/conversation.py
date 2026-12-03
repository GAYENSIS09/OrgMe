"""Conversation and chat schemas."""

from __future__ import annotations

from pydantic import Field

from app.db.enums import ConversationStatus, MessageRole
from app.schemas.common import ORMModel


class MessageAttachment(ORMModel):
    """Reference to a user-owned resource attached to a message or chat turn."""

    resource_id: str = Field(min_length=1, max_length=36)
    kind: str | None = None
    filename: str | None = None


class ConversationCreate(ORMModel):
    thread_id: str = Field(min_length=1, max_length=100)
    title: str | None = None


class ConversationRead(ORMModel):
    id: str
    user_id: str
    thread_id: str
    title: str | None
    status: ConversationStatus


class MessageCreate(ORMModel):
    content: str = Field(min_length=1)
    role: MessageRole = MessageRole.USER
    attachments: list[MessageAttachment] = Field(default_factory=list)


class MessageRead(ORMModel):
    id: str
    conversation_id: str
    role: MessageRole
    content: str
    metadata: dict = Field(default_factory=dict)
    attachments: list[MessageAttachment] = Field(default_factory=list)


class ChatRequest(ORMModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1)
    agent_name: str = "general"
    context_resource_ids: list[str] = Field(default_factory=list)
