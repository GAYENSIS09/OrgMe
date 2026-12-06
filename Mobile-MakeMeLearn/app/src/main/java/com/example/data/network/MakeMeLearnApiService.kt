package com.example.data.network

import com.example.data.model.ActivityCompletion
import com.example.data.model.ActivityNoteCreate
import com.example.data.model.ActivityNoteRead
import com.example.data.model.AgentProfile
import com.example.data.model.AuthConfigResponse
import com.example.data.model.DevLoginRequest
import com.example.data.model.ApprovalDecision
import com.example.data.model.ApprovalRead
import com.example.data.model.CalendarConnectRequest
import com.example.data.model.CalendarConnectResponse
import com.example.data.model.CalendarConnectionRead
import com.example.data.model.CalendarCredentialsUpsert
import com.example.data.model.CalendarEventCreate
import com.example.data.model.CalendarEventRead
import com.example.data.model.CalendarOAuthCallback
import com.example.data.model.CalendarSyncResult
import com.example.data.model.ChatRequest
import com.example.data.model.ConversationCreate
import com.example.data.model.ConversationRead
import com.example.data.model.DocumentAnalysis
import com.example.data.model.GoalCreate
import com.example.data.model.GoalRead
import com.example.data.model.GoalUpdate
import com.example.data.model.HealthResponse
import com.example.data.model.MessageCreate
import com.example.data.model.MessageRead
import com.example.data.model.NotificationRead
import com.example.data.model.UnreadNotificationCount
import com.example.data.model.OidcExchangeRequest
import com.example.data.model.PreferenceInput
import com.example.data.model.PreferenceUpdate
import com.example.data.model.ResourceRead
import com.example.data.model.RoadmapGenerateRequest
import com.example.data.model.RoadmapRead
import com.example.data.model.RunOutcome
import com.example.data.model.RunRead
import com.example.data.model.ScheduleBody
import com.example.data.model.ScheduleResult
import com.example.data.model.ScheduleRevisionRead
import com.example.data.model.TokenResponse
import com.example.data.model.UploadResult
import com.example.data.model.UserRead
import com.example.data.model.UserRegister
import okhttp3.MultipartBody
import okhttp3.ResponseBody
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Part
import retrofit2.http.Path
import retrofit2.http.Query

interface MakeMeLearnApiService {

    // ==================== HEALTH ====================
    @GET("health")
    suspend fun health(): HealthResponse

    // ==================== AGENTS ====================
    @GET("api/v1/agents")
    suspend fun listAgents(): List<AgentProfile>

    @POST("api/v1/agents/chat/async")
    suspend fun chat(@Body request: ChatRequest): RunOutcome

    @GET("api/v1/agents/runs")
    suspend fun listRuns(): List<RunRead>

    @GET("api/v1/agents/runs/{run_id}")
    suspend fun getRun(@Path("run_id") runId: String): RunRead

    @POST("api/v1/agents/runs/{run_id}/cancel")
    suspend fun cancelRun(@Path("run_id") runId: String): RunRead

    @GET("api/v1/agents/approvals")
    suspend fun listApprovals(@Query("run_id") runId: String? = null): List<ApprovalRead>

    @POST("api/v1/agents/approvals/{approval_id}/decide")
    suspend fun decideApproval(
        @Path("approval_id") approvalId: String,
        @Body decision: ApprovalDecision
    ): RunOutcome

    // ==================== AUTH ====================
    @GET("api/v1/auth/config")
    suspend fun getAuthConfig(): AuthConfigResponse

    @POST("api/v1/auth/dev-login")
    suspend fun devLogin(@Body body: DevLoginRequest): TokenResponse

    @POST("api/v1/auth/oidc/exchange")
    suspend fun exchangeOidcCode(@Body body: OidcExchangeRequest): TokenResponse

    @GET("api/v1/auth/me")
    suspend fun getAuthUser(): UserRead

    @POST("api/v1/auth/logout")
    suspend fun logout()

    // ==================== USERS ====================
    @POST("api/v1/users/register")
    suspend fun registerUser(@Body body: UserRegister): UserRead

    // ==================== GOALS ====================
    @POST("api/v1/goals")
    suspend fun createGoal(@Body body: GoalCreate): GoalRead

    @GET("api/v1/goals")
    suspend fun listGoals(): List<GoalRead>

    @GET("api/v1/goals/{goal_id}")
    suspend fun getGoal(@Path("goal_id") goalId: String): GoalRead

    @PATCH("api/v1/goals/{goal_id}")
    suspend fun updateGoal(
        @Path("goal_id") goalId: String,
        @Body body: GoalUpdate
    ): GoalRead

    @DELETE("api/v1/goals/{goal_id}")
    suspend fun deleteGoal(@Path("goal_id") goalId: String)

    // ==================== FILES & DOCUMENTS ====================
    @Multipart
    @POST("api/v1/files/upload")
    suspend fun uploadFile(@Part file: MultipartBody.Part): UploadResult

    @GET("api/v1/files")
    suspend fun listResources(): List<ResourceRead>

    @GET("api/v1/files/{resource_id}")
    suspend fun getResource(@Path("resource_id") resourceId: String): ResourceRead

    @GET("api/v1/files/{resource_id}/open")
    suspend fun openResource(@Path("resource_id") resourceId: String): ResponseBody

    @POST("api/v1/documents/{resource_id}/analyze")
    suspend fun analyzeDocument(@Path("resource_id") resourceId: String): DocumentAnalysis

    // ==================== ROADMAPS ====================
    @GET("api/v1/roadmaps")
    suspend fun listRoadmaps(@Query("goal_id") goalId: String? = null): List<RoadmapRead>

    @POST("api/v1/roadmaps/generate")
    suspend fun generateRoadmap(@Body body: RoadmapGenerateRequest): RoadmapRead

    @GET("api/v1/roadmaps/{roadmap_id}")
    suspend fun getRoadmap(@Path("roadmap_id") roadmapId: String): RoadmapRead

    @POST("api/v1/roadmaps/{roadmap_id}/schedule")
    suspend fun scheduleRoadmap(
        @Path("roadmap_id") roadmapId: String,
        @Body body: ScheduleBody
    ): ScheduleResult

    @DELETE("api/v1/roadmaps/{roadmap_id}")
    suspend fun deleteRoadmap(@Path("roadmap_id") roadmapId: String)

    @POST("api/v1/roadmaps/activities/{activity_id}/complete")
    suspend fun completeActivity(
        @Path("activity_id") activityId: String,
        @Body body: ActivityCompletion = ActivityCompletion()
    ): Map<String, Any?>

    // ==================== LEARNING ====================
    @POST("api/v1/learning/activities/{activity_id}/notes")
    suspend fun addActivityNote(
        @Path("activity_id") activityId: String,
        @Body body: ActivityNoteCreate
    ): ActivityNoteRead

    @GET("api/v1/learning/activities/{activity_id}/notes")
    suspend fun listActivityNotes(@Path("activity_id") activityId: String): List<ActivityNoteRead>

    // ==================== PREFERENCES ====================
    @GET("api/v1/preferences")
    suspend fun getPreferences(): PreferenceInput

    @PUT("api/v1/preferences")
    suspend fun updatePreferences(@Body body: PreferenceUpdate): PreferenceInput

    // ==================== CALENDAR ====================
    @POST("api/v1/calendar/events")
    suspend fun createCalendarEvent(@Body body: CalendarEventCreate): CalendarEventRead

    @GET("api/v1/calendar/events")
    suspend fun listCalendarEvents(
        @Query("start") start: String,
        @Query("end") end: String
    ): List<CalendarEventRead>

    @GET("api/v1/calendar/events/export.ics")
    suspend fun exportCalendarIcs(
        @Query("start") start: String,
        @Query("end") end: String
    ): ResponseBody

    @Multipart
    @POST("api/v1/calendar/events/import.ics")
    suspend fun importCalendarIcs(@Part file: MultipartBody.Part): Map<String, Any?>

    @GET("api/v1/calendar/revisions")
    suspend fun listCalendarRevisions(): List<ScheduleRevisionRead>

    @GET("api/v1/calendar/connections")
    suspend fun listCalendarConnections(): List<CalendarConnectionRead>

    @PUT("api/v1/calendar/connections/credentials")
    suspend fun upsertCalendarCredentials(@Body body: CalendarCredentialsUpsert): CalendarConnectionRead

    @POST("api/v1/calendar/connections/connect")
    suspend fun connectCalendar(@Body body: CalendarConnectRequest): CalendarConnectResponse

    @POST("api/v1/calendar/connections/callback")
    suspend fun calendarOAuthCallback(@Body body: CalendarOAuthCallback): CalendarConnectionRead

    @POST("api/v1/calendar/connections/{provider}/sync")
    suspend fun syncCalendar(
        @Path("provider") provider: String,
        @Query("start") start: String,
        @Query("end") end: String
    ): CalendarSyncResult

    @DELETE("api/v1/calendar/connections/{provider}")
    suspend fun disconnectCalendar(@Path("provider") provider: String): CalendarConnectionRead

    // ==================== CONVERSATIONS ====================
    @POST("api/v1/conversations")
    suspend fun createConversation(@Body body: ConversationCreate): ConversationRead

    @GET("api/v1/conversations")
    suspend fun listConversations(): List<ConversationRead>

    @GET("api/v1/conversations/{thread_id}/messages")
    suspend fun listMessages(@Path("thread_id") threadId: String): List<MessageRead>

    @POST("api/v1/conversations/{thread_id}/messages")
    suspend fun addMessage(
        @Path("thread_id") threadId: String,
        @Body body: MessageCreate
    ): MessageRead

    @DELETE("api/v1/conversations/{thread_id}")
    suspend fun deleteConversation(@Path("thread_id") threadId: String)

    // ==================== NOTIFICATIONS ====================
    @GET("api/v1/notifications")
    suspend fun listNotifications(
        @Query("unread_only") unreadOnly: Boolean = false,
        @Query("limit") limit: Int = 100
    ): List<NotificationRead>

    @GET("api/v1/notifications/unread-count")
    suspend fun getUnreadNotificationCount(): UnreadNotificationCount

    @POST("api/v1/notifications/{notification_id}/read")
    suspend fun markNotificationRead(@Path("notification_id") notificationId: String): NotificationRead

}
