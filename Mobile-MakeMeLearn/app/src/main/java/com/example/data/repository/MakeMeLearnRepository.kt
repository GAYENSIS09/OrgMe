package com.example.data.repository

import com.example.data.model.ActivityCompletion
import com.example.data.model.ActivityNoteCreate
import com.example.data.model.ActivityNoteRead
import com.example.data.model.AgentProfile
import com.example.data.model.AuthConfigResponse
import com.example.data.model.ApprovalDecision
import com.example.data.model.DevLoginRequest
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
import com.example.data.model.MessageAttachment
import com.example.data.model.MessageCreate
import com.example.data.model.MessageRead
import com.example.data.model.NotificationRead
import com.example.data.model.OidcExchangeRequest
import com.example.data.model.PreferenceInput
import com.example.data.model.PreferenceUpdate
import com.example.data.model.ResourceRead
import com.example.data.model.RoadmapGenerateRequest
import com.example.data.model.RoadmapRead
import com.example.data.model.RunRead
import com.example.data.model.RunEvent
import com.example.data.model.RunOutcome
import com.example.data.model.ScheduleBody
import com.example.data.model.ScheduleResult
import com.example.data.model.ScheduleRevisionRead
import com.example.data.model.TokenResponse
import com.example.data.model.UploadResult
import com.example.data.model.UnreadNotificationCount
import com.example.data.model.UserRead
import com.example.data.model.UserRegister
import com.example.data.network.ApiException
import com.example.data.network.DynamicServerClient
import kotlinx.coroutines.flow.Flow
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import retrofit2.HttpException
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.time.Instant
import java.time.temporal.ChronoUnit

class MakeMeLearnRepository(private val client: DynamicServerClient) {

    private val api get() = client.getService()

    private suspend fun <T> safeCall(
        unauthorizedMessage: String? = null,
        block: suspend () -> T
    ): Result<T> {
        return try {
            Result.success(block())
        } catch (e: HttpException) {
            val message = if (e.code() == 401 && unauthorizedMessage != null) {
                unauthorizedMessage
            } else {
                friendlyHttpMessage(e)
            }
            Result.failure(ApiException(e.code(), message))
        } catch (e: IOException) {
            Result.failure(Exception("Impossible de joindre MakeMeLearn. Vérifiez votre connexion, puis réessayez."))
        } catch (e: Exception) {
            Result.failure(Exception("Une erreur est survenue. Réessayez dans un instant."))
        }
    }

    private fun friendlyHttpMessage(error: HttpException): String = when (error.code()) {
        401 -> "Votre session a expiré. Connectez-vous à nouveau."
        403 -> apiErrorMessage(error) ?: "Vous n'avez pas accès à cette information."
        404 -> apiErrorMessage(error) ?: "Cette information n'est pas disponible."
        409 -> apiErrorMessage(error) ?: "Cette modification entre en conflit avec une donnée existante."
        422 -> validationMessage(error)
        in 500..599 -> apiErrorMessage(error) ?: "MakeMeLearn est momentanément indisponible. Réessayez bientôt."
        else -> apiErrorMessage(error) ?: "Une erreur est survenue. Réessayez dans un instant."
    }

    private fun readErrorBody(error: HttpException): JSONObject? = runCatching {
        JSONObject(error.response()?.errorBody()?.string().orEmpty())
    }.getOrNull()

    private fun apiErrorMessage(error: HttpException): String? = runCatching {
        readErrorBody(error)?.optJSONObject("error")?.optString("message")
            ?.takeIf { it.isNotBlank() && it != "null" }
    }.getOrNull()

    private fun validationMessage(error: HttpException): String {
        val body = readErrorBody(error) ?: return "Vérifiez les informations saisies."
        return runCatching {
            // FastAPI's own request validation uses `detail`; application domain
            // errors use our `{ error: { message, details } }` envelope.
            val domainMessage = body.optJSONObject("error")?.optString("message")
                ?.takeIf { it.isNotBlank() && it != "null" }
            if (domainMessage != null) {
                return@runCatching "La demande a été refusée : ${validationReason(domainMessage)}"
            }
            val detail = body.opt("detail")
            if (detail is JSONArray) {
                val messages = (0 until detail.length()).mapNotNull { index ->
                    val item = detail.optJSONObject(index) ?: return@mapNotNull null
                    val location = item.optJSONArray("loc")
                    val field = location?.let { loc ->
                        (0 until loc.length()).map { loc.optString(it) }
                            .lastOrNull { it !in setOf("body", "query", "path", "header") }
                    }
                    val reason = item.optString("msg").takeIf { it.isNotBlank() }
                        ?: "valeur invalide"
                    if (field.isNullOrBlank()) reason else "${fieldLabel(field)} : ${validationReason(reason)}"
                }.distinct().take(3)
                if (messages.isEmpty()) "Vérifiez les informations saisies."
                else "Vérifiez le formulaire : ${messages.joinToString(" ; ")}."
            } else if (detail is String && detail.isNotBlank()) {
                "Vérifiez le formulaire : ${validationReason(detail)}."
            } else {
                "Vérifiez les informations saisies."
            }
        }.getOrDefault("Vérifiez les informations saisies.")
    }

    private fun fieldLabel(field: String): String {
        val labels = mapOf(
            "title" to "titre", "name" to "nom", "email" to "adresse e-mail",
            "full_name" to "nom complet", "domain" to "domaine", "deadline" to "date limite",
            "start_at" to "date de début", "end_at" to "date de fin", "start_date" to "date de début",
            "timezone" to "fuseau horaire", "weekly_goal_minutes" to "objectif hebdomadaire",
            "min_session_min" to "durée minimale de session", "max_session_min" to "durée maximale de session",
            "client_id" to "Client ID", "client_secret" to "Client Secret", "redirect_uri" to "URI de redirection",
            "content" to "contenu", "goal_id" to "objectif", "code" to "code", "state" to "état"
        )
        return labels[field] ?: field.replace('_', ' ')
    }

    private fun validationReason(reason: String): String = when {
        reason.contains("The model omitted source topics", ignoreCase = true) ->
            "le parcours généré n’a pas repris les sujets du document source. Réessayez avec une ressource plus ciblée"
        reason.contains("The model referenced a resource", ignoreCase = true) ->
            "le parcours généré contient une ressource non liée à votre bibliothèque"
        reason.contains("The model referenced a URL", ignoreCase = true) ->
            "le parcours généré contient une adresse Web qui n’a pas été vérifiée"
        reason.contains("The generated design has no modules", ignoreCase = true) ||
            reason.contains("generated design has no modules", ignoreCase = true) ->
            "le modèle n’a pas produit de modules pour ce parcours. Réessayez"
        reason.contains("end_at must be after start_at", ignoreCase = true) ->
            "l’heure de fin doit être après l’heure de début"
        reason.contains("No profile fields supplied", ignoreCase = true) ->
            "aucune modification du profil n’a été saisie"
        reason.contains("Field required", ignoreCase = true) -> "ce champ est obligatoire"
        reason.contains("at least", ignoreCase = true) -> "la valeur est trop courte"
        reason.contains("at most", ignoreCase = true) -> "la valeur est trop longue"
        reason.contains("valid datetime", ignoreCase = true) -> "saisissez une date et une heure valides"
        reason.contains("valid date", ignoreCase = true) -> "saisissez une date valide"
        reason.contains("valid email", ignoreCase = true) -> "saisissez une adresse e-mail valide"
        reason.contains("greater than", ignoreCase = true) || reason.contains("after", ignoreCase = true) ->
            "la valeur doit être supérieure à la limite indiquée"
        else -> reason
    }

    // ==================== AUTH ====================
    suspend fun getAuthConfig(): Result<AuthConfigResponse> = safeCall { api.getAuthConfig() }
    suspend fun devLogin(email: String, fullName: String): Result<TokenResponse> =
        safeCall(unauthorizedMessage = "La connexion par e-mail n'est pas activée sur ce serveur.") {
            api.devLogin(DevLoginRequest(email = email.trim(), fullName = fullName.trim().ifBlank { null }))
        }
    suspend fun exchangeOidcCode(request: OidcExchangeRequest): Result<TokenResponse> =
        safeCall { api.exchangeOidcCode(request) }
    suspend fun getAuthUser(): Result<UserRead> = safeCall { api.getAuthUser() }
    suspend fun logout(): Result<Unit> = safeCall { api.logout() }

    // Health
    suspend fun checkHealth(): Result<HealthResponse> = safeCall { api.health() }

    // Agents
    suspend fun listAgents(): Result<List<AgentProfile>> = safeCall { api.listAgents() }
    suspend fun chatWithAgent(request: ChatRequest): Result<RunOutcome> = safeCall { api.chat(request) }
    suspend fun listRuns(): Result<List<RunRead>> = safeCall { api.listRuns() }
    suspend fun getRun(runId: String): Result<RunRead> = safeCall { api.getRun(runId) }
    suspend fun cancelRun(runId: String): Result<RunRead> = safeCall { api.cancelRun(runId) }
    fun streamRunEvents(runId: String): Flow<RunEvent> = client.streamRunEvents(runId)
    suspend fun listApprovals(runId: String? = null): Result<List<ApprovalRead>> =
        safeCall { api.listApprovals(runId) }
    suspend fun decideApproval(approvalId: String, approved: Boolean, comment: String? = null): Result<RunOutcome> =
        safeCall {
            api.decideApproval(
                approvalId,
                ApprovalDecision(
                    approved = approved,
                    reason = comment
                )
            )
        }

    // Users & Preferences
    suspend fun registerUser(body: UserRegister): Result<UserRead> = safeCall { api.registerUser(body) }
    suspend fun getPreferences(): Result<PreferenceInput> = safeCall { api.getPreferences() }
    suspend fun updatePreferences(body: PreferenceUpdate): Result<PreferenceInput> = safeCall { api.updatePreferences(body) }

    // Goals
    suspend fun createGoal(body: GoalCreate): Result<GoalRead> = safeCall { api.createGoal(body) }
    suspend fun listGoals(): Result<List<GoalRead>> = safeCall { api.listGoals() }
    suspend fun getGoal(goalId: String): Result<GoalRead> = safeCall { api.getGoal(goalId) }
    suspend fun updateGoal(goalId: String, body: GoalUpdate): Result<GoalRead> = safeCall { api.updateGoal(goalId, body) }
    suspend fun deleteGoal(goalId: String): Result<Unit> = safeCall { api.deleteGoal(goalId) }

    // Files & Documents
    suspend fun uploadFile(fileName: String, mimeType: String, bytes: ByteArray): Result<UploadResult> = safeCall {
        val body = bytes.toRequestBody(mimeType.toMediaTypeOrNull())
        val part = MultipartBody.Part.createFormData("file", fileName, body)
        api.uploadFile(part)
    }
    suspend fun listResources(): Result<List<ResourceRead>> = safeCall { api.listResources() }
    suspend fun getResource(resourceId: String): Result<ResourceRead> = safeCall { api.getResource(resourceId) }
    suspend fun downloadResource(resourceId: String): Result<Pair<ByteArray, String?>> = safeCall {
        api.openResource(resourceId).use { body ->
            body.bytes() to body.contentType()?.toString()
        }
    }
    suspend fun analyzeDocument(resourceId: String): Result<DocumentAnalysis> = safeCall {
        api.analyzeDocument(resourceId)
    }

    // Roadmaps
    suspend fun listRoadmaps(goalId: String? = null): Result<List<RoadmapRead>> = safeCall {
        api.listRoadmaps(goalId)
    }
    suspend fun generateRoadmap(body: RoadmapGenerateRequest): Result<RoadmapRead> = safeCall { api.generateRoadmap(body) }
    suspend fun getRoadmap(roadmapId: String): Result<RoadmapRead> = safeCall { api.getRoadmap(roadmapId) }
    suspend fun scheduleRoadmap(roadmapId: String, body: ScheduleBody): Result<ScheduleResult> =
        safeCall { api.scheduleRoadmap(roadmapId, body) }
    suspend fun deleteRoadmap(roadmapId: String): Result<Unit> = safeCall { api.deleteRoadmap(roadmapId) }
    suspend fun completeActivity(activityId: String, body: ActivityCompletion = ActivityCompletion()): Result<Map<String, Any?>> =
        safeCall { api.completeActivity(activityId, body) }

    // Learning
    suspend fun addActivityNote(activityId: String, body: ActivityNoteCreate): Result<ActivityNoteRead> =
        safeCall { api.addActivityNote(activityId, body) }
    suspend fun listActivityNotes(activityId: String): Result<List<ActivityNoteRead>> =
        safeCall { api.listActivityNotes(activityId) }

    // Calendar
    suspend fun createCalendarEvent(body: CalendarEventCreate): Result<CalendarEventRead> =
        safeCall { api.createCalendarEvent(body) }
    suspend fun listCalendarEvents(): Result<List<CalendarEventRead>> = safeCall {
        val now = Instant.now()
        api.listCalendarEvents(
            start = now.minus(30, ChronoUnit.DAYS).toString(),
            end = now.plus(90, ChronoUnit.DAYS).toString()
        )
    }
    suspend fun exportCalendarIcs(): Result<String> = safeCall {
        val now = Instant.now()
        api.exportCalendarIcs(
            start = now.minus(30, ChronoUnit.DAYS).toString(),
            end = now.plus(90, ChronoUnit.DAYS).toString()
        ).string()
    }
    suspend fun importCalendarIcs(fileName: String, bytes: ByteArray): Result<Map<String, Any?>> = safeCall {
        val body = bytes.toRequestBody("text/calendar".toMediaTypeOrNull())
        val part = MultipartBody.Part.createFormData("file", fileName, body)
        api.importCalendarIcs(part)
    }
    suspend fun listCalendarRevisions(): Result<List<ScheduleRevisionRead>> = safeCall { api.listCalendarRevisions() }
    suspend fun listCalendarConnections(): Result<List<CalendarConnectionRead>> = safeCall { api.listCalendarConnections() }
    suspend fun upsertCalendarCredentials(body: CalendarCredentialsUpsert): Result<CalendarConnectionRead> =
        safeCall { api.upsertCalendarCredentials(body) }
    suspend fun connectCalendar(body: CalendarConnectRequest): Result<CalendarConnectResponse> =
        safeCall { api.connectCalendar(body) }
    suspend fun calendarOAuthCallback(body: CalendarOAuthCallback): Result<CalendarConnectionRead> =
        safeCall { api.calendarOAuthCallback(body) }
    suspend fun syncCalendar(provider: String): Result<CalendarSyncResult> = safeCall {
        val now = Instant.now()
        api.syncCalendar(
            provider,
            start = now.minus(30, ChronoUnit.DAYS).toString(),
            end = now.plus(90, ChronoUnit.DAYS).toString()
        )
    }
    suspend fun disconnectCalendar(provider: String): Result<CalendarConnectionRead> =
        safeCall { api.disconnectCalendar(provider) }

    // Conversations
    suspend fun createConversation(threadId: String, title: String? = null): Result<ConversationRead> =
        safeCall { api.createConversation(ConversationCreate(threadId, title)) }
    suspend fun listConversations(): Result<List<ConversationRead>> = safeCall { api.listConversations() }
    suspend fun listMessages(threadId: String): Result<List<MessageRead>> = safeCall { api.listMessages(threadId) }
    suspend fun addMessage(
        threadId: String,
        content: String,
        role: String = "user",
        attachments: List<MessageAttachment> = emptyList()
    ): Result<MessageRead> = safeCall {
        api.addMessage(threadId, MessageCreate(role = role, content = content, attachments = attachments))
    }
    suspend fun deleteConversation(threadId: String): Result<Unit> =
        safeCall { api.deleteConversation(threadId) }

    // Notifications
    suspend fun listNotifications(unreadOnly: Boolean = false, limit: Int = 100): Result<List<NotificationRead>> =
        safeCall { api.listNotifications(unreadOnly, limit) }
    suspend fun getUnreadNotificationCount(): Result<UnreadNotificationCount> =
        safeCall { api.getUnreadNotificationCount() }
    suspend fun markNotificationRead(id: String): Result<NotificationRead> = safeCall { api.markNotificationRead(id) }

    // Evaluation
}
