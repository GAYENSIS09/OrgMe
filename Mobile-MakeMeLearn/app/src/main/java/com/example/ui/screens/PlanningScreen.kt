package com.example.ui.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.GridView
import androidx.compose.material.icons.outlined.History
import androidx.compose.material.icons.outlined.Link
import androidx.compose.material.icons.outlined.LinkOff
import androidx.compose.material.icons.outlined.Sync
import androidx.compose.material.icons.outlined.UploadFile
import androidx.compose.material.icons.outlined.ViewAgenda
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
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
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.example.R
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import com.example.ui.components.EditorialKicker
import com.example.ui.components.EditorialPill
import com.example.ui.components.EditorialPillTone
import com.example.ui.components.DateSelectorField
import com.example.ui.components.EmptyStudioState
import com.example.ui.components.SectionHeader
import com.example.ui.components.StudioCard
import com.example.ui.components.StudyCompositionDonut
import com.example.ui.components.TimeSelectorField
import com.example.ui.components.VisualTimetableView
import com.example.ui.components.WeeklyStudyBarsChart
import com.example.ui.components.WindowWidthTier
import com.example.ui.components.activityTypeLabel
import com.example.ui.components.eventKindLabel
import com.example.ui.components.eventKindSlices
import com.example.ui.components.eventStatusLabel
import com.example.ui.components.formatApiDate
import com.example.ui.components.formatEventTimeRange
import com.example.ui.components.parseApiDateTime
import com.example.ui.components.studyWeekSnapshot
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Accent
import com.example.ui.theme.Danger
import com.example.ui.theme.Line
import com.example.ui.theme.LineStrong
import com.example.ui.theme.Muted
import com.example.ui.theme.Sage
import java.time.LocalDateTime
import java.time.ZoneId

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PlanningScreen(
    state: MakeMeLearnUiState,
    widthTier: WindowWidthTier,
    onCreateEvent: (title: String, startAt: String, endAt: String, kind: String, timezone: String) -> Unit,
    onScheduleRoadmap: (String) -> Unit,
    onExportIcs: () -> Unit,
    onDismissIcsPreview: () -> Unit,
    onImportIcsUri: (Uri) -> Unit,
    onUpsertCredentials: (provider: String, clientId: String, clientSecret: String, redirectUri: String) -> Unit,
    onConnectCalendar: (provider: String, redirectUri: String?) -> Unit,
    onSubmitOAuthCallback: (provider: String, code: String, state: String) -> Unit,
    onDismissPendingAuth: () -> Unit,
    onSyncCalendar: (String) -> Unit,
    onDisconnectCalendar: (String) -> Unit,
    onOpenResource: (String) -> Unit,
    onOpenLink: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    var selectedTab by remember { mutableIntStateOf(0) }
    var useGridView by remember(widthTier) {
        mutableStateOf(widthTier != WindowWidthTier.Compact)
    }
    var eventFilter by remember { mutableStateOf("all") }
    var showAddEventDialog by remember { mutableStateOf(false) }
    var showCredsDialogFor by remember { mutableStateOf<String?>(null) }
    var inspectedEvent by remember { mutableStateOf<com.example.data.model.CalendarEventRead?>(null) }

    val filteredEvents = remember(state.calendarEvents, eventFilter) {
        val matchingEvents = when (eventFilter) {
            "fixed", "flexible", "buffer", "locked" ->
                state.calendarEvents.filter { it.kind.equals(eventFilter, ignoreCase = true) }
            else -> state.calendarEvents
        }
        matchingEvents.sortedBy { parseApiDateTime(it.effectiveStart, it.timezone) }
    }
    val weekSnapshot = remember(state.calendarEvents, state.preferences.weeklyGoalMinutes) {
        studyWeekSnapshot(
            events = state.calendarEvents,
            weeklyGoalMinutes = state.preferences.weeklyGoalMinutes
        )
    }
    val kindSlices = remember(state.calendarEvents) { eventKindSlices(state.calendarEvents) }

    val icsPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri != null) onImportIcsUri(uri)
    }

    if (widthTier != WindowWidthTier.Compact) {
        Row(
            modifier = modifier
                .fillMaxSize()
                .padding(20.dp),
            horizontalArrangement = Arrangement.spacedBy(24.dp)
        ) {
            LazyColumn(
                modifier = Modifier.weight(1.3f),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                item {
                    EditorialKicker("EMPLOI DU TEMPS VISUEL")
                    Text(
                        "Grille & Créneaux",
                        style = MaterialTheme.typography.displaySmall,
                        modifier = Modifier.semantics { heading() }
                    )
                    Spacer(Modifier.height(10.dp))
                    SectionHeader(
                        title = "Emploi du temps (${filteredEvents.size})",
                        icon = Icons.Outlined.CalendarMonth,
                        actionLabel = "+ Séance",
                        onAction = { showAddEventDialog = true }
                    )
                    Spacer(Modifier.height(8.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(
                            modifier = Modifier
                                .weight(1f)
                                .horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            listOf(
                                "all" to "Toutes",
                                "fixed" to "Fixe",
                                "flexible" to "Flexible",
                                "buffer" to "Pause",
                                "locked" to "Verrouillé"
                            ).forEach { (k, lbl) ->
                                FilterChip(selected = eventFilter == k, onClick = { eventFilter = k }, label = { Text(lbl, maxLines = 1) })
                            }
                        }
                        Row {
                            IconButton(onClick = { useGridView = true }) {
                                Icon(Icons.Outlined.GridView, contentDescription = "Grille horaire", tint = if (useGridView) Accent else Muted)
                            }
                            IconButton(onClick = { useGridView = false }) {
                                Icon(Icons.Outlined.ViewAgenda, contentDescription = "Liste", tint = if (!useGridView) Accent else Muted)
                            }
                        }
                    }
                }
                item {
                    WeeklyStudyBarsChart(
                        snapshot = weekSnapshot,
                        kicker = "Charge",
                        title = "Semaine planifiée"
                    )
                }
                if (useGridView) {
                    item {
                        VisualTimetableView(
                            events = filteredEvents,
                            onAddEventClick = { showAddEventDialog = true },
                            onEventClick = { inspectedEvent = it }
                        )
                    }
                } else if (filteredEvents.isEmpty()) {
                    item {
                        EmptyStudioState(
                            icon = Icons.Outlined.CalendarMonth,
                            title = "Aucune séance",
                            description = stringResource(R.string.no_events),
                            actionLabel = "Créer une séance",
                            onAction = { showAddEventDialog = true }
                        )
                    }
                } else {
                    items(filteredEvents) { ev ->
                        EditorialSlotRow(ev) { inspectedEvent = ev }
                    }
                }
                if (state.calendarRevisions.isNotEmpty()) {
                    item {
                        Spacer(Modifier.height(10.dp))
                        SectionHeader(title = "Révisions de planning", icon = Icons.Outlined.History)
                    }
                    items(state.calendarRevisions) { rev ->
                        Column(modifier = Modifier.padding(vertical = 8.dp)) {
                            Text(rev.reason, style = MaterialTheme.typography.titleSmall)
                            rev.summary?.takeIf { it.isNotBlank() }?.let {
                                Text(it, style = MaterialTheme.typography.bodySmall, color = Muted)
                            }
                            Spacer(Modifier.height(8.dp))
                            HorizontalDivider(color = Line)
                        }
                    }
                }
            }

            LazyColumn(
                modifier = Modifier.weight(0.85f),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                item {
                    StudyCompositionDonut(
                        slices = kindSlices,
                        centerValue = "${kindSlices.sumOf { it.value.toInt() }}",
                        centerLabel = "séances",
                        kicker = "Nature",
                        title = "Types de séances"
                    )
                }
                item {
                    PlanningToolsColumn(
                        state = state,
                        onScheduleRoadmap = onScheduleRoadmap,
                        onExportIcs = onExportIcs,
                        onImportIcs = { icsPickerLauncher.launch(arrayOf("text/calendar", "*/*")) },
                        onOpenCredsDialog = { showCredsDialogFor = it },
                        onConnectCalendar = onConnectCalendar,
                        onSyncCalendar = onSyncCalendar,
                        onDisconnectCalendar = onDisconnectCalendar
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
                Tab(selected = selectedTab == 0, onClick = { selectedTab = 0 }, text = { Text("Emploi du temps") })
                Tab(selected = selectedTab == 1, onClick = { selectedTab = 1 }, text = { Text("Révisions") })
                Tab(selected = selectedTab == 2, onClick = { selectedTab = 2 }, text = { Text("Sync & ICS") })
            }
            when (selectedTab) {
                0 -> LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(horizontal = 18.dp, vertical = 20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    item {
                        EditorialKicker("EMPLOI DU TEMPS VISUEL")
                        Text(
                        "Grille & Créneaux",
                        style = MaterialTheme.typography.displaySmall,
                        modifier = Modifier.semantics { heading() }
                    )
                        Spacer(Modifier.height(10.dp))
                        SectionHeader(
                            title = "Séances (${filteredEvents.size})",
                            icon = Icons.Outlined.CalendarMonth,
                            actionLabel = "+ Séance",
                            onAction = { showAddEventDialog = true }
                        )
                        Spacer(Modifier.height(6.dp))
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Row(
                                modifier = Modifier
                                    .weight(1f)
                                    .horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                listOf(
                                    "all" to "Toutes",
                                    "fixed" to "Fixe",
                                    "flexible" to "Flexible",
                                    "buffer" to "Pause",
                                    "locked" to "Verrouillé"
                                ).forEach { (k, lbl) ->
                                    FilterChip(selected = eventFilter == k, onClick = { eventFilter = k }, label = { Text(lbl, maxLines = 1) })
                                }
                            }
                            Row {
                                IconButton(onClick = { useGridView = true }) {
                                    Icon(Icons.Outlined.GridView, contentDescription = "Grille horaire", tint = if (useGridView) Accent else Muted)
                                }
                                IconButton(onClick = { useGridView = false }) {
                                    Icon(Icons.Outlined.ViewAgenda, contentDescription = "Liste", tint = if (!useGridView) Accent else Muted)
                                }
                            }
                        }
                    }
                    item {
                        WeeklyStudyBarsChart(
                            snapshot = weekSnapshot,
                            kicker = "Charge",
                            title = "Semaine planifiée"
                        )
                    }
                    item {
                        StudyCompositionDonut(
                            slices = kindSlices,
                            centerValue = "${state.calendarEvents.size}",
                            centerLabel = "séances",
                            kicker = "Nature",
                            title = "Types de séances"
                        )
                    }
                    if (useGridView) {
                        item {
                            VisualTimetableView(
                                events = filteredEvents,
                                onAddEventClick = { showAddEventDialog = true },
                                onEventClick = { inspectedEvent = it }
                            )
                        }
                    } else if (filteredEvents.isEmpty()) {
                        item {
                            EmptyStudioState(
                                icon = Icons.Outlined.CalendarMonth,
                                title = "Agenda vide",
                                description = stringResource(R.string.no_events),
                                actionLabel = "Ajouter une séance",
                                onAction = { showAddEventDialog = true }
                            )
                        }
                    } else {
                        items(filteredEvents) { ev ->
                            EditorialSlotRow(ev) { inspectedEvent = ev }
                        }
                    }
                }
                1 -> LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(horizontal = 24.dp, vertical = 20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    if (state.calendarRevisions.isEmpty()) {
                        item {
                            EmptyStudioState(
                                icon = Icons.Outlined.History,
                                title = "Aucune révision",
                                description = "Les replanifications intelligentes apparaîtront ici."
                            )
                        }
                    } else {
                        items(state.calendarRevisions) { rev ->
                            Column(modifier = Modifier.padding(vertical = 8.dp)) {
                                Text(rev.reason, style = MaterialTheme.typography.titleSmall)
                                Text(rev.summary ?: rev.label, style = MaterialTheme.typography.bodySmall, color = Muted)
                                Spacer(Modifier.height(8.dp))
                                HorizontalDivider(color = Line)
                            }
                        }
                    }
                }
                else -> LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(horizontal = 24.dp, vertical = 20.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    item {
                        PlanningToolsColumn(
                            state = state,
                            onScheduleRoadmap = onScheduleRoadmap,
                            onExportIcs = onExportIcs,
                            onImportIcs = { icsPickerLauncher.launch(arrayOf("text/calendar", "*/*")) },
                            onOpenCredsDialog = { showCredsDialogFor = it },
                            onConnectCalendar = onConnectCalendar,
                            onSyncCalendar = onSyncCalendar,
                            onDisconnectCalendar = onDisconnectCalendar
                        )
                    }
                }
            }
        }
    }

    if (showAddEventDialog) {
        AddCalendarEventDialog(
            onDismiss = { showAddEventDialog = false },
            onConfirm = { t, s, e, k, timezone ->
                onCreateEvent(t, s, e, k, timezone)
                showAddEventDialog = false
            }
        )
    }

    inspectedEvent?.let { event ->
        CalendarEventDetailsDialog(
            event = event,
            resources = state.resources,
            onDismiss = { inspectedEvent = null },
            onOpenResource = onOpenResource,
            onOpenLink = onOpenLink
        )
    }

    state.exportedIcsPreview?.let { ics ->
        AlertDialog(
            onDismissRequest = onDismissIcsPreview,
            title = { Text("Export .ICS", style = MaterialTheme.typography.headlineSmall) },
            text = { Text(ics.take(1500), style = MaterialTheme.typography.bodySmall) },
            confirmButton = { TextButton(onClick = onDismissIcsPreview) { Text("Fermer") } }
        )
    }

    showCredsDialogFor?.let { provider ->
        CalendarCredentialsDialog(
            provider = provider,
            onDismiss = { showCredsDialogFor = null },
            onSave = { cid, csec, redir ->
                onUpsertCredentials(provider, cid, csec, redir)
                showCredsDialogFor = null
            }
        )
    }

    state.pendingCalendarAuth?.let { auth ->
        var code by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = onDismissPendingAuth,
            title = { Text("Callback OAuth ${auth.provider}", style = MaterialTheme.typography.headlineSmall) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (!auth.authUrl.isNullOrBlank()) {
                        Text("URL OAuth: ${auth.authUrl}", style = MaterialTheme.typography.bodySmall)
                    }
                    OutlinedTextField(
                        value = code,
                        onValueChange = { code = it },
                        label = { Text("Code d'autorisation") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            },
            confirmButton = {
                Button(onClick = { onSubmitOAuthCallback(auth.provider, code, auth.state) }, shape = CircleShape) {
                    Text("Valider")
                }
            },
            dismissButton = {
                TextButton(onClick = onDismissPendingAuth) { Text("Annuler") }
            }
        )
    }
}

@Composable
private fun EditorialSlotRow(
    ev: com.example.data.model.CalendarEventRead,
    onClick: () -> Unit
) {
    val activity = ev.activity
    val isComplete = activity?.status == "completed_by_user"
    StudioCard(onClick = onClick) {
        Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text(
                text = formatApiDate(ev.effectiveStart, ev.timezone),
                style = MaterialTheme.typography.labelMedium,
                color = Accent
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    ev.title,
                    style = MaterialTheme.typography.titleSmall,
                    modifier = Modifier.weight(1f)
                )
                Spacer(Modifier.width(8.dp))
                EditorialPill(
                    text = if (isComplete) "Terminé" else eventStatusLabel(ev.status),
                    tone = if (isComplete || ev.status == "completed") EditorialPillTone.Ok else EditorialPillTone.Muted
                )
            }
            Text(
                formatEventTimeRange(ev),
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurface
            )
            activity?.let {
                val resourceCount = it.effectiveResources.size
                Text(
                    "${activityTypeLabel(it.effectiveType)} · ${it.effectiveDuration} min" +
                        if (resourceCount > 0) " · $resourceCount ressource${if (resourceCount > 1) "s" else ""}" else "",
                    style = MaterialTheme.typography.bodySmall,
                    color = Muted
                )
            }
            EditorialPill(
                text = eventKindLabel(ev.kind),
                tone = EditorialPillTone.Accent
            )
        }
    }
}

@Composable
private fun CalendarEventDetailsDialog(
    event: com.example.data.model.CalendarEventRead,
    resources: List<com.example.data.model.ResourceRead>,
    onDismiss: () -> Unit,
    onOpenResource: (String) -> Unit,
    onOpenLink: (String) -> Unit
) {
    val activityResources = event.activity?.effectiveResources.orEmpty()
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(event.title, style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(
                modifier = Modifier
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                EditorialPill(
                    text = eventKindLabel(event.kind),
                    tone = EditorialPillTone.Accent
                )
                Text(
                    "Créneau : ${formatApiDate(event.effectiveStart, event.timezone)} · ${formatEventTimeRange(event)}",
                    style = MaterialTheme.typography.bodySmall,
                    color = Muted
                )
                event.activity?.let { activity ->
                    Text(
                        "${activityTypeLabel(activity.effectiveType)} • ${activity.effectiveDuration} min",
                        style = MaterialTheme.typography.bodySmall,
                        color = Muted
                    )
                    activity.objectives.forEach { objective ->
                        Text("• $objective", style = MaterialTheme.typography.bodySmall)
                    }
                }
                Text("Statut : ${eventStatusLabel(event.status)}", style = MaterialTheme.typography.bodySmall)
                HorizontalDivider(color = Line)
                Text("Ressources de l’activité", style = MaterialTheme.typography.titleSmall)
                if (activityResources.isEmpty()) {
                    Text(
                        "Aucune ressource n’a été associée à cette activité.",
                        style = MaterialTheme.typography.bodySmall,
                        color = Muted
                    )
                } else {
                    activityResources.forEach { resource ->
                        val libraryItem = resource.resourceId?.let { id ->
                            resources.firstOrNull { it.id == id }
                        }
                        Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(
                                resource.title?.takeIf { it.isNotBlank() }
                                    ?: libraryItem?.displayTitle
                                    ?: resource.kind
                                    ?: "Ressource",
                                style = MaterialTheme.typography.titleSmall
                            )
                            resource.description?.takeIf { it.isNotBlank() }?.let {
                                Text(it, style = MaterialTheme.typography.bodySmall, color = Muted)
                            }
                            resource.rationale?.takeIf { it.isNotBlank() }?.let {
                                Text("Pourquoi : $it", style = MaterialTheme.typography.bodySmall, color = Muted)
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                resource.resourceId?.let { resourceId ->
                                    TextButton(onClick = { onOpenResource(resourceId) }) {
                                        Text("Ouvrir le fichier")
                                    }
                                }
                                resource.url?.let { url ->
                                    TextButton(onClick = { onOpenLink(url) }) {
                                        Icon(Icons.Outlined.Link, contentDescription = null)
                                        Spacer(Modifier.width(4.dp))
                                        Text("Ouvrir le lien")
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) { Text("Fermer") }
        }
    )
}

@Composable
private fun PlanningToolsColumn(
    state: MakeMeLearnUiState,
    onScheduleRoadmap: (String) -> Unit,
    onExportIcs: () -> Unit,
    onImportIcs: () -> Unit,
    onOpenCredsDialog: (String) -> Unit,
    onConnectCalendar: (String, String?) -> Unit,
    onSyncCalendar: (String) -> Unit,
    onDisconnectCalendar: (String) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        if (state.activeRoadmap != null) {
            StudioCard(accentBorder = true) {
                Text("Planifier la roadmap active", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                Text(state.activeRoadmap.title, style = MaterialTheme.typography.bodySmall, color = Muted)
                Spacer(Modifier.height(10.dp))
                Button(
                    onClick = { onScheduleRoadmap(state.activeRoadmap.id) },
                    shape = CircleShape,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Générer les créneaux")
                }
            }
        }

        StudioCard {
            Text("Fichiers .ICS", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(
                    onClick = onExportIcs,
                    shape = CircleShape,
                    border = BorderStroke(1.dp, LineStrong),
                    modifier = Modifier.weight(1f).testTag("export_ics_button")
                ) {
                    Icon(Icons.Outlined.Download, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Exporter")
                }
                Button(
                    onClick = onImportIcs,
                    shape = CircleShape,
                    modifier = Modifier.weight(1f).testTag("import_ics_button")
                ) {
                    Icon(Icons.Outlined.UploadFile, contentDescription = null, modifier = Modifier.size(16.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("Importer")
                }
            }
        }

        SectionHeader(title = "Connexions externes", icon = Icons.Outlined.Link)

        val providers = if (state.calendarConnections.isNotEmpty()) {
            state.calendarConnections.map { it.provider }
        } else {
            listOf("google", "outlook")
        }

        providers.forEach { provider ->
            val conn = state.calendarConnections.find { it.provider.equals(provider, ignoreCase = true) }
            val connected = conn?.status.equals("connected", ignoreCase = true)
            StudioCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(provider.replaceFirstChar { it.uppercase() }, style = MaterialTheme.typography.titleSmall)
                        Text(
                            text = if (connected) "Connecté (${conn?.accountEmail ?: "OK"})" else "Non connecté",
                            style = MaterialTheme.typography.bodySmall,
                            color = if (connected) Sage else Muted
                        )
                    }
                    Row {
                        IconButton(onClick = { onOpenCredsDialog(provider) }) {
                            Icon(Icons.Outlined.Add, contentDescription = "Identifiants")
                        }
                        if (connected) {
                            IconButton(onClick = { onSyncCalendar(provider) }) {
                                Icon(Icons.Outlined.Sync, contentDescription = "Synchroniser", tint = Sage)
                            }
                            IconButton(onClick = { onDisconnectCalendar(provider) }) {
                                Icon(Icons.Outlined.LinkOff, contentDescription = "Déconnecter", tint = Danger)
                            }
                        } else {
                            TextButton(onClick = { onConnectCalendar(provider, null) }) {
                                Text("Connecter", color = Accent)
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AddCalendarEventDialog(
    onDismiss: () -> Unit,
    onConfirm: (String, String, String, String, String) -> Unit
) {
    var title by remember { mutableStateOf("") }
    val initialStart = remember { LocalDateTime.now().withSecond(0).withNano(0) }
    var startDate by remember { mutableStateOf(initialStart.toLocalDate()) }
    var startTime by remember { mutableStateOf(initialStart.toLocalTime()) }
    var endDate by remember { mutableStateOf(initialStart.plusHours(1).toLocalDate()) }
    var endTime by remember { mutableStateOf(initialStart.plusHours(1).toLocalTime()) }
    var kind by remember { mutableStateOf("flexible") }
    val startDateTime = LocalDateTime.of(startDate, startTime)
    val endDateTime = LocalDateTime.of(endDate, endTime)
    val timezone = remember { ZoneId.systemDefault() }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Nouvelle séance", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(
                modifier = Modifier
                    .heightIn(max = 440.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                OutlinedTextField(value = title, onValueChange = { title = it }, label = { Text("Titre") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    DateSelectorField(
                        label = "Début",
                        selectedDate = startDate,
                        onDateSelected = { selectedDate ->
                            selectedDate?.let {
                                startDate = it
                                if (endDate.isBefore(it)) endDate = it
                            }
                        },
                        modifier = Modifier.weight(1f)
                    )
                    TimeSelectorField(
                        label = "Heure",
                        selectedTime = startTime,
                        onTimeSelected = { startTime = it },
                        modifier = Modifier.weight(0.75f)
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    DateSelectorField(
                        label = "Fin",
                        selectedDate = endDate,
                        onDateSelected = { selectedDate -> selectedDate?.let { endDate = it } },
                        modifier = Modifier.weight(1f)
                    )
                    TimeSelectorField(
                        label = "Heure",
                        selectedTime = endTime,
                        onTimeSelected = { endTime = it },
                        modifier = Modifier.weight(0.75f)
                    )
                }
                if (!endDateTime.isAfter(startDateTime)) {
                    Text(
                        "La fin doit être après le début.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.error
                    )
                }
                Text("Type de créneau", style = MaterialTheme.typography.labelLarge)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    listOf("fixed", "flexible", "buffer", "locked").forEach { eventKind ->
                        FilterChip(
                            selected = kind == eventKind,
                            onClick = { kind = eventKind },
                            label = { Text(eventKindLabel(eventKind)) }
                        )
                    }
                }
            }
        },
        confirmButton = {
            Button(
                onClick = {
                    onConfirm(
                        title.trim(),
                        startDateTime.atZone(timezone).toOffsetDateTime().toString(),
                        endDateTime.atZone(timezone).toOffsetDateTime().toString(),
                        kind,
                        timezone.id
                    )
                },
                enabled = title.isNotBlank() && endDateTime.isAfter(startDateTime),
                shape = CircleShape
            ) { Text("Ajouter") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Annuler") } }
    )
}

@Composable
private fun CalendarCredentialsDialog(
    provider: String,
    onDismiss: () -> Unit,
    onSave: (String, String, String) -> Unit
) {
    var clientId by remember { mutableStateOf("") }
    var clientSecret by remember { mutableStateOf("") }
    var redirectUri by remember { mutableStateOf("") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Identifiants $provider", style = MaterialTheme.typography.headlineSmall) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = clientId, onValueChange = { clientId = it }, label = { Text("Client ID") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = clientSecret, onValueChange = { clientSecret = it }, label = { Text("Client Secret") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = redirectUri, onValueChange = { redirectUri = it }, label = { Text("Redirect URI (optionnel)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            }
        },
        confirmButton = {
            Button(onClick = { onSave(clientId, clientSecret, redirectUri) }, enabled = clientId.isNotBlank() && clientSecret.isNotBlank(), shape = CircleShape) {
                Text("Enregistrer")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Annuler") } }
    )
}
