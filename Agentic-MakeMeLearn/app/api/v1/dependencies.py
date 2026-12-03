"""Service factories bound to the authenticated user and request session."""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runtime.checkpointer import Checkpointer
from app.backends.factory import build_storage_backend
from app.backends.filesystem_backend import FilesystemBackend
from app.core.config import Settings, get_settings
from app.core.dependencies import UserContext, get_user_context
from app.db.session import get_db_session
from app.services.activity_note_service import ActivityNoteService
from app.services.agent_service import AgentService
from app.services.calendar_connection_service import CalendarConnectionService
from app.services.calendar_service import CalendarService
from app.services.conversation_service import ConversationService
from app.services.document_service import DocumentService
from app.services.file_service import FileService
from app.services.goal_service import GoalService
from app.services.learning_designer_service import LearningDesignerService
from app.services.notification_service import NotificationService, ProgressService
from app.services.preference_service import PreferenceService
from app.services.profile_service import ProfileService
from app.services.resource_service import ResourceService
from app.services.scheduling_service import SchedulingService
from app.services.user_service import UserService


def get_storage(settings: Settings = Depends(get_settings)) -> FilesystemBackend:
    return build_storage_backend(settings)


def get_checkpointer(request: Request) -> Checkpointer:
    """Return the saver created once by the application lifespan."""

    checkpointer = getattr(request.app.state, "checkpointer", None)
    if checkpointer is None:
        raise RuntimeError(
            "Checkpointer is not initialised; the application lifespan did not run"
        )
    return checkpointer


def get_agent_service(
    context: UserContext = Depends(get_user_context),
    storage: FilesystemBackend = Depends(get_storage),
    settings: Settings = Depends(get_settings),
    checkpointer: Checkpointer = Depends(get_checkpointer),
) -> AgentService:
    return AgentService(
        context.session,
        context.user_id,
        storage,
        settings,
        checkpointer=checkpointer.saver,
    )


def get_user_service(context: UserContext = Depends(get_user_context)) -> UserService:
    from app.repositories.user_repository import UserRepository  # pylint: disable=import-outside-toplevel

    return UserService(context.session, UserRepository(context.session))


def get_registration_service(
    session: AsyncSession = Depends(get_db_session),
) -> UserService:
    """Registration is unauthenticated so a first account can be created."""

    from app.repositories.user_repository import UserRepository  # pylint: disable=import-outside-toplevel

    return UserService(session, UserRepository(session))


def get_profile_service(
    context: UserContext = Depends(get_user_context),
) -> ProfileService:
    return ProfileService(context.session, context.user_id, context.profiles)


def get_preference_service(
    context: UserContext = Depends(get_user_context),
) -> PreferenceService:
    return PreferenceService(context.session, context.user_id, context.preferences)


def get_goal_service(context: UserContext = Depends(get_user_context)) -> GoalService:
    return GoalService(context.session, context.user_id)


def get_resource_service(
    context: UserContext = Depends(get_user_context),
) -> ResourceService:
    return ResourceService(context.session, context.user_id, context.resources, context.outbox)


def get_file_service(
    context: UserContext = Depends(get_user_context),
    storage: FilesystemBackend = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> FileService:
    return FileService(
        context.session,
        context.user_id,
        storage,
        ResourceService(context.session, context.user_id, context.resources, context.outbox),
        max_upload_bytes=settings.max_upload_bytes,
    )


def get_document_service(
    context: UserContext = Depends(get_user_context),
    storage: FilesystemBackend = Depends(get_storage),
    settings: Settings = Depends(get_settings),
) -> DocumentService:
    return DocumentService(
        context.session,
        context.user_id,
        storage,
        context.resources,
        context.outbox,
        settings=settings,
    )


def get_learning_designer(
    context: UserContext = Depends(get_user_context),
    settings: Settings = Depends(get_settings),
) -> LearningDesignerService:
    from app.repositories.activity_repository import ActivityRepository  # pylint: disable=import-outside-toplevel

    return LearningDesignerService(
        context.session,
        context.user_id,
        context.goals,
        context.roadmaps,
        ActivityRepository(context.session, context.user_id),
        context.resources,
        context.profiles,
        context.preferences,
        context.outbox,
        settings=settings,
    )


def get_scheduling_service(
    context: UserContext = Depends(get_user_context),
) -> SchedulingService:
    from app.repositories.activity_repository import ActivityRepository  # pylint: disable=import-outside-toplevel
    from app.repositories.reminder_repository import ReminderRepository  # pylint: disable=import-outside-toplevel

    return SchedulingService(
        context.session,
        context.user_id,
        context.roadmaps,
        ActivityRepository(context.session, context.user_id),
        context.calendar,
        context.preferences,
        ReminderRepository(context.session, context.user_id),
        context.outbox,
    )


def get_calendar_service(
    context: UserContext = Depends(get_user_context),
) -> CalendarService:
    return CalendarService(context.session, context.user_id)


def get_calendar_connection_service(
    context: UserContext = Depends(get_user_context),
    settings: Settings = Depends(get_settings),
) -> CalendarConnectionService:
    return CalendarConnectionService(context.session, context.user_id, settings=settings)


def get_conversation_service(
    context: UserContext = Depends(get_user_context),
) -> ConversationService:
    return ConversationService(context.session, context.user_id)


def get_notification_service(
    context: UserContext = Depends(get_user_context),
    settings: Settings = Depends(get_settings),
) -> NotificationService:
    return NotificationService(context.session, context.user_id, settings=settings)


def get_progress_service(
    context: UserContext = Depends(get_user_context),
) -> ProgressService:
    return ProgressService(context.session, context.user_id)


def get_activity_note_service(
    context: UserContext = Depends(get_user_context),
) -> ActivityNoteService:
    return ActivityNoteService(context.session, context.user_id)
