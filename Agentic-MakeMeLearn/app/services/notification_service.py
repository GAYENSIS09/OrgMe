"""Notification and reminder services."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import ValidationError
from app.db.base import utcnow
from app.db.enums import ActivityStatus, ProgressStatus
from app.models.factory import build_model
from app.models.routing import ModelRouter, TaskKind
from app.repositories.activity_repository import ActivityRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.progress_repository import ProgressRepository
from app.repositories.queues import ReminderQueueRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.user_repository import UserRepository

ACTIVITY_COMPLETED = "ACTIVITY_COMPLETED"
_MOTIVATION_KIND = "motivation"

_MOTIVATION_PROMPT = """Tu écris un message de motivation court et bienveillant
pour un apprenant. Réponds uniquement avec le message, sans guillemets ni
explication. Le message doit être différent d'un simple accusé de réception,
encourager une action concrète et respecter la langue et le ton demandés."""


def _reply_text(response: Any) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, list):
        return "".join(str(part) for part in content).strip()
    return str(content).strip()


def motivation_period_days(frequency_per_week: int) -> int:
    """Return the spacing (in days) implied by a weekly motivation frequency.

    ``2`` messages per week means one message every three days, so two sends
    in the same ISO week remain possible.
    """

    return max(1, 7 // max(1, frequency_per_week))


def motivation_idempotency_key(
    user_id: str, now: datetime, frequency_per_week: int
) -> str:
    """Build a key scoped to the computed motivation period, not to the week."""

    period_days = motivation_period_days(frequency_per_week)
    period_index = now.date().toordinal() // period_days
    return f"{_MOTIVATION_KIND}:{user_id}:p{period_days}d:{period_index}"


class ProgressService:
    def __init__(self, session: AsyncSession, user_id: str) -> None:
        self.session = session
        self.user_id = user_id
        self.activities = ActivityRepository(session, user_id)
        self.progress = ProgressRepository(session, user_id)
        self.outbox = OutboxRepository(session, user_id)

    async def confirm(self, activity_id: str, *, note: str | None = None) -> dict:
        activity = await self.activities.get(activity_id)
        if activity is None:
            from app.core.exceptions import NotFoundError  # pylint: disable=import-outside-toplevel

            raise NotFoundError("Activity not found")

        event = await self.progress.add(
            self.progress.new(
                activity_id=activity.id,
                status=ProgressStatus.COMPLETED_BY_USER,
                confirmed_by=self.user_id,
                confirmed_at=utcnow(),
                note=note,
            )
        )
        await self.activities.set_status(activity, ActivityStatus.COMPLETED_BY_USER)
        await self.outbox.enqueue(
            event_type=ACTIVITY_COMPLETED,
            aggregate_type="activity",
            aggregate_id=activity.id,
            payload={"activity_id": activity.id, "progress_event_id": event.id},
            idempotency_key=f"{ACTIVITY_COMPLETED.lower()}:{event.id}",
        )
        await self.session.commit()
        return {
            "activity_id": activity.id,
            "progress_event_id": event.id,
            "status": ActivityStatus.COMPLETED_BY_USER.value,
        }


class NotificationService:
    """Creates durable in-app notifications; delivery channels come later."""

    def __init__(
        self,
        session: AsyncSession,
        user_id: str | None = None,
        *,
        model: Any | None = None,
        settings: Settings | None = None,
        router: ModelRouter | None = None,
    ) -> None:
        self.session = session
        self.user_id = user_id
        self.queue = ReminderQueueRepository(session)
        self._model = model
        self.settings = settings or get_settings()
        self.router = router

    @property
    def model(self) -> Any:
        """Resolve the real model lazily, only when generation is needed."""

        if self._model is None:
            self._model = build_model(
                self.settings, task=TaskKind.CHAT, router=self.router
            )
        return self._model

    async def send_due_reminders(self, now: datetime | None = None) -> int:
        due = await self.queue.list_due(now or utcnow())
        sent = 0
        for reminder in due:
            calendar = CalendarRepository(self.session, reminder.user_id)
            notifications = NotificationRepository(self.session, reminder.user_id)
            reminders = ReminderRepository(self.session, reminder.user_id)
            event = await calendar.get(reminder.calendar_event_id)
            title = event.title if event else "Séance de travail"
            await notifications.create_once(
                kind="reminder",
                payload={
                    "title": title,
                    "calendar_event_id": reminder.calendar_event_id,
                    "offset_minutes": reminder.offset_minutes,
                },
                idempotency_key=f"reminder-notification:{reminder.id}",
            )
            await reminders.mark_sent(reminder)
            await self.session.commit()
            sent += 1
        return sent

    async def send_motivation(self, user_id: str) -> bool:
        preferences = PreferenceRepository(self.session, user_id)
        preference = await preferences.get_preferences()
        if preference is None or not preference.motivation_opt_in:
            return False
        if preference.motivation_frequency_per_week <= 0:
            return False

        notifications = NotificationRepository(self.session, user_id)
        frequency = preference.motivation_frequency_per_week
        period_days = motivation_period_days(frequency)
        latest = await notifications.latest_by_kind(_MOTIVATION_KIND)
        now = utcnow()
        if latest is not None:
            created_at = latest.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            if created_at > now - timedelta(days=period_days):
                return False

        context = json.dumps(
            {
                "language": preference.language,
                "tone": preference.tone,
                "frequency_per_week": frequency,
                "timezone": getattr(preference, "timezone", "UTC"),
            },
            ensure_ascii=False,
        )
        response = await self.model.ainvoke(
            [
                SystemMessage(content=_MOTIVATION_PROMPT),
                HumanMessage(content=context),
            ]
        )
        message = _reply_text(response)
        if not message:
            raise ValidationError("Le modèle n'a pas produit de message de motivation")

        await notifications.create_once(
            kind=_MOTIVATION_KIND,
            payload={
                "message": message,
                "language": preference.language,
                "tone": preference.tone,
                "generated_by_model": True,
            },
            idempotency_key=motivation_idempotency_key(user_id, now, frequency),
        )
        await self.session.commit()
        return True

    async def send_motivation_to_all(self) -> int:
        users = await UserRepository(self.session).list_active()
        sent = 0
        for user in users:
            if await self.send_motivation(user.id):
                sent += 1
        settings = get_settings()
        if settings.app_env != "test":
            await self.session.commit()
        return sent
