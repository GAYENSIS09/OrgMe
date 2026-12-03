package com.example.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.data.model.RoadmapRead
import com.example.ui.theme.Accent
import com.example.ui.theme.Sage
import kotlin.math.roundToInt

private val BarDayLabels = listOf("L", "M", "M", "J", "V", "S", "D")

private fun formatMinutes(minutes: Int): String {
    val safe = minutes.coerceAtLeast(0)
    val hours = safe / 60
    val mins = safe % 60
    return when {
        hours == 0 -> "$mins min"
        mins == 0 -> "$hours h"
        else -> "$hours h ${mins.toString().padStart(2, '0')}"
    }
}

@Composable
private fun chartPalette(): List<Color> = listOf(
    MaterialTheme.colorScheme.tertiary,
    MaterialTheme.colorScheme.secondary,
    MaterialTheme.colorScheme.onTertiaryContainer,
    MaterialTheme.colorScheme.primary,
    MaterialTheme.colorScheme.outline
)

/**
 * Barres quotidiennes : le volume planifié sert de socle clair, la part terminée
 * vient par-dessus. La ligne pointillée matérialise l'objectif journalier.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun WeeklyStudyBarsChart(
    snapshot: StudyWeekSnapshot,
    modifier: Modifier = Modifier,
    kicker: String = "Charge hebdomadaire",
    title: String = "Répartition des séances"
) {
    val targetPerDay = if (snapshot.weeklyGoalMinutes > 0) {
        snapshot.weeklyGoalMinutes / 7f
    } else 0f
    val maxValue = maxOf(
        (snapshot.dailyMinutes.maxOrNull() ?: 0).toFloat(),
        targetPerDay * 1.25f,
        30f
    )
    val reveal = remember { Animatable(0f) }
    LaunchedEffect(snapshot.dailyMinutes) {
        reveal.snapTo(0f)
        reveal.animateTo(1f, tween(850, easing = FastOutSlowInEasing))
    }

    val accent = Accent
    val sage = Sage
    val track = MaterialTheme.colorScheme.outlineVariant
    val empty = MaterialTheme.colorScheme.surfaceVariant
    val muted = MaterialTheme.colorScheme.onSurfaceVariant

    ChartFrame(
        modifier = modifier,
        kicker = kicker,
        title = title,
        trailing = {
            Text(
                formatMinutes(snapshot.scheduledMinutes),
                style = MaterialTheme.typography.labelSmall,
                color = muted
            )
        }
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Bottom
        ) {
            Column {
                Text(
                    formatMinutes(snapshot.completedMinutes),
                    style = MaterialTheme.typography.displaySmall,
                    fontWeight = FontWeight.SemiBold,
                    color = MaterialTheme.colorScheme.onSurface
                )
                Text(
                    "terminées sur ${formatMinutes(snapshot.scheduledMinutes)} prévues",
                    style = MaterialTheme.typography.bodySmall,
                    color = muted
                )
            }
            Column(horizontalAlignment = Alignment.End) {
                Text(
                    "${(snapshot.goalProgress * 100).roundToInt()} %",
                    style = MaterialTheme.typography.titleMedium,
                    color = accent
                )
                Text(
                    "de l'objectif",
                    style = MaterialTheme.typography.labelSmall,
                    color = muted
                )
            }
        }

        Spacer(Modifier.height(12.dp))

        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(14.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
            modifier = Modifier.padding(bottom = 4.dp)
        ) {
            LegendDot(accent, "Terminé")
            LegendDot(track, "Planifié")
            LegendDot(sage, "Objectif ${targetPerDay.roundToInt()} min/j")
        }

        Spacer(Modifier.height(10.dp))

        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(168.dp)
                .semantics {
                    contentDescription = "Charge de la semaine : " +
                        BarDayLabels.indices.joinToString(", ") {
                            "${BarDayLabels[it]} ${snapshot.dailyMinutes[it]} minutes planifiées"
                        } +
                        ". ${snapshot.completedMinutes} minutes terminées sur " +
                        "${snapshot.scheduledMinutes} planifiées."
                }
        ) {
            val padTop = 14.dp.toPx()
            val padBottom = 6.dp.toPx()
            val plotH = size.height - padTop - padBottom
            val baseline = padTop + plotH
            val slot = size.width / 7f
            val barW = slot * 0.44f

            // Grille discrète : trois lignes, jamais plus.
            repeat(3) { i ->
                val y = padTop + plotH * (i / 2f)
                drawLine(
                    color = track.copy(alpha = 0.35f),
                    start = Offset(0f, y),
                    end = Offset(size.width, y),
                    strokeWidth = 1.dp.toPx()
                )
            }

            val targetY = if (targetPerDay > 0f) {
                padTop + plotH * (1f - (targetPerDay / maxValue).coerceIn(0f, 1f))
            } else null
            targetY?.let { y ->
                drawLine(
                    color = sage.copy(alpha = 0.8f),
                    start = Offset(0f, y),
                    end = Offset(size.width, y),
                    strokeWidth = 1.3.dp.toPx(),
                    pathEffect = PathEffect.dashPathEffect(
                        floatArrayOf(6.dp.toPx(), 6.dp.toPx())
                    )
                )
            }

            snapshot.dailyMinutes.forEachIndexed { index, minutes ->
                val x = index * slot + (slot - barW) / 2f
                val isToday = index == snapshot.todayIndex
                val scheduledH = plotH * (minutes / maxValue).coerceIn(0f, 1f) * reveal.value
                val completedH = plotH *
                    (snapshot.completedDailyMinutes[index] / maxValue).coerceIn(0f, 1f) * reveal.value
                val radius = CornerRadius(barW / 2.6f, barW / 2.6f)

                if (isToday) {
                    drawRoundRect(
                        color = accent.copy(alpha = 0.07f),
                        topLeft = Offset(index * slot, padTop - 4.dp.toPx()),
                        size = Size(slot, plotH + 8.dp.toPx()),
                        cornerRadius = CornerRadius(12.dp.toPx(), 12.dp.toPx())
                    )
                }

                drawRoundRect(
                    color = if (minutes > 0) track.copy(alpha = 0.45f) else empty,
                    topLeft = Offset(x, baseline - scheduledH),
                    size = Size(barW, if (minutes > 0) scheduledH.coerceAtLeast(2.dp.toPx()) else 3.dp.toPx()),
                    cornerRadius = radius
                )
                if (completedH > 0f) {
                    drawRoundRect(
                        color = accent,
                        topLeft = Offset(x, baseline - completedH),
                        size = Size(barW, completedH.coerceAtLeast(2.dp.toPx())),
                        cornerRadius = radius
                    )
                }
                if (isToday && minutes > 0) {
                    drawCircle(
                        color = accent,
                        radius = 3.dp.toPx(),
                        center = Offset(x + barW / 2f, baseline + 4.dp.toPx())
                    )
                }
            }
        }

        Spacer(Modifier.height(6.dp))
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            BarDayLabels.forEachIndexed { index, label ->
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelSmall,
                    color = if (index == snapshot.todayIndex) accent else muted,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.width(24.dp)
                )
            }
        }
    }
}

@Composable
private fun LegendDot(color: Color, label: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            modifier = Modifier
                .size(8.dp)
        ) {
            Canvas(Modifier.size(8.dp)) {
                drawCircle(color)
            }
        }
        Spacer(Modifier.width(5.dp))
        Text(
            label,
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

/**
 * Anneau de composition : domaines d'objectifs, types de ressources ou nature
 * des séances. Le centre porte le total, la légende porte le détail.
 */
@Composable
fun StudyCompositionDonut(
    slices: List<ChartSlice>,
    centerValue: String,
    centerLabel: String,
    modifier: Modifier = Modifier,
    kicker: String = "Composition",
    title: String = "Répartition de l'atelier",
    emptyLabel: String = "Ajoutez des données pour voir la répartition."
) {
    val total = slices.sumOf { it.value.toDouble() }.toFloat()
    val reveal = remember { Animatable(0f) }
    LaunchedEffect(slices) {
        reveal.snapTo(0f)
        reveal.animateTo(1f, tween(900, easing = FastOutSlowInEasing))
    }
    val palette = chartPalette()
    val track = MaterialTheme.colorScheme.outlineVariant
    val trailingContent: (@Composable () -> Unit)? = if (total > 0f) {
        {
            Text(
                "${slices.size} catégories",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    } else null

    ChartFrame(
        modifier = modifier,
        kicker = kicker,
        title = title,
        trailing = trailingContent
    ) {
        if (total <= 0f) {
            Text(
                emptyLabel,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(vertical = 10.dp)
            )
            return@ChartFrame
        }

        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val stackVertically = maxWidth < 300.dp
            val donutBlock: @Composable () -> Unit = {
                Box(
                    modifier = Modifier
                        .size(138.dp)
                        .semantics {
                            contentDescription = slices.joinToString(", ") {
                                "${it.label} ${(it.value / total * 100f).roundToInt()} pour cent"
                            }
                        },
                    contentAlignment = Alignment.Center
                ) {
                    Canvas(modifier = Modifier.size(138.dp)) {
                        val stroke = 16.dp.toPx()
                        val inset = stroke / 2f
                        val arcSize = Size(size.width - stroke, size.height - stroke)
                        drawArc(
                            color = track.copy(alpha = 0.4f),
                            startAngle = -90f,
                            sweepAngle = 360f,
                            useCenter = false,
                            topLeft = Offset(inset, inset),
                            size = arcSize,
                            style = Stroke(stroke)
                        )
                        var start = -90f
                        slices.forEachIndexed { index, slice ->
                            val sweep = (slice.value / total) * 360f * reveal.value
                            val gap = if (slices.size > 1) 2.2f else 0f
                            if (sweep > gap) {
                                drawArc(
                                    color = palette[index % palette.size],
                                    startAngle = start + gap / 2f,
                                    sweepAngle = sweep - gap,
                                    useCenter = false,
                                    topLeft = Offset(inset, inset),
                                    size = arcSize,
                                    style = Stroke(stroke, cap = StrokeCap.Round)
                                )
                            }
                            start += sweep
                        }
                    }
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(
                            centerValue,
                            style = MaterialTheme.typography.headlineMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Text(
                            centerLabel,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            textAlign = TextAlign.Center
                        )
                    }
                }
            }
            val legendBlock: @Composable (Modifier) -> Unit = { mod ->
                Column(
                    modifier = mod,
                    verticalArrangement = Arrangement.spacedBy(9.dp)
                ) {
                    slices.forEachIndexed { index, slice ->
                        val pct = (slice.value / total * 100f).roundToInt()
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(9.dp)
                            ) {
                                Canvas(Modifier.size(9.dp)) {
                                    drawCircle(palette[index % palette.size])
                                }
                            }
                            Spacer(Modifier.width(7.dp))
                            Text(
                                slice.label,
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.weight(1f)
                            )
                            Text(
                                "$pct %",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
            }

            if (stackVertically) {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    donutBlock()
                    legendBlock(Modifier.fillMaxWidth())
                }
            } else {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(18.dp)
                ) {
                    donutBlock()
                    legendBlock(Modifier.weight(1f))
                }
            }
        }
    }
}

/**
 * Avancement d'un parcours : un anneau compact, puis une barre par module.
 * Les modules sans activité restent visibles mais neutres.
 */
@Composable
fun RoadmapProgressChart(
    roadmap: RoadmapRead,
    modifier: Modifier = Modifier,
    kicker: String = "Parcours",
    title: String = "Avancement du parcours"
) {
    val progress = roadmapProgress(roadmap)
    val accent = Accent
    val track = MaterialTheme.colorScheme.outlineVariant
    val reveal = remember { Animatable(0f) }
    LaunchedEffect(progress.completed, progress.total) {
        reveal.snapTo(0f)
        reveal.animateTo(1f, tween(850, easing = FastOutSlowInEasing))
    }

    ChartFrame(
        modifier = modifier,
        kicker = kicker,
        title = title,
        trailing = {
            Text(
                "${progress.completed}/${progress.total} activités",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    ) {
        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val stackVertically = maxWidth < 300.dp
            val ringBlock: @Composable () -> Unit = {
                Box(
                    modifier = Modifier
                        .size(92.dp)
                        .semantics { contentDescription = "Parcours terminé à ${progress.percent} pour cent" },
                    contentAlignment = Alignment.Center
                ) {
                    Canvas(modifier = Modifier.size(92.dp)) {
                        val stroke = 10.dp.toPx()
                        val inset = stroke / 2f
                        val arcSize = Size(size.width - stroke, size.height - stroke)
                        drawArc(
                            color = track.copy(alpha = 0.45f),
                            startAngle = -90f,
                            sweepAngle = 360f,
                            useCenter = false,
                            topLeft = Offset(inset, inset),
                            size = arcSize,
                            style = Stroke(stroke)
                        )
                        drawArc(
                            color = accent,
                            startAngle = -90f,
                            sweepAngle = 360f * progress.fraction * reveal.value,
                            useCenter = false,
                            topLeft = Offset(inset, inset),
                            size = arcSize,
                            style = Stroke(stroke, cap = StrokeCap.Round)
                        )
                    }
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(
                            "${progress.percent} %",
                            style = MaterialTheme.typography.titleLarge,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Text(
                            formatMinutes(progress.completedMinutes),
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
            val modulesBlock: @Composable (Modifier) -> Unit = { mod ->
                Column(
                    modifier = mod,
                    verticalArrangement = Arrangement.spacedBy(7.dp)
                ) {
                    roadmap.modules.take(4).forEach { module ->
                        val activities = module.activities
                        val done = activities.count {
                            it.status.equals("completed_by_user", ignoreCase = true) ||
                                it.status.equals("completed", ignoreCase = true)
                        }
                        val fraction = if (activities.isEmpty()) 0f else done.toFloat() / activities.size
                        Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(
                                    module.title,
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurface,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                    modifier = Modifier.weight(1f)
                                )
                                Text(
                                    if (activities.isEmpty()) "—" else "$done/${activities.size}",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            EditorialTickBar(
                                fraction = fraction,
                                color = accent,
                                tickCount = 6,
                                contentLabel = "${module.title} : $done sur ${activities.size}"
                            )
                        }
                    }
                }
            }

            if (stackVertically) {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    ringBlock()
                    modulesBlock(Modifier.fillMaxWidth())
                }
            } else {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(18.dp)
                ) {
                    ringBlock()
                    modulesBlock(Modifier.weight(1f))
                }
            }
        }
    }
}

/** Tuile de statistique compacte, pensée pour les bandeaux de synthèse. */
@Composable
fun StudyStatTile(
    label: String,
    value: String,
    caption: String,
    accentColor: Color,
    modifier: Modifier = Modifier
) {
    Surface(
        modifier = modifier,
        shape = MaterialTheme.shapes.medium,
        color = MaterialTheme.colorScheme.surfaceContainerLowest,
        border = androidx.compose.foundation.BorderStroke(
            1.dp,
            MaterialTheme.colorScheme.outline.copy(alpha = 0.7f)
        )
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Surface(shape = CircleShape, color = accentColor.copy(alpha = 0.16f)) {
                    Box(Modifier.size(8.dp))
                }
                Spacer(Modifier.width(7.dp))
                Text(
                    label.uppercase(),
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            }
            Spacer(Modifier.height(6.dp))
            Text(
                value,
                style = MaterialTheme.typography.headlineSmall,
                color = MaterialTheme.colorScheme.onSurface
            )
            Text(
                caption,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}
