"""Repositories. All user-owned data access goes through user-scoped classes."""

from app.repositories.activity_repository import ActivityRepository
from app.repositories.activity_note_repository import ActivityNoteRepository
from app.repositories.agent_repository import AgentDefinitionRepository
from app.repositories.approval_repository import ApprovalRepository
from app.repositories.base import UserScopedRepository
from app.repositories.calendar_connection_repository import CalendarConnectionRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.outbox_repository import OutboxRepository
from app.repositories.preference_repository import PreferenceRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.progress_repository import ProgressRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.resource_repository import ResourceRepository
from app.repositories.roadmap_repository import RoadmapRepository
from app.repositories.run_repository import RunRepository
from app.repositories.user_repository import UserRepository

__all__ = [
    "ActivityNoteRepository",
    "ActivityRepository",
    "AgentDefinitionRepository",
    "ApprovalRepository",
    "CalendarConnectionRepository",
    "CalendarRepository",
    "ConversationRepository",
    "GoalRepository",
    "NotificationRepository",
    "OutboxRepository",
    "PreferenceRepository",
    "ProfileRepository",
    "ProgressRepository",
    "ReminderRepository",
    "ResourceRepository",
    "RoadmapRepository",
    "RunRepository",
    "UserRepository",
    "UserScopedRepository",
]
