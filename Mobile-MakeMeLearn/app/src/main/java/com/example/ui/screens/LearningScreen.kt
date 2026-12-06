package com.example.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.AutoFixHigh
import androidx.compose.material.icons.outlined.CalendarToday
import androidx.compose.material.icons.outlined.CheckCircle
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material.icons.outlined.Description
import androidx.compose.material.icons.outlined.EditNote
import androidx.compose.material.icons.outlined.Flag
import androidx.compose.material.icons.outlined.Link
import androidx.compose.material.icons.outlined.Image
import androidx.compose.material.icons.outlined.Route
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.UploadFile
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SecondaryTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.R
import com.example.data.model.GoalRead
import com.example.data.model.ResourceRead
import com.example.data.model.RoadmapRead
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import com.example.ui.components.EditorialPill
import com.example.ui.components.EditorialPillTone
import com.example.ui.components.DateSelectorField
import com.example.ui.components.EditorialSectionLabel
import com.example.ui.components.EmptyStudioState
import com.example.ui.components.RoadmapProgressChart
import com.example.ui.components.SectionHeader
import com.example.ui.components.StudioCard
import com.example.ui.components.StudyCompositionDonut
import com.example.ui.components.WindowWidthTier
import com.example.ui.components.goalDomainSlices
import com.example.ui.components.resourceKindSlices
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Accent
import com.example.ui.theme.Line
import com.example.ui.theme.LineStrong
import com.example.ui.theme.Muted
import com.example.ui.theme.Sage
import coil.compose.AsyncImage
import com.example.ui.components.activityStatusLabel
import com.example.ui.components.activityTypeLabel
import com.example.ui.components.analysisStatusLabel
import com.example.ui.components.formatFileSize
import com.example.ui.components.formattedTargetDate
import com.example.ui.components.goalDomainLabel
import com.example.ui.components.goalStatusLabel
import com.example.ui.components.isImageResource
import com.example.ui.components.parseLocalDate
import com.example.ui.components.resourceTypeLabel
import java.time.LocalDate

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LearningScreen(
    state: MakeMeLearnUiState,
    widthTier: WindowWidthTier,
    onCreateGoal: (title: String, desc: String, domain: String, targetDate: String?) -> Unit,
    onOpenGoalDetail: (goalId: String) -> Unit,
    onDismissGoalDetail: () -> Unit,
    onUpdateGoal: (goalId: String, title: String?, desc: String?, domain: String?, status: String?, targetDate: String?) -> Unit,
    onUpdateGoalStatus: (goalId: String, status: String) -> Unit,
    onGenerateRoadmap: (goalId: String, resourceIds: List<String>, notes: String, weeks: Int) -> Unit,
    onLoadRoadmap: (roadmapId: String) -> Unit,
    onDeleteGoal: (goalId: String) -> Unit,
    onDeleteRoadmap: (roadmapId: String) -> Unit,
    onScheduleRoadmap: (roadmapId: String) -> Unit,
    onCompleteActivity: (activityId: String, note: String?) -> Unit,
    onUploadUri: (Uri) -> Unit,
    onOpenResourceFile: (resourceId: String) -> Unit,
    onLoadResourcePreview: (resourceId: String) -> Unit,
    onAnalyzeDocument: (resourceId: String) -> Unit,
    onDismissDocDialogs: () -> Unit,
    onLoadActivityNotes: (activityId: String) -> Unit,
    onAddActivityNote: (activityId: String, title: String, content: String) -> Unit,
    onCloseNotes: () -> Unit,
    onOpenLink: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    var selectedTab by remember { mutableIntStateOf(0) }
    var showCreateGoalDialog by remember { mutableStateOf(false) }
    var roadmapDialogForGoal by remember { mutableStateOf<GoalRead?>(null) }
    var completeActivityId by remember { mutableStateOf<String?>(null) }

    val docPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument()
    ) { uri -> if (uri != null) onUploadUri(uri) }

    val photoPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia()
    ) { uri -> if (uri != null) onUploadUri(uri) }

    if (widthTier == WindowWidthTier.Expanded) {
        Row(
            modifier = modifier
                .fillMaxSize()
                .padding(20.dp),
            horizontalArrangement = Arrangement.spacedBy(24.dp)
        ) {
            LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                item {
                    GoalsAndRoadmapSection(
                        state = state,
                        onOpenCreateGoal = { showCreateGoalDialog = true },
                        onOpenGoalDetail = onOpenGoalDetail,
                        onUpdateGoalStatus = onUpdateGoalStatus,
                        onOpenGenerateRoadmap = { roadmapDialogForGoal = it },
                        onLoadRoadmap = onLoadRoadmap,
                        onDeleteGoal = onDeleteGoal,
                        onDeleteRoadmap = onDeleteRoadmap,
                        onScheduleRoadmap = onScheduleRoadmap,
                        onCompleteActivity = { completeActivityId = it },
                        onOpenNotes = onLoadActivityNotes,
                        onOpenLink = onOpenLink,
                        onOpenResourceFile = onOpenResourceFile
                    )
                }
            }
            LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                item {
                    LibrarySection(
                        state = state,
                        onPickDoc = { docPickerLauncher.launch(arrayOf("application/pdf", "text/*", "*/*")) },
                        onPickImage = { photoPickerLauncher.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) },
                        onOpenResourceFile = onOpenResourceFile,
                        onLoadResourcePreview = onLoadResourcePreview,
                        onAnalyzeDocument = onAnalyzeDocument
                    )
                }
            }
        }
    } else {
        Column(modifier = modifier.fillMaxSize()) {
            SecondaryTabRow(
                selectedTabIndex = selectedTab,
                containerColor = MaterialTheme.colorScheme.background
            ) {
                Tab(selected = selectedTab == 0, onClick = { selectedTab = 0 }, text = { Text("Parcours") })
                Tab(selected = selectedTab == 1, onClick = { selectedTab = 1 }, text = { Text("Bibliothèque") })
            }
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .widthIn(max = 760.dp)
                    .align(Alignment.CenterHorizontally),
                contentPadding = PaddingValues(
                    horizontal = if (widthTier == WindowWidthTier.Compact) 18.dp else 24.dp,
                    vertical = 20.dp
                ),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                when (selectedTab) {
                    0 -> item {
                        GoalsAndRoadmapSection(
                            state = state,
                            onOpenCreateGoal = { showCreateGoalDialog = true },
                            onOpenGoalDetail = onOpenGoalDetail,
                            onUpdateGoalStatus = onUpdateGoalStatus,
                            onOpenGenerateRoadmap = { roadmapDialogForGoal = it },
                            onLoadRoadmap = onLoadRoadmap,
                            onDeleteGoal = onDeleteGoal,
                            onDeleteRoadmap = onDeleteRoadmap,
                            onScheduleRoadmap = onScheduleRoadmap,
                            onCompleteActivity = { completeActivityId = it },
                            onOpenNotes = onLoadActivityNotes,
                            onOpenLink = onOpenLink,
                            onOpenResourceFile = onOpenResourceFile
                        )
                    }
                    1 -> item {
                        LibraryEditorialHeader(
                            onPickDoc = { docPickerLauncher.launch(arrayOf("application/pdf", "text/*", "*/*")) },
                            onPickImage = { photoPickerLauncher.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }
                        )
                        Spacer(Modifier.height(16.dp))
                        ResourcesListSection(
                            state = state,
                            onOpenResourceFile = onOpenResourceFile,
                            onLoadResourcePreview = onLoadResourcePreview,
                            onAnalyzeDocument = onAnalyzeDocument
                        )
                    }
                }
            }
        }
    }

    // Dialogs
    if (showCreateGoalDialog) {
        CreateGoalDialog(
            onDismiss = { showCreateGoalDialog = false },
            onCreate = { t, d, dom, date ->
                onCreateGoal(t, d, dom, date)
                showCreateGoalDialog = false
            }
        )
    }

    state.selectedGoalDetail?.let { goal ->
        GoalDetailEditDialog(
            goal = goal,
            onDismiss = onDismissGoalDetail,
            onSave = { title, desc, domain, status, targetDate ->
                onUpdateGoal(goal.id, title, desc, domain, status, targetDate)
            }
        )
    }

    roadmapDialogForGoal?.let { goal ->
        GenerateRoadmapDialog(
            goal = goal,
            onDismiss = { roadmapDialogForGoal = null },
            resources = state.resources,
            onGenerate = { resourceId, notes, weeks ->
                onGenerateRoadmap(goal.id, listOfNotNull(resourceId), notes, weeks)
                roadmapDialogForGoal = null
            }
        )
    }

    completeActivityId?.let { actId ->
        CompleteActivityDialog(
            onDismiss = { completeActivityId = null },
            onConfirm = { note ->
                onCompleteActivity(actId, note)
                completeActivityId = null
            }
        )
    }

    state.activeNotesActivityId?.let { actId ->
        ActivityNotesDialog(
            notes = state.activeActivityNotes,
            onAddNote = { title, content -> onAddActivityNote(actId, title, content) },
            onDismiss = onCloseNotes
        )
    }

    state.activeDocumentAnalysis?.let { analysis ->
        AlertDialog(
            onDismissRequest = onDismissDocDialogs,
            title = { Text("Analyse du document", style = MaterialTheme.typography.headlineSmall) },
            text = {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (!analysis.summary.isNullOrBlank()) {
                        item { Text(analysis.summary, style = MaterialTheme.typography.bodyMedium) }
                    }
                    if (analysis.keyConcepts.isNotEmpty()) {
                        item {
                            Text("Concepts cles :", style = MaterialTheme.typography.titleSmall)
                            Text(analysis.keyConcepts.joinToString(" • "), style = MaterialTheme.typography.bodySmall, color = Sage)
                        }
                    }
                    if (analysis.pages.isNotEmpty()) {
                        items(analysis.pages.take(5)) { page ->
                            Text("Page ${page.pageNumber}: ${(page.summary ?: page.text).take(180)}", style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = onDismissDocDialogs) { Text("Fermer") } }
        )
    }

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
private fun GoalsAndRoadmapSection(
    state: MakeMeLearnUiState,
    onOpenCreateGoal: () -> Unit,
    onOpenGoalDetail: (String) -> Unit,
    onUpdateGoalStatus: (String, String) -> Unit,
    onOpenGenerateRoadmap: (GoalRead) -> Unit,
    onLoadRoadmap: (String) -> Unit,
    onDeleteGoal: (String) -> Unit,
    onDeleteRoadmap: (String) -> Unit,
    onScheduleRoadmap: (String) -> Unit,
    onCompleteActivity: (String) -> Unit,
    onOpenNotes: (String) -> Unit,
    onOpenLink: (String) -> Unit,
    onOpenResourceFile: (String) -> Unit
) {
    var searchQuery by remember { mutableStateOf("") }
    var statusFilter by remember { mutableStateOf("all") }
    val filteredGoals = remember(state.goals, searchQuery, statusFilter) {
        state.goals.filter { goal ->
            val matchesQuery = searchQuery.isBlank() ||
                goal.title.contains(searchQuery, ignoreCase = true) ||
                goal.domain.contains(searchQuery, ignoreCase = true)
            val matchesStatus = when (statusFilter) {
                "active" -> goal.status != "completed"
                "completed" -> goal.status == "completed"
                else -> true
            }
            matchesQuery && matchesStatus
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        val activeGoalCount = state.goals.count { it.status != "completed" }
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    "Mes objectifs",
                    style = MaterialTheme.typography.displaySmall,
                    modifier = Modifier.semantics { heading() }
                )
            }
            if (state.goals.isNotEmpty()) {
                OutlinedButton(onClick = onOpenCreateGoal, shape = MaterialTheme.shapes.small) {
                    Icon(Icons.Outlined.Add, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(4.dp))
                    Text("Ajouter")
                }
            }
        }
        Text(
            text = when {
                state.goals.isEmpty() -> "Un sujet en tête ? Ajoutez-le ici pour commencer."
                activeGoalCount == 0 -> "Tout est terminé. Vous pourrez ajouter un nouveau sujet quand vous le souhaitez."
                activeGoalCount == 1 -> "Un objectif en cours. Avancez à votre rythme."
                else -> "$activeGoalCount objectifs en cours. Choisissez celui qui compte aujourd'hui."
            },
            style = MaterialTheme.typography.bodyMedium,
            color = Muted
        )
        if (state.goals.isNotEmpty()) {
            val domainSlices = remember(state.goals) { goalDomainSlices(state.goals) }
            StudyCompositionDonut(
                slices = domainSlices,
                centerValue = "${state.goals.size}",
                centerLabel = "objectifs",
                kicker = "Domaines",
                title = "Équilibre des objectifs"
            )
        }
        if (state.goals.isNotEmpty()) {
            OutlinedTextField(
                value = searchQuery,
                onValueChange = { searchQuery = it },
                placeholder = { Text("Rechercher un objectif ou domaine...") },
                leadingIcon = { Icon(Icons.Outlined.Search, contentDescription = null) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("all" to "Tous", "active" to "Actifs", "completed" to "Terminés").forEach { (key, label) ->
                    FilterChip(
                        selected = statusFilter == key,
                        onClick = { statusFilter = key },
                        label = { Text(label) }
                    )
                }
            }
        }
        Text(
            if (filteredGoals.size == 1) "1 objectif" else "${filteredGoals.size} objectifs",
            style = MaterialTheme.typography.labelMedium,
            color = Muted
        )
        if (filteredGoals.isEmpty()) {
            EmptyStudioState(
                icon = Icons.Outlined.Flag,
                title = if (state.goals.isEmpty()) "Aucun objectif" else "Aucun résultat",
                description = if (state.goals.isEmpty()) {
                    stringResource(R.string.no_goals)
                } else {
                    "Essayez une autre recherche ou modifiez le filtre."
                },
                actionLabel = if (state.goals.isEmpty()) "Créer un objectif" else null,
                onAction = if (state.goals.isEmpty()) onOpenCreateGoal else null
            )
        } else {
            filteredGoals.forEach { goal ->
                var confirmDelete by remember(goal.id) { mutableStateOf(false) }
                StudioCard(onClick = { onOpenGoalDetail(goal.id) }) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            goal.title,
                            style = MaterialTheme.typography.titleMedium,
                            modifier = Modifier.weight(1f)
                        )
                        EditorialPill(
                            text = goalStatusLabel(goal.status),
                            tone = when (goal.status.lowercase()) {
                                "completed" -> EditorialPillTone.Ok
                                "active" -> EditorialPillTone.Accent
                                else -> EditorialPillTone.Muted
                            }
                        )
                    }
                    if (!goal.description.isNullOrBlank()) {
                        Spacer(Modifier.height(8.dp))
                        Text(goal.description, style = MaterialTheme.typography.bodySmall, color = Muted)
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            goalDomainLabel(goal.domain),
                            style = MaterialTheme.typography.labelMedium,
                            color = Muted,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f)
                        )
                        goal.formattedTargetDate()?.let { date ->
                            Text(
                                "Échéance · $date",
                                style = MaterialTheme.typography.bodySmall,
                                color = Muted,
                                maxLines = 1
                            )
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        OutlinedButton(
                            onClick = { onOpenGenerateRoadmap(goal) },
                            shape = MaterialTheme.shapes.small
                        ) {
                            Icon(Icons.Outlined.Route, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Créer un parcours")
                        }
                        if (goal.status != "completed") {
                            IconButton(onClick = { onUpdateGoalStatus(goal.id, "completed") }) {
                                Icon(
                                    Icons.Outlined.CheckCircle,
                                    contentDescription = "Marquer comme terminé",
                                    tint = Sage
                                )
                            }
                        }
                        IconButton(onClick = { confirmDelete = true }) {
                            Icon(
                                Icons.Outlined.Delete,
                                contentDescription = "Supprimer l'objectif",
                                tint = MaterialTheme.colorScheme.error
                            )
                        }
                    }
                }
                if (confirmDelete) {
                    ConfirmDeleteDialog(
                        title = "Supprimer l'objectif ?",
                        description = "Ses parcours et leurs séances planifiées seront aussi supprimés.",
                        onConfirm = {
                            confirmDelete = false
                            onDeleteGoal(goal.id)
                        },
                        onDismiss = { confirmDelete = false }
                    )
                }
            }
        }

        var roadmapIdInput by remember { mutableStateOf("") }
        SectionHeader(
            title = "Parcours disponibles",
            icon = Icons.Outlined.Route
        )
        if (state.savedRoadmaps.isEmpty()) {
            Text(
                "Aucun parcours enregistré pour le moment.",
                style = MaterialTheme.typography.bodySmall,
                color = Muted
            )
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                state.savedRoadmaps.forEach { roadmap ->
                    val goalTitle = state.goals
                        .firstOrNull { it.id == roadmap.goalId }
                        ?.title
                    val details = buildList {
                        goalTitle?.takeIf { it.isNotBlank() }?.let { add(it) }
                        add("v${roadmap.version} · ${roadmap.status}")
                        if (state.activeRoadmap?.id == roadmap.id) add("actif")
                    }.joinToString(" · ")
                    var confirmDelete by remember(roadmap.id) { mutableStateOf(false) }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        OutlinedButton(
                            onClick = { onLoadRoadmap(roadmap.id) },
                            shape = MaterialTheme.shapes.small,
                            modifier = Modifier.weight(1f)
                        ) {
                            Column(modifier = Modifier.fillMaxWidth()) {
                                Text(
                                    roadmap.title,
                                    style = MaterialTheme.typography.titleSmall,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    details,
                                    style = MaterialTheme.typography.bodySmall,
                                    color = Muted,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                        }
                        IconButton(onClick = { confirmDelete = true }) {
                            Icon(
                                Icons.Outlined.Delete,
                                contentDescription = "Supprimer le parcours",
                                tint = MaterialTheme.colorScheme.error
                            )
                        }
                    }
                    if (confirmDelete) {
                        ConfirmDeleteDialog(
                            title = "Supprimer le parcours ?",
                            description = "Ses séances planifiées seront aussi supprimées.",
                            onConfirm = {
                                confirmDelete = false
                                onDeleteRoadmap(roadmap.id)
                            },
                            onDismiss = { confirmDelete = false }
                        )
                    }
                }
            }
        }

        SectionHeader(
            title = "Ouvrir par identifiant",
            icon = Icons.Outlined.Route
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            OutlinedTextField(
                value = roadmapIdInput,
                onValueChange = { roadmapIdInput = it },
                label = { Text("Identifiant du parcours") },
                singleLine = true,
                modifier = Modifier.weight(1f)
            )
            Button(
                onClick = { if (roadmapIdInput.isNotBlank()) onLoadRoadmap(roadmapIdInput.trim()) },
                enabled = roadmapIdInput.isNotBlank(),
                shape = CircleShape
            ) { Text("Ouvrir") }
        }

        state.activeRoadmap?.let { roadmap ->
            RoadmapProgressChart(
                roadmap = roadmap,
                kicker = "Parcours",
                title = "Avancement du parcours"
            )
            ActiveRoadmapCard(
                roadmap = roadmap,
                onSchedule = { onScheduleRoadmap(roadmap.id) },
                onCompleteActivity = onCompleteActivity,
                onOpenNotes = onOpenNotes,
                onOpenLink = onOpenLink,
                onOpenResourceFile = onOpenResourceFile
            )
        }
    }
}

@Composable
private fun ActiveRoadmapCard(
    roadmap: RoadmapRead,
    onSchedule: () -> Unit,
    onCompleteActivity: (String) -> Unit,
    onOpenNotes: (String) -> Unit,
    onOpenLink: (String) -> Unit,
    onOpenResourceFile: (String) -> Unit
) {
    StudioCard(accentBorder = true) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                EditorialSectionLabel("Parcours actif")
                Text(roadmap.title, style = MaterialTheme.typography.headlineSmall)
                Spacer(Modifier.height(4.dp))
                EditorialPill(text = roadmap.status, tone = EditorialPillTone.Ok)
            }
            Button(onClick = onSchedule, shape = CircleShape) {
                Icon(Icons.Outlined.CalendarToday, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Planifier")
            }
        }
        Spacer(Modifier.height(14.dp))
        roadmap.modules.forEach { module ->
            Text(module.title, style = MaterialTheme.typography.titleMedium, color = Accent)
            Spacer(Modifier.height(8.dp))
            module.activities.forEachIndexed { idx, act ->
                val isDone = act.status.equals("completed_by_user", ignoreCase = true)
                val isLast = idx == module.activities.lastIndex
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.Top
                ) {
                    // Connected vertical node graph column
                    Column(
                        horizontalAlignment = Alignment.CenterHorizontally,
                        modifier = Modifier.width(24.dp).padding(top = 6.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(12.dp)
                                .clip(CircleShape)
                                .background(if (isDone) Sage else MaterialTheme.colorScheme.background)
                                .border(2.dp, if (isDone) Sage else Accent, CircleShape)
                        )
                        if (!isLast) {
                            Box(
                                modifier = Modifier
                                    .width(1.5.dp)
                                    .height(44.dp)
                                    .background(LineStrong)
                            )
                        }
                    }
                    Spacer(Modifier.width(8.dp))
                    Column(modifier = Modifier.weight(1f).padding(bottom = 12.dp)) {
                        Text(act.title, style = MaterialTheme.typography.titleSmall)
                        Spacer(Modifier.height(2.dp))
                        Text(
                            "${activityTypeLabel(act.effectiveType)} • ${act.effectiveDuration} min • ${activityStatusLabel(act.status)}",
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted
                        )
                        act.effectiveResources.takeIf { it.isNotEmpty() }?.let { resources ->
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "Ressources recommandées",
                                style = MaterialTheme.typography.labelMedium,
                                color = Accent,
                            )
                            resources.forEach { resource ->
                                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                    TextButton(
                                        enabled = resource.url != null || !resource.resourceId.isNullOrBlank(),
                                        onClick = {
                                            val url = resource.url
                                            val resourceId = resource.resourceId
                                            when {
                                                url != null -> onOpenLink(url)
                                                !resourceId.isNullOrBlank() -> onOpenResourceFile(resourceId)
                                            }
                                        },
                                        contentPadding = PaddingValues(horizontal = 4.dp, vertical = 0.dp)
                                    ) {
                                        Icon(Icons.Outlined.Link, contentDescription = null, modifier = Modifier.size(15.dp))
                                        Spacer(Modifier.width(4.dp))
                                        Text(
                                            resource.title?.takeIf { it.isNotBlank() }
                                                ?: resource.kind
                                                ?: "Consulter la ressource",
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis
                                        )
                                    }
                                    resource.description?.takeIf { it.isNotBlank() }?.let {
                                        Text(it, style = MaterialTheme.typography.bodySmall, color = Muted)
                                    }
                                    (resource.attributes["published_date"] as? String)
                                        ?.takeIf { it.isNotBlank() }
                                        ?.let {
                                            Text("Publié le $it", style = MaterialTheme.typography.labelSmall, color = Muted)
                                        }
                                    resource.rationale?.takeIf { it.isNotBlank() }?.let {
                                        Text("Pourquoi : $it", style = MaterialTheme.typography.bodySmall, color = Muted)
                                    }
                                }
                            }
                        }
                        Spacer(Modifier.height(6.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            OutlinedButton(
                                onClick = { onOpenNotes(act.id) },
                                shape = CircleShape,
                                border = BorderStroke(1.dp, LineStrong),
                                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)
                            ) {
                                Icon(Icons.Outlined.EditNote, contentDescription = null, modifier = Modifier.size(15.dp))
                                Spacer(Modifier.width(4.dp))
                                Text("Notes", style = MaterialTheme.typography.labelSmall)
                            }
                            if (!isDone) {
                                Button(
                                    onClick = { onCompleteActivity(act.id) },
                                    shape = CircleShape,
                                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp)
                                ) {
                                    Icon(Icons.Outlined.CheckCircle, contentDescription = null, modifier = Modifier.size(15.dp))
                                    Spacer(Modifier.width(4.dp))
                                    Text("Fait", style = MaterialTheme.typography.labelSmall)
                                }
                            }
                        }
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
        }
    }
}

@Composable
private fun LibraryEditorialHeader(
    onPickDoc: () -> Unit,
    onPickImage: () -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        EditorialSectionLabel("COURS, NOTES ET DOCUMENTS")
        Text(
            "Bibliothèque",
            style = MaterialTheme.typography.displaySmall,
            modifier = Modifier.semantics { heading() }
        )
        Text(
            "Les supports que vous ajoutez restent réunis ici.",
            style = MaterialTheme.typography.bodyMedium,
            color = Muted
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(
                onClick = onPickDoc,
                shape = MaterialTheme.shapes.small,
                modifier = Modifier.testTag("upload_doc_button")
            ) {
                Icon(Icons.Outlined.UploadFile, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Importer un fichier")
            }
            OutlinedButton(
                onClick = onPickImage,
                shape = MaterialTheme.shapes.small,
                modifier = Modifier.testTag("upload_image_button")
            ) {
                Icon(Icons.Outlined.Image, contentDescription = null, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(6.dp))
                Text("Photo")
            }
        }
    }
}

@Composable
private fun LibrarySection(
    state: MakeMeLearnUiState,
    onPickDoc: () -> Unit,
    onPickImage: () -> Unit,
    onOpenResourceFile: (String) -> Unit,
    onLoadResourcePreview: (String) -> Unit,
    onAnalyzeDocument: (String) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        LibraryEditorialHeader(onPickDoc = onPickDoc, onPickImage = onPickImage)
        ResourcesListSection(
            state = state,
            onOpenResourceFile = onOpenResourceFile,
            onLoadResourcePreview = onLoadResourcePreview,
            onAnalyzeDocument = onAnalyzeDocument
        )
    }
}

@Composable
private fun ResourcesListSection(
    state: MakeMeLearnUiState,
    onOpenResourceFile: (String) -> Unit,
    onLoadResourcePreview: (String) -> Unit,
    onAnalyzeDocument: (String) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        SectionHeader(title = "Ressources (${state.resources.size})", icon = Icons.Outlined.Description)
        if (state.resources.isNotEmpty()) {
            val kindSlices = remember(state.resources) { resourceKindSlices(state.resources) }
            StudyCompositionDonut(
                slices = kindSlices,
                centerValue = "${state.resources.size}",
                centerLabel = "fichiers",
                kicker = "Bibliothèque",
                title = "Types de ressources"
            )
        }
        if (state.resources.isEmpty()) {
            EmptyStudioState(
                icon = Icons.Outlined.Description,
                title = "Bibliotheque vide",
                description = stringResource(R.string.no_resources)
            )
        } else {
            state.resources.forEach { res ->
                val isImage = isImageResource(res)
                val preview = state.resourceImagePreviews[res.id]
                val isLoadingPreview = res.id in state.loadingResourcePreviewIds
                StudioCard {
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            when {
                                preview != null -> AsyncImage(
                                    model = preview,
                                    contentDescription = "Aperçu de ${res.displayTitle}",
                                    contentScale = ContentScale.Crop,
                                    modifier = Modifier
                                        .size(88.dp)
                                        .clip(RoundedCornerShape(14.dp))
                                        .clickable { onOpenResourceFile(res.id) }
                                )
                                isImage -> OutlinedButton(
                                    onClick = { onLoadResourcePreview(res.id) },
                                    enabled = !isLoadingPreview,
                                    modifier = Modifier.size(88.dp),
                                    contentPadding = PaddingValues(4.dp)
                                ) {
                                    if (isLoadingPreview) {
                                        CircularProgressIndicator(modifier = Modifier.size(22.dp), strokeWidth = 2.dp)
                                    } else {
                                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                            Icon(Icons.Outlined.Image, contentDescription = null, modifier = Modifier.size(24.dp))
                                            Text("Aperçu", style = MaterialTheme.typography.labelSmall)
                                        }
                                    }
                                }
                                else -> androidx.compose.material3.Surface(
                                    shape = RoundedCornerShape(14.dp),
                                    color = MaterialTheme.colorScheme.secondaryContainer,
                                    modifier = Modifier.size(88.dp)
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Icon(
                                            Icons.Outlined.Description,
                                            contentDescription = resourceTypeLabel(res),
                                            modifier = Modifier.size(30.dp),
                                            tint = MaterialTheme.colorScheme.onSecondaryContainer
                                        )
                                    }
                                }
                            }
                            Column(
                                modifier = Modifier.weight(1f),
                                verticalArrangement = Arrangement.spacedBy(5.dp)
                            ) {
                                Text(
                                    res.displayTitle,
                                    style = MaterialTheme.typography.titleSmall,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    "${resourceTypeLabel(res)} · ${formatFileSize(res.sizeBytes)}",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = Muted
                                )
                                res.analysisStatus?.let { status ->
                                    EditorialPill(
                                        text = analysisStatusLabel(status),
                                        tone = when (status.lowercase()) {
                                            "processed", "completed" -> EditorialPillTone.Ok
                                            "failed", "error" -> EditorialPillTone.Warn
                                            else -> EditorialPillTone.Accent
                                        }
                                    )
                                }
                            }
                        }
                        res.analysisError?.takeIf { it.isNotBlank() }?.let { error ->
                            Text(error, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error)
                        }
                        res.warnings.forEach { warning ->
                            Text(warning, style = MaterialTheme.typography.bodySmall, color = Muted)
                        }
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            OutlinedButton(
                                onClick = { onOpenResourceFile(res.id) },
                                modifier = Modifier.weight(1f),
                                shape = CircleShape,
                                border = BorderStroke(1.dp, LineStrong)
                            ) {
                                Text("Ouvrir")
                            }
                            OutlinedButton(
                                onClick = { onAnalyzeDocument(res.id) },
                                modifier = Modifier.weight(1f),
                                shape = CircleShape,
                                border = BorderStroke(1.dp, LineStrong)
                            ) {
                                Icon(Icons.Outlined.AutoFixHigh, contentDescription = null, modifier = Modifier.size(15.dp))
                                Spacer(Modifier.width(4.dp))
                                Text("Analyser")
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun CreateGoalDialog(
    onDismiss: () -> Unit,
    onCreate: (String, String, String, String?) -> Unit
) {
    var title by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("learning") }
    var targetDate by remember { mutableStateOf<LocalDate?>(null) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Nouvel objectif", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 440.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Titre") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = description, onValueChange = { description = it }, label = { Text("Description") }, modifier = Modifier.fillMaxWidth())
                Text("Domaine", style = MaterialTheme.typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf("learning", "career", "project", "life", "habit").forEach { option ->
                        FilterChip(
                            selected = domain == option,
                            onClick = { domain = option },
                            label = { Text(goalDomainLabel(option)) }
                        )
                    }
                }
                DateSelectorField(
                    label = "Échéance (facultative)",
                    selectedDate = targetDate,
                    onDateSelected = { targetDate = it },
                    modifier = Modifier.fillMaxWidth(),
                    allowClear = true
                )
            }
        },
        confirmButton = {
            Button(
                onClick = { onCreate(title.trim(), description.trim(), domain, targetDate?.toString()) },
                enabled = title.isNotBlank(),
                shape = CircleShape
            ) {
                Text("Créer")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Annuler") } }
    )
}

@Composable
private fun GoalDetailEditDialog(
    goal: GoalRead,
    onDismiss: () -> Unit,
    onSave: (title: String?, desc: String?, domain: String?, status: String?, targetDate: String?) -> Unit
) {
    var title by remember(goal.id) { mutableStateOf(goal.title) }
    var desc by remember(goal.id) { mutableStateOf(goal.description.orEmpty()) }
    var domain by remember(goal.id) {
        mutableStateOf(goal.domain.takeIf { it in setOf("learning", "career", "project", "life", "habit") } ?: "learning")
    }
    var status by remember(goal.id) {
        mutableStateOf(goal.status.takeIf { it in setOf("active", "paused", "completed", "archived") } ?: "active")
    }
    var targetDate by remember(goal.id) { mutableStateOf(parseLocalDate(goal.targetDate)) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Détail de l'objectif", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 460.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Titre") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = desc, onValueChange = { desc = it }, label = { Text("Description") }, modifier = Modifier.fillMaxWidth())
                Text("Domaine", style = MaterialTheme.typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf("learning", "career", "project", "life", "habit").forEach { option ->
                        FilterChip(
                            selected = domain == option,
                            onClick = { domain = option },
                            label = { Text(goalDomainLabel(option)) }
                        )
                    }
                }
                Text("Statut", style = MaterialTheme.typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf("active", "paused", "completed", "archived").forEach { option ->
                        FilterChip(
                            selected = status == option,
                            onClick = { status = option },
                            label = { Text(goalStatusLabel(option)) }
                        )
                    }
                }
                DateSelectorField(
                    label = "Échéance",
                    selectedDate = targetDate,
                    onDateSelected = { selectedDate -> selectedDate?.let { targetDate = it } },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onSave(title.ifBlank { null }, desc.ifBlank { null }, domain, status, targetDate?.toString())
                    onDismiss()
                },
                shape = CircleShape
            ) { Text("Mettre à jour") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Fermer") } }
    )
}

@Composable
private fun GenerateRoadmapDialog(
    goal: GoalRead,
    resources: List<ResourceRead>,
    onDismiss: () -> Unit,
    onGenerate: (String?, String, Int) -> Unit
) {
    var notes by remember { mutableStateOf("") }
    var weeks by remember { mutableStateOf("4") }
    var selectedResourceId by remember(goal.id, resources) {
        mutableStateOf(resources.firstOrNull()?.id)
    }
    val weeksValue = weeks.toIntOrNull()

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Roadmap : ${goal.title}", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = notes, onValueChange = { notes = it }, label = { Text("Consignes ou priorités") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = weeks, onValueChange = { weeks = it }, label = { Text("Durée (semaines)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Text("Ressource principale", style = MaterialTheme.typography.labelLarge)
                FilterChip(
                    selected = selectedResourceId == null,
                    onClick = { selectedResourceId = null },
                    label = { Text("Aucune") }
                )
                resources.forEach { resource ->
                    FilterChip(
                        selected = selectedResourceId == resource.id,
                        onClick = { selectedResourceId = resource.id },
                        label = {
                            Text(
                                resource.displayTitle,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    )
                }
            }
        },
        confirmButton = {
            Button(
                onClick = { weeksValue?.let { onGenerate(selectedResourceId, notes, it) } },
                enabled = weeksValue != null && weeksValue in 1..52,
                shape = CircleShape
            ) { Text("Générer") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Annuler") } }
    )
}

@Composable
private fun CompleteActivityDialog(
    onDismiss: () -> Unit,
    onConfirm: (String?) -> Unit
) {
    var notes by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Terminer l'activité", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = notes, onValueChange = { notes = it }, label = { Text("Bilan / notes") }, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = {
                onConfirm(notes.ifBlank { null })
            }, shape = CircleShape) { Text("Valider") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Annuler") } }
    )
}

@Composable
private fun ActivityNotesDialog(
    notes: List<com.example.data.model.ActivityNoteRead>,
    onAddNote: (String, String) -> Unit,
    onDismiss: () -> Unit
) {
    var title by remember { mutableStateOf("") }
    var content by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Notes de l'activité", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Titre") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = content, onValueChange = { content = it }, label = { Text("Nouvelle note") }, modifier = Modifier.fillMaxWidth())
                Button(
                    onClick = {
                        if (content.isNotBlank()) {
                            onAddNote(title, content)
                            title = ""
                            content = ""
                        }
                    },
                    enabled = content.isNotBlank(),
                    shape = CircleShape,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(Icons.Outlined.Add, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Ajouter la note")
                }
                notes.forEach { n ->
                    StudioCard {
                        if (!n.title.isNullOrBlank()) Text(n.title, style = MaterialTheme.typography.titleSmall)
                        Text(n.content, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Fermer") } }
    )
}
