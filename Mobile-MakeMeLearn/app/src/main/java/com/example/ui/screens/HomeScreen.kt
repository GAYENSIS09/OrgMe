package com.example.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.CalendarToday
import androidx.compose.material.icons.outlined.Description
import androidx.compose.material.icons.outlined.Flag
import androidx.compose.material.icons.outlined.NotificationsActive
import androidx.compose.material.icons.outlined.Route
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import com.example.R
import com.example.data.model.NotificationRead
import com.example.ui.components.ApprovalBannerCard
import com.example.ui.components.AnimatedStudyArcGauge
import com.example.ui.components.ChronoFocusDial
import com.example.ui.components.StudyActivityHeatmap
import com.example.ui.components.WeeklyStudyBarsChart
import com.example.ui.components.dailyMinutesForLastDays
import com.example.ui.components.studyWeekSnapshot
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import com.example.ui.components.activityTypeLabel
import com.example.ui.components.EditorialKicker
import com.example.ui.components.EditorialPill
import com.example.ui.components.EditorialPillTone
import com.example.ui.components.EditorialSectionLabel
import com.example.ui.components.EmptyStudioState
import com.example.ui.components.eventKindLabel
import com.example.ui.components.eventStatusLabel
import com.example.ui.components.formatApiTime
import com.example.ui.components.formatEventTimeRange
import com.example.ui.components.goalDomainLabel
import com.example.ui.components.goalStatusLabel
import com.example.ui.components.parseApiDateTime
import com.example.ui.components.MakeMeLearnLogoMark
import com.example.ui.components.OverlappingFeatureCard
import com.example.ui.components.SectionHeader
import com.example.ui.components.WindowWidthTier
import com.example.ui.state.MainDestination
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft
import com.example.ui.theme.Danger
import com.example.ui.theme.Faint
import com.example.ui.theme.Line
import com.example.ui.theme.LineStrong
import com.example.ui.theme.Muted
import com.example.ui.theme.PaperDeep
import com.example.ui.theme.Sage
import com.example.ui.theme.SageSoft
import com.example.ui.theme.Warn
import com.example.ui.theme.WarnSoft
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.temporal.WeekFields
import java.time.temporal.TemporalAdjusters
import java.time.format.DateTimeFormatter
import java.util.Locale

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun HomeScreen(
    state: MakeMeLearnUiState,
    widthTier: WindowWidthTier,
    onNavigate: (MainDestination) -> Unit,
    onMarkNotificationRead: (String) -> Unit,
    onOpenNotification: (NotificationRead) -> Unit,
    onDecideApproval: (String, Boolean) -> Unit,
    onQuickAskAssistant: (String) -> Unit,
    onSprintCompleted: () -> Unit,
    modifier: Modifier = Modifier
) {
    val isWide = widthTier != WindowWidthTier.Compact
    val accentInk = Accent
    val pendingApprovals = remember(state.approvals) {
        state.approvals.filter { it.status.equals("pending", ignoreCase = true) }
    }
    val today = LocalDate.now()
    val frenchLocale = remember { Locale.forLanguageTag("fr-FR") }
    val dayOfMonth = today.dayOfMonth
    val monthLabel = today.format(DateTimeFormatter.ofPattern("MMM", frenchLocale))
        .replaceFirstChar { it.uppercase(frenchLocale) }
    val dayName = today.format(DateTimeFormatter.ofPattern("EEEE", frenchLocale))
        .replaceFirstChar { it.uppercase(frenchLocale) }
    val weekNumber = today.get(WeekFields.ISO.weekOfWeekBasedYear())
    val weekStart = today.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))
    val weekEnd = weekStart.plusDays(6)
    val weeklyScheduledCount = remember(state.calendarEvents, weekStart) {
        state.calendarEvents.count { event ->
            val eventDate = parseApiDateTime(event.effectiveStart, event.timezone)?.toLocalDate()
            !event.status.equals("cancelled", ignoreCase = true) &&
                eventDate != null && !eventDate.isBefore(weekStart) && !eventDate.isAfter(weekEnd)
        }
    }
    val weekSnapshot = remember(state.calendarEvents, state.preferences.weeklyGoalMinutes) {
        studyWeekSnapshot(
            events = state.calendarEvents,
            weeklyGoalMinutes = state.preferences.weeklyGoalMinutes
        )
    }
    val heatmapMinutes = remember(state.calendarEvents) {
        dailyMinutesForLastDays(state.calendarEvents, days = 56)
    }

    val horizontalPad = if (widthTier == WindowWidthTier.Compact) 18.dp else 28.dp

    Box(
        modifier = modifier.fillMaxSize(),
        contentAlignment = Alignment.TopCenter
    ) {
    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .widthIn(max = 1140.dp),
        contentPadding = PaddingValues(horizontal = horizontalPad, vertical = 20.dp),
        verticalArrangement = Arrangement.spacedBy(24.dp)
    ) {
        // 01. Editorial Masthead
        item {
            Column(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        MakeMeLearnLogoMark(size = 36.dp)
                        Column {
                            EditorialKicker("ATELIER D'ÉTUDE")
                            Text(
                                text = "MakeMeLearn",
                                style = MaterialTheme.typography.titleLarge,
                                color = MaterialTheme.colorScheme.onBackground
                            )
                        }
                    }
                }
                Spacer(Modifier.height(12.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.Top
                ) {
                    Column {
                        Text(
                            text = "$dayOfMonth $monthLabel",
                            style = MaterialTheme.typography.displayMedium,
                            color = MaterialTheme.colorScheme.onBackground,
                            modifier = Modifier.semantics { heading() }
                        )
                        Text(
                            text = dayName,
                            style = MaterialTheme.typography.headlineSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                    Column(horizontalAlignment = Alignment.End) {
                        Surface(
                            shape = CircleShape,
                            color = MaterialTheme.colorScheme.surfaceContainerLowest,
                            border = BorderStroke(1.dp, LineStrong)
                        ) {
                            Text(
                                text = "Semaine $weekNumber",
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.onSurface,
                                modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)
                            )
                        }
                        Spacer(Modifier.height(8.dp))
                        Text(
                            text = weeklyScheduledCount.toString(),
                            style = MaterialTheme.typography.headlineMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Text(
                            text = "séances planifiées cette semaine",
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted
                        )
                    }
                }
                Spacer(Modifier.height(14.dp))
                HorizontalDivider(color = Line)
                Spacer(Modifier.height(16.dp))

                Text(
                    text = buildAnnotatedString {
                        append("Apprendre avec ")
                        withStyle(SpanStyle(fontStyle = FontStyle.Italic, color = accentInk)) {
                            append("cadence")
                        }
                        append(" et clarté.")
                    },
                    style = MaterialTheme.typography.displaySmall,
                    color = MaterialTheme.colorScheme.onBackground,
                    modifier = Modifier.semantics { heading() }
                )
                Spacer(Modifier.height(8.dp))
                Text(
                    text = if (state.serverConfig.userName.isNotBlank()) {
                        "Carnet de ${state.serverConfig.userName} : visualisez votre élan, pilotez vos séances et dialoguez avec vos agents."
                    } else {
                        "Visualisez votre élan d'étude, pilotez votre emploi du temps et dialoguez avec vos agents."
                    },
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.height(14.dp))
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Button(
                        onClick = { onNavigate(MainDestination.ASSISTANT) },
                        shape = CircleShape,
                        contentPadding = PaddingValues(horizontal = 20.dp, vertical = 12.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = MaterialTheme.colorScheme.primary,
                            contentColor = MaterialTheme.colorScheme.onPrimary
                        ),
                        modifier = Modifier.testTag("hero_assistant_cta")
                    ) {
                        Text(stringResource(R.string.ask_assistant_cta))
                        Spacer(Modifier.width(8.dp))
                        Icon(
                            imageVector = Icons.AutoMirrored.Filled.ArrowForward,
                            contentDescription = null,
                            modifier = Modifier.size(16.dp)
                        )
                    }
                    OutlinedButton(
                        onClick = { onQuickAskAssistant("Génère un parcours d'apprentissage et planifie mes prochaines séances.") },
                        shape = CircleShape,
                        border = BorderStroke(1.dp, LineStrong),
                        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 12.dp),
                        modifier = Modifier.testTag("quick_action_roadmap")
                    ) {
                        Icon(Icons.Outlined.Route, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("Générer une roadmap")
                    }
                }
            }
        }

        // Focus timer
        item {
            ChronoFocusDial(onSprintCompleted = onSprintCompleted)
        }

        // Weekly study dashboard — real calendar data, no decorative sample values.
        item {
            if (isWide) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(20.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    AnimatedStudyArcGauge(
                        completedMinutes = weekSnapshot.completedMinutes,
                        goalMinutes = state.preferences.weeklyGoalMinutes,
                        goalsCount = state.goals.count { it.status != "completed" },
                        eventsCount = weekSnapshot.scheduledCount,
                        modifier = Modifier.weight(1f)
                    )
                    WeeklyStudyBarsChart(
                        snapshot = weekSnapshot,
                        modifier = Modifier.weight(1f)
                    )
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(20.dp)) {
                    AnimatedStudyArcGauge(
                        completedMinutes = weekSnapshot.completedMinutes,
                        goalMinutes = state.preferences.weeklyGoalMinutes,
                        goalsCount = state.goals.count { it.status != "completed" },
                        eventsCount = weekSnapshot.scheduledCount
                    )
                    WeeklyStudyBarsChart(snapshot = weekSnapshot)
                }
            }
        }

        // Consistency over the last two months.
        item {
            StudyActivityHeatmap(
                dailyMinutes = heatmapMinutes,
                todayIndex = weekSnapshot.todayIndex
            )
        }

        // Overlapping Asymmetric Studio Cards Carousel
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                EditorialSectionLabel("02 • Espaces d'atelier")
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    OverlappingFeatureCard(
                        title = "Objectifs",
                        subtitle = "Parcours et jalons actifs",
                        metric = "${state.goals.size}",
                        metricUnit = "actifs",
                        icon = Icons.Outlined.Flag,
                        containerColor = MaterialTheme.colorScheme.primaryContainer,
                        accentColor = MaterialTheme.colorScheme.onPrimaryContainer,
                        onClick = { onNavigate(MainDestination.LEARNING) },
                        modifier = Modifier.testTag("quick_action_goal")
                    )
                    OverlappingFeatureCard(
                        title = "Emploi du temps",
                        subtitle = "Grille horaire & .ICS",
                        metric = "${state.calendarEvents.size}",
                        metricUnit = "séances",
                        icon = Icons.Outlined.CalendarToday,
                        containerColor = MaterialTheme.colorScheme.secondaryContainer,
                        accentColor = MaterialTheme.colorScheme.onSecondaryContainer,
                        onClick = { onNavigate(MainDestination.PLANNING) }
                    )
                    OverlappingFeatureCard(
                        title = "Documents",
                        subtitle = "PDF, notes & analyse IA",
                        metric = "${state.resources.size}",
                        metricUnit = "fichiers",
                        icon = Icons.Outlined.Description,
                        containerColor = MaterialTheme.colorScheme.tertiaryContainer,
                        accentColor = MaterialTheme.colorScheme.onTertiaryContainer,
                        onClick = { onNavigate(MainDestination.LEARNING) },
                        modifier = Modifier.testTag("quick_action_upload")
                    )
                    OverlappingFeatureCard(
                        title = "Assistant",
                        subtitle = "Agents & flux SSE",
                        metric = "${state.agents.size}",
                        metricUnit = "agents",
                        icon = Icons.Outlined.AutoAwesome,
                        containerColor = MaterialTheme.colorScheme.primaryContainer,
                        accentColor = MaterialTheme.colorScheme.onPrimaryContainer,
                        onClick = { onNavigate(MainDestination.ASSISTANT) }
                    )
                }
            }
        }

        // Pending Agent Decisions (Before / After Split)
        if (pendingApprovals.isNotEmpty()) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    HorizontalDivider(color = Line)
                    pendingApprovals.take(2).forEach { approval ->
                        ApprovalBannerCard(
                            approval = approval,
                            onApprove = { onDecideApproval(approval.effectiveId, true) },
                            onReject = { onDecideApproval(approval.effectiveId, false) }
                        )
                    }
                }
            }
        }

        // Responsive Split Columns: Agenda + Notifications / Goals + Evaluation
        item {
            if (isWide) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(24.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Column(
                        modifier = Modifier.weight(1f),
                        verticalArrangement = Arrangement.spacedBy(22.dp)
                    ) {
                        EditorialAgendaSection(state, onNavigate)
                        NotificationsEditorialSection(
                            state.notifications.filter { it.readAt == null },
                            state.unreadNotificationCount,
                            onMarkNotificationRead,
                            onOpenNotification
                        )
                    }
                    Column(
                        modifier = Modifier.weight(1f),
                        verticalArrangement = Arrangement.spacedBy(22.dp)
                    ) {
                        GoalsEditorialSection(state, onNavigate)
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(22.dp)) {
                    EditorialAgendaSection(state, onNavigate)
                    GoalsEditorialSection(state, onNavigate)
                    NotificationsEditorialSection(
                        state.notifications.filter { it.readAt == null },
                        state.unreadNotificationCount,
                        onMarkNotificationRead,
                        onOpenNotification
                    )
                }
            }
        }
    }
    }
}

@Composable
private fun EditorialAgendaSection(
    state: MakeMeLearnUiState,
    onNavigate: (MainDestination) -> Unit
) {
    val todayIso = LocalDate.now().toString()
    val todayEvents = remember(state.calendarEvents, todayIso) {
        state.calendarEvents
            .filter { parseApiDateTime(it.effectiveStart, it.timezone)?.toLocalDate()?.toString() == todayIso }
            .sortedBy { parseApiDateTime(it.effectiveStart, it.timezone) }
    }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        SectionHeader(
            title = "Agenda du jour",
            icon = Icons.Outlined.CalendarToday,
            actionLabel = "Grille horaire",
            onAction = { onNavigate(MainDestination.PLANNING) }
        )
        if (todayEvents.isEmpty()) {
            EmptyStudioState(
                icon = Icons.Outlined.CalendarToday,
                title = "Aucune séance planifiée",
                description = stringResource(R.string.no_events),
                actionLabel = "Ouvrir l'emploi du temps",
                onAction = { onNavigate(MainDestination.PLANNING) }
            )
        } else {
            todayEvents.take(4).forEach { ev ->
                val isDone = ev.activity?.status.equals("completed_by_user", ignoreCase = true)
                val eventStart = parseApiDateTime(ev.effectiveStart, ev.timezone)
                val eventEnd = parseApiDateTime(ev.effectiveEnd, ev.timezone)
                val isCurrent = !isDone && eventStart != null && eventEnd != null &&
                    !java.time.ZonedDateTime.now(eventStart.zone).isBefore(eventStart) &&
                    java.time.ZonedDateTime.now(eventEnd.zone).isBefore(eventEnd)
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onNavigate(MainDestination.PLANNING) }
                        .padding(vertical = 12.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Text(
                        text = formatApiTime(ev.effectiveStart, ev.timezone),
                        style = MaterialTheme.typography.labelLarge,
                        color = if (isCurrent) Accent else Muted,
                        modifier = Modifier.width(56.dp)
                    )
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = ev.title,
                            style = MaterialTheme.typography.titleSmall,
                            color = if (isCurrent) Accent else MaterialTheme.colorScheme.onSurface,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = formatEventTimeRange(ev),
                            style = MaterialTheme.typography.labelSmall,
                            color = Muted
                        )
                        Text(
                            text = ev.activity?.let {
                                "${activityTypeLabel(it.effectiveType)} · ${it.effectiveDuration} min" +
                                    it.effectiveResources.size.takeIf { count -> count > 0 }?.let { count ->
                                        " · $count ressource${if (count > 1) "s" else ""}"
                                    }.orEmpty()
                            } ?: eventKindLabel(ev.kind),
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Spacer(Modifier.width(8.dp))
                    EditorialPill(
                        text = when {
                            isDone -> "Terminé"
                            isCurrent -> "En cours"
                            else -> eventStatusLabel(ev.status)
                        },
                        tone = when {
                            isDone -> EditorialPillTone.Ok
                            isCurrent -> EditorialPillTone.Accent
                            else -> EditorialPillTone.Muted
                        }
                    )
                }
                HorizontalDivider(color = Line)
            }
        }
    }
}

@Composable
private fun GoalsEditorialSection(
    state: MakeMeLearnUiState,
    onNavigate: (MainDestination) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        SectionHeader(
            title = "Objectifs en cours",
            icon = Icons.Outlined.Flag,
            actionLabel = "Parcours",
            onAction = { onNavigate(MainDestination.LEARNING) }
        )
        if (state.goals.isEmpty()) {
            EmptyStudioState(
                icon = Icons.Outlined.Flag,
                title = "Aucun objectif actif",
                description = stringResource(R.string.no_goals),
                actionLabel = "Créer un objectif",
                onAction = { onNavigate(MainDestination.LEARNING) }
            )
        } else {
            state.goals.take(4).forEach { goal ->
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onNavigate(MainDestination.LEARNING) }
                        .padding(vertical = 10.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = goal.title,
                            style = MaterialTheme.typography.titleSmall,
                            color = MaterialTheme.colorScheme.onSurface,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Spacer(Modifier.width(8.dp))
                        EditorialPill(
                            text = goalStatusLabel(goal.status),
                            tone = if (goal.status == "completed") EditorialPillTone.Ok else EditorialPillTone.Muted
                        )
                    }
                    Spacer(Modifier.height(6.dp))
                    Text(
                        text = "${goalDomainLabel(goal.domain)} • ${goalStatusLabel(goal.status)}",
                        style = MaterialTheme.typography.bodySmall,
                        color = Muted
                    )
                }
                HorizontalDivider(color = Line)
            }
        }
    }
}

@Composable
private fun NotificationsEditorialSection(
    notifications: List<com.example.data.model.NotificationRead>,
    unreadCount: Int,
    onMarkRead: (String) -> Unit,
    onOpenNotification: (NotificationRead) -> Unit
) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        SectionHeader(
            title = "${stringResource(R.string.notifications_title)} ($unreadCount)",
            icon = Icons.Outlined.NotificationsActive
        )
        if (notifications.isEmpty()) {
            Text(
                text = stringResource(R.string.no_notifications),
                style = MaterialTheme.typography.bodySmall,
                color = Muted,
                modifier = Modifier.padding(vertical = 8.dp)
            )
        } else {
            notifications.forEach { notif ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 10.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            notif.title,
                            style = MaterialTheme.typography.titleSmall,
                            modifier = Modifier.clickable { onOpenNotification(notif) }
                        )
                        if (notif.displayBody.isNotBlank()) {
                            Text(
                                notif.displayBody,
                                style = MaterialTheme.typography.bodySmall,
                                color = Muted,
                                modifier = Modifier.clickable { onOpenNotification(notif) }
                            )
                        }
                    }
                    if (!notif.isRead) {
                        TextButton(onClick = { onMarkRead(notif.id) }) {
                            Text("Marquer lu", color = Accent, fontWeight = FontWeight.SemiBold)
                        }
                    } else {
                        Text("Lu", color = Muted, style = MaterialTheme.typography.labelSmall)
                    }
                }
                HorizontalDivider(color = Line)
            }
        }
    }
}
