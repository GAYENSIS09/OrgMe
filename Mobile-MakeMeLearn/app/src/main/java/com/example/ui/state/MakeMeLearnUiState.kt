package com.example.ui.state

import com.example.data.model.ActivityNoteRead
import com.example.data.model.AgentProfile
import com.example.data.model.AuthConfigResponse
import com.example.data.model.ApprovalRead
import com.example.data.model.CalendarConnectResponse
import com.example.data.model.CalendarConnectionRead
import com.example.data.model.CalendarEventRead
import com.example.data.model.ConversationRead
import com.example.data.model.DocumentAnalysis
import com.example.data.model.GoalRead
import com.example.data.model.HealthResponse
import com.example.data.model.MessageRead
import com.example.data.model.NotificationRead
import com.example.data.model.PreferenceInput
import com.example.data.model.ResourceRead
import com.example.data.model.RoadmapRead
import com.example.data.model.RunRead
import com.example.data.model.RunEvent
import com.example.data.model.ScheduleRevisionRead
import com.example.data.preferences.ServerConfig

sealed interface ConnectionStatus {
    data object Idle : ConnectionStatus
    data object Checking : ConnectionStatus
    data class Online(val health: HealthResponse) : ConnectionStatus
    data class Offline(val reason: String) : ConnectionStatus
}

enum class MainDestination(val route: String) {
    HOME("home"),
    ASSISTANT("assistant"),
    PLANNING("planning"),
    LEARNING("learning"),
    PROFILE("profile")
}

data class MakeMeLearnUiState(
    val serverConfig: ServerConfig = ServerConfig(),
    val connectionStatus: ConnectionStatus = ConnectionStatus.Idle,
    val authConfig: AuthConfigResponse? = null,
    val isAuthenticating: Boolean = false,
    val authError: String? = null,
    val isRefreshing: Boolean = false,
    val snackbarMessage: String? = null,

    // Agents & Conversations
    val agents: List<AgentProfile> = emptyList(),
    val selectedAgentName: String? = null,
    val conversations: List<ConversationRead> = emptyList(),
    val activeThreadId: String = "",
    val messages: List<MessageRead> = emptyList(),
    val runs: List<RunRead> = emptyList(),
    val activeRunEvents: List<RunEvent> = emptyList(),
    val activeStreamRunId: String? = null,
    val activeStreamThreadId: String? = null,
    val isStreamingRun: Boolean = false,
    val activeRunError: String? = null,
    val isSendingChat: Boolean = false,
    val chatDraftRecovery: String? = null,
    val activeRunDetail: RunRead? = null,
    val approvals: List<ApprovalRead> = emptyList(),
    val pendingChatAttachments: List<ResourceRead> = emptyList(),
    val isUploadingChatAttachment: Boolean = false,

    // Goals, Roadmaps & Learning
    val goals: List<GoalRead> = emptyList(),
    val selectedGoalDetail: GoalRead? = null,
    val activeRoadmap: RoadmapRead? = null,
    val savedRoadmaps: List<RoadmapRead> = emptyList(),
    val resources: List<ResourceRead> = emptyList(),
    val resourceImagePreviews: Map<String, String> = emptyMap(),
    val loadingResourcePreviewIds: Set<String> = emptySet(),
    val activeDocumentAnalysis: DocumentAnalysis? = null,
    val activeActivityNotes: List<ActivityNoteRead> = emptyList(),
    val activeNotesActivityId: String? = null,

    // Planning & Calendar
    val calendarEvents: List<CalendarEventRead> = emptyList(),
    val calendarRevisions: List<ScheduleRevisionRead> = emptyList(),
    val calendarConnections: List<CalendarConnectionRead> = emptyList(),
    val pendingCalendarAuth: CalendarConnectResponse? = null,
    val exportedIcsPreview: String? = null,

    // Notifications, Preferences & Evaluation
    val notifications: List<NotificationRead> = emptyList(),
    val unreadNotificationCount: Int = 0,
    val preferences: PreferenceInput = PreferenceInput()
) {
    /** L'utilisateur est connecté dès que le backend lui a délivré une session. */
    val isSignedIn: Boolean
        get() = serverConfig.userId.isNotBlank() && serverConfig.authToken.isNotBlank()
}
