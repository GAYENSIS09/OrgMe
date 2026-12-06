package com.example.ui.viewmodel

import android.app.Application
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.provider.OpenableColumns
import android.util.Base64
import android.webkit.MimeTypeMap
import androidx.core.content.FileProvider
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.example.data.model.ActivityCompletion
import com.example.data.model.ActivityNoteCreate
import com.example.data.model.ApprovalRead
import com.example.data.model.AuthConfigResponse
import com.example.data.model.CalendarConnectRequest
import com.example.data.model.CalendarCredentialsUpsert
import com.example.data.model.CalendarEventCreate
import com.example.data.model.CalendarOAuthCallback
import com.example.data.model.ChatRequest
import com.example.data.model.ConversationRead
import com.example.data.model.GoalCreate
import com.example.data.model.GoalUpdate
import com.example.data.model.MessageAttachment
import com.example.data.model.MessageRead
import com.example.data.model.NotificationRead
import com.example.data.model.OidcExchangeRequest
import com.example.data.model.PreferenceUpdate
import com.example.data.model.RoadmapGenerateRequest
import com.example.data.model.RunEvent
import com.example.data.model.RunRead
import com.example.data.model.ScheduleBody
import com.example.data.model.UserRegister
import com.example.data.network.ApiException
import com.example.data.network.DynamicServerClient
import com.example.data.network.OAuthRedirectBus
import com.example.data.preferences.AppPreferencesStore
import com.example.data.repository.MakeMeLearnRepository
import com.example.ui.state.ConnectionStatus
import com.example.ui.state.MakeMeLearnUiState
import kotlinx.coroutines.Job
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.security.MessageDigest
import java.security.SecureRandom
import java.io.File
import java.io.IOException
import java.time.Instant
import java.util.UUID

class MakeMeLearnViewModel(application: Application) : AndroidViewModel(application) {

    private val prefsStore = AppPreferencesStore(application)
    private val serverClient = DynamicServerClient()
    private val repository = MakeMeLearnRepository(serverClient)

    private val _uiState = MutableStateFlow(MakeMeLearnUiState())
    val uiState: StateFlow<MakeMeLearnUiState> = _uiState.asStateFlow()

    private var streamJob: Job? = null
    private var resumeRunsJob: Job? = null
    private var offlineNotificationJob: Job? = null
    private var offlineNotificationScheduled = false
    init {
        var initialSessionChecked = false
        viewModelScope.launch {
            serverClient.expiredSessions.collect { expiredToken ->
                if (_uiState.value.serverConfig.authToken == expiredToken) {
                    clearLocalSession(
                        authError = "Votre session a expiré. Connectez-vous à nouveau.",
                        snackbarMessage = null
                    )
                }
            }
        }
        viewModelScope.launch {
            prefsStore.configFlow.collect { config ->
                serverClient.updateConfig(config.baseUrl, config.authToken)
                _uiState.update { state ->
                    state.copy(
                        serverConfig = config,
                        activeThreadId = state.activeThreadId.ifEmpty { config.activeThreadId }
                    )
                }
                val signedIn = config.userId.isNotBlank() && config.authToken.isNotBlank()
                if (signedIn && !initialSessionChecked) {
                    initialSessionChecked = true
                    checkHealthAndRefresh()
                }
            }
        }
        loadAuthConfig()
        observeOAuthRedirect()
    }

    // ==================== ACCÈS À L'ESPACE UTILISATEUR ====================

    fun loadAuthConfig() {
        viewModelScope.launch {
            repository.getAuthConfig().onSuccess { config ->
                _uiState.update { it.copy(authConfig = config) }
            }
        }
    }

    /** Connexion locale de développement : le backend crée ou retrouve l'utilisateur par e-mail. */
    fun signIn(email: String, fullName: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isAuthenticating = true, authError = null) }
            repository.devLogin(email, fullName).fold(
                onSuccess = { token ->
                    finishSignIn(token.accessToken, token.user, "Bienvenue, ${token.user.fullName.ifBlank { token.user.email }} !")
                },
                onFailure = { error ->
                    _uiState.update {
                        it.copy(
                            isAuthenticating = false,
                            authError = error.message ?: "Connexion impossible. Réessayez."
                        )
                    }
                }
            )
        }
    }

    /** Prépare le parcours OIDC et renvoie l'URL à ouvrir dans le navigateur système. */
    suspend fun prepareOidcSignIn(): String? {
        val config = repository.getAuthConfig().getOrNull() ?: _uiState.value.authConfig
        if (config == null || !config.enabled || config.authorizationEndpoint.isNullOrBlank() || config.clientId.isNullOrBlank()) {
            _uiState.update {
                it.copy(authError = "La connexion sécurisée n'est pas disponible pour le moment.")
            }
            return null
        }
        _uiState.update { it.copy(authConfig = config, authError = null) }
        val verifier = randomUrlSafe(32)
        val state = randomUrlSafe(24)
        val nonce = randomUrlSafe(16)
        prefsStore.saveOidcChallenge(verifier, state, nonce)
        val challenge = Base64.encodeToString(
            MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray()),
            Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING
        )
        val url = Uri.parse(config.authorizationEndpoint).buildUpon()
            .appendQueryParameter("client_id", config.clientId)
            .appendQueryParameter("response_type", "code")
            .appendQueryParameter("scope", config.scopes.joinToString(" ").ifBlank { "openid email profile" })
            .appendQueryParameter("redirect_uri", config.redirectUri)
            .appendQueryParameter("state", state)
            .appendQueryParameter("nonce", nonce)
            .appendQueryParameter("code_challenge", challenge)
            .appendQueryParameter("code_challenge_method", "S256")
            .build()
            .toString()
        _uiState.update { it.copy(authError = null) }
        return url
    }

    private fun observeOAuthRedirect() {
        viewModelScope.launch {
            OAuthRedirectBus.redirect.collect { raw ->
                val uri = Uri.parse(raw)
                val code = uri.getQueryParameter("code") ?: return@collect
                val returnedState = uri.getQueryParameter("state")
                val challenge = prefsStore.configFlow.first()
                if (challenge.oidcState.isNotBlank() && returnedState != challenge.oidcState) {
                    _uiState.update { it.copy(authError = "La connexion a été interrompue. Réessayez.") }
                    prefsStore.clearOidcChallenge()
                    return@collect
                }
                _uiState.update { it.copy(isAuthenticating = true, authError = null) }
                repository.exchangeOidcCode(
                    OidcExchangeRequest(
                        code = code,
                        codeVerifier = challenge.oidcCodeVerifier,
                        redirectUri = challenge.let { _uiState.value.authConfig?.redirectUri },
                        state = returnedState,
                        nonce = challenge.oidcNonce
                    )
                ).fold(
                    onSuccess = { token ->
                        prefsStore.clearOidcChallenge()
                        finishSignIn(token.accessToken, token.user, "Bienvenue, ${token.user.fullName.ifBlank { token.user.email }} !")
                    },
                    onFailure = { error ->
                        _uiState.update {
                            it.copy(
                                isAuthenticating = false,
                                authError = error.message ?: "Connexion impossible. Réessayez."
                            )
                        }
                    }
                )
            }
        }
    }

    private suspend fun finishSignIn(token: String, user: com.example.data.model.UserRead, welcome: String) {
        prefsStore.saveSession(token, user)
        serverClient.updateConfig(_uiState.value.serverConfig.baseUrl, token)
        _uiState.update { state ->
            state.copy(
                isAuthenticating = false,
                authError = null,
                snackbarMessage = welcome,
                serverConfig = state.serverConfig.copy(
                    authToken = token,
                    userId = user.id,
                    userEmail = user.email,
                    userName = user.fullName
                )
            )
        }
        checkHealthAndRefresh()
    }

    fun signOut() {
        viewModelScope.launch {
            clearLocalSession(authError = null, snackbarMessage = "À bientôt !")
            repository.logout()
        }
    }

    private suspend fun clearLocalSession(authError: String?, snackbarMessage: String?) {
        prefsStore.clearSession()
        serverClient.updateConfig(_uiState.value.serverConfig.baseUrl, "")
        _uiState.update { state ->
            state.copy(
                connectionStatus = ConnectionStatus.Idle,
                isRefreshing = false,
                isAuthenticating = false,
                authError = authError,
                snackbarMessage = snackbarMessage,
                serverConfig = state.serverConfig.copy(
                    authToken = "",
                    userId = "",
                    userEmail = "",
                    userName = "",
                    activeThreadId = ""
                ),
                activeThreadId = "",
                agents = emptyList(),
                conversations = emptyList(),
                messages = emptyList(),
                runs = emptyList(),
                activeRunDetail = null,
                activeRunEvents = emptyList(),
                activeRunError = null,
                isStreamingRun = false,
                activeStreamRunId = null,
                activeStreamThreadId = null,
                approvals = emptyList(),
                goals = emptyList(),
                resources = emptyList(),
                pendingChatAttachments = emptyList(),
                calendarEvents = emptyList(),
                calendarRevisions = emptyList(),
                calendarConnections = emptyList(),
                notifications = emptyList(),
                unreadNotificationCount = 0
            )
        }
    }

    private fun randomUrlSafe(byteCount: Int): String {
        val bytes = ByteArray(byteCount)
        SecureRandom().nextBytes(bytes)
        return Base64.encodeToString(bytes, Base64.URL_SAFE or Base64.NO_WRAP or Base64.NO_PADDING)
    }

    fun clearSnackbar() {
        _uiState.update { it.copy(snackbarMessage = null) }
    }

    fun showMessage(msg: String) {
        _uiState.update { it.copy(snackbarMessage = msg) }
    }

    private fun scheduleOfflineNotification() {
        if (offlineNotificationScheduled) return
        offlineNotificationScheduled = true
        offlineNotificationJob = viewModelScope.launch {
            delay(2_000)
            if (_uiState.value.connectionStatus is ConnectionStatus.Offline) {
                showMessage("Connexion indisponible. Vérifiez votre connexion Internet.")
            } else {
                offlineNotificationScheduled = false
            }
        }
    }

    fun toggleDarkTheme(enabled: Boolean) {
        viewModelScope.launch { prefsStore.setDarkTheme(enabled) }
    }

    fun checkHealthAndRefresh() {
        viewModelScope.launch {
            _uiState.update { it.copy(connectionStatus = ConnectionStatus.Checking, isRefreshing = true) }
            val healthResult = repository.checkHealth()
            healthResult.fold(
                onSuccess = { health ->
                    offlineNotificationJob?.cancel()
                    offlineNotificationScheduled = false
                    _uiState.update { it.copy(connectionStatus = ConnectionStatus.Online(health)) }
                    refreshAllData()
                },
                onFailure = { error ->
                    _uiState.update {
                        it.copy(
                            connectionStatus = ConnectionStatus.Offline(error.message ?: "Hors ligne"),
                            isRefreshing = false
                        )
                    }
                    scheduleOfflineNotification()
                }
            )
        }
    }

    fun refreshAllData() {
        viewModelScope.launch {
            _uiState.update { it.copy(isRefreshing = true) }
            val agentsDef = async { repository.listAgents() }
            val convsDef = async { repository.listConversations() }
            val runsDef = async { repository.listRuns() }
            val approvalsDef = async { repository.listApprovals() }
            val goalsDef = async { repository.listGoals() }
            val roadmapsDef = async { repository.listRoadmaps() }
            val resourcesDef = async { repository.listResources() }
            val eventsDef = async { repository.listCalendarEvents() }
            val revisionsDef = async { repository.listCalendarRevisions() }
            val connectionsDef = async { repository.listCalendarConnections() }
            val notificationsDef = async { repository.listNotifications() }
            val unreadCountDef = async { repository.getUnreadNotificationCount() }
            val prefsDef = async { repository.getPreferences() }

            val agents = agentsDef.await().getOrNull()
            val convs = convsDef.await().getOrNull()
            val runs = runsDef.await().getOrNull()
            val approvals = approvalsDef.await().getOrNull()
            val goals = goalsDef.await().getOrNull()
            val roadmaps = roadmapsDef.await().getOrNull()
            val resources = resourcesDef.await().getOrNull()
            val events = eventsDef.await().getOrNull()
            val revisions = revisionsDef.await().getOrNull()
            val connections = connectionsDef.await().getOrNull()
            val notifications = notificationsDef.await().getOrNull()
            val unreadCount = unreadCountDef.await().getOrNull()
            val prefs = prefsDef.await().getOrNull()

            _uiState.update { state ->
                val resolvedThread = state.activeThreadId.ifEmpty {
                    convs?.firstOrNull()?.threadId.orEmpty()
                }
                val resolvedAgent = agentForThread(
                    resolvedThread,
                    convs ?: state.conversations,
                    runs ?: state.runs
                )
                state.copy(
                    isRefreshing = false,
                    agents = agents ?: state.agents,
                    selectedAgentName = resolvedAgent
                        ?: state.selectedAgentName
                        ?: agents?.firstOrNull()?.name,
                    conversations = convs ?: state.conversations,
                    activeThreadId = resolvedThread,
                    runs = runs?.let { mergeRuns(state.runs, it) } ?: state.runs,
                    activeRunDetail = state.activeRunDetail?.let { detail ->
                        runs?.firstOrNull { it.effectiveId == detail.effectiveId }?.let { mergeRun(detail, it) } ?: detail
                    },
                    approvals = approvals ?: state.approvals,
                    goals = goals ?: state.goals,
                    savedRoadmaps = roadmaps
                        ?.map { summary ->
                            state.savedRoadmaps.firstOrNull {
                                it.id == summary.id && it.modules.isNotEmpty()
                            } ?: summary
                        }
                        ?: state.savedRoadmaps,
                    resources = resources ?: state.resources,
                    calendarEvents = events ?: state.calendarEvents,
                    calendarRevisions = revisions ?: state.calendarRevisions,
                    calendarConnections = connections ?: state.calendarConnections,
                    notifications = notifications ?: state.notifications,
                    unreadNotificationCount = unreadCount?.unreadCount ?: state.unreadNotificationCount,
                    preferences = prefs ?: state.preferences
                )
            }
            val newestRoadmap = roadmaps?.firstOrNull()
            if (newestRoadmap != null && _uiState.value.activeRoadmap == null) {
                // Roadmaps can be created by conversational agents without the app
                // seeing the run event, so always surface the newest saved path.
                loadRoadmap(newestRoadmap.id)
            }
            val activeThread = _uiState.value.activeThreadId
            if (activeThread.isNotBlank()) {
                loadMessages(activeThread)
            }
            if (_uiState.value.activeRoadmap == null) {
                _uiState.value.runs.firstOrNull { it.status.equals("succeeded", ignoreCase = true) }
                    ?.let(::loadRoadmapCreatedBy)
            }
            resumeActiveRuns()
        }
    }

    // ==================== ASSISTANT & AGENTS ====================

    fun selectAgent(name: String) {
        _uiState.update { it.copy(selectedAgentName = name) }
    }

    fun selectConversation(threadId: String) {
        viewModelScope.launch {
            val current = _uiState.value
            val restoredAgent = agentForThread(
                threadId,
                current.conversations,
                current.runs
            )
            _uiState.update {
                it.copy(
                    activeThreadId = threadId,
                    selectedAgentName = restoredAgent ?: it.selectedAgentName,
                    activeRunDetail = null,
                    activeRunEvents = emptyList(),
                    activeRunError = null,
                    pendingChatAttachments = emptyList()
                )
            }
            prefsStore.saveActiveThreadId(threadId)
            loadMessages(threadId)
        }
    }

    private fun agentForThread(
        threadId: String,
        conversations: List<ConversationRead>,
        runs: List<RunRead>
    ): String? {
        val conversationId = conversations.firstOrNull { it.threadId == threadId }?.id
            ?: return null
        return runs.firstOrNull { it.conversationId == conversationId }
            ?.agentName
            ?.takeIf { it.isNotBlank() }
    }

    fun createConversation(title: String) {
        viewModelScope.launch {
            val threadId = UUID.randomUUID().toString()
            repository.createConversation(
                threadId = threadId,
                title = title.ifBlank { "Nouvelle session" }
            ).fold(
                onSuccess = { conv ->
                    _uiState.update {
                        it.copy(
                            conversations = listOf(conv) + it.conversations,
                            activeThreadId = conv.threadId,
                            activeRunDetail = null,
                            activeRunEvents = emptyList(),
                            activeRunError = null,
                            pendingChatAttachments = emptyList(),
                            messages = emptyList(),
                            snackbarMessage = "Conversation créée"
                        )
                    }
                    prefsStore.saveActiveThreadId(conv.threadId)
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de création de la conversation") }
            )
        }
    }

    fun loadMessages(threadId: String) {
        if (threadId.isBlank()) return
        viewModelScope.launch {
            repository.listMessages(threadId).fold(
                onSuccess = { msgs ->
                    _uiState.update { state ->
                        if (state.activeThreadId == threadId) state.copy(messages = msgs)
                        else state
                    }
                },
                onFailure = { error ->
                    showMessage(error.message ?: "Impossible d'actualiser les messages")
                }
            )
        }
    }

    fun sendChatPrompt(promptText: String, contextResourceIds: List<String> = emptyList()) {
        val trimmed = promptText.trim()
        if (trimmed.isEmpty()) return
        if (
            _uiState.value.isSendingChat ||
                _uiState.value.isStreamingRun ||
                streamJob?.isActive == true
        ) return

        val attachments = _uiState.value.pendingChatAttachments
            .filter { it.id in contextResourceIds }
        val optimisticId = "local-${UUID.randomUUID()}"
        val optimisticMessage = MessageRead(
            id = optimisticId,
            threadId = _uiState.value.activeThreadId.takeIf { it.isNotBlank() },
            role = "user",
            content = trimmed,
            createdAt = Instant.now().toString(),
            attachments = attachments.map { resource ->
                MessageAttachment(
                    resourceId = resource.id,
                    kind = resource.kind,
                    filename = resource.displayTitle
                )
            }
        )
        _uiState.update {
            it.copy(
                isSendingChat = true,
                chatDraftRecovery = null,
                messages = it.messages + optimisticMessage
            )
        }
        viewModelScope.launch {
            var threadId = _uiState.value.activeThreadId
            if (threadId.isBlank()) {
                threadId = UUID.randomUUID().toString()
                val conversation = repository.createConversation(
                    threadId = threadId,
                    title = conversationTitle(trimmed)
                ).getOrElse { error ->
                    removeOptimisticMessage(optimisticId)
                    _uiState.update {
                        it.copy(isSendingChat = false, chatDraftRecovery = trimmed)
                    }
                    showMessage(error.message ?: "Impossible de créer la conversation")
                    return@launch
                }
                _uiState.update { it.copy(conversations = listOf(conversation) + it.conversations) }
                prefsStore.saveActiveThreadId(threadId)
            }
            val selectedAgent = _uiState.value.selectedAgentName
            repository.chatWithAgent(
                ChatRequest(
                    message = trimmed,
                    threadId = threadId,
                    agentName = selectedAgent ?: "general",
                    contextResourceIds = contextResourceIds
                )
            ).fold(
                onSuccess = { outcome ->
                    val newThread = outcome.threadId
                    _uiState.update { state ->
                        state.copy(
                            isSendingChat = false,
                            activeThreadId = newThread,
                            pendingChatAttachments = state.pendingChatAttachments.filterNot {
                                it.id in contextResourceIds
                            }
                        )
                    }
                    if (newThread.isNotBlank()) {
                        prefsStore.saveActiveThreadId(newThread)
                        loadMessages(newThread)
                    }
                    if (outcome.runId.isNotBlank()) {
                        streamRunEvents(outcome.runId)
                        refreshRunDetail(outcome.runId)
                    }
                    refreshRunsAndApprovals()
                },
                onFailure = { e ->
                    removeOptimisticMessage(optimisticId)
                    _uiState.update {
                        it.copy(isSendingChat = false, chatDraftRecovery = trimmed)
                    }
                    showMessage(e.message ?: "Échec de l'envoi à l'assistant")
                }
            )
        }
    }

    private fun conversationTitle(prompt: String): String {
        val firstLine = prompt.lineSequence().firstOrNull().orEmpty().trim()
        val compact = firstLine.replace(Regex("\\s+"), " ")
        return when {
            compact.isEmpty() -> "Nouvelle session"
            compact.length <= 48 -> compact
            else -> compact.take(47).trimEnd() + "…"
        }
    }

    private fun removeOptimisticMessage(id: String) {
        _uiState.update { state ->
            state.copy(messages = state.messages.filterNot { it.id == id })
        }
    }

    fun streamRunEvents(runId: String) {
        if (streamJob?.isActive == true) return
        streamJob = viewModelScope.launch {
            val currentStreamJob = coroutineContext[Job]
            _uiState.update {
                val detail = it.activeRunDetail?.takeIf { run -> run.effectiveId == runId }
                it.copy(
                    isStreamingRun = true,
                    activeRunDetail = detail,
                    activeStreamRunId = runId,
                    activeStreamThreadId = detail?.threadId ?: it.activeThreadId,
                    activeRunEvents = emptyList(),
                    activeRunError = null
                )
            }
            val lastEventAt = java.util.concurrent.atomic.AtomicLong(System.currentTimeMillis())
            var eventStreamJob: Job? = null
            val statusPollingJob = launch {
                var consecutiveFailures = 0
                while (isActive) {
                    delay(RUN_STATUS_POLL_INTERVAL_MS)
                    if (System.currentTimeMillis() - lastEventAt.get() < RUN_STATUS_SSE_GRACE_MS) continue
                    val runResult = repository.getRun(runId)
                    if (runResult.isFailure) {
                        consecutiveFailures += 1
                        if (consecutiveFailures >= 5) {
                            showMessage(
                                runResult.exceptionOrNull()?.message
                                    ?: "Impossible d'actualiser le statut du run"
                            )
                            eventStreamJob?.cancel()
                            break
                        }
                        continue
                    }
                    consecutiveFailures = 0
                    val run = runResult.getOrNull()
                    if (run == null) {
                        eventStreamJob?.cancel()
                        break
                    }
                    val approvals = if (run.status.equals("interrupted", ignoreCase = true)) {
                        repository.listApprovals(runId).getOrNull() ?: run.approvals
                    } else {
                        run.approvals
                    }
                    saveRunDetail(run.copy(approvals = approvals))
                    if (!isRunStreaming(run.status)) {
                        eventStreamJob?.cancel()
                        break
                    }
                }
            }
            fun startEventStream(): Job = launch {
                repository.streamRunEvents(runId)
                    .catch { e ->
                        lastEventAt.set(0L)
                        _uiState.update {
                            it.copy(
                                activeRunError = e.message
                                    ?: "La connexion au flux d'exécution a été interrompue."
                            )
                        }
                    }
                    .collect { event ->
                        lastEventAt.set(System.currentTimeMillis())
                        handleRunEvent(runId, event)
                    }
            }
            eventStreamJob = startEventStream()
            try {
                var reconnects = 0
                var latestRun: RunRead? = null
                while (isActive) {
                    eventStreamJob?.join()
                    // The SSE stream can end before the run does (proxy/ngrok
                    // hiccup, stale END marker). Trust the persisted status:
                    // while the run is still active, reconnect instead of
                    // silently going stale until the app is restarted.
                    latestRun = repository.getRun(runId).getOrNull() ?: break
                    val approvals = repository.listApprovals(runId).getOrNull()
                        ?: latestRun.approvals
                    latestRun = latestRun.copy(approvals = approvals)
                    saveRunDetail(latestRun)
                    if (!isRunStreaming(latestRun.status)) break
                    if (reconnects >= MAX_STREAM_RECONNECTS) {
                        showMessage("Le suivi de l'exécution s'est interrompu. Rouvrez la session pour le reprendre.")
                        break
                    }
                    reconnects += 1
                    delay(STREAM_RECONNECT_DELAY_MS)
                    if (!isActive) break
                    eventStreamJob = startEventStream()
                }
                latestRun?.takeIf { !isRunStreaming(it.status) }?.let { completedRun ->
                    loadRoadmapCreatedBy(completedRun)
                    refreshCalendarCreatedBy(completedRun)
                }
                val threadId = _uiState.value.activeThreadId
                if (threadId.isNotBlank()) loadMessages(threadId)
            } finally {
                eventStreamJob?.cancel()
                statusPollingJob.cancel()
                if (streamJob == currentStreamJob) {
                    _uiState.update {
                        it.copy(
                            isStreamingRun = false,
                            activeStreamRunId = null,
                            activeStreamThreadId = null
                        )
                    }
                }
            }
        }
    }

    private fun handleRunEvent(runId: String, event: RunEvent) {
        when (event.type) {
            "interrupted" -> applyStreamedApprovals(runId, event.approvals)
            "succeeded" -> showStreamedAnswer(runId, event.answer)
            "failed" -> _uiState.update {
                it.copy(activeRunError = event.error ?: "L'exécution a échoué.")
            }
            "stream_error" -> _uiState.update {
                it.copy(
                    activeRunError = event.error
                        ?: "La connexion au flux d'exécution a été interrompue."
                )
            }
        }
        _uiState.update { state ->
            val events = state.activeRunEvents + event
            state.copy(
                activeRunEvents = if (events.size <= MAX_RUN_EVENTS) {
                    events
                } else {
                    events.takeLast(MAX_RUN_EVENTS)
                }
            )
        }
    }

    private fun applyStreamedApprovals(runId: String, approvals: List<ApprovalRead>) {
        if (approvals.isEmpty()) return
        _uiState.update { state ->
            val merged = approvals + state.approvals.filterNot { existing ->
                approvals.any { it.id == existing.id }
            }
            val detail = state.activeRunDetail?.takeIf { it.effectiveId == runId }
            state.copy(
                approvals = merged,
                activeRunDetail = detail?.copy(status = "interrupted", approvals = approvals),
                runs = state.runs.map { run ->
                    if (run.effectiveId == runId) {
                        run.copy(status = "interrupted", approvals = approvals)
                    } else {
                        run
                    }
                }
            )
        }
    }

    private fun showStreamedAnswer(runId: String, answer: String?) {
        val value = answer?.takeIf { it.isNotBlank() } ?: return
        _uiState.update { state ->
            val alreadyShown = state.messages.lastOrNull()?.let { message ->
                message.role.equals("assistant", ignoreCase = true) && message.content == value
            } == true
            if (alreadyShown) {
                state
            } else {
                state.copy(
                    messages = state.messages + MessageRead(
                        id = "stream-$runId",
                        threadId = state.activeThreadId.takeIf { it.isNotBlank() },
                        role = "assistant",
                        content = value,
                        createdAt = Instant.now().toString()
                    )
                )
            }
        }
    }

    fun refreshRunDetail(runId: String, streamIfRunning: Boolean = false) {
        if (runId.isBlank()) return
        viewModelScope.launch {
            repository.getRun(runId).fold(
                onSuccess = { run ->
                    val approvals = repository.listApprovals(runId).getOrNull() ?: run.approvals
                    val detailedRun = run.copy(approvals = approvals)
                    saveRunDetail(detailedRun)
                    if (streamIfRunning && isRunStreaming(detailedRun.status) && streamJob?.isActive != true) {
                        streamRunEvents(runId)
                    }
                },
                onFailure = { error ->
                    showMessage(error.message ?: "Impossible de reprendre cette exécution")
                }
            )
        }
    }

    private fun saveRunDetail(run: com.example.data.model.RunRead) {
        _uiState.update { state ->
            val existing = state.runs.firstOrNull { it.effectiveId == run.effectiveId }
                ?: state.activeRunDetail?.takeIf { it.effectiveId == run.effectiveId }
            val merged = existing?.let { mergeRun(it, run) } ?: run
            state.copy(
                activeRunDetail = merged,
                runs = mergeRuns(state.runs, listOf(merged)),
                approvals = merged.approvals + state.approvals.filterNot { existingApproval ->
                    existingApproval.runId == merged.effectiveId ||
                        merged.approvals.any { it.effectiveId == existingApproval.effectiveId }
                }
            )
        }
    }

    private fun mergeRuns(current: List<RunRead>, incoming: List<RunRead>): List<RunRead> {
        val byId = linkedMapOf<String, RunRead>()
        (incoming + current).forEach { candidate ->
            val previous = byId[candidate.effectiveId]
            byId[candidate.effectiveId] = previous?.let { mergeRun(it, candidate) } ?: candidate
        }
        return byId.values.sortedByDescending { run ->
            run.finishedAt?.let { runTimestamp(it) } ?: run.startedAt?.let { runTimestamp(it) } ?: 0L
        }
    }

    private fun mergeRun(current: RunRead, incoming: RunRead): RunRead {
        val currentTime = current.finishedAt?.let { runTimestamp(it) } ?: current.startedAt?.let { runTimestamp(it) } ?: 0L
        val incomingTime = incoming.finishedAt?.let { runTimestamp(it) } ?: incoming.startedAt?.let { runTimestamp(it) } ?: 0L
        val currentTerminal = isTerminalRunStatus(current.status)
        val incomingTerminal = isTerminalRunStatus(incoming.status)
        val preferIncoming = when {
            incomingTerminal && !currentTerminal -> true
            currentTerminal && !incomingTerminal -> false
            incomingTime != currentTime -> incomingTime > currentTime
            else -> true
        }
        val preferred = if (preferIncoming) incoming else current
        val fallback = if (preferIncoming) current else incoming
        return preferred.copy(
            approvals = preferred.approvals.ifEmpty { fallback.approvals },
            inputData = preferred.inputData.ifEmpty { fallback.inputData },
            outputData = preferred.outputData.ifEmpty { fallback.outputData },
            error = preferred.error ?: fallback.error
        )
    }

    private fun runTimestamp(value: String): Long = runCatching { Instant.parse(value).toEpochMilli() }.getOrDefault(0L)

    private fun isTerminalRunStatus(status: String): Boolean =
        status.lowercase() in setOf("succeeded", "failed", "cancelled", "canceled", "completed", "rejected")

    /** Refresh everything the server may have changed while the app was away. */
    fun onAppResumed() {
        refreshRunsAndApprovals()
        val detail = _uiState.value.activeRunDetail
        if (detail != null && isRunActive(detail.status)) {
            refreshRunDetail(detail.effectiveId, streamIfRunning = true)
        }
        resumeActiveRuns()
    }

    fun resumeActiveRuns() {
        if (resumeRunsJob?.isActive == true) return
        resumeRunsJob = viewModelScope.launch {
            if (streamJob?.isActive == true) return@launch
            repository.listRuns().onSuccess { runs ->
                _uiState.update { state -> state.copy(runs = mergeRuns(state.runs, runs)) }
                for (run in runs.asReversed().filter { isRunStreaming(it.status) }) {
                    if (streamJob?.isActive == true) break
                    repository.getRun(run.effectiveId).onSuccess { detail ->
                        val approvals = repository.listApprovals(run.effectiveId).getOrNull()
                            ?: detail.approvals
                        saveRunDetail(detail.copy(approvals = approvals))
                        streamRunEvents(run.effectiveId)
                        streamJob?.join()
                    }
                }
            }
            repository.listNotifications().onSuccess { notifications ->
                _uiState.update { it.copy(notifications = notifications) }
            }
            refreshNotificationCount()
        }
    }

    fun clearChatDraftRecovery() {
        _uiState.update { it.copy(chatDraftRecovery = null) }
    }

    private fun isRunActive(status: String): Boolean =
        status.lowercase() in setOf("pending", "running", "interrupted")

    private fun isRunStreaming(status: String): Boolean =
        status.lowercase() in setOf("pending", "running")

    fun cancelRun(runId: String) {
        viewModelScope.launch {
            repository.cancelRun(runId).fold(
                onSuccess = { run ->
                    saveRunDetail(run)
                    showMessage("Exécution annulée")
                    refreshRunsAndApprovals()
                },
                onFailure = { e -> showMessage(e.message ?: "Impossible d'annuler") }
            )
        }
    }

    /** Approvals with a decision request in flight, so retries cannot flood the API. */
    private val decidingApprovals = mutableSetOf<String>()

    fun decideApproval(approvalId: String, approved: Boolean, comment: String? = null) {
        if (!decidingApprovals.add(approvalId)) return
        viewModelScope.launch {
            try {
                repository.decideApproval(approvalId, approved, comment).fold(
                    onSuccess = { outcome ->
                        showMessage(
                            if (approved) "Décision envoyée : approbation en cours"
                            else "Décision envoyée : refus en cours"
                        )
                        // The server accepted the decision and the worker resumes
                        // the run; it must not stay pending in the UI.
                        dropApproval(approvalId)
                        refreshRunsAndApprovals()
                        val runId = outcome.runId.takeIf { id -> id.isNotBlank() }
                            ?: _uiState.value.activeRunDetail?.effectiveId
                        if (!runId.isNullOrBlank()) {
                            refreshRunDetail(runId)
                            // The worker resumes the run for both decisions.
                            streamRunEvents(runId)
                        }
                    },
                    onFailure = { error ->
                        if (error is ApiException && error.code in setOf(404, 409)) {
                            // Already decided elsewhere or the run is terminal:
                            // remove it instead of retrying the same request.
                            dropApproval(approvalId)
                            refreshRunsAndApprovals()
                            showMessage("Cette demande n'est plus en attente.")
                        } else {
                            showMessage(error.message ?: "Erreur decision")
                        }
                    }
                )
            } finally {
                decidingApprovals.remove(approvalId)
            }
        }
    }

    private fun dropApproval(approvalId: String) {
        _uiState.update { state ->
            state.copy(
                approvals = state.approvals.filterNot { it.effectiveId == approvalId },
                activeRunDetail = state.activeRunDetail?.let { detail ->
                    detail.copy(
                        approvals = detail.approvals.filterNot {
                            it.effectiveId == approvalId
                        }
                    )
                },
                runs = state.runs.map { run ->
                    if (run.approvals.none { it.effectiveId == approvalId }) run
                    else run.copy(
                        approvals = run.approvals.filterNot {
                            it.effectiveId == approvalId
                        }
                    )
                }
            )
        }
    }

    fun refreshRunsAndApprovals() {
        viewModelScope.launch {
            val runs = repository.listRuns().getOrNull()
            val approvals = repository.listApprovals().getOrNull()
            _uiState.update {
                it.copy(
                    runs = runs?.let { fetched -> mergeRuns(it.runs, fetched) } ?: it.runs,
                    activeRunDetail = it.activeRunDetail?.let { detail ->
                        runs?.firstOrNull { run -> run.effectiveId == detail.effectiveId }?.let { fetched -> mergeRun(detail, fetched) } ?: detail
                    },
                    approvals = approvals ?: it.approvals
                )
            }
        }
    }

    fun openNotification(notification: NotificationRead) {
        val payload = notification.payload.orEmpty()
        val threadId = payload["thread_id"] as? String
        val runId = payload["run_id"] as? String
        val resourceId = payload["resource_id"] as? String
        val kind = notification.kind.orEmpty().lowercase()
        when {
            !threadId.isNullOrBlank() -> selectConversation(threadId)
            !runId.isNullOrBlank() -> refreshRunDetail(runId, streamIfRunning = true)
            !resourceId.isNullOrBlank() -> openResourceFile(resourceId)
            kind.contains("run") || kind.contains("agent") -> resumeActiveRuns()
        }
    }

    // ==================== GOALS & ROADMAPS ====================

    fun createGoal(title: String, description: String, domain: String, targetDate: String?) {
        val selectedDomain = domain.ifBlank { "learning" }
        if (selectedDomain !in setOf("learning", "career", "project", "life", "habit")) {
            showMessage("Choisissez un domaine pris en charge : learning, career, project, life ou habit.")
            return
        }
        viewModelScope.launch {
            repository.createGoal(
                GoalCreate(
                    title = title,
                    description = description.ifBlank { null },
                    domain = selectedDomain,
                    targetDate = targetDate?.ifBlank { null }
                )
            ).fold(
                onSuccess = { goal ->
                    _uiState.update {
                        it.copy(goals = listOf(goal) + it.goals, snackbarMessage = "Objectif créé")
                    }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de création de l'objectif") }
            )
        }
    }

    fun loadGoalDetail(goalId: String) {
        viewModelScope.launch {
            repository.getGoal(goalId).fold(
                onSuccess = { goal -> _uiState.update { it.copy(selectedGoalDetail = goal) } },
                onFailure = { e -> showMessage(e.message ?: "Impossible de charger l'objectif") }
            )
        }
    }

    fun dismissGoalDetail() {
        _uiState.update { it.copy(selectedGoalDetail = null) }
    }

    fun updateGoal(
        goalId: String,
        title: String? = null,
        description: String? = null,
        domain: String? = null,
        status: String? = null,
        targetDate: String? = null
    ) {
        if (domain != null && domain !in setOf("learning", "career", "project", "life", "habit")) {
            showMessage("Choisissez un domaine pris en charge : learning, career, project, life ou habit.")
            return
        }
        if (status != null && status !in setOf("active", "paused", "completed", "archived")) {
            showMessage("Choisissez un statut pris en charge : active, paused, completed ou archived.")
            return
        }
        viewModelScope.launch {
            repository.updateGoal(
                goalId,
                GoalUpdate(
                    title = title,
                    description = description,
                    domain = domain,
                    status = status,
                    targetDate = targetDate
                )
            ).fold(
                onSuccess = { updated ->
                    _uiState.update { state ->
                        state.copy(
                            goals = state.goals.map { if (it.id == goalId) updated else it },
                            selectedGoalDetail = if (state.selectedGoalDetail?.id == goalId) updated else state.selectedGoalDetail,
                            snackbarMessage = "Objectif mis à jour"
                        )
                    }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de mise à jour de l'objectif") }
            )
        }
    }

    fun updateGoalStatus(goalId: String, newStatus: String) {
        updateGoal(goalId = goalId, status = newStatus)
    }

    fun generateRoadmap(goalId: String, resourceIds: List<String>, focusNotes: String, weeksCount: Int) {
        viewModelScope.launch {
            _uiState.update { it.copy(isRefreshing = true) }
            repository.generateRoadmap(
                RoadmapGenerateRequest(
                    goalId = goalId,
                    sourceResourceId = resourceIds.firstOrNull(),
                    extraContext = buildList {
                        focusNotes.trim().takeIf { it.isNotEmpty() }?.let { add(it) }
                        add("Target duration: $weeksCount weeks")
                    }
                )
            ).fold(
                onSuccess = { roadmap ->
                    _uiState.update { state ->
                        state.copy(
                            isRefreshing = false,
                            activeRoadmap = roadmap,
                            savedRoadmaps = listOf(roadmap) + state.savedRoadmaps.filterNot { it.id == roadmap.id },
                            snackbarMessage = "Parcours généré !"
                        )
                    }
                },
                onFailure = { e ->
                    _uiState.update { it.copy(isRefreshing = false) }
                    showMessage(e.message ?: "Erreur generation roadmap")
                }
            )
        }
    }

    fun loadRoadmap(roadmapId: String) {
        viewModelScope.launch {
            repository.getRoadmap(roadmapId).fold(
                onSuccess = { roadmap ->
                    _uiState.update { state ->
                        state.copy(
                            activeRoadmap = roadmap,
                            savedRoadmaps = listOf(roadmap) + state.savedRoadmaps.filterNot { it.id == roadmap.id }
                        )
                    }
                },
                onFailure = { e -> showMessage(e.message ?: "Roadmap introuvable") }
            )
        }
    }

    private fun loadRoadmapCreatedBy(run: RunRead) {
        if (!run.status.equals("succeeded", ignoreCase = true)) return
        val mutations = run.outputData["mutations"] as? List<*> ?: return
        val roadmapId = mutations.asSequence()
            .mapNotNull { it as? Map<*, *> }
            .firstOrNull { mutation ->
                mutation["resource_type"] == "roadmap" &&
                    mutation["tool_name"] == "generate_roadmap"
            }
            ?.get("resource_id")
            ?.toString()
            ?.takeIf { it.isNotBlank() }
            ?: return
        if (_uiState.value.activeRoadmap?.id != roadmapId) loadRoadmap(roadmapId)
    }

    private suspend fun refreshCalendarCreatedBy(run: RunRead) {
        if (!run.status.equals("succeeded", ignoreCase = true)) return
        val mutations = run.outputData["mutations"] as? List<*> ?: return
        val calendarWasChanged = mutations.asSequence()
            .mapNotNull { it as? Map<*, *> }
            .any { mutation ->
                mutation["resource_type"] == "schedule_revision" &&
                    mutation["tool_name"] == "schedule_roadmap"
            }
        if (!calendarWasChanged) return

        val events = repository.listCalendarEvents().getOrNull()
        val revisions = repository.listCalendarRevisions().getOrNull()
        _uiState.update { state ->
            state.copy(
                calendarEvents = events ?: state.calendarEvents,
                calendarRevisions = revisions ?: state.calendarRevisions
            )
        }
    }

    fun scheduleRoadmap(roadmapId: String) {
        viewModelScope.launch {
            repository.scheduleRoadmap(
                roadmapId,
                ScheduleBody(startDate = Instant.now().toString(), days = 7, preserveFixed = true)
            ).fold(
                onSuccess = { res ->
                    val omitted = res.omittedActivities.size
                    showMessage(
                        "Séances planifiées : ${res.scheduledCount} créées ou déplacées" +
                            if (omitted > 0) " ; $omitted activité(s) non planifiée(s)." else "."
                    )
                    repository.listCalendarEvents().onSuccess { events ->
                        _uiState.update { it.copy(calendarEvents = events) }
                    }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur planification roadmap") }
            )
        }
    }

    fun completeActivity(activityId: String, note: String?) {
        viewModelScope.launch {
            repository.completeActivity(
                activityId,
                ActivityCompletion(note = note)
            ).fold(
                onSuccess = {
                    showMessage("Activité terminée !")
                    _uiState.value.activeRoadmap?.id?.let { loadRoadmap(it) }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de finalisation de l'activité") }
            )
        }
    }

    // ==================== DELETIONS ====================

    fun deleteConversation(threadId: String) {
        viewModelScope.launch {
            repository.deleteConversation(threadId).fold(
                onSuccess = {
                    _uiState.update { state ->
                        val wasActive = state.activeThreadId == threadId
                        state.copy(
                            conversations = state.conversations.filterNot { it.threadId == threadId },
                            activeThreadId = if (wasActive) "" else state.activeThreadId,
                            messages = if (wasActive) emptyList() else state.messages,
                            activeRunDetail = if (wasActive) null else state.activeRunDetail
                        )
                    }
                    showMessage("Conversation supprimée")
                },
                onFailure = { e -> showMessage(e.message ?: "Suppression impossible") }
            )
        }
    }

    fun deleteGoal(goalId: String) {
        viewModelScope.launch {
            repository.deleteGoal(goalId).fold(
                onSuccess = {
                    _uiState.update { state ->
                        state.copy(
                            goals = state.goals.filterNot { it.id == goalId },
                            selectedGoalDetail = state.selectedGoalDetail?.takeIf { it.id != goalId },
                            savedRoadmaps = state.savedRoadmaps.filterNot { it.goalId == goalId },
                            activeRoadmap = state.activeRoadmap?.takeIf { it.goalId != goalId }
                        )
                    }
                    repository.listCalendarEvents().onSuccess { events ->
                        _uiState.update { it.copy(calendarEvents = events) }
                    }
                    showMessage("Objectif supprimé")
                },
                onFailure = { e -> showMessage(e.message ?: "Suppression impossible") }
            )
        }
    }

    fun deleteRoadmap(roadmapId: String) {
        viewModelScope.launch {
            repository.deleteRoadmap(roadmapId).fold(
                onSuccess = {
                    _uiState.update { state ->
                        state.copy(
                            savedRoadmaps = state.savedRoadmaps.filterNot { it.id == roadmapId },
                            activeRoadmap = state.activeRoadmap?.takeIf { it.id != roadmapId }
                        )
                    }
                    repository.listCalendarEvents().onSuccess { events ->
                        _uiState.update { it.copy(calendarEvents = events) }
                    }
                    showMessage("Parcours supprimé")
                },
                onFailure = { e -> showMessage(e.message ?: "Suppression impossible") }
            )
        }
    }

    // ==================== FILES, DOCUMENTS, NOTES ====================

    fun uploadFileFromUri(uri: Uri) {
        viewModelScope.launch {
            _uiState.update { it.copy(isRefreshing = true) }
            val resource = uploadAndWaitForAnalysis(uri)
            if (resource != null) {
                upsertResource(resource)
                val statusMessage = if (resource.analysisStatus.equals("pending", ignoreCase = true)) {
                    "Fichier importé ; analyse toujours en cours."
                } else {
                    "Fichier importé : ${resource.displayTitle}"
                }
                showMessage(statusMessage)
            }
            _uiState.update { it.copy(isRefreshing = false) }
        }
    }

    fun uploadChatAttachment(uri: Uri) {
        viewModelScope.launch {
            _uiState.update { it.copy(isUploadingChatAttachment = true) }
            val resource = uploadAndWaitForAnalysis(uri)
            if (resource != null) {
                upsertResource(resource)
                _uiState.update { state ->
                    state.copy(
                        pendingChatAttachments = state.pendingChatAttachments
                            .filterNot { it.id == resource.id } + resource
                    )
                }
                showMessage(
                    if (resource.analysisStatus.equals("pending", ignoreCase = true)) {
                        "${resource.displayTitle} joint ; analyse en cours."
                    } else {
                        "${resource.displayTitle} joint au message."
                    }
                )
            }
            _uiState.update { it.copy(isUploadingChatAttachment = false) }
        }
    }

    fun removeChatAttachment(resourceId: String) {
        _uiState.update {
            it.copy(pendingChatAttachments = it.pendingChatAttachments.filterNot { resource -> resource.id == resourceId })
        }
    }

    private suspend fun uploadAndWaitForAnalysis(uri: Uri): com.example.data.model.ResourceRead? {
        val resolver = getApplication<Application>().contentResolver
        val fileDetails = withContext(Dispatchers.IO) {
            val mimeType = resolver.getType(uri) ?: "application/octet-stream"
            var fileName = "document_${System.currentTimeMillis()}"
            resolver.query(uri, null, null, null, null)?.use { cursor ->
                val nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (cursor.moveToFirst() && nameIdx >= 0) {
                    fileName = cursor.getString(nameIdx) ?: fileName
                }
            }
            Triple(fileName, mimeType, resolver.openInputStream(uri)?.use { it.readBytes() })
        }
        val (fileName, mimeType, bytes) = fileDetails
        if (bytes == null) {
            showMessage("Impossible de lire le fichier")
            return null
        }
        val upload = repository.uploadFile(fileName, mimeType, bytes).getOrElse { error ->
            showMessage(error.message ?: "Échec de l'import du fichier")
            return null
        }
        val resourceId = upload.effectiveResourceId
        if (resourceId.isNullOrBlank()) {
            showMessage("Le serveur a importé le fichier sans retourner son identifiant.")
            return null
        }
        var latestResource: com.example.data.model.ResourceRead =
            repository.getResource(resourceId).getOrElse { error ->
                showMessage(error.message ?: "Impossible de charger le statut du fichier")
                return null
            }
        repeat(15) {
            if (!latestResource.analysisStatus.equals("pending", ignoreCase = true)) return latestResource
            delay(2_000)
            latestResource = repository.getResource(resourceId).getOrElse { error ->
                showMessage(error.message ?: "Impossible d'actualiser le statut du fichier")
                return latestResource
            }
        }
        return latestResource
    }

    private fun upsertResource(resource: com.example.data.model.ResourceRead) {
        _uiState.update { state ->
            state.copy(resources = listOf(resource) + state.resources.filterNot { it.id == resource.id })
        }
    }

    fun loadResourcePreview(resourceId: String) {
        val currentState = _uiState.value
        if (resourceId in currentState.resourceImagePreviews ||
            resourceId in currentState.loadingResourcePreviewIds
        ) return

        _uiState.update {
            it.copy(loadingResourcePreviewIds = it.loadingResourcePreviewIds + resourceId)
        }
        viewModelScope.launch {
            try {
                val resource = _uiState.value.resources.firstOrNull { it.id == resourceId }
                    ?: repository.getResource(resourceId).getOrElse { error ->
                        showMessage(error.message ?: "Impossible de trouver l’image.")
                        return@launch
                    }
                if (!resource.mimeType.startsWith("image/", ignoreCase = true)) {
                    showMessage("L’aperçu est disponible uniquement pour les images.")
                    return@launch
                }

                val extension = resource.filename.substringAfterLast('.', "")
                    .lowercase()
                    .takeIf { it.matches(Regex("[a-z0-9]{1,10}")) }
                    ?: MimeTypeMap.getSingleton().getExtensionFromMimeType(resource.mimeType)
                    ?: "img"
                val safeId = resourceId.filter(Char::isLetterOrDigit).ifBlank {
                    UUID.randomUUID().toString().replace("-", "")
                }
                val file = File(getApplication<Application>().cacheDir, "resource-previews/$safeId.$extension")
                if (!file.exists()) {
                    val (bytes, responseMimeType) = repository.downloadResource(resourceId).getOrElse { error ->
                        showMessage(error.message ?: "Impossible de charger l’aperçu de l’image.")
                        return@launch
                    }
                    val mimeType = responseMimeType?.takeIf { it.startsWith("image/", ignoreCase = true) }
                        ?: resource.mimeType
                    if (!mimeType.startsWith("image/", ignoreCase = true)) {
                        showMessage("Le fichier reçu n’est pas une image.")
                        return@launch
                    }
                    withContext(Dispatchers.IO) {
                        file.parentFile?.mkdirs()
                        file.writeBytes(bytes)
                    }
                }
                _uiState.update {
                    it.copy(resourceImagePreviews = it.resourceImagePreviews + (resourceId to Uri.fromFile(file).toString()))
                }
            } catch (error: IOException) {
                showMessage(error.message ?: "Impossible d’enregistrer l’aperçu de l’image.")
            } finally {
                _uiState.update {
                    it.copy(loadingResourcePreviewIds = it.loadingResourcePreviewIds - resourceId)
                }
            }
        }
    }

    fun openResourceFile(resourceId: String) {
        viewModelScope.launch {
            val resource = repository.getResource(resourceId).getOrElse { error ->
                showMessage(error.message ?: "Impossible de trouver le fichier associé")
                return@launch
            }
            val (bytes, responseMimeType) = repository.downloadResource(resourceId).getOrElse { error ->
                showMessage(error.message ?: "Impossible de télécharger le fichier associé")
                return@launch
            }
            val mimeType = resource.mimeType
                .takeIf { it.isNotBlank() }
                ?: responseMimeType
                ?: "application/octet-stream"
            val extension = resource.filename.substringAfterLast('.', "")
                .lowercase()
                .takeIf { it.matches(Regex("[a-z0-9]{1,10}")) }
                ?: MimeTypeMap.getSingleton().getExtensionFromMimeType(mimeType)
                ?: "bin"
            val safeId = resourceId.filter(Char::isLetterOrDigit).ifBlank {
                UUID.randomUUID().toString().replace("-", "")
            }
            val file = File(getApplication<Application>().cacheDir, "shared-resources/$safeId.$extension")
            withContext(Dispatchers.IO) {
                file.parentFile?.mkdirs()
                file.writeBytes(bytes)
            }
            val uri = FileProvider.getUriForFile(
                getApplication(),
                "${getApplication<Application>().packageName}.fileprovider",
                file
            )
            val viewIntent = Intent(Intent.ACTION_VIEW)
                .setDataAndType(uri, mimeType)
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            try {
                getApplication<Application>().startActivity(
                    Intent.createChooser(viewIntent, "Ouvrir ${resource.displayTitle}")
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                )
            } catch (_: ActivityNotFoundException) {
                showMessage("Aucune application ne peut ouvrir ce fichier.")
            }
        }
    }

    fun openExternalUrl(url: String) {
        val uri = Uri.parse(url)
        if (uri.scheme !in setOf("https", "http") || uri.host.isNullOrBlank()) {
            showMessage("Ce lien Web n’est pas valide.")
            return
        }
        try {
            getApplication<Application>().startActivity(
                Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
        } catch (_: ActivityNotFoundException) {
            showMessage("Aucun navigateur ne peut ouvrir ce lien.")
        }
    }

    fun analyzeDocument(resourceId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isRefreshing = true) }
            repository.analyzeDocument(resourceId).fold(
                onSuccess = { analysis ->
                    _uiState.update { it.copy(isRefreshing = false, activeDocumentAnalysis = analysis) }
                },
                onFailure = { e ->
                    _uiState.update { it.copy(isRefreshing = false) }
                    showMessage(e.message ?: "Échec de l'analyse du document")
                }
            )
        }
    }

    fun dismissDocumentDialogs() {
        _uiState.update { it.copy(activeDocumentAnalysis = null) }
    }

    fun loadActivityNotes(activityId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(activeNotesActivityId = activityId) }
            repository.listActivityNotes(activityId).fold(
                onSuccess = { notes -> _uiState.update { it.copy(activeActivityNotes = notes) } },
                onFailure = { e -> showMessage(e.message ?: "Erreur lecture notes") }
            )
        }
    }

    fun addActivityNote(activityId: String, title: String, content: String) {
        viewModelScope.launch {
            repository.addActivityNote(activityId, ActivityNoteCreate(content = content, title = title.ifBlank { null })).fold(
                onSuccess = { note ->
                    _uiState.update { it.copy(activeActivityNotes = listOf(note) + it.activeActivityNotes) }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur ajout note") }
            )
        }
    }

    fun closeActivityNotes() {
        _uiState.update { it.copy(activeNotesActivityId = null, activeActivityNotes = emptyList()) }
    }

    // ==================== CALENDAR ====================

    fun createCalendarEvent(title: String, startAt: String, endAt: String, kind: String, timezone: String) {
        viewModelScope.launch {
            repository.createCalendarEvent(
                CalendarEventCreate(
                    title = title,
                    startAt = startAt,
                    endAt = endAt,
                    kind = kind,
                    timezone = timezone
                )
            ).fold(
                onSuccess = { ev ->
                    _uiState.update {
                        it.copy(calendarEvents = listOf(ev) + it.calendarEvents, snackbarMessage = "Événement ajouté")
                    }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de création de l'événement") }
            )
        }
    }

    fun exportCalendarIcs() {
        viewModelScope.launch {
            repository.exportCalendarIcs().fold(
                onSuccess = { ics -> _uiState.update { it.copy(exportedIcsPreview = ics) } },
                onFailure = { e -> showMessage(e.message ?: "Échec de l'export ICS") }
            )
        }
    }

    fun dismissIcsPreview() {
        _uiState.update { it.copy(exportedIcsPreview = null) }
    }

    fun importCalendarIcsFromUri(uri: Uri) {
        viewModelScope.launch {
            val resolver = getApplication<Application>().contentResolver
            val bytes = resolver.openInputStream(uri)?.use { it.readBytes() } ?: return@launch
            repository.importCalendarIcs("calendar.ics", bytes).fold(
                onSuccess = {
                    showMessage("Calendrier ICS importé")
                    repository.listCalendarEvents().onSuccess { ev -> _uiState.update { it.copy(calendarEvents = ev) } }
                },
                onFailure = { e -> showMessage(e.message ?: "Échec de l'import ICS") }
            )
        }
    }

    fun upsertCalendarCredentials(provider: String, clientId: String, clientSecret: String, redirectUri: String) {
        viewModelScope.launch {
            repository.upsertCalendarCredentials(
                CalendarCredentialsUpsert(provider, clientId, clientSecret, redirectUri.ifBlank { null })
            ).fold(
                onSuccess = {
                    showMessage("Identifiants $provider enregistrés")
                    refreshCalendarConnections()
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur identifiants calendrier") }
            )
        }
    }

    fun connectCalendar(provider: String, redirectUri: String?) {
        viewModelScope.launch {
            repository.connectCalendar(CalendarConnectRequest(provider, redirectUri?.ifBlank { null })).fold(
                onSuccess = { res ->
                    _uiState.update { it.copy(pendingCalendarAuth = res) }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur connexion $provider") }
            )
        }
    }

    fun submitCalendarCallback(provider: String, code: String, state: String) {
        viewModelScope.launch {
            repository.calendarOAuthCallback(CalendarOAuthCallback(code, state)).fold(
                onSuccess = {
                    _uiState.update { it.copy(pendingCalendarAuth = null, snackbarMessage = "Calendrier $provider connecté") }
                    refreshCalendarConnections()
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur callback OAuth") }
            )
        }
    }

    fun dismissPendingCalendarAuth() {
        _uiState.update { it.copy(pendingCalendarAuth = null) }
    }

    fun syncCalendar(provider: String) {
        viewModelScope.launch {
            repository.syncCalendar(provider).fold(
                onSuccess = { res ->
                    val imported = res.importedCreated + res.importedUpdated
                    val exported = res.exportedCreated + res.exportedUpdated
                    showMessage("Sync $provider : $imported importés / $exported exportés")
                    repository.listCalendarEvents().onSuccess { ev -> _uiState.update { it.copy(calendarEvents = ev) } }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur sync $provider") }
            )
        }
    }

    fun disconnectCalendar(provider: String) {
        viewModelScope.launch {
            repository.disconnectCalendar(provider).fold(
                onSuccess = {
                    showMessage("$provider déconnecté")
                    refreshCalendarConnections()
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur deconnexion") }
            )
        }
    }

    private fun refreshCalendarConnections() {
        viewModelScope.launch {
            repository.listCalendarConnections().onSuccess { conns ->
                _uiState.update { it.copy(calendarConnections = conns) }
            }
        }
    }

    // ==================== USER, PREFERENCES, MEMORY, NOTIFICATIONS, OBSERVABILITY ====================

    fun registerUser(request: UserRegister) {
        viewModelScope.launch {
            repository.registerUser(request).fold(
                onSuccess = { user ->
                    prefsStore.saveUser(user.id, user.email, user.fullName)
                    showMessage("Profil enregistré : ${user.fullName}")
                    repository.getPreferences().onSuccess { p -> _uiState.update { it.copy(preferences = p) } }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur inscription utilisateur") }
            )
        }
    }

    fun updatePreferences(update: PreferenceUpdate) {
        viewModelScope.launch {
            repository.updatePreferences(update).fold(
                onSuccess = { updated ->
                    _uiState.update { it.copy(preferences = updated, snackbarMessage = "Préférences enregistrées") }
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur de mise à jour des préférences") }
            )
        }
    }

    fun markNotificationRead(id: String) {
        viewModelScope.launch {
            repository.markNotificationRead(id).fold(
                onSuccess = { updated ->
                    _uiState.update { state ->
                        state.copy(
                            notifications = state.notifications.map { if (it.id == id) updated else it },
                            unreadNotificationCount = (state.unreadNotificationCount - 1).coerceAtLeast(0)
                        )
                    }
                    refreshNotificationCount()
                },
                onFailure = { e -> showMessage(e.message ?: "Erreur notification") }
            )
        }
    }

    private fun refreshNotificationCount() {
        viewModelScope.launch {
            repository.getUnreadNotificationCount().onSuccess { count ->
                _uiState.update { it.copy(unreadNotificationCount = count.unreadCount) }
            }
        }
    }

    companion object {
        private const val RUN_STATUS_POLL_INTERVAL_MS = 12_000L
        private const val RUN_STATUS_SSE_GRACE_MS = 20_000L
        private const val MAX_RUN_EVENTS = 12
        private const val MAX_STREAM_RECONNECTS = 3
        private const val STREAM_RECONNECT_DELAY_MS = 3_000L
    }

}
