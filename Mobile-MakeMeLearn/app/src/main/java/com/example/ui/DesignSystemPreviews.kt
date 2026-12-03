package com.example.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.example.ui.components.AnimatedStudyArcGauge
import com.example.ui.components.ChartDayRail
import com.example.ui.components.ChartFrame
import com.example.ui.components.ChartLegend
import com.example.ui.components.ChronoFocusDial
import com.example.ui.components.EditorialBottomNavigationBar
import com.example.ui.components.EditorialPill
import com.example.ui.components.EditorialPillTone
import com.example.ui.components.EditorialTickBar
import com.example.ui.components.StudyActivityHeatmap
import com.example.ui.components.StudyMomentumSplineChart
import com.example.ui.components.WindowWidthTier
import com.example.ui.screens.HomeScreen
import com.example.ui.state.MainDestination
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Accent
import com.example.ui.theme.MakeMeLearnTheme

private val PreviewMinutes = listOf(35, 62, 48, 91, 74, 120, 86)
private val PreviewHeatmap = List(56) { (it * 17) % 90 }

@Preview(name = "Pills – light", showBackground = true)
@Composable
private fun EditorialPillLightPreview() {
    MakeMeLearnTheme {
        Column(Modifier.padding(16.dp)) {
            EditorialPill("En pause", EditorialPillTone.Muted)
            EditorialPill("A faire", EditorialPillTone.Warn)
            EditorialPill("Actif", EditorialPillTone.Ok)
            EditorialPill("Priority", EditorialPillTone.Accent)
        }
    }
}

@Preview(name = "Pills – dark", showBackground = true)
@Composable
private fun EditorialPillDarkPreview() {
    MakeMeLearnTheme(darkTheme = true) {
        Column(Modifier.padding(16.dp)) {
            EditorialPill("En pause", EditorialPillTone.Muted)
            EditorialPill("A faire", EditorialPillTone.Warn)
            EditorialPill("Actif", EditorialPillTone.Ok)
            EditorialPill("Priority", EditorialPillTone.Accent)
        }
    }
}

@Preview(name = "Bottom bar – light", showBackground = true)
@Composable
private fun EditorialBottomBarPreview() {
    MakeMeLearnTheme {
        EditorialBottomNavigationBar(
            currentTab = MainDestination.ASSISTANT,
            pendingApprovalsCount = 3,
            onSelectTab = {}
        )
    }
}

@Preview(name = "Bottom bar – dark", showBackground = true)
@Composable
private fun EditorialBottomBarDarkPreview() {
    MakeMeLearnTheme(darkTheme = true) {
        EditorialBottomNavigationBar(
            currentTab = MainDestination.HOME,
            pendingApprovalsCount = 0,
            onSelectTab = {}
        )
    }
}

@Preview(name = "Chart primitives – light", showBackground = true)
@Composable
private fun ChartPrimitivesPreview() {
    MakeMeLearnTheme {
        ChartFrame(
            modifier = Modifier.padding(16.dp),
            kicker = "05 · Langage commun",
            title = "Primitives éditoriales"
        ) {
            ChartLegend(actualLabel = "Votre rythme", targetLabel = "Objectif")
            EditorialTickBar(fraction = 0.68f, color = Accent, contentLabel = "68 %")
            ChartDayRail(
                labels = listOf("L", "M", "M", "J", "V", "S", "D"),
                selectedIndex = 3
            )
        }
    }
}

@Preview(name = "Momentum – light", showBackground = true)
@Composable
private fun StudyMomentumPreview() {
    MakeMeLearnTheme {
        StudyMomentumSplineChart(
            dailyMinutes = PreviewMinutes,
            todayIndex = 6,
            weeklyGoalMinutes = 480,
            modifier = Modifier.padding(16.dp)
        )
    }
}

@Preview(name = "Heatmap – dark", showBackground = true)
@Composable
private fun StudyHeatmapDarkPreview() {
    MakeMeLearnTheme(darkTheme = true) {
        StudyActivityHeatmap(
            dailyMinutes = PreviewHeatmap,
            todayIndex = 6,
            modifier = Modifier.padding(16.dp)
        )
    }
}

@Preview(name = "Focus dial – dark", showBackground = true)
@Composable
private fun ChronoFocusDialDarkPreview() {
    MakeMeLearnTheme(darkTheme = true) {
        ChronoFocusDial(
            onSprintCompleted = {},
            modifier = Modifier.padding(16.dp)
        )
    }
}

@Preview(name = "Study gauge", showBackground = true)
@Composable
private fun StudyArcGaugePreview() {
    MakeMeLearnTheme {
        AnimatedStudyArcGauge(
            completedMinutes = 320,
            goalMinutes = 480,
            goalsCount = 4,
            eventsCount = 9,
            modifier = Modifier.padding(16.dp)
        )
    }
}

@Preview(name = "Home – compact", showBackground = true)
@Composable
private fun HomeScreenPreview() {
    MakeMeLearnTheme {
        HomeScreen(
            state = MakeMeLearnUiState(),
            widthTier = WindowWidthTier.Compact,
            onNavigate = {},
            onMarkNotificationRead = {},
            onOpenNotification = {},
            onDecideApproval = { _, _ -> },
            onQuickAskAssistant = {},
            onSprintCompleted = {}
        )
    }
}
