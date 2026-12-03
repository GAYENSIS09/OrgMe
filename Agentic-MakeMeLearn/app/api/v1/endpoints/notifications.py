"""Notification endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import UserContext, get_user_context
from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
async def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=200),
    context: UserContext = Depends(get_user_context),
) -> list[NotificationRead]:
    notifications = NotificationRepository(context.session, context.user_id)
    if unread_only:
        items = await notifications.list_unread(limit=limit)
    else:
        items = await notifications.list_recent(limit=limit)
    return [NotificationRead.model_validate(item) for item in items]


@router.get("/unread-count")
async def unread_count(
    context: UserContext = Depends(get_user_context),
) -> dict[str, int]:
    notifications = NotificationRepository(context.session, context.user_id)
    return {"unread_count": await notifications.count_unread()}


@router.post("/{notification_id}/read", response_model=NotificationRead)
async def mark_read(
    notification_id: str,
    context: UserContext = Depends(get_user_context),
) -> NotificationRead:
    notifications = NotificationRepository(context.session, context.user_id)
    notification = await notifications.get(notification_id)
    if notification is None:
        from app.core.exceptions import NotFoundError  # pylint: disable=import-outside-toplevel

        raise NotFoundError("Notification not found")
    await notifications.mark_read(notification)
    await context.session.commit()
    return NotificationRead.model_validate(notification)
