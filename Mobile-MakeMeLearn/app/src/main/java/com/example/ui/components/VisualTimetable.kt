package com.example.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.ChevronLeft
import androidx.compose.material.icons.outlined.ChevronRight
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.data.model.CalendarEventRead
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft
import com.example.ui.theme.Faint
import com.example.ui.theme.Ink
import com.example.ui.theme.Line
import com.example.ui.theme.LineStrong
import com.example.ui.theme.Muted
import com.example.ui.theme.PaperCard
import com.example.ui.theme.Sage
import com.example.ui.theme.SageSoft
import com.example.ui.theme.Warn
import com.example.ui.theme.WarnSoft
import java.time.DayOfWeek
import java.time.Duration
import java.time.LocalDate
import java.time.LocalTime
import java.time.temporal.TemporalAdjusters
import java.time.format.DateTimeFormatter
import java.util.Locale

private data class ParsedTimeBlock(
    val event: CalendarEventRead,
    val startHourFloat: Float,
    val durationHours: Float,
    val timeLabel: String
)

/**
 * Interactive Visual Timetable Grid with week-day strip,
 * proportional positioned event blocks, current time hairline, and multi-day overview.
 */
@Composable
fun VisualTimetableView(
    events: List<CalendarEventRead>,
    onAddEventClick: () -> Unit,
    onEventClick: (CalendarEventRead) -> Unit,
    modifier: Modifier = Modifier
) {
    val today = LocalDate.now()
    val todayIso = today.toString()
    var weekOffset by remember { mutableIntStateOf(0) }
    val weekStart = remember(today, weekOffset) {
        today.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).plusWeeks(weekOffset.toLong())
    }
    val frenchLocale = remember { Locale.forLanguageTag("fr-FR") }
    val dayFormatter = remember(frenchLocale) { DateTimeFormatter.ofPattern("EEE", frenchLocale) }
    val weekDays = remember(weekStart, dayFormatter) {
        (0..6).map { offset ->
            val date = weekStart.plusDays(offset.toLong())
            Triple(
                date.format(dayFormatter).take(3).replaceFirstChar { it.uppercase(frenchLocale) },
                date.dayOfMonth,
                date.toString()
            )
        }
    }
    var selectedDayIdx by remember { mutableIntStateOf(today.dayOfWeek.value - 1) }
    selectedDayIdx = selectedDayIdx.coerceIn(0, weekDays.lastIndex)
    val selectedIso = weekDays[selectedDayIdx].third
    val dayEvents = remember(events, selectedIso) {
        val matching = events.filter {
            parseApiDateTime(it.effectiveStart, it.timezone)?.toLocalDate()?.toString() == selectedIso
        }
        if (matching.isEmpty() && selectedIso == todayIso) {
            events.filter { parseApiDateTime(it.effectiveStart, it.timezone) == null }
        } else {
            matching.sortedBy { parseApiDateTime(it.effectiveStart, it.timezone) }
        }
    }

    val parsedBlocks = remember(dayEvents) {
        dayEvents.map { ev -> parseEventBlock(ev) }
    }

    val firstEventHour = parsedBlocks.minOfOrNull { it.startHourFloat.toInt() } ?: 8
    val lastEventHour = parsedBlocks.maxOfOrNull { (it.startHourFloat + it.durationHours).toInt() + 1 } ?: 22
    val hourStart = minOf(8, firstEventHour).coerceAtLeast(0)
    val hourEnd = maxOf(22, lastEventHour).coerceAtMost(24)
    val hourHeight = 54.dp

    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onClick = {
                weekOffset -= 1
                selectedDayIdx = 0
            }) {
                Icon(Icons.Outlined.ChevronLeft, contentDescription = "Semaine précédente")
            }
            Text(
                "Semaine du ${weekStart.format(DateTimeFormatter.ofPattern("d MMM", frenchLocale))}" +
                    " au ${weekStart.plusDays(6).format(DateTimeFormatter.ofPattern("d MMM", frenchLocale))}",
                style = MaterialTheme.typography.labelLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            IconButton(onClick = {
                weekOffset += 1
                selectedDayIdx = 0
            }) {
                Icon(Icons.Outlined.ChevronRight, contentDescription = "Semaine suivante")
            }
        }
        // Responsive Week Day Selector Strip (fills evenly on wide panes, scrolls on narrow phones)
        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val fillEvenly = maxWidth >= 440.dp
            Row(
                modifier = if (fillEvenly) {
                    Modifier.fillMaxWidth()
                } else {
                    Modifier
                        .fillMaxWidth()
                        .horizontalScroll(rememberScrollState())
                },
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                weekDays.forEachIndexed { idx, (name, num, iso) ->
                    val isSelected = idx == selectedDayIdx
                    val isToday = iso == todayIso
                    val countOnDay = events.count {
                        parseApiDateTime(it.effectiveStart, it.timezone)?.toLocalDate()?.toString() == iso
                    }

                    Surface(
                        shape = RoundedCornerShape(14.dp),
                        color = when {
                            isSelected -> MaterialTheme.colorScheme.primary
                            isToday -> MaterialTheme.colorScheme.primaryContainer
                            else -> MaterialTheme.colorScheme.surfaceContainerLowest
                        },
                        border = BorderStroke(
                            1.dp,
                            when {
                                isSelected -> MaterialTheme.colorScheme.primary
                                isToday -> Accent.copy(alpha = 0.55f)
                                else -> MaterialTheme.colorScheme.outline
                            }
                        ),
                        modifier = (if (fillEvenly) Modifier.weight(1f) else Modifier.width(56.dp))
                            .clickable { selectedDayIdx = idx }
                    ) {
                        Column(
                            modifier = Modifier.padding(vertical = 10.dp),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Text(
                                text = name,
                                style = MaterialTheme.typography.labelSmall,
                                maxLines = 1,
                                color = if (isSelected) MaterialTheme.colorScheme.onPrimary.copy(alpha = 0.78f) else MaterialTheme.colorScheme.onSurfaceVariant
                            )
                            Spacer(Modifier.height(4.dp))
                            Text(
                                text = "$num",
                                style = MaterialTheme.typography.titleMedium,
                                color = if (isSelected) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface
                            )
                            Spacer(Modifier.height(4.dp))
                            Box(
                                modifier = Modifier
                                    .size(6.dp)
                                    .clip(CircleShape)
                                    .background(
                                        when {
                                            countOnDay > 0 && isSelected -> Accent
                                            countOnDay > 0 -> Sage
                                            else -> Color.Transparent
                                        }
                                    )
                            )
                        }
                    }
                }
            }
        }

        // Visual Hour-by-Hour Timetable Grid
        Surface(
            shape = RoundedCornerShape(18.dp),
            color = MaterialTheme.colorScheme.surfaceContainerLowest,
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
            modifier = Modifier.fillMaxWidth()
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp, vertical = 14.dp)
            ) {
                // Background Hour Grid Lines
                Column(modifier = Modifier.fillMaxWidth()) {
                    for (h in hourStart..hourEnd) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(hourHeight),
                            verticalAlignment = Alignment.Top
                        ) {
                            Text(
                                text = "${h.toString().padStart(2, '0')}:00",
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                modifier = Modifier.width(46.dp)
                            )
                            HorizontalDivider(
                                color = MaterialTheme.colorScheme.outline.copy(alpha = 0.75f),
                                modifier = Modifier
                                    .weight(1f)
                                    .padding(top = 6.dp)
                            )
                        }
                    }
                }

                // Current Time Marker (if viewing today)
                if (selectedIso == todayIso) {
                    val now = LocalTime.now()
                    val nowFloat = now.hour + now.minute / 60f
                    if (nowFloat in hourStart.toFloat()..hourEnd.toFloat()) {
                        val offsetDp = hourHeight * (nowFloat - hourStart)
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(start = 42.dp)
                                .offset(y = offsetDp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(8.dp)
                                    .clip(CircleShape)
                                    .background(Accent)
                            )
                            HorizontalDivider(
                                color = Accent,
                                thickness = 1.5.dp,
                                modifier = Modifier.weight(1f)
                            )
                        }
                    }
                }

                // Positioned Event Blocks
                if (parsedBlocks.isEmpty()) {
                    
                } else {
                    parsedBlocks.forEach { block ->
                        val clampedStart = block.startHourFloat.coerceIn(hourStart.toFloat(), (hourEnd - 0.5f))
                        val topOffset = hourHeight * (clampedStart - hourStart)
                        val blockHeight = (hourHeight * block.durationHours.coerceIn(0.65f, 4f)).coerceAtLeast(44.dp)
                        val (bg, stripe) = when (block.event.kind?.lowercase()) {
                            "fixed", "locked" ->
                                MaterialTheme.colorScheme.secondaryContainer to MaterialTheme.colorScheme.onSecondaryContainer
                            "buffer" -> WarnSoft to Warn
                            else -> MaterialTheme.colorScheme.primaryContainer to MaterialTheme.colorScheme.onPrimaryContainer
                        }

                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = bg,
                            border = BorderStroke(1.dp, stripe.copy(alpha = 0.45f)),
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(start = 52.dp, end = 4.dp)
                                .offset(y = topOffset)
                                .height(blockHeight)
                                .clickable { onEventClick(block.event) }
                        ) {
                            Row(modifier = Modifier.fillMaxWidth()) {
                                Box(
                                    modifier = Modifier
                                        .width(5.dp)
                                        .height(blockHeight)
                                        .background(stripe)
                                )
                                Column(
                                    modifier = Modifier
                                        .weight(1f)
                                        .padding(horizontal = 10.dp, vertical = 6.dp),
                                    verticalArrangement = Arrangement.Center
                                ) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        Text(
                                            text = block.event.title,
                                            style = MaterialTheme.typography.titleSmall,
                                            color = MaterialTheme.colorScheme.onSurface,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                            modifier = Modifier.weight(1f)
                                        )
                                        Spacer(Modifier.width(6.dp))
                                        Text(
                                            text = block.timeLabel,
                                            style = MaterialTheme.typography.labelSmall,
                                            color = stripe,
                                            fontWeight = FontWeight.Bold
                                        )
                                    }
                                    block.event.activity?.let { activity ->
                                        if (blockHeight >= 52.dp) {
                                            Text(
                                                text = "${activityTypeLabel(activity.effectiveType)} · ${activity.effectiveDuration} min",
                                                style = MaterialTheme.typography.bodySmall,
                                                color = Muted,
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

}

private fun parseEventBlock(ev: CalendarEventRead): ParsedTimeBlock {
    val start = parseApiDateTime(ev.effectiveStart, ev.timezone)
    val end = parseApiDateTime(ev.effectiveEnd, ev.timezone)
    val startHour = start?.let { it.hour + it.minute / 60f } ?: 9f
    val duration = if (start != null && end != null) {
        (Duration.between(start, end).toMinutes() / 60f).coerceAtLeast(0.25f)
    } else {
        1f
    }
    val hh = startHour.toInt().toString().padStart(2, '0')
    val mm = (((startHour - startHour.toInt()) * 60).toInt()).toString().padStart(2, '0')
    return ParsedTimeBlock(
        event = ev,
        startHourFloat = startHour,
        durationHours = duration,
        timeLabel = if (start != null) formatApiTime(ev.effectiveStart, ev.timezone) else "$hh:$mm"
    )
}
