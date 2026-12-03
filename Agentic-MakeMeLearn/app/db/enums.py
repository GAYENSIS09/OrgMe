"""Domain enumerations stored as portable string columns."""

from __future__ import annotations

from enum import Enum

from sqlalchemy import Enum as SAEnum


class GoalDomain(str, Enum):
    LEARNING = "learning"
    CAREER = "career"
    PROJECT = "project"
    LIFE = "life"
    HABIT = "habit"


class GoalStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class RoadmapStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"


class ActivityType(str, Enum):
    READING = "reading"
    PRACTICE = "practice"
    VIDEO = "video"
    REVIEW = "review"
    PROJECT = "project"
    REFLECTION = "reflection"


class ActivityStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED_BY_USER = "completed_by_user"
    POSTPONED = "postponed"
    RESCHEDULED = "rescheduled"
    SKIPPED = "skipped"


class ResourceKind(str, Enum):
    PDF = "pdf"
    VIDEO = "video"
    AUDIO = "audio"
    WEB = "web"
    EPUB = "epub"
    IMAGE = "image"
    OTHER = "other"


class ResourceSource(str, Enum):
    USER_UPLOAD = "user_upload"
    IMPORT = "import"
    AGENT_SUGGESTION = "agent_suggestion"
    EXTERNAL = "external"


class EventKind(str, Enum):
    FIXED = "fixed"
    FLEXIBLE = "flexible"
    BUFFER = "buffer"
    LOCKED = "locked"


class EventStatus(str, Enum):
    SCHEDULED = "scheduled"
    MOVED = "moved"
    CANCELLED = "cancelled"


class EventSource(str, Enum):
    AGENT = "agent"
    IMPORT = "import"
    GOOGLE = "google"
    OUTLOOK = "outlook"


class ProgressStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED_BY_USER = "completed_by_user"
    POSTPONED = "postponed"
    RESCHEDULED = "rescheduled"
    SKIPPED = "skipped"


class ReminderChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"


class ReminderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    CANCELLED = "cancelled"


class OutboxStatus(str, Enum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class ConversationStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
    CANCELLED = "cancelled"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CalendarProvider(str, Enum):
    GOOGLE = "google"
    OUTLOOK = "outlook"


class CalendarConnectionStatus(str, Enum):
    DISCONNECTED = "disconnected"
    PENDING = "pending"
    CONNECTED = "connected"
    ERROR = "error"


class CalendarSyncDirection(str, Enum):
    IMPORT_ONLY = "import_only"
    EXPORT_ONLY = "export_only"
    BIDIRECTIONAL = "bidirectional"


def sa_enum(enum_cls: type[Enum]) -> SAEnum:
    """Create a non-native enum column for PostgreSQL."""

    return SAEnum(
        enum_cls,
        native_enum=False,
        values_callable=lambda values: [member.value for member in values],
        length=64,
    )
