"""Import every model so SQLAlchemy metadata is complete."""

from app.db.base import Base
from app.db.models.activity import Activity
from app.db.models.activity_note import ActivityNote
from app.db.models.agent import AgentDefinition
from app.db.models.audit_event import AuditEvent
from app.db.models.approval import Approval
from app.db.models.calendar_connection import CalendarConnection
from app.db.models.calendar_event import CalendarEvent
from app.db.models.conversation import Conversation, Message
from app.db.models.goal import Goal
from app.db.models.memory import MemoryEntry
from app.db.models.notification import Notification
from app.db.models.outbox import OutboxEvent
from app.db.models.preference import Preference
from app.db.models.profile import Certification, UserProfile, UserSkill
from app.db.models.progress import ProgressEvent
from app.db.models.reminder import Reminder
from app.db.models.resource import Resource, ResourceSegment
from app.db.models.roadmap import Roadmap, RoadmapModule
from app.db.models.run import Run
from app.db.models.schedule_revision import ScheduleRevision
from app.db.models.user import User

__all__ = [
    "Activity",
    "ActivityNote",
    "AgentDefinition",
    "Approval",
    "AuditEvent",
    "Base",
    "CalendarConnection",
    "CalendarEvent",
    "Certification",
    "Conversation",
    "Goal",
    "MemoryEntry",
    "Message",
    "Notification",
    "OutboxEvent",
    "Preference",
    "ProgressEvent",
    "Reminder",
    "Resource",
    "ResourceSegment",
    "Roadmap",
    "RoadmapModule",
    "Run",
    "ScheduleRevision",
    "User",
    "UserProfile",
    "UserSkill",
]
