package com.example.data.model

import com.squareup.moshi.Json
import com.squareup.moshi.JsonClass

@JsonClass(generateAdapter = true)
data class HealthResponse(
    val status: String? = null,
    val version: String? = null,
    val service: String? = null,
    val details: Map<String, Any?>? = null
)

// ==================== AUTH ====================

@JsonClass(generateAdapter = true)
data class AuthConfigResponse(
    val enabled: Boolean = false,
    val issuer: String? = null,
    @Json(name = "client_id") val clientId: String? = null,
    @Json(name = "redirect_uri") val redirectUri: String? = null,
    @Json(name = "authorization_endpoint") val authorizationEndpoint: String? = null,
    val scopes: List<String> = emptyList(),
    @Json(name = "dev_login_enabled") val devLoginEnabled: Boolean = false
)

@JsonClass(generateAdapter = true)
data class DevLoginRequest(
    val email: String,
    @Json(name = "full_name") val fullName: String? = null
)

@JsonClass(generateAdapter = true)
data class OidcExchangeRequest(
    val code: String,
    @Json(name = "code_verifier") val codeVerifier: String,
    @Json(name = "redirect_uri") val redirectUri: String? = null,
    val state: String? = null,
    val nonce: String? = null
)

@JsonClass(generateAdapter = true)
data class TokenResponse(
    @Json(name = "access_token") val accessToken: String,
    @Json(name = "token_type") val tokenType: String = "bearer",
    @Json(name = "expires_in") val expiresIn: Int = 0,
    val user: UserRead
)

// ==================== USERS & PREFERENCES ====================

@JsonClass(generateAdapter = true)
data class SkillInput(
    val name: String,
    @Json(name = "declared_level") val declaredLevel: String = "intermediate",
    @Json(name = "years_experience") val yearsExperience: Int = 0
)

@JsonClass(generateAdapter = true)
data class CertificationInput(
    val name: String,
    val issuer: String = "",
    @Json(name = "issued_on") val issuedOn: String = "2026-11-30",
    @Json(name = "credential_url") val credentialUrl: String = ""
)

@JsonClass(generateAdapter = true)
data class ProfileInput(
    @Json(name = "academic_level") val academicLevel: String = "",
    val profession: String = "",
    @Json(name = "experience_years") val experienceYears: Int = 0,
    val bio: String = "",
    val skills: List<SkillInput> = emptyList(),
    val certifications: List<CertificationInput> = emptyList()
)

@JsonClass(generateAdapter = true)
data class PreferredWindow(
    val start: String,
    val end: String,
    val days: List<String> = emptyList()
)

@JsonClass(generateAdapter = true)
data class PreferenceInput(
    val language: String = "fr",
    val tone: String = "neutral",
    val timezone: String = "UTC",
    @Json(name = "preferred_windows") val preferredWindows: List<PreferredWindow> = emptyList(),
    val formats: List<String> = listOf("article", "video", "exercise"),
    @Json(name = "quiet_hours") val quietHours: Map<String, Any?> = emptyMap(),
    @Json(name = "weekly_availability") val weeklyAvailability: Map<String, List<String>> = emptyMap(),
    @Json(name = "min_session_min") val minSessionMin: Int = 15,
    @Json(name = "max_session_min") val maxSessionMin: Int = 60,
    @Json(name = "break_after_min") val breakAfterMin: Int = 0,
    @Json(name = "break_duration_min") val breakDurationMin: Int = 10,
    @Json(name = "weekly_goal_minutes") val weeklyGoalMinutes: Int = 300,
    @Json(name = "reminders_enabled") val remindersEnabled: Boolean = true,
    @Json(name = "motivation_opt_in") val motivationOptIn: Boolean = true,
    @Json(name = "motivation_frequency_per_week") val motivationFrequencyPerWeek: Int = 2
)

@JsonClass(generateAdapter = true)
data class PreferenceUpdate(
    val language: String? = null,
    val tone: String? = null,
    val timezone: String? = null,
    @Json(name = "preferred_windows") val preferredWindows: List<PreferredWindow>? = null,
    val formats: List<String>? = null,
    @Json(name = "quiet_hours") val quietHours: Map<String, Any?>? = null,
    @Json(name = "weekly_availability") val weeklyAvailability: Map<String, List<String>>? = null,
    @Json(name = "min_session_min") val minSessionMin: Int? = null,
    @Json(name = "max_session_min") val maxSessionMin: Int? = null,
    @Json(name = "break_after_min") val breakAfterMin: Int? = null,
    @Json(name = "break_duration_min") val breakDurationMin: Int? = null,
    @Json(name = "weekly_goal_minutes") val weeklyGoalMinutes: Int? = null,
    @Json(name = "reminders_enabled") val remindersEnabled: Boolean? = null,
    @Json(name = "motivation_opt_in") val motivationOptIn: Boolean? = null,
    @Json(name = "motivation_frequency_per_week") val motivationFrequencyPerWeek: Int? = null
)

@JsonClass(generateAdapter = true)
data class UserRegister(
    val email: String,
    @Json(name = "full_name") val fullName: String,
    val profile: ProfileInput = ProfileInput(),
    val preferences: PreferenceInput = PreferenceInput()
)

@JsonClass(generateAdapter = true)
data class UserRead(
    val id: String = "",
    val email: String = "",
    @Json(name = "full_name") val fullName: String = "",
    @Json(name = "is_active") val isActive: Boolean = true
)

// ==================== AGENTS, RUNS, APPROVALS ====================

@JsonClass(generateAdapter = true)
data class AgentProfile(
    val id: String? = null,
    val name: String = "",
    val role: String? = null,
    val description: String? = null,
    val capabilities: List<String> = emptyList(),
    val model: String? = null
)

@JsonClass(generateAdapter = true)
data class ChatRequest(
    val message: String,
    @Json(name = "thread_id") val threadId: String,
    @Json(name = "agent_name") val agentName: String = "general",
    @Json(name = "context_resource_ids") val contextResourceIds: List<String> = emptyList()
)

@JsonClass(generateAdapter = true)
data class RunOutcome(
    @Json(name = "run_id") val runId: String = "",
    @Json(name = "thread_id") val threadId: String = "",
    val status: String = "pending",
    val answer: String? = null,
    val approvals: List<ApprovalRead> = emptyList()
) {
    val reply: String? get() = answer
}

@JsonClass(generateAdapter = true)
data class RunRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "conversation_id") val conversationId: String? = null,
    @Json(name = "agent_name") val agentName: String = "",
    val status: String = "pending",
    @Json(name = "started_at") val startedAt: String? = null,
    @Json(name = "finished_at") val finishedAt: String? = null,
    val error: String? = null,
    @Json(name = "input_data") val inputData: Map<String, Any?> = emptyMap(),
    @Json(name = "output_data") val outputData: Map<String, Any?> = emptyMap(),
    val approvals: List<ApprovalRead> = emptyList(),
) {
    val effectiveId: String get() = id
    val runId: String get() = id
    val threadId: String? get() = inputData["thread_id"] as? String
    val message: String? get() = inputData["message"] as? String
    val answer: String? get() = (outputData["answer"] as? String) ?: (outputData["result"] as? String)
    val reply: String? get() = answer
}

@JsonClass(generateAdapter = true)
data class ApprovalRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "run_id") val runId: String = "",
    @Json(name = "tool_name") val toolName: String = "",
    val status: String = "pending",
    val payload: Map<String, Any?> = emptyMap(),
    @Json(name = "decided_at") val decidedAt: String? = null
) {
    val displayToolName: String
        get() = when (toolName) {
            "schedule_roadmap" -> "Ajouter au planning"
            "confirm_activity" -> "Confirmer une activité"
            "add_note" -> "Ajouter une note"
            else -> toolName.ifBlank { "Validation" }
        }

    val displayDescription: String?
        get() = (payload["description"] as? String)?.takeIf { it.isNotBlank() }

    val displayReason: String?
        get() = (payload["reason"] as? String)?.takeIf { it.isNotBlank() }

    val effectiveId: String get() = id
}

@JsonClass(generateAdapter = true)
data class ApprovalDecision(
    val approved: Boolean,
    val reason: String? = null
)

// ==================== CONVERSATIONS & MESSAGES ====================

@JsonClass(generateAdapter = true)
data class ConversationCreate(
    @Json(name = "thread_id") val threadId: String,
    val title: String? = null
)

@JsonClass(generateAdapter = true)
data class ConversationRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "thread_id") val threadId: String = "",
    val title: String? = null,
    val status: String = "active"
)

@JsonClass(generateAdapter = true)
data class MessageCreate(
    val role: String = "user",
    val content: String,
    val attachments: List<MessageAttachment> = emptyList()
)

@JsonClass(generateAdapter = true)
data class MessageAttachment(
    @Json(name = "resource_id") val resourceId: String,
    val kind: String? = null,
    val filename: String? = null
)

@JsonClass(generateAdapter = true)
data class MessageRead(
    val id: String = "",
    @Json(name = "thread_id") val threadId: String? = null,
    val role: String = "assistant",
    val content: String = "",
    @Json(name = "created_at") val createdAt: String? = null,
    val metadata: Map<String, Any?>? = null,
    val attachments: List<MessageAttachment> = emptyList()
)

// ==================== GOALS ====================

@JsonClass(generateAdapter = true)
data class GoalCreate(
    val title: String,
    val description: String? = null,
    val domain: String = "learning",
    @Json(name = "deadline") val targetDate: String? = null,
    val priority: Int = 5
)

@JsonClass(generateAdapter = true)
data class GoalUpdate(
    val title: String? = null,
    val description: String? = null,
    val domain: String? = null,
    val status: String? = null,
    @Json(name = "deadline") val targetDate: String? = null,
    val priority: Int? = null
)

@JsonClass(generateAdapter = true)
data class GoalRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    val title: String = "",
    val description: String? = null,
    val domain: String = "learning",
    val status: String = "active",
    @Json(name = "deadline") val targetDate: String? = null,
    val priority: Int = 5
)

// ==================== FILES & DOCUMENTS ====================

@JsonClass(generateAdapter = true)
data class ResourceRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "original_filename") val filename: String = "",
    @Json(name = "stored_path") val storedPath: String = "",
    val kind: String? = null,
    val source: String? = null,
    @Json(name = "media_type") val mimeType: String = "",
    @Json(name = "size_bytes") val sizeBytes: Long = 0,
    val sha256: String = "",
    val metadata: Map<String, Any?>? = null,
    @Json(name = "analysis_status") val analysisStatus: String? = null,
    @Json(name = "analysis_error") val analysisError: String? = null,
    @Json(name = "file_format") val fileFormat: String? = null,
    @Json(name = "analysis_mode") val analysisMode: String? = null,
    val warnings: List<String> = emptyList()
) {
    val displayTitle: String get() = filename.ifBlank { "Ressource" }
}

@JsonClass(generateAdapter = true)
data class UploadResult(
    @Json(name = "resource_id") val resourceId: String = "",
    @Json(name = "original_filename") val originalFilename: String = "",
    @Json(name = "stored_path") val storedPath: String = "",
    @Json(name = "media_type") val mediaType: String = "",
    @Json(name = "size_bytes") val sizeBytes: Long = 0,
    val sha256: String = "",
    val duplicate: Boolean = false,
    @Json(name = "outbox_event_id") val outboxEventId: String = ""
) {
    val effectiveResourceId: String? get() = resourceId.takeIf { it.isNotBlank() }
}

@JsonClass(generateAdapter = true)
data class ExtractedPage(
    @Json(name = "page_number") val pageNumber: Int = 1,
    val text: String = "",
    val summary: String? = null
)

@JsonClass(generateAdapter = true)
data class DocumentAnalysis(
    @Json(name = "resource_id") val resourceId: String = "",
    val summary: String? = null,
    @Json(name = "key_concepts") val keyConcepts: List<String> = emptyList(),
    val topics: List<String> = emptyList(),
    @Json(name = "estimated_minutes") val estimatedMinutes: Int? = null,
    val pages: List<ExtractedPage> = emptyList()
)

// ==================== ROADMAPS & ACTIVITIES ====================

@JsonClass(generateAdapter = true)
data class RoadmapGenerateRequest(
    @Json(name = "goal_id") val goalId: String,
    @Json(name = "source_resource_id") val sourceResourceId: String? = null,
    @Json(name = "extra_context") val extraContext: List<String> = emptyList()
)

@JsonClass(generateAdapter = true)
data class ActivityRead(
    val id: String = "",
    @Json(name = "module_id") val moduleId: String = "",
    val title: String = "",
    @Json(name = "activity_type") val activityType: String? = null,
    val status: String = "planned",
    @Json(name = "estimated_minutes") val estimatedMinutes: Int? = null,
    @Json(name = "resource_id") val resourceId: String? = null,
    @Json(name = "depends_on") val dependsOn: List<String> = emptyList(),
    @Json(name = "strategy_tags") val strategyTags: List<String> = emptyList(),
    val objectives: List<String> = emptyList(),
    val attributes: Map<String, Any?> = emptyMap(),
    val resources: List<ActivityResource> = emptyList()
) {
    val effectiveDuration: Int get() = estimatedMinutes ?: 30
    val effectiveType: String get() = activityType ?: "reading"
    val effectiveResources: List<ActivityResource>
        get() = if (resourceId.isNullOrBlank() || resources.any { it.resourceId == resourceId }) {
            resources
        } else {
            listOf(ActivityResource(resourceId = resourceId)) + resources
        }

    val resourceLabels: List<String>
        get() = effectiveResources.map { resource ->
            resource.title?.takeIf { it.isNotBlank() }
                ?: resource.description?.takeIf { it.isNotBlank() }
                ?: resource.kind?.takeIf { it.isNotBlank() }
                ?: "Ressource liée"
        }
}

@JsonClass(generateAdapter = true)
data class ActivityResource(
    @Json(name = "resource_id") val resourceId: String? = null,
    val title: String? = null,
    val kind: String? = null,
    val url: String? = null,
    val description: String? = null,
    val rationale: String? = null,
    val attributes: Map<String, Any?> = emptyMap()
)

@JsonClass(generateAdapter = true)
data class ModuleRead(
    val id: String = "",
    @Json(name = "roadmap_id") val roadmapId: String = "",
    val position: Int = 0,
    val title: String = "",
    val objectives: List<String> = emptyList(),
    val prerequisites: List<String> = emptyList(),
    val attributes: Map<String, Any?> = emptyMap(),
    val activities: List<ActivityRead> = emptyList()
)

@JsonClass(generateAdapter = true)
data class RoadmapRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "goal_id") val goalId: String? = null,
    @Json(name = "goal_title") val goalTitle: String? = null,
    val title: String = "",
    val version: Int = 1,
    val status: String = "draft",
    val attributes: Map<String, Any?> = emptyMap(),
    @Json(name = "source_resource_id") val sourceResourceId: String? = null,
    @Json(name = "created_by_run_id") val createdByRunId: String? = null,
    @Json(name = "created_at") val createdAt: String? = null,
    val modules: List<ModuleRead> = emptyList()
)

@JsonClass(generateAdapter = true)
data class ScheduleBody(
    @Json(name = "start_date") val startDate: String,
    val days: Int = 7,
    @Json(name = "preserve_fixed") val preserveFixed: Boolean = true
)

@JsonClass(generateAdapter = true)
data class ScheduleResult(
    @Json(name = "roadmap_id") val roadmapId: String = "",
    @Json(name = "events_created") val eventsCreated: Int = 0,
    @Json(name = "events_moved") val eventsMoved: Int = 0,
    @Json(name = "fixed_events_preserved") val fixedEventsPreserved: Int = 0,
    @Json(name = "revision_id") val revisionId: String = "",
    @Json(name = "buffers_created") val buffersCreated: Int = 0,
    @Json(name = "weekly_goal_minutes") val weeklyGoalMinutes: Int = 300,
    @Json(name = "weekly_planned_minutes") val weeklyPlannedMinutes: Int = 0,
    @Json(name = "omitted_activities") val omittedActivities: List<String> = emptyList()
) {
    val scheduledCount: Int get() = eventsCreated + eventsMoved
}

@JsonClass(generateAdapter = true)
data class ActivityCompletion(
    val note: String? = null
)

// ==================== LEARNING NOTES ====================

@JsonClass(generateAdapter = true)
data class ActivityNoteCreate(
    val content: String,
    val title: String? = null
)

@JsonClass(generateAdapter = true)
data class ActivityNoteRead(
    val id: String = "",
    @Json(name = "activity_id") val activityId: String? = null,
    val title: String? = null,
    val content: String = "",
    @Json(name = "created_at") val createdAt: String? = null
)

// ==================== CALENDAR & REVISIONS ====================

@JsonClass(generateAdapter = true)
data class CalendarEventCreate(
    val title: String,
    @Json(name = "start_at") val startAt: String,
    @Json(name = "end_at") val endAt: String,
    val timezone: String = "UTC",
    @Json(name = "recurrence_rule") val recurrenceRule: String? = null,
    val kind: String = "flexible",
    val status: String = "scheduled",
    val source: String = "agent",
    @Json(name = "external_id") val externalId: String? = null,
    @Json(name = "activity_id") val activityId: String? = null
)

@JsonClass(generateAdapter = true)
data class CalendarEventRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    @Json(name = "activity_id") val activityId: String? = null,
    val activity: ActivityRead? = null,
    val title: String = "",
    @Json(name = "start_at") val startAt: String = "",
    @Json(name = "end_at") val endAt: String = "",
    val timezone: String = "UTC",
    @Json(name = "recurrence_rule") val recurrenceRule: String? = null,
    val kind: String? = null,
    val source: String? = null,
    val status: String? = null,
    @Json(name = "external_id") val externalId: String? = null,
    @Json(name = "last_synced_at") val lastSyncedAt: String? = null
) {
    val effectiveStart: String get() = startAt
    val effectiveEnd: String get() = endAt
    val description: String?
        get() = activity?.let { linkedActivity ->
            buildList {
                add("${linkedActivity.effectiveType} • ${linkedActivity.effectiveDuration} min")
                linkedActivity.resourceLabels.takeIf { it.isNotEmpty() }?.let {
                    add("Ressources : ${it.joinToString()}")
                }
            }.joinToString(" • ")
        }
}

@JsonClass(generateAdapter = true)
data class ScheduleRevisionRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    val label: String = "",
    val snapshot: Map<String, Any?> = emptyMap(),
    @Json(name = "parent_id") val parentId: String? = null,
    @Json(name = "created_by_run_id") val createdByRunId: String? = null
) {
    val reason: String get() = label
    val summary: String? get() = snapshot["summary"] as? String
}

@JsonClass(generateAdapter = true)
data class CalendarConnectionRead(
    val provider: String = "",
    val status: String = "disconnected",
    @Json(name = "account_email") val accountEmail: String? = null,
    @Json(name = "last_synced_at") val lastSyncedAt: String? = null
)

@JsonClass(generateAdapter = true)
data class CalendarCredentialsUpsert(
    val provider: String,
    @Json(name = "client_id") val clientId: String,
    @Json(name = "client_secret") val clientSecret: String,
    @Json(name = "redirect_uri") val redirectUri: String? = null
)

@JsonClass(generateAdapter = true)
data class CalendarConnectRequest(
    val provider: String,
    @Json(name = "redirect_uri") val redirectUri: String? = null
)

@JsonClass(generateAdapter = true)
data class CalendarConnectResponse(
    val provider: String = "",
    @Json(name = "authorization_url") val authUrl: String = "",
    val state: String = ""
)

@JsonClass(generateAdapter = true)
data class CalendarOAuthCallback(
    val code: String,
    val state: String,
    @Json(name = "redirect_uri") val redirectUri: String? = null
)

@JsonClass(generateAdapter = true)
data class CalendarSyncResult(
    val provider: String = "",
    @Json(name = "imported_created") val importedCreated: Int = 0,
    @Json(name = "imported_updated") val importedUpdated: Int = 0,
    @Json(name = "exported_created") val exportedCreated: Int = 0,
    @Json(name = "exported_updated") val exportedUpdated: Int = 0,
    @Json(name = "deleted_remote") val deletedRemote: Int = 0,
    @Json(name = "cancelled_local") val cancelledLocal: Int = 0,
    val skipped: Int = 0,
    val conflicts: Int = 0,
    @Json(name = "last_synced_at") val lastSyncedAt: String? = null
)

// ==================== NOTIFICATIONS, MEMORY, EVALUATION, OBSERVABILITY ====================

@JsonClass(generateAdapter = true)
data class NotificationRead(
    val id: String = "",
    @Json(name = "user_id") val userId: String = "",
    val kind: String = "",
    val payload: Map<String, Any?> = emptyMap(),
    @Json(name = "read_at") val readAt: String? = null,
    @Json(name = "created_at") val createdAt: String? = null
) {
    val title: String
        get() = (payload["title"] as? String)?.takeIf { it.isNotBlank() }
            ?: kind.replace('_', ' ').replaceFirstChar { it.uppercase() }

    val displayBody: String
        get() = (payload["message"] as? String)
            ?: (payload["body"] as? String)
            ?: ""

    val isRead: Boolean get() = !readAt.isNullOrBlank()
}

@JsonClass(generateAdapter = true)
data class UnreadNotificationCount(
    @Json(name = "unread_count") val unreadCount: Int = 0
)

@JsonClass(generateAdapter = true)
data class MemoryCreate(
    val content: String,
    val category: String = "learning",
    val tags: List<String> = emptyList()
)

@JsonClass(generateAdapter = true)
data class MemoryRead(
    val id: String = "",
    val content: String = "",
    val category: String? = null,
    val tags: List<String> = emptyList(),
    @Json(name = "created_at") val createdAt: String? = null
)

