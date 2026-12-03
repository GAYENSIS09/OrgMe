package com.example.ui.components

import com.example.data.model.CalendarEventRead
import com.example.data.model.GoalRead
import com.example.data.model.ResourceRead
import com.example.data.model.RoadmapRead
import java.time.DayOfWeek
import java.time.Duration
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import java.time.temporal.TemporalAdjusters
import kotlin.math.roundToInt

/**
 * Agrégations pures autour du carnet d'étude.
 *
 * Les écrans ne calculent jamais leurs graphiques eux-mêmes : ils passent un
 * [StudyWeekSnapshot] ou une liste de [ChartSlice] aux composants de dessin.
 * Cela garde les cartes testables et évite de dupliquer la logique de dates.
 */

data class ChartSlice(
    val label: String,
    val value: Float
) {
    val isPositive: Boolean get() = value > 0f
}

data class StudyWeekSnapshot(
    val dailyMinutes: List<Int>,
    val completedDailyMinutes: List<Int>,
    val weeklyGoalMinutes: Int,
    val scheduledMinutes: Int,
    val completedMinutes: Int,
    val todayIndex: Int,
    val scheduledCount: Int,
    val completedCount: Int
) {
    val goalProgress: Float
        get() = if (weeklyGoalMinutes <= 0) 0f
        else (completedMinutes.toFloat() / weeklyGoalMinutes).coerceIn(0f, 1f)

    val completionRate: Float
        get() = if (scheduledCount <= 0) 0f
        else (completedCount.toFloat() / scheduledCount).coerceIn(0f, 1f)
}

private fun CalendarEventRead.minutes(): Int {
    val start = parseApiDateTime(effectiveStart, timezone)
    val end = parseApiDateTime(effectiveEnd, timezone)
    val fromRange = if (start != null && end != null) {
        Duration.between(start, end).toMinutes().toInt()
    } else {
        0
    }
    return fromRange.takeIf { it > 0 } ?: activity?.effectiveDuration ?: 0
}

private fun CalendarEventRead.isCompleted(): Boolean =
    status.equals("completed", ignoreCase = true) ||
        status.equals("completed_by_user", ignoreCase = true) ||
        activity?.status.equals("completed_by_user", ignoreCase = true) ||
        activity?.status.equals("completed", ignoreCase = true)

fun studyWeekSnapshot(
    events: List<CalendarEventRead>,
    weeklyGoalMinutes: Int,
    today: LocalDate = LocalDate.now()
): StudyWeekSnapshot {
    val weekStart = today.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))
    val daily = MutableList(7) { 0 }
    val completedDaily = MutableList(7) { 0 }
    var scheduled = 0
    var completed = 0
    var scheduledCount = 0
    var completedCount = 0

    events.forEach { event ->
        val date = parseApiDateTime(event.effectiveStart, event.timezone)?.toLocalDate() ?: return@forEach
        if (date.isBefore(weekStart) || date.isAfter(weekStart.plusDays(6))) return@forEach
        if (event.status.equals("cancelled", ignoreCase = true) ||
            event.status.equals("canceled", ignoreCase = true)
        ) return@forEach

        val index = (date.dayOfWeek.value - 1).coerceIn(0, 6)
        val minutes = event.minutes()
        daily[index] += minutes
        scheduled += minutes
        scheduledCount += 1
        if (event.isCompleted()) {
            completedDaily[index] += minutes
            completed += minutes
            completedCount += 1
        }
    }

    return StudyWeekSnapshot(
        dailyMinutes = daily,
        completedDailyMinutes = completedDaily,
        weeklyGoalMinutes = weeklyGoalMinutes.coerceAtLeast(0),
        scheduledMinutes = scheduled,
        completedMinutes = completed,
        todayIndex = (today.dayOfWeek.value - 1).coerceIn(0, 6),
        scheduledCount = scheduledCount,
        completedCount = completedCount
    )
}

/** Minutes par jour sur [days] jours, le dernier élément étant aujourd'hui. */
fun dailyMinutesForLastDays(
    events: List<CalendarEventRead>,
    days: Int = 56,
    today: LocalDate = LocalDate.now()
): List<Int> {
    if (days <= 0) return emptyList()
    val start = today.minusDays((days - 1).toLong())
    val buckets = MutableList(days) { 0 }
    events.forEach { event ->
        val date = parseApiDateTime(event.effectiveStart, event.timezone)?.toLocalDate() ?: return@forEach
        if (date.isBefore(start) || date.isAfter(today)) return@forEach
        if (event.status.equals("cancelled", ignoreCase = true) ||
            event.status.equals("canceled", ignoreCase = true)
        ) return@forEach
        // LocalDate ne représente pas une heure : Duration.between tente de
        // calculer des secondes et lève UnsupportedTemporalTypeException.
        val index = ChronoUnit.DAYS.between(start, date).toInt()
        if (index in buckets.indices) buckets[index] += event.minutes()
    }
    return buckets
}

fun goalDomainSlices(goals: List<GoalRead>, limit: Int = 4): List<ChartSlice> {
    if (goals.isEmpty()) return emptyList()
    val grouped = goals.groupingBy { goalDomainLabel(it.domain) }.eachCount()
    val sorted = grouped.entries.sortedByDescending { it.value }
    val top = sorted.take(limit)
    val rest = sorted.drop(limit).sumOf { it.value }
    return buildList {
        top.forEach { add(ChartSlice(it.key, it.value.toFloat())) }
        if (rest > 0) add(ChartSlice("Autres", rest.toFloat()))
    }
}

fun resourceKindSlices(resources: List<ResourceRead>, limit: Int = 4): List<ChartSlice> {
    if (resources.isEmpty()) return emptyList()
    val grouped = resources.groupingBy { resourceTypeLabel(it) }.eachCount()
    val sorted = grouped.entries.sortedByDescending { it.value }
    val top = sorted.take(limit)
    val rest = sorted.drop(limit).sumOf { it.value }
    return buildList {
        top.forEach { add(ChartSlice(it.key, it.value.toFloat())) }
        if (rest > 0) add(ChartSlice("Autres", rest.toFloat()))
    }
}

fun eventKindSlices(events: List<CalendarEventRead>, limit: Int = 4): List<ChartSlice> {
    if (events.isEmpty()) return emptyList()
    val grouped = events
        .filterNot {
            it.status.equals("cancelled", ignoreCase = true) ||
                it.status.equals("canceled", ignoreCase = true)
        }
        .groupingBy { eventKindLabel(it.kind) }
        .eachCount()
    if (grouped.isEmpty()) return emptyList()
    val sorted = grouped.entries.sortedByDescending { it.value }
    val top = sorted.take(limit)
    val rest = sorted.drop(limit).sumOf { it.value }
    return buildList {
        top.forEach { add(ChartSlice(it.key, it.value.toFloat())) }
        if (rest > 0) add(ChartSlice("Autres", rest.toFloat()))
    }
}

fun activityTypeSlices(roadmap: RoadmapRead, limit: Int = 4): List<ChartSlice> {
    val activities = roadmap.modules.flatMap { it.activities }
    if (activities.isEmpty()) return emptyList()
    val grouped = activities.groupingBy { activityTypeLabel(it.effectiveType) }.eachCount()
    val sorted = grouped.entries.sortedByDescending { it.value }
    val top = sorted.take(limit)
    val rest = sorted.drop(limit).sumOf { it.value }
    return buildList {
        top.forEach { add(ChartSlice(it.key, it.value.toFloat())) }
        if (rest > 0) add(ChartSlice("Autres", rest.toFloat()))
    }
}

data class RoadmapProgress(
    val total: Int,
    val completed: Int,
    val totalMinutes: Int,
    val completedMinutes: Int
) {
    val fraction: Float get() = if (total == 0) 0f else completed.toFloat() / total
    val percent: Int get() = (fraction * 100f).roundToInt()
}

fun roadmapProgress(roadmap: RoadmapRead): RoadmapProgress {
    val activities = roadmap.modules.flatMap { it.activities }
    val completed = activities.count {
        it.status.equals("completed_by_user", ignoreCase = true) ||
            it.status.equals("completed", ignoreCase = true)
    }
    val totalMinutes = activities.sumOf { it.effectiveDuration }
    val completedMinutes = activities
        .filter {
            it.status.equals("completed_by_user", ignoreCase = true) ||
                it.status.equals("completed", ignoreCase = true)
        }
        .sumOf { it.effectiveDuration }
    return RoadmapProgress(
        total = activities.size,
        completed = completed,
        totalMinutes = totalMinutes,
        completedMinutes = completedMinutes
    )
}
