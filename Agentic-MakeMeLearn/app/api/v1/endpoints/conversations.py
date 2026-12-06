"""Conversation and message endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.dependencies import get_conversation_service
from app.db.enums import MessageRole
from app.schemas.conversation import (
    ConversationCreate,
    ConversationRead,
    MessageCreate,
    MessageRead,
)
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreate,
    service: ConversationService = Depends(get_conversation_service),
) -> ConversationRead:
    return await service.create(payload)


@router.get("", response_model=list[ConversationRead])
async def list_conversations(
    service: ConversationService = Depends(get_conversation_service),
) -> list[ConversationRead]:
    return await service.list()


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    thread_id: str,
    service: ConversationService = Depends(get_conversation_service),
) -> None:
    """Delete a conversation and its messages; run history is kept."""
    await service.delete(thread_id)


@router.get("/{thread_id}/messages", response_model=list[MessageRead])
async def list_messages(
    thread_id: str,
    service: ConversationService = Depends(get_conversation_service),
) -> list[MessageRead]:
    return await service.messages(thread_id)


@router.post("/{thread_id}/messages", response_model=MessageRead)
async def add_message(
    thread_id: str,
    payload: MessageCreate,
    service: ConversationService = Depends(get_conversation_service),
) -> MessageRead:
    return await service.add_message(
        thread_id,
        payload.content,
        role=payload.role or MessageRole.USER,
        attachments=payload.attachments,
    )
