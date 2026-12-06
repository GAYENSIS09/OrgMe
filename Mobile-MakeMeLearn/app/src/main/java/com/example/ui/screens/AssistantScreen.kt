package com.example.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.outlined.AddComment
import androidx.compose.material.icons.outlined.AttachFile
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.Cancel
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Close
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material.icons.outlined.Forum
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.SmartToy
import androidx.compose.material.icons.outlined.StopCircle
import androidx.compose.material.icons.outlined.Terminal
import androidx.compose.material.icons.outlined.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SecondaryTabRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.R
import com.example.data.model.MessageAttachment
import com.example.data.model.MessageRead
import com.example.data.model.RunEvent
import com.example.ui.components.ApprovalBannerCard
import com.example.ui.components.AtelierAgentCrest
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import com.example.ui.components.EditorialKicker
import com.example.ui.components.EditorialPill
import com.example.ui.components.EditorialPillTone
import com.example.ui.components.conversationStatusLabel
import com.example.ui.components.EmptyStudioState
import com.example.ui.components.MarkdownMessageContent
import com.example.ui.components.runStatusLabel
import com.example.ui.components.StudioCard
import com.example.ui.components.WindowWidthTier
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Accent
import com.example.ui.theme.Danger
import com.example.ui.theme.FrauncesFontFamily
import com.example.ui.theme.JetBrainsMonoFontFamily
import com.example.ui.theme.Line
import com.example.ui.theme.Muted
import com.example.ui.theme.Sage
import com.example.ui.theme.Warn

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AssistantScreen(
    state: MakeMeLearnUiState,
    widthTier: WindowWidthTier,
    onSelectAgent: (String) -> Unit,
    onSelectConversation: (String) -> Unit,
    onCreateConversation: (String) -> Unit,
    onSendPrompt: (String, List<String>) -> Unit,
    onConsumeChatDraftRecovery: () -> Unit,
    onUploadChatAttachment: (Uri) -> Unit,
    onRemoveChatAttachment: (String) -> Unit,
    onStreamRun: (String) -> Unit,
    onCancelRun: (String) -> Unit,
    onDecideApproval: (String, Boolean) -> Unit,
    onDeleteConversation: (String) -> Unit,
    onRefreshRuns: () -> Unit,
    modifier: Modifier = Modifier
) {
    var showNewConvDialog by remember { mutableStateOf(false) }
    var compactSubTab by remember { mutableIntStateOf(0) }
    val attachmentPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        uri?.let(onUploadChatAttachment)
    }

    if (widthTier == WindowWidthTier.Expanded) {
        Row(modifier = modifier.fillMaxSize()) {
            Column(
                modifier = Modifier
                    .width(340.dp)
                    .fillMaxHeight()
                    .background(MaterialTheme.colorScheme.surfaceContainer)
                    .padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "DeepAgents & Fils",
                        style = MaterialTheme.typography.headlineSmall
                    )
                    Row {
                        IconButton(
                            onClick = { showNewConvDialog = true },
                            modifier = Modifier.testTag("new_conversation_button")
                        ) {
                            Icon(Icons.Outlined.AddComment, contentDescription = "Nouvelle conversation")
                        }
                    }
                }
                ThreadsAndRunsPane(
                    state = state,
                    onSelectAgent = onSelectAgent,
                    onSelectConversation = onSelectConversation,
                    onStreamRun = onStreamRun,
                    onCancelRun = onCancelRun,
                    onDecideApproval = onDecideApproval,
                    onDeleteConversation = onDeleteConversation,
                    modifier = Modifier.weight(1f)
                )
            }
            HorizontalDivider(
                color = Line,
                modifier = Modifier
                    .width(1.dp)
                    .fillMaxHeight()
            )
            ChatDetailPane(
                state = state,
                onSelectAgent = onSelectAgent,
                onSendPrompt = onSendPrompt,
                onConsumeChatDraftRecovery = onConsumeChatDraftRecovery,
                onPickAttachment = { attachmentPicker.launch(arrayOf("*/*")) },
                onRemoveChatAttachment = onRemoveChatAttachment,
                onCancelRun = onCancelRun,
                onDecideApproval = onDecideApproval,
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
            )
        }
    } else {
        Column(modifier = modifier.fillMaxSize()) {
            SecondaryTabRow(
                selectedTabIndex = compactSubTab,
                containerColor = MaterialTheme.colorScheme.background
            ) {
                Tab(selected = compactSubTab == 0, onClick = { compactSubTab = 0 }, text = { Text("Assistant") })
                Tab(selected = compactSubTab == 1, onClick = { compactSubTab = 1 }, text = { Text("Fils (${state.conversations.size})") })
                Tab(
                    selected = compactSubTab == 2,
                    onClick = { compactSubTab = 2; onRefreshRuns() },
                    text = {
                        val pending = state.approvals.count { it.status.equals("pending", ignoreCase = true) }
                        Text(if (pending > 0) "Runs ($pending!)" else "Runs")
                    }
                )
            }
            when (compactSubTab) {
                0 -> ChatDetailPane(
                    state = state,
                    onSelectAgent = onSelectAgent,
                    onSendPrompt = onSendPrompt,
                    onConsumeChatDraftRecovery = onConsumeChatDraftRecovery,
                    onPickAttachment = { attachmentPicker.launch(arrayOf("*/*")) },
                    onRemoveChatAttachment = onRemoveChatAttachment,
                    onCancelRun = onCancelRun,
                    onDecideApproval = onDecideApproval,
                    onNewConversation = { showNewConvDialog = true },
                    modifier = Modifier.weight(1f)
                )
                1 -> ThreadsListPane(
                    state = state,
                    onSelectConversation = {
                        onSelectConversation(it)
                        compactSubTab = 0
                    },
                    onNewConversation = { showNewConvDialog = true },
                    onSelectAgent = onSelectAgent,
                    onDeleteConversation = onDeleteConversation,
                    modifier = Modifier
                        .weight(1f)
                        .padding(horizontal = 24.dp, vertical = 16.dp)
                )
                else -> RunsAndApprovalsPane(
                    state = state,
                    onStreamRun = onStreamRun,
                    onCancelRun = onCancelRun,
                    onDecideApproval = onDecideApproval,
                    modifier = Modifier
                        .weight(1f)
                        .padding(horizontal = 24.dp, vertical = 16.dp)
                )
            }
        }
    }

    if (showNewConvDialog) {
        var title by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { showNewConvDialog = false },
            title = { Text("Nouvelle conversation", style = MaterialTheme.typography.headlineSmall) },
            text = {
                OutlinedTextField(
                    value = title,
                    onValueChange = { title = it },
                    label = { Text("Titre de la session") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
            },
            confirmButton = {
                Button(onClick = {
                    onCreateConversation(title)
                    showNewConvDialog = false
                }, shape = CircleShape) {
                    Text("Créer")
                }
            },
            dismissButton = {
                TextButton(onClick = { showNewConvDialog = false }) {
                    Text("Annuler")
                }
            }
        )
    }
}

@Composable
private fun ChatDetailPane(
    state: MakeMeLearnUiState,
    onSelectAgent: (String) -> Unit,
    onSendPrompt: (String, List<String>) -> Unit,
    onConsumeChatDraftRecovery: () -> Unit,
    onPickAttachment: () -> Unit,
    onRemoveChatAttachment: (String) -> Unit,
    onCancelRun: (String) -> Unit,
    onDecideApproval: (String, Boolean) -> Unit,
    onNewConversation: (() -> Unit)? = null,
    modifier: Modifier = Modifier
) {
    var inputText by remember { mutableStateOf("") }
    val listState = rememberLazyListState()

    LaunchedEffect(state.chatDraftRecovery) {
        state.chatDraftRecovery?.let { failedPrompt ->
            if (inputText.isBlank()) inputText = failedPrompt else inputText = "$failedPrompt\n$inputText"
            onConsumeChatDraftRecovery()
        }
    }

    val nearBottom by remember {
        derivedStateOf {
            val info = listState.layoutInfo
            val lastVisible = info.visibleItemsInfo.lastOrNull()?.index ?: -1
            lastVisible >= info.totalItemsCount - 2
        }
    }

    LaunchedEffect(state.messages.size, state.activeRunEvents.size, state.isStreamingRun) {
        if (nearBottom && listState.layoutInfo.totalItemsCount > 0) {
            listState.animateScrollToItem(listState.layoutInfo.totalItemsCount - 1)
        }
    }

    Column(modifier = modifier.fillMaxSize()) {
        // Editorial Atelier Header with agent vignette
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 24.dp, vertical = 14.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                AtelierAgentCrest(size = 46.dp)
                Column(modifier = Modifier.weight(1f)) {
                    EditorialKicker("ATELIER DEEPAGENTS")
                    Text(
                        text = state.selectedAgentName ?: "Mentor d'apprentissage",
                        style = MaterialTheme.typography.headlineSmall,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    val activeTitle = state.conversations
                        .firstOrNull { it.threadId == state.activeThreadId }
                        ?.title
                        ?.takeIf { it.isNotBlank() }
                    if (activeTitle != null) {
                        Text(
                            text = activeTitle,
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
                if (onNewConversation != null) {
                    IconButton(onClick = onNewConversation) {
                        Icon(Icons.Outlined.AddComment, contentDescription = "Nouveau fil", tint = Accent)
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            HorizontalDivider(color = Line)
        }

        if (state.agents.isNotEmpty()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 24.dp, vertical = 4.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                state.agents.forEach { agent ->
                    val selected = agent.name == state.selectedAgentName
                    FilterChip(
                        selected = selected,
                        onClick = { onSelectAgent(agent.name) },
                        label = { Text(agent.name) },
                        leadingIcon = {
                            Icon(Icons.Outlined.SmartToy, contentDescription = null, modifier = Modifier.size(16.dp))
                        }
                    )
                }
            }
        }

        LazyColumn(
            state = listState,
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth(),
            contentPadding = PaddingValues(horizontal = 24.dp, vertical = 12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            if (state.messages.isEmpty()) {
                item {
                    EmptyStudioState(
                        icon = Icons.Outlined.AutoAwesome,
                        title = "Atelier conversationnel",
                        description = stringResource(R.string.empty_chat_hint)
                    )
                }
            } else {
                itemsIndexed(
                    state.messages,
                    key = { index, msg -> msg.id.ifBlank { "local_$index" } }
                ) { _, msg ->
                    MessageBubble(message = msg)
                }
            }

            state.activeRunDetail?.takeIf { run ->
                run.threadId == state.activeThreadId ||
                    state.conversations.firstOrNull { it.threadId == state.activeThreadId }?.id == run.conversationId
            }?.let { run ->
                item(key = "active_run_${run.effectiveId}") {
                    StudioCard(accentBorder = true) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text("Exécution ${run.effectiveId.take(10)}", style = MaterialTheme.typography.titleSmall)
                            EditorialPill(runStatusLabel(run.status), tone = runStatusTone(run.status))
                        }
                        run.error?.takeIf { it.isNotBlank() }?.let {
                            Spacer(Modifier.height(6.dp))
                            Text(it, color = Danger, style = MaterialTheme.typography.bodySmall)
                        }
                        run.approvals.filter { it.status.equals("pending", ignoreCase = true) }.forEach { approval ->
                            ApprovalBannerCard(
                                approval = approval,
                                onApprove = { onDecideApproval(approval.effectiveId, true) },
                                onReject = { onDecideApproval(approval.effectiveId, false) }
                            )
                        }
                    }
                }
            }

            val streamBelongsToThread =
                state.isStreamingRun && state.activeStreamThreadId == state.activeThreadId
            if (streamBelongsToThread) {
                item {
                    RunEventTimeline(
                        events = state.activeRunEvents,
                        error = state.activeRunError
                    )
                }
            }
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 24.dp, vertical = 6.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            val suggestions = listOf(
                "Planifie ma semaine d'étude",
                "Génère un parcours pour mon objectif",
                "Recommande mes prochaines révisions",
            )
            suggestions.forEach { suggestion ->
                AssistChip(
                    onClick = { onSendPrompt(suggestion, state.pendingChatAttachments.map { it.id }) },
                    enabled = !state.isSendingChat && !state.isStreamingRun,
                    label = { Text(suggestion, style = MaterialTheme.typography.bodySmall) }
                )
            }
        }

        if (state.pendingChatAttachments.isNotEmpty() || state.isUploadingChatAttachment) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState())
                    .padding(horizontal = 20.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                state.pendingChatAttachments.forEach { resource ->
                    Surface(
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.surfaceContainerHighest
                    ) {
                        Row(
                            modifier = Modifier.padding(start = 10.dp, end = 2.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(
                                resource.displayTitle,
                                style = MaterialTheme.typography.labelMedium,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            IconButton(
                                onClick = { onRemoveChatAttachment(resource.id) },
                                modifier = Modifier.size(32.dp)
                            ) {
                                Icon(Icons.Outlined.Close, contentDescription = "Retirer ${resource.displayTitle}")
                            }
                        }
                    }
                }
                if (state.isUploadingChatAttachment) {
                    CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                    Text("Import et analyse...", style = MaterialTheme.typography.labelSmall, color = Muted)
                }
            }
            state.pendingChatAttachments.forEach { resource ->
                resource.analysisError?.takeIf { it.isNotBlank() }?.let { error ->
                    Text(
                        "${resource.displayTitle} : $error",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.error,
                        modifier = Modifier.padding(horizontal = 24.dp, vertical = 2.dp)
                    )
                }
                resource.warnings.forEach { warning ->
                    Text(
                        "${resource.displayTitle} : $warning",
                        style = MaterialTheme.typography.labelSmall,
                        color = Muted,
                        modifier = Modifier.padding(horizontal = 24.dp, vertical = 2.dp)
                    )
                }
            }
            Text(
                "Les fichiers sont joints au run ; leur contenu n'est pas encore injecte automatiquement dans le contexte de l'agent.",
                style = MaterialTheme.typography.labelSmall,
                color = Muted,
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 4.dp)
            )
        }

        HorizontalDivider(color = Line)
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            OutlinedTextField(
                value = inputText,
                onValueChange = { inputText = it },
                placeholder = { Text("Écrivez à l'assistant...") },
                maxLines = 4,
                modifier = Modifier
                    .weight(1f)
                    .testTag("chat_message_input")
            )
            IconButton(
                onClick = onPickAttachment,
                enabled = !state.isUploadingChatAttachment && !state.isSendingChat && !state.isStreamingRun,
                modifier = Modifier.size(44.dp)
            ) {
                Icon(Icons.Outlined.AttachFile, contentDescription = "Joindre un fichier")
            }
            if (state.isStreamingRun) {
                state.activeStreamRunId?.let { runId ->
                    IconButton(
                        onClick = { onCancelRun(runId) },
                        modifier = Modifier.size(44.dp)
                    ) {
                        Icon(
                            imageVector = Icons.Outlined.StopCircle,
                            contentDescription = "Arrêter l'exécution",
                            tint = Danger
                        )
                    }
                }
            }
            Spacer(Modifier.width(10.dp))
            IconButton(
                onClick = {
                    if (inputText.isNotBlank()) {
                        onSendPrompt(inputText, state.pendingChatAttachments.map { it.id })
                        inputText = ""
                    }
                },
                enabled = !state.isSendingChat && !state.isStreamingRun && inputText.isNotBlank(),
                modifier = Modifier
                    .size(48.dp)
                    .clip(CircleShape)
                    .background(MaterialTheme.colorScheme.primary)
                    .testTag("chat_send_button")
            ) {
                if (state.isSendingChat) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        strokeWidth = 2.dp,
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                } else {
                    Icon(
                        imageVector = Icons.AutoMirrored.Filled.Send,
                        contentDescription = stringResource(R.string.send_message),
                        tint = MaterialTheme.colorScheme.onPrimary
                    )
                }
            }
        }
    }
}

@Composable
private fun RunEventTimeline(
    events: List<RunEvent>,
    error: String?,
    modifier: Modifier = Modifier
) {
    var showDetails by remember { mutableStateOf(false) }
    val visible = events.takeLast(4)
    StudioCard(modifier = modifier, accentBorder = true) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(
                imageVector = if (error != null) Icons.Outlined.Warning else Icons.Outlined.Terminal,
                contentDescription = null,
                tint = if (error != null) Danger else Accent,
                modifier = Modifier.size(16.dp)
            )
            Spacer(Modifier.width(8.dp))
            Text(
                text = if (error != null) {
                    "L'ASSISTANT A RENCONTRÉ UN PROBLÈME"
                } else {
                    "L'ASSISTANT TRAVAILLE"
                },
                style = MaterialTheme.typography.labelSmall,
                color = if (error != null) Danger else Accent
            )
            Spacer(Modifier.weight(1f))
            if (error == null) {
                CircularProgressIndicator(
                    modifier = Modifier.size(14.dp),
                    strokeWidth = 2.dp,
                    color = Accent
                )
            }
        }
        error?.takeIf { it.isNotBlank() }?.let {
            Spacer(Modifier.height(8.dp))
            Text(it, style = MaterialTheme.typography.bodySmall, color = Danger)
        }
        if (visible.isEmpty() && error == null) {
            Spacer(Modifier.height(8.dp))
            Text(
                "Préparation de la réponse…",
                style = MaterialTheme.typography.bodySmall,
                color = Muted
            )
        } else {
            Spacer(Modifier.height(10.dp))
            visible.forEach { event ->
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.Top
                ) {
                    Icon(
                        imageVector = runEventIcon(event),
                        contentDescription = null,
                        tint = runEventTint(event),
                        modifier = Modifier
                            .padding(top = 2.dp)
                            .size(14.dp)
                    )
                    Spacer(Modifier.width(8.dp))
                    Text(
                        text = runEventLabel(event),
                        style = MaterialTheme.typography.bodySmall,
                        color = runEventColor(event),
                        modifier = Modifier.weight(1f)
                    )
                }
                Spacer(Modifier.height(6.dp))
            }
        }
        if (events.isNotEmpty()) {
            TextButton(
                onClick = { showDetails = !showDetails },
                contentPadding = PaddingValues(horizontal = 0.dp, vertical = 4.dp)
            ) {
                Text(
                    text = if (showDetails) "Masquer les détails" else "Détails techniques",
                    style = MaterialTheme.typography.labelSmall,
                    color = Muted
                )
            }
            if (showDetails) {
                events.forEach { event ->
                    Text(
                        text = event.raw.ifBlank { "${event.type} ${event.data}" },
                        style = MaterialTheme.typography.bodySmall.copy(
                            fontFamily = JetBrainsMonoFontFamily
                        ),
                        color = Muted,
                        modifier = Modifier.padding(bottom = 4.dp)
                    )
                }
            }
        }
    }
}

private fun runEventIcon(event: RunEvent) = when (event.type) {
    "succeeded" -> Icons.Outlined.CheckCircle
    "failed", "stream_error" -> Icons.Outlined.Warning
    "cancelled" -> Icons.Outlined.Cancel
    "interrupted" -> Icons.Outlined.PlayArrow
    else -> Icons.Outlined.Terminal
}

private fun runEventLabel(event: RunEvent): String = when (event.type) {
    "connected" -> "Connexion au serveur"
    "started" -> event.agent?.let { "L'agent $it démarre" } ?: "L'agent démarre"
    "working" -> "Recherche et rédaction en cours…"
    "fallback" -> event.message ?: "Bascule vers un autre fournisseur"
    "resumed" -> "Reprise après validation"
    "interrupted" -> "Une validation est requise"
    "succeeded" -> "Réponse prête"
    "failed" -> event.error ?: "L'exécution a échoué"
    "cancelled" -> "Exécution annulée"
    "stream_error" -> event.error ?: "Connexion au flux interrompue"
    else -> event.message ?: event.type
}

@Composable
private fun runEventTint(event: RunEvent): Color = when (event.type) {
    "succeeded" -> Sage
    "fallback" -> Warn
    "failed", "stream_error" -> Danger
    "cancelled" -> Muted
    else -> Accent
}

@Composable
private fun runEventColor(event: RunEvent): Color = when (event.type) {
    "failed", "stream_error" -> Danger
    "fallback" -> Warn
    "cancelled" -> Muted
    else -> MaterialTheme.colorScheme.onSurface
}

@Composable
private fun MessageBubble(message: MessageRead) {
    val isUser = message.role.equals("user", ignoreCase = true)
    val attachments = message.attachments.ifEmpty {
        (message.metadata?.get("attachments") as? List<*>)
            .orEmpty()
            .mapNotNull { item ->
                val metadata = item as? Map<*, *> ?: return@mapNotNull null
                val resourceId = metadata["resource_id"] as? String ?: return@mapNotNull null
                MessageAttachment(
                    resourceId = resourceId,
                    kind = metadata["kind"] as? String,
                    filename = metadata["filename"] as? String
                )
            }
    }
    if (isUser) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.End
        ) {
            Surface(
                shape = RoundedCornerShape(
                    topStart = 20.dp,
                    topEnd = 4.dp,
                    bottomStart = 20.dp,
                    bottomEnd = 20.dp
                ),
                color = MaterialTheme.colorScheme.primary,
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary),
                modifier = Modifier.widthIn(max = 500.dp)
            ) {
                Column(modifier = Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
                    Text(
                        text = "APPRENANT",
                        style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.72f)
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = message.content,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onPrimary
                    )
                    attachments.forEach { attachment ->
                        Text(
                            text = attachment.filename ?: attachment.resourceId,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.75f),
                            modifier = Modifier.padding(top = 6.dp)
                        )
                    }
                }
            }
        }
    } else {
        // Editorial margin-ruled atelier block instead of generic grey bubble
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .widthIn(max = 560.dp)
                .height(IntrinsicSize.Min)
        ) {
            Box(
                modifier = Modifier
                    .width(3.dp)
                    .fillMaxHeight()
                    .background(Accent, CircleShape)
            )
            Spacer(Modifier.width(12.dp))
            Surface(
                shape = RoundedCornerShape(topEnd = 24.dp, bottomEnd = 16.dp, topStart = 4.dp, bottomStart = 4.dp),
                color = MaterialTheme.colorScheme.surfaceContainerLowest,
                border = BorderStroke(1.dp, Line),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(horizontal = 16.dp, vertical = 14.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "Note de l'atelier",
                            style = MaterialTheme.typography.titleLarge.copy(
                                fontFamily = FrauncesFontFamily,
                                fontStyle = FontStyle.Italic
                            ),
                            color = Accent
                        )
                        EditorialPill(text = "DeepAgents", tone = EditorialPillTone.Ok)
                    }
                    Spacer(Modifier.height(8.dp))
                    HorizontalDivider(color = Line.copy(alpha = 0.65f))
                    Spacer(Modifier.height(8.dp))
                    MarkdownMessageContent(
                        markdown = message.content,
                        textColor = MaterialTheme.colorScheme.onSurface
                    )
                    attachments.forEach { attachment ->
                        Text(
                            text = attachment.filename ?: attachment.resourceId,
                            style = MaterialTheme.typography.labelSmall,
                            color = Muted,
                            modifier = Modifier.padding(top = 8.dp)
                        )
                    }
                }
            }
        }
    }
}

private fun runStatusTone(status: String): EditorialPillTone = when (status.lowercase()) {
    "succeeded", "completed" -> EditorialPillTone.Ok
    "pending", "running" -> EditorialPillTone.Accent
    "interrupted", "failed" -> EditorialPillTone.Warn
    else -> EditorialPillTone.Muted
}

@Composable
private fun ConfirmDeleteDialog(
    title: String,
    description: String,
    onConfirm: () -> Unit,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = { Text(description) },
        confirmButton = {
            TextButton(onClick = onConfirm) { Text("Supprimer") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Annuler") }
        }
    )
}

@Composable
private fun ThreadsAndRunsPane(
    state: MakeMeLearnUiState,
    onSelectAgent: (String) -> Unit,
    onSelectConversation: (String) -> Unit,
    onStreamRun: (String) -> Unit,
    onCancelRun: (String) -> Unit,
    onDecideApproval: (String, Boolean) -> Unit,
    onDeleteConversation: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    val pendingApprovals = remember(state.approvals) {
        state.approvals.filter { it.status.equals("pending", ignoreCase = true) }
    }
    LazyColumn(
        modifier = modifier,
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        if (state.agents.isNotEmpty()) {
            item { Text("AGENTS", style = MaterialTheme.typography.labelSmall, color = Muted) }
            items(state.agents) { agent ->
                val selected = agent.name == state.selectedAgentName
                StudioCard(onClick = { onSelectAgent(agent.name) }, accentBorder = selected) {
                    Text(agent.name, style = MaterialTheme.typography.titleSmall)
                    if (!agent.description.isNullOrBlank()) {
                        Text(agent.description, style = MaterialTheme.typography.bodySmall, color = Muted)
                    }
                }
            }
        }

        item { Text("CONVERSATIONS", style = MaterialTheme.typography.labelSmall, color = Muted) }
        items(state.conversations) { conv ->
            val active = conv.threadId == state.activeThreadId
            var confirmDelete by remember(conv.threadId) { mutableStateOf(false) }
            StudioCard(onClick = { onSelectConversation(conv.threadId) }, accentBorder = active) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Outlined.Forum, contentDescription = null, tint = if (active) Accent else Muted, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(8.dp))
                    Text(
                        text = conv.title?.takeIf { it.isNotBlank() } ?: conv.threadId,
                        style = MaterialTheme.typography.titleSmall,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )
                    IconButton(onClick = { confirmDelete = true }) {
                        Icon(
                            Icons.Outlined.Delete,
                            contentDescription = "Supprimer la conversation",
                            tint = Danger,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                }
            }
            if (confirmDelete) {
                ConfirmDeleteDialog(
                    title = "Supprimer la conversation ?",
                    description = "Les messages seront supprimés. L'historique des exécutions est conservé.",
                    onConfirm = {
                        confirmDelete = false
                        onDeleteConversation(conv.threadId)
                    },
                    onDismiss = { confirmDelete = false }
                )
            }
        }

        if (pendingApprovals.isNotEmpty()) {
            item { Text("APPROBATIONS", style = MaterialTheme.typography.labelSmall, color = Accent) }
            items(pendingApprovals) { approval ->
                ApprovalBannerCard(
                    approval = approval,
                    onApprove = { onDecideApproval(approval.effectiveId, true) },
                    onReject = { onDecideApproval(approval.effectiveId, false) }
                )
            }
        }

        if (state.runs.isNotEmpty()) {
            item { Text("EXÉCUTIONS", style = MaterialTheme.typography.labelSmall, color = Muted) }
            items(state.runs.take(5)) { run ->
                StudioCard {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Run ${run.effectiveId.take(8)}", style = MaterialTheme.typography.titleSmall)
                            EditorialPill(text = runStatusLabel(run.status), tone = runStatusTone(run.status))
                        }
                        if (run.status.lowercase() in setOf("pending", "running", "interrupted")) {
                            Row {
                                IconButton(onClick = { onStreamRun(run.effectiveId) }) {
                                    Icon(Icons.Outlined.PlayArrow, contentDescription = "Suivre le run")
                                }
                                IconButton(onClick = { onCancelRun(run.effectiveId) }) {
                                    Icon(Icons.Outlined.Cancel, contentDescription = "Annuler run", tint = Danger)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ThreadsListPane(
    state: MakeMeLearnUiState,
    onSelectConversation: (String) -> Unit,
    onNewConversation: () -> Unit,
    onSelectAgent: (String) -> Unit,
    onDeleteConversation: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    LazyColumn(modifier = modifier, verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                "Fils de discussion",
                style = MaterialTheme.typography.headlineSmall,
                modifier = Modifier.semantics { heading() }
            )
                Button(onClick = onNewConversation, shape = CircleShape) { Text("Nouveau fil") }
            }
        }
        if (state.agents.isNotEmpty()) {
            item {
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    state.agents.forEach { agent ->
                        FilterChip(
                            selected = agent.name == state.selectedAgentName,
                            onClick = { onSelectAgent(agent.name) },
                            label = { Text(agent.name) }
                        )
                    }
                }
            }
        }
        if (state.conversations.isEmpty()) {
            item {
                EmptyStudioState(
                    icon = Icons.Outlined.Forum,
                    title = "Aucune conversation",
                    description = "Créez un fil ou envoyez directement un message dans l'onglet Assistant.",
                    actionLabel = "Créer un fil",
                    onAction = onNewConversation
                )
            }
        } else {
            items(state.conversations) { conv ->
                var confirmDelete by remember(conv.threadId) { mutableStateOf(false) }
                StudioCard(
                    onClick = { onSelectConversation(conv.threadId) },
                    accentBorder = conv.threadId == state.activeThreadId
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                conv.title?.takeIf { it.isNotBlank() } ?: "Conversation sans titre",
                                style = MaterialTheme.typography.titleSmall
                            )
                            Text(
                                "Statut : ${conversationStatusLabel(conv.status)}",
                                style = MaterialTheme.typography.bodySmall,
                                color = Muted
                            )
                        }
                        IconButton(onClick = { confirmDelete = true }) {
                            Icon(
                                Icons.Outlined.Delete,
                                contentDescription = "Supprimer la conversation",
                                tint = Danger,
                                modifier = Modifier.size(18.dp)
                            )
                        }
                    }
                }
                if (confirmDelete) {
                    ConfirmDeleteDialog(
                        title = "Supprimer la conversation ?",
                        description = "Les messages seront supprimés. L'historique des exécutions est conservé.",
                        onConfirm = {
                            confirmDelete = false
                            onDeleteConversation(conv.threadId)
                        },
                        onDismiss = { confirmDelete = false }
                    )
                }
            }
        }
    }
}

@Composable
private fun RunsAndApprovalsPane(
    state: MakeMeLearnUiState,
    onStreamRun: (String) -> Unit,
    onCancelRun: (String) -> Unit,
    onDecideApproval: (String, Boolean) -> Unit,
    modifier: Modifier = Modifier
) {
    val pendingApprovals = remember(state.approvals) {
        state.approvals.filter { it.status.equals("pending", ignoreCase = true) }
    }
    LazyColumn(modifier = modifier, verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                "Exécutions & Approbations",
                style = MaterialTheme.typography.headlineSmall,
                modifier = Modifier.semantics { heading() }
            )
            }
        }
        items(pendingApprovals) { approval ->
            ApprovalBannerCard(
                approval = approval,
                onApprove = { onDecideApproval(approval.effectiveId, true) },
                onReject = { onDecideApproval(approval.effectiveId, false) }
            )
        }
        if (state.runs.isEmpty()) {
            item {
                EmptyStudioState(
                    icon = Icons.Outlined.Terminal,
                    title = "Aucune exécution",
                    description = "Les exécutions DeepAgents et leurs flux SSE apparaîtront ici."
                )
            }
        } else {
            items(state.runs) { run ->
                StudioCard {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Run ${run.effectiveId.take(12)}", style = MaterialTheme.typography.titleSmall)
                            Text("Statut : ${runStatusLabel(run.status)}", style = MaterialTheme.typography.bodySmall, color = Sage)
                            (run.answer ?: run.reply)?.let { reply ->
                                Text(reply, maxLines = 2, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.bodySmall)
                            }
                        }
                        if (run.status.lowercase() in setOf("pending", "running", "interrupted")) {
                            Row {
                                IconButton(onClick = { onStreamRun(run.effectiveId) }) {
                                    Icon(Icons.Outlined.PlayArrow, contentDescription = "Suivre le run")
                                }
                                IconButton(onClick = { onCancelRun(run.effectiveId) }) {
                                    Icon(Icons.Outlined.Cancel, contentDescription = "Annuler", tint = Danger)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
