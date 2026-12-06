package com.example.ui

import android.Manifest
import android.content.Intent
import android.os.Build
import android.net.Uri
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.School
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.ArrowDownward
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.School
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.NavigationRailItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Snackbar
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlinx.coroutines.launch
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.Velocity
import com.example.R
import com.example.notifications.LocalMessageNotifier
import com.example.ui.components.AtelierNavGlyph
import com.example.ui.components.EditorialBottomNavigationBar
import com.example.ui.components.MakeMeLearnLogoMark
import com.example.ui.components.WindowWidthTier
import com.example.ui.components.editorialNotebookLines
import com.example.ui.components.widthTierFor
import com.example.ui.screens.AssistantScreen
import com.example.ui.screens.AuthScreen
import com.example.ui.screens.HomeScreen
import com.example.ui.screens.LearningScreen
import com.example.ui.screens.PlanningScreen
import com.example.ui.screens.ProfileScreen
import com.example.ui.state.MainDestination
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft
import com.example.ui.theme.Faint
import com.example.ui.theme.MakeMeLearnTheme
import com.example.ui.theme.NotebookRuleDark
import com.example.ui.theme.NotebookRuleLight
import com.example.ui.viewmodel.MakeMeLearnViewModel

private data class NavTabItem(
    val destination: MainDestination,
    val labelRes: Int,
    val selectedIcon: ImageVector,
    val unselectedIcon: ImageVector
)

private val railItems = listOf(
    NavTabItem(MainDestination.HOME, R.string.nav_home, Icons.Filled.Home, Icons.Outlined.Home),
    NavTabItem(MainDestination.ASSISTANT, R.string.nav_assistant, Icons.Filled.AutoAwesome, Icons.Outlined.AutoAwesome),
    NavTabItem(MainDestination.PLANNING, R.string.nav_planning, Icons.Filled.CalendarMonth, Icons.Outlined.CalendarMonth),
    NavTabItem(MainDestination.LEARNING, R.string.nav_learning, Icons.Filled.School, Icons.Outlined.School),
    NavTabItem(MainDestination.PROFILE, R.string.nav_profile, Icons.Filled.Person, Icons.Outlined.Person)
)

@Composable
fun MakeMeLearnApp(viewModel: MakeMeLearnViewModel = viewModel()) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    var currentTab by rememberSaveable { mutableStateOf(MainDestination.HOME) }
    val snackbarHostState = remember { SnackbarHostState() }
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val lifecycleOwner = LocalLifecycleOwner.current
    var notificationPermissionRequested by rememberSaveable { mutableStateOf(false) }
    var pendingNotificationMessage by remember { mutableStateOf<String?>(null) }
    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        val message = pendingNotificationMessage
        pendingNotificationMessage = null
        if (!message.isNullOrBlank() &&
            (!granted || !LocalMessageNotifier.show(context, message))
        ) {
            scope.launch {
                if (state.isSignedIn) {
                    snackbarHostState.showSnackbar(message)
                } else {
                    Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
                }
            }
        }
    }

    LaunchedEffect(Unit) {
        LocalMessageNotifier.createChannel(context)
    }

    LaunchedEffect(state.snackbarMessage) {
        val message = state.snackbarMessage
        if (!message.isNullOrBlank()) {
            when {
                LocalMessageNotifier.hasPermission(context) -> {
                    if (!LocalMessageNotifier.show(context, message)) {
                        if (state.isSignedIn) {
                            snackbarHostState.showSnackbar(message)
                        } else {
                            Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
                        }
                    }
                }
                state.isSignedIn &&
                    Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                    !notificationPermissionRequested -> {
                    notificationPermissionRequested = true
                    pendingNotificationMessage = message
                    notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                }
                state.isSignedIn -> snackbarHostState.showSnackbar(message)
                else -> Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
            }
            viewModel.clearSnackbar()
        }
    }

    DisposableEffect(lifecycleOwner, state.isSignedIn) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME && state.isSignedIn) {
                viewModel.onAppResumed()
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    val openSecureSignIn: () -> Unit = {
        scope.launch {
            val url = viewModel.prepareOidcSignIn()
            if (url != null) {
                runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
                    .onFailure { viewModel.showMessage("Ouvrez un navigateur pour continuer.") }
            }
        }
    }

    MakeMeLearnTheme(darkTheme = state.serverConfig.darkTheme) {
        if (!state.isSignedIn) {
            AuthScreen(
                authConfig = state.authConfig,
                isAuthenticating = state.isAuthenticating,
                authError = state.authError,
                onSignIn = { email, name -> viewModel.signIn(email, name) },
                onSecureSignIn = openSecureSignIn
            )
            return@MakeMeLearnTheme
        }

        if (currentTab != MainDestination.HOME) {
            BackHandler { currentTab = MainDestination.HOME }
        }

        val pendingApprovalsCount = remember(state.approvals) {
            state.approvals.count { it.status.equals("pending", ignoreCase = true) }
        }
        val mobileBadgeCount = pendingApprovalsCount + state.unreadNotificationCount

        BoxWithConstraints(
            modifier = Modifier
                .fillMaxSize()
                .background(
                    Brush.verticalGradient(
                        colors = listOf(
                            MaterialTheme.colorScheme.background,
                            MaterialTheme.colorScheme.surfaceContainerHighest
                        )
                    )
                )
                .editorialNotebookLines(
                    lineColor = if (state.serverConfig.darkTheme) NotebookRuleDark else NotebookRuleLight,
                    marginColor = Accent.copy(alpha = 0.10f)
                )
        ) {
            val widthTier = widthTierFor(maxWidth)
            val useRail = widthTier != WindowWidthTier.Compact

            Scaffold(
                containerColor = Color.Transparent,
                snackbarHost = {
                    SnackbarHost(snackbarHostState) { data ->
                        Snackbar(
                            snackbarData = data,
                            containerColor = MaterialTheme.colorScheme.primary,
                            contentColor = MaterialTheme.colorScheme.onPrimary
                        )
                    }
                },
                contentWindowInsets = WindowInsets(0, 0, 0, 0),
                bottomBar = {
                    if (!useRail) {
                        EditorialBottomNavigationBar(
                            currentTab = currentTab,
                            pendingApprovalsCount = mobileBadgeCount,
                            onSelectTab = { currentTab = it }
                        )
                    }
                }
            ) { innerPadding ->
                Row(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(innerPadding)
                ) {
                    if (useRail) {
                        NavigationRail(
                            containerColor = MaterialTheme.colorScheme.surfaceContainerLowest,
                            header = {
                                MakeMeLearnLogoMark(
                                    size = 38.dp,
                                    modifier = Modifier.padding(vertical = 8.dp)
                                )
                            },
                            modifier = Modifier
                                .fillMaxHeight()
                                .windowInsetsPadding(WindowInsets.statusBars)
                        ) {
                            railItems.forEach { item ->
                                val selected = currentTab == item.destination
                                val label = stringResource(item.labelRes)
                                NavigationRailItem(
                                    selected = selected,
                                    onClick = { currentTab = item.destination },
                                    colors = NavigationRailItemDefaults.colors(
                                        selectedIconColor = Accent,
                                        selectedTextColor = MaterialTheme.colorScheme.onSurface,
                                        indicatorColor = AccentSoft,
                                        unselectedIconColor = Faint,
                                        unselectedTextColor = Faint
                                    ),
                                    icon = {
                                        val glyphTint = if (selected) Accent else MaterialTheme.colorScheme.onSurfaceVariant
                                        if (item.destination == MainDestination.ASSISTANT && mobileBadgeCount > 0) {
                                            BadgedBox(badge = { Badge { Text("$mobileBadgeCount") } }) {
                                                AtelierNavGlyph(destination = item.destination, selected = selected, tint = glyphTint)
                                            }
                                        } else {
                                            AtelierNavGlyph(destination = item.destination, selected = selected, tint = glyphTint)
                                        }
                                    },
                                    label = { Text(label, style = MaterialTheme.typography.labelSmall, maxLines = 1) },
                                    modifier = Modifier.testTag("rail_${item.destination.route}")
                                )
                            }
                        }
                    }

                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .fillMaxHeight()
                            .windowInsetsPadding(WindowInsets.statusBars)
                    ) {
                        if (state.isRefreshing) {
                            LinearProgressIndicator(
                                modifier = Modifier.fillMaxWidth(),
                                color = MaterialTheme.colorScheme.tertiary,
                                trackColor = MaterialTheme.colorScheme.outline.copy(alpha = 0.3f)
                            )
                        }
                        PullToRefreshContainer(
                            isRefreshing = state.isRefreshing,
                            onRefresh = { viewModel.checkHealthAndRefresh() },
                            modifier = Modifier.weight(1f)
                        ) {
                            when (currentTab) {
                                MainDestination.HOME -> HomeScreen(
                                    state = state,
                                    widthTier = widthTier,
                                    onNavigate = { currentTab = it },
                                    onMarkNotificationRead = { viewModel.markNotificationRead(it) },
                                    onOpenNotification = { notification ->
                                        viewModel.openNotification(notification)
                                        val payload = notification.payload.orEmpty()
                                        val kind = notification.kind.orEmpty().lowercase()
                                        currentTab = when {
                                            payload["resource_id"] is String || kind.contains("resource") || kind.contains("file") ->
                                                MainDestination.LEARNING
                                            payload["thread_id"] is String || payload["run_id"] is String ||
                                                kind.contains("run") || kind.contains("agent") || kind.contains("chat") ->
                                                MainDestination.ASSISTANT
                                            else -> MainDestination.HOME
                                        }
                                    },
                                    onDecideApproval = { id, approved -> viewModel.decideApproval(id, approved) },
                                    onQuickAskAssistant = { prompt ->
                                        currentTab = MainDestination.ASSISTANT
                                        viewModel.sendChatPrompt(prompt)
                                    },
                                    onSprintCompleted = {
                                        viewModel.showMessage("Sprint de 25 min terminé ! Bravo.")
                                    }
                                )
                                MainDestination.ASSISTANT -> AssistantScreen(
                                    state = state,
                                    widthTier = widthTier,
                                    onSelectAgent = { viewModel.selectAgent(it) },
                                    onSelectConversation = { viewModel.selectConversation(it) },
                                    onCreateConversation = { viewModel.createConversation(it) },
                                    onSendPrompt = { prompt, resourceIds ->
                                        viewModel.sendChatPrompt(prompt, resourceIds)
                                    },
                                    onConsumeChatDraftRecovery = { viewModel.clearChatDraftRecovery() },
                                    onUploadChatAttachment = { viewModel.uploadChatAttachment(it) },
                                    onRemoveChatAttachment = { viewModel.removeChatAttachment(it) },
                                    onStreamRun = { viewModel.refreshRunDetail(it, streamIfRunning = true) },
                                    onCancelRun = { viewModel.cancelRun(it) },
                                    onDecideApproval = { id, ok -> viewModel.decideApproval(id, ok) },
                                    onDeleteConversation = { viewModel.deleteConversation(it) },
                                    onRefreshRuns = { viewModel.refreshRunsAndApprovals() },
                                )
                                MainDestination.PLANNING -> PlanningScreen(
                                    state = state,
                                    widthTier = widthTier,
                                    onCreateEvent = { t, s, e, k, timezone ->
                                        viewModel.createCalendarEvent(t, s, e, k, timezone)
                                    },
                                    onScheduleRoadmap = { viewModel.scheduleRoadmap(it) },
                                    onExportIcs = { viewModel.exportCalendarIcs() },
                                    onDismissIcsPreview = { viewModel.dismissIcsPreview() },
                                    onImportIcsUri = { viewModel.importCalendarIcsFromUri(it) },
                                    onUpsertCredentials = { p, cid, sec, redir -> viewModel.upsertCalendarCredentials(p, cid, sec, redir) },
                                    onConnectCalendar = { p, r -> viewModel.connectCalendar(p, r) },
                                    onSubmitOAuthCallback = { p, c, s -> viewModel.submitCalendarCallback(p, c, s) },
                                    onDismissPendingAuth = { viewModel.dismissPendingCalendarAuth() },
                                    onSyncCalendar = { viewModel.syncCalendar(it) },
                                    onDisconnectCalendar = { viewModel.disconnectCalendar(it) },
                                    onOpenResource = { viewModel.openResourceFile(it) },
                                    onOpenLink = { viewModel.openExternalUrl(it) }
                                )
                                MainDestination.LEARNING -> LearningScreen(
                                    state = state,
                                    widthTier = widthTier,
                                    onCreateGoal = { t, d, dom, date -> viewModel.createGoal(t, d, dom, date) },
                                    onOpenGoalDetail = { viewModel.loadGoalDetail(it) },
                                    onDismissGoalDetail = { viewModel.dismissGoalDetail() },
                                    onUpdateGoal = { id, t, d, dom, st, date ->
                                        viewModel.updateGoal(id, t, d, dom, st, date)
                                    },
                                    onUpdateGoalStatus = { id, st -> viewModel.updateGoalStatus(id, st) },
                                    onGenerateRoadmap = { gid, res, notes, w -> viewModel.generateRoadmap(gid, res, notes, w) },
                                    onLoadRoadmap = { viewModel.loadRoadmap(it) },
                                    onDeleteGoal = { viewModel.deleteGoal(it) },
                                    onDeleteRoadmap = { viewModel.deleteRoadmap(it) },
                                    onScheduleRoadmap = { viewModel.scheduleRoadmap(it) },
                                    onCompleteActivity = { aid, note -> viewModel.completeActivity(aid, note) },
                                    onUploadUri = { viewModel.uploadFileFromUri(it) },
                                    onOpenResourceFile = { viewModel.openResourceFile(it) },
                                    onLoadResourcePreview = { viewModel.loadResourcePreview(it) },
                                    onAnalyzeDocument = { viewModel.analyzeDocument(it) },
                                    onDismissDocDialogs = { viewModel.dismissDocumentDialogs() },
                                    onLoadActivityNotes = { viewModel.loadActivityNotes(it) },
                                    onAddActivityNote = { aid, t, c -> viewModel.addActivityNote(aid, t, c) },
                                    onCloseNotes = { viewModel.closeActivityNotes() },
                                    onOpenLink = { viewModel.openExternalUrl(it) }
                                )
                                MainDestination.PROFILE -> ProfileScreen(
                                    state = state,
                                    widthTier = widthTier,
                                    onToggleDarkTheme = { viewModel.toggleDarkTheme(it) },
                                    onRegisterUser = { viewModel.registerUser(it) },
                                    onUpdatePreferences = { viewModel.updatePreferences(it) },
                                    onSignOut = { viewModel.signOut() }
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun PullToRefreshContainer(
    isRefreshing: Boolean,
    onRefresh: () -> Unit,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit
) {
    val thresholdPx = with(androidx.compose.ui.platform.LocalDensity.current) { 72.dp.toPx() }
    val latestOnRefresh by rememberUpdatedState(onRefresh)
    val latestIsRefreshing by rememberUpdatedState(isRefreshing)
    var pullDistancePx by remember { mutableStateOf(0f) }
    val nestedScrollConnection = remember(thresholdPx) {
        object : NestedScrollConnection {
            override fun onPreScroll(
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (available.y < 0f) pullDistancePx = 0f
                return Offset.Zero
            }

            override fun onPostScroll(
                consumed: Offset,
                available: Offset,
                source: NestedScrollSource
            ): Offset {
                if (source == NestedScrollSource.UserInput && !latestIsRefreshing) {
                    if (available.y > 0f) {
                        pullDistancePx = (pullDistancePx + available.y)
                            .coerceAtMost(thresholdPx * 1.5f)
                    } else if (available.y < 0f) {
                        pullDistancePx = 0f
                    }
                }
                return Offset.Zero
            }

            override suspend fun onPostFling(
                consumed: Velocity,
                available: Velocity
            ): Velocity {
                if (!latestIsRefreshing && pullDistancePx >= thresholdPx) {
                    latestOnRefresh()
                }
                pullDistancePx = 0f
                return Velocity.Zero
            }
        }
    }

    Box(modifier = modifier.fillMaxSize().nestedScroll(nestedScrollConnection)) {
        content()
        if (isRefreshing || pullDistancePx > 0f) {
            Surface(
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 10.dp)
                    .graphicsLayer {
                        alpha = if (isRefreshing) 1f
                        else (pullDistancePx / thresholdPx).coerceIn(0.25f, 1f)
                    },
                shape = CircleShape,
                color = MaterialTheme.colorScheme.surfaceContainerLowest,
                shadowElevation = 4.dp
            ) {
                Box(
                    modifier = Modifier.padding(10.dp),
                    contentAlignment = Alignment.Center
                ) {
                    if (isRefreshing) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(20.dp),
                            strokeWidth = 2.dp
                        )
                    } else {
                        Icon(
                            imageVector = Icons.Outlined.ArrowDownward,
                            contentDescription = "Tirer pour actualiser",
                            modifier = Modifier.size(20.dp)
                        )
                    }
                }
            }
        }
    }
}
