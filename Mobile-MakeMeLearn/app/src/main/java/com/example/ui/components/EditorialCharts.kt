package com.example.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.animateIntAsState
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Pause
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.Replay
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.example.ui.theme.Accent
import com.example.ui.theme.Sage
import kotlinx.coroutines.delay
import kotlin.math.PI
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.roundToInt
import kotlin.math.sin

private val FullDays = listOf("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
private val ShortDays = listOf("L", "M", "M", "J", "V", "S", "D")

/** Hauteur de la courbe : elle occupe l'écran, pas une vignette. */
private val MomentumHeight = 260.dp

/**
 * Courbe de la semaine.
 * - un seul chiffre héros (la valeur du jour sélectionné), pas de graduations ;
 * - on glisse le doigt sur la courbe ou on touche un jour du rail pour changer de jour ;
 * - tracé animé de gauche à droite, bande cible, marqueur qui glisse sur la courbe.
 */
@Composable
fun StudyMomentumSplineChart(
    dailyMinutes: List<Int>,
    todayIndex: Int,
    weeklyGoalMinutes: Int,
    modifier: Modifier = Modifier
) {
    val values = if (dailyMinutes.size == 7) dailyMinutes else List(7) { 0 }
    val today = todayIndex.coerceIn(0, 6)
    val targetPerDay = (weeklyGoalMinutes / 7f).coerceAtLeast(1f)
    val maxVal = maxOf((values.maxOrNull() ?: 0).toFloat(), targetPerDay * 1.35f, 30f)

    var selected by rememberSaveable { mutableIntStateOf(today) }
    val haptic = LocalHapticFeedback.current
    val select: (Int) -> Unit = { i ->
        if (i != selected) {
            selected = i
            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
        }
    }
    val delta = if (selected > 0) values[selected] - values[selected - 1] else 0

    val reveal = remember { Animatable(0f) }
    LaunchedEffect(values) {
        reveal.snapTo(0f)
        reveal.animateTo(1f, tween(900, easing = FastOutSlowInEasing))
    }
    val selAnim by animateFloatAsState(
        targetValue = selected.toFloat(),
        animationSpec = spring(stiffness = Spring.StiffnessMediumLow),
        label = "momentum_selected"
    )
    val shownMinutes by animateIntAsState(
        targetValue = values[selected],
        animationSpec = tween(300),
        label = "momentum_value"
    )

    val outlineCol = MaterialTheme.colorScheme.outline
    val primaryCol = MaterialTheme.colorScheme.primary
    val mutedCol = MaterialTheme.colorScheme.onSurfaceVariant
    val surfaceCol = MaterialTheme.colorScheme.surface
    val accentColor = Accent
    val sageColor = Sage

    ChartFrame(
        modifier = modifier,
        kicker = "Rythme hebdomadaire",
        title = "Élan de la semaine",
        trailing = { ChartDeltaBadge(deltaMinutes = delta) }
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Bottom
        ) {
            Column {
                Row(verticalAlignment = Alignment.Bottom) {
                    Text(
                        text = "$shownMinutes",
                        style = MaterialTheme.typography.displaySmall,
                        fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    Text(
                        text = " min",
                        style = MaterialTheme.typography.titleMedium,
                        color = mutedCol,
                        modifier = Modifier.padding(bottom = 6.dp)
                    )
                }
                Text(
                    text = FullDays[selected],
                    style = MaterialTheme.typography.bodyMedium,
                    color = mutedCol
                )
            }
            Text(
                text = "objectif ${targetPerDay.roundToInt()} min/j",
                style = MaterialTheme.typography.bodySmall,
                color = sageColor,
                modifier = Modifier.padding(bottom = 4.dp)
            )
        }

        Spacer(Modifier.height(10.dp))
        ChartLegend(actualLabel = "Votre rythme", targetLabel = "Objectif")
        Spacer(Modifier.height(8.dp))

        Canvas(
            modifier = Modifier
                .fillMaxWidth()
                .height(MomentumHeight)
                .semantics {
                    contentDescription = "Minutes d'étude par jour cette semaine : " +
                        values.indices.joinToString(", ") { "${FullDays[it]} ${values[it]} minutes" }
                }
                .pointerInput(Unit) {
                    val padX = 12.dp.toPx()
                    detectTapGestures { o ->
                        val step = (size.width - 2 * padX) / 6f
                        select((((o.x - padX) / step).roundToInt()).coerceIn(0, 6))
                    }
                }
                .pointerInput(Unit) {
                    val padX = 12.dp.toPx()
                    detectHorizontalDragGestures { change, _ ->
                        val step = (size.width - 2 * padX) / 6f
                        select((((change.position.x - padX) / step).roundToInt()).coerceIn(0, 6))
                    }
                }
        ) {
            val padX = 12.dp.toPx()
            val topPad = 16.dp.toPx()
            val bottomPad = 18.dp.toPx()
            val plotW = size.width - 2 * padX
            val plotH = size.height - topPad - bottomPad
            val stepX = plotW / 6f
            val baseline = topPad + plotH
            val targetY = topPad + plotH * (1f - (targetPerDay / maxVal).coerceIn(0f, 1f))

            // Bande cible : l'objectif devient une zone lisible, pas une simple ligne.
            drawRect(
                color = sageColor.copy(alpha = 0.08f),
                topLeft = Offset(padX, targetY - 9.dp.toPx()),
                size = Size(plotW, 18.dp.toPx())
            )

            drawLine(
                color = outlineCol.copy(alpha = 0.5f),
                start = Offset(padX, baseline),
                end = Offset(padX + plotW, baseline),
                strokeWidth = 1.dp.toPx()
            )
            drawLine(
                color = sageColor.copy(alpha = 0.85f),
                start = Offset(padX, targetY),
                end = Offset(padX + plotW, targetY),
                strokeWidth = 1.3.dp.toPx(),
                pathEffect = PathEffect.dashPathEffect(floatArrayOf(6.dp.toPx(), 6.dp.toPx()))
            )

            val points = values.mapIndexed { i, v ->
                Offset(padX + i * stepX, topPad + plotH * (1f - (v / maxVal).coerceIn(0f, 1f)))
            }
            val linePath = Path().apply {
                moveTo(points.first().x, points.first().y)
                for (i in 0 until points.lastIndex) {
                    val a = points[i]
                    val b = points[i + 1]
                    val cx = (a.x + b.x) / 2f
                    cubicTo(cx, a.y, cx, b.y, b.x, b.y)
                }
            }
            val fillPath = Path().apply {
                addPath(linePath)
                lineTo(points.last().x, baseline)
                lineTo(points.first().x, baseline)
                close()
            }

            clipRect(right = size.width * reveal.value) {
                drawPath(
                    path = fillPath,
                    brush = Brush.verticalGradient(
                        colors = listOf(accentColor.copy(alpha = 0.32f), accentColor.copy(alpha = 0f)),
                        startY = topPad,
                        endY = baseline
                    )
                )
                drawPath(
                    path = linePath,
                    color = accentColor,
                    style = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
                )
                // Terminus : un point net marque le dernier jour de la série.
                drawCircle(
                    color = surfaceCol,
                    radius = 5.5.dp.toPx(),
                    center = points.last()
                )
                drawCircle(color = accentColor, radius = 3.dp.toPx(), center = points.last())
            }

            val selX = padX + selAnim * stepX
            val selY = yOnCurve(points, selX)
            drawLine(
                color = primaryCol.copy(alpha = 0.28f),
                start = Offset(selX, selY),
                end = Offset(selX, baseline),
                strokeWidth = 1.5.dp.toPx()
            )
            drawCircle(color = primaryCol.copy(alpha = 0.16f), radius = 16.dp.toPx(), center = Offset(selX, selY))
            drawCircle(color = surfaceCol, radius = 7.dp.toPx(), center = Offset(selX, selY))
            drawCircle(color = primaryCol, radius = 4.5.dp.toPx(), center = Offset(selX, selY))
        }

        Spacer(Modifier.height(4.dp))
        ChartDayRail(labels = ShortDays, selectedIndex = selected, onSelect = select)
    }
}

/** Ordonnée de la courbe de Bézier à l'abscisse x (bissection sur le segment concerné). */
private fun yOnCurve(points: List<Offset>, x: Float): Float {
    val i = points.indexOfLast { it.x <= x }.coerceIn(0, points.lastIndex - 1)
    val p0 = points[i]
    val p1 = points[i + 1]
    val cx = (p0.x + p1.x) / 2f
    var lo = 0f
    var hi = 1f
    repeat(14) {
        val s = (lo + hi) / 2f
        val u = 1f - s
        val bx = u * u * u * p0.x + 3 * u * u * s * cx + 3 * u * s * s * cx + s * s * s * p1.x
        if (bx < x) lo = s else hi = s
    }
    val s = (lo + hi) / 2f
    val u = 1f - s
    return u * u * u * p0.y + 3 * u * u * s * p0.y + 3 * u * s * s * p1.y + s * s * s * p1.y
}

/**
 * Régularité sur 8 semaines, à partir de vraies données.
 * [dailyMinutes] : minutes par jour, ordre chronologique, le dernier élément étant aujourd'hui.
 * Une cellule sélectionnée révèle son jour et son volume exact.
 */
@Composable
fun StudyActivityHeatmap(
    dailyMinutes: List<Int>,
    todayIndex: Int,
    modifier: Modifier = Modifier
) {
    val weeks = 8
    val days = 7
    val today = todayIndex.coerceIn(0, 6)
    val data = remember(dailyMinutes) {
        val tail = dailyMinutes.takeLast(weeks * days).map { it.coerceAtLeast(0) }
        List(weeks * days - tail.size) { 0 } + tail
    }
    val maxMin = (data.maxOrNull() ?: 0).coerceAtLeast(1)
    val activeDays = data.count { it > 0 }
    val offset = 6 - today

    var selectedCell by remember { mutableIntStateOf(-1) }

    val reveal = remember { Animatable(0f) }
    LaunchedEffect(data) {
        reveal.snapTo(0f)
        reveal.animateTo(1f, tween(900, easing = LinearEasing))
    }

    val emptyCol = MaterialTheme.colorScheme.surfaceVariant
    val accentColor = Accent
    val sageColor = Sage

    ChartFrame(
        modifier = modifier,
        kicker = "Régularité",
        title = "Activité des 8 semaines",
        trailing = { ChartIntensityLegend() }
    ) {
        Row(verticalAlignment = Alignment.Bottom) {
            Text(
                text = "$activeDays",
                style = MaterialTheme.typography.displaySmall,
                fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold
            )
            Text(
                text = if (activeDays == 1) "  jour actif" else "  jours actifs",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier.padding(bottom = 6.dp)
            )
        }

        Spacer(Modifier.height(12.dp))

        if (selectedCell in data.indices) {
            val dayIndex = (selectedCell - offset).coerceIn(0, 6)
            Text(
                text = "${FullDays[dayIndex]} · ${data[selectedCell]} min",
                style = MaterialTheme.typography.labelLarge,
                color = accentColor,
                modifier = Modifier.padding(bottom = 8.dp)
            )
        }

        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val gutter = 24.dp
            val gap = 6.dp
            val cell = (maxWidth - gutter - 8.dp - gap * (weeks - 1)) / weeks
            val gridHeight = cell * days + gap * (days - 1)

            Row(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier
                        .width(gutter)
                        .height(gridHeight),
                    verticalArrangement = Arrangement.spacedBy(gap)
                ) {
                    ShortDays.forEach { label ->
                        Text(
                            text = label,
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            textAlign = TextAlign.Center,
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(cell)
                        )
                    }
                }
                Spacer(Modifier.width(8.dp))

                Canvas(
                    modifier = Modifier
                        .weight(1f)
                        .height(gridHeight)
                        .semantics {
                            contentDescription = "Activité des 8 dernières semaines : $activeDays jours actifs. " +
                                "Touchez une cellule pour connaître le détail d'un jour."
                        }
                        .pointerInput(data, offset) {
                            detectTapGestures { o ->
                                val c = cell.toPx()
                                val g = gap.toPx()
                                val w = (o.x / (c + g)).toInt().coerceIn(0, weeks - 1)
                                val d = (o.y / (c + g)).toInt().coerceIn(0, days - 1)
                                val pos = w * days + d + offset
                                if (pos in data.indices) {
                                    selectedCell = if (selectedCell == pos) -1 else pos
                                }
                            }
                        }
                ) {
                    val c = cell.toPx()
                    val g = gap.toPx()
                    val radius = androidx.compose.ui.geometry.CornerRadius(8.dp.toPx(), 8.dp.toPx())
                    for (w in 0 until weeks) {
                        val colAlpha = (reveal.value * (weeks + 3) - w).coerceIn(0f, 1f)
                        for (d in 0 until days) {
                            val pos = w * days + d + offset
                            if (pos > data.lastIndex) continue
                            val minutes = data[pos]
                            val level = if (minutes == 0) 0 else
                                ceil(minutes * 4f / maxMin).toInt().coerceIn(1, 4)
                            val color = if (level == 0) emptyCol else sageColor.copy(alpha = 0.25f * level)
                            val topLeft = Offset(w * (c + g), d * (c + g))
                            drawRoundRect(
                                color = color.copy(alpha = color.alpha * colAlpha),
                                topLeft = topLeft,
                                size = Size(c, c),
                                cornerRadius = radius
                            )
                            if (pos == data.lastIndex || pos == selectedCell) {
                                drawRoundRect(
                                    color = accentColor.copy(alpha = colAlpha),
                                    topLeft = topLeft,
                                    size = Size(c, c),
                                    cornerRadius = radius,
                                    style = Stroke(if (pos == selectedCell) 3.dp.toPx() else 2.dp.toPx())
                                )
                            }
                        }
                    }
                }
            }
        }

        Spacer(Modifier.height(8.dp))
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(
                "Il y a 8 semaines",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Text(
                "Aujourd'hui",
                style = MaterialTheme.typography.labelSmall,
                color = accentColor
            )
        }
    }
}

/**
 * Minuteur de focus : cadran gradué, un chiffre héros, un bouton principal.
 * L'échéance est un horodatage et l'état survit à la rotation.
 */
@Composable
fun ChronoFocusDial(
    onSprintCompleted: () -> Unit,
    modifier: Modifier = Modifier
) {
    val totalSeconds = 25 * 60
    var secondsLeft by rememberSaveable { mutableIntStateOf(totalSeconds) }
    var endAt by rememberSaveable { mutableLongStateOf(0L) }
    val running = endAt > 0L
    val haptic = LocalHapticFeedback.current
    val onDone by rememberUpdatedState(onSprintCompleted)

    LaunchedEffect(endAt) {
        if (endAt == 0L) return@LaunchedEffect
        while (true) {
            val left = ceil((endAt - System.currentTimeMillis()) / 1000.0).toInt()
            if (left <= 0) {
                secondsLeft = 0
                endAt = 0L
                haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                onDone()
                break
            }
            secondsLeft = left
            delay(200L)
        }
    }

    val progress by animateFloatAsState(
        targetValue = 1f - secondsLeft.toFloat() / totalSeconds,
        animationSpec = tween(if (running) 1000 else 300, easing = LinearEasing),
        label = "chrono_progress"
    )

    val trackCol = MaterialTheme.colorScheme.outlineVariant
    val idleCol = MaterialTheme.colorScheme.primary
    val outlineCol = MaterialTheme.colorScheme.outline
    val accentColor = Accent
    val timeText = "%02d:%02d".format(secondsLeft / 60, secondsLeft % 60)

    ChartFrame(
        modifier = modifier,
        kicker = "Atelier focus",
        title = "Sprint de concentration",
        trailing = {
            Text(
                "25 MIN",
                style = MaterialTheme.typography.labelSmall,
                color = if (running) accentColor else MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    ) {
        Box(
            modifier = Modifier
                .size(240.dp)
                .align(Alignment.CenterHorizontally)
                .semantics {
                    contentDescription = "Minuteur : $timeText restantes"
                    stateDescription = if (running) "En cours" else "En pause"
                },
            contentAlignment = Alignment.Center
        ) {
            Canvas(modifier = Modifier.size(240.dp)) {
                val center = Offset(size.width / 2f, size.height / 2f)
                val radius = size.minDimension / 2f - 10.dp.toPx()

                // Graduations : douze repères forts, trente-six fins.
                repeat(48) { i ->
                    val angle = (i * 7.5f - 90f) * PI.toFloat() / 180f
                    val major = i % 4 == 0
                    val length = if (major) 9.dp.toPx() else 4.dp.toPx()
                    drawLine(
                        color = outlineCol.copy(alpha = if (major) 0.6f else 0.28f),
                        start = Offset(
                            center.x + (radius - length) * cos(angle),
                            center.y + (radius - length) * sin(angle)
                        ),
                        end = Offset(
                            center.x + radius * cos(angle),
                            center.y + radius * sin(angle)
                        ),
                        strokeWidth = if (major) 1.5.dp.toPx() else 1.dp.toPx()
                    )
                }

                drawCircle(
                    color = outlineCol.copy(alpha = 0.35f),
                    radius = size.minDimension / 2f - 28.dp.toPx(),
                    style = Stroke(width = 1.dp.toPx())
                )

                val stroke = 12.dp.toPx()
                val inset = stroke / 2f
                val arcSize = Size(size.width - stroke, size.height - stroke)
                drawArc(
                    color = trackCol.copy(alpha = 0.5f),
                    startAngle = -90f,
                    sweepAngle = 360f,
                    useCenter = false,
                    topLeft = Offset(inset, inset),
                    size = arcSize,
                    style = Stroke(stroke)
                )
                if (progress > 0f) {
                    drawArc(
                        color = if (running) accentColor else idleCol,
                        startAngle = -90f,
                        sweepAngle = 360f * progress,
                        useCenter = false,
                        topLeft = Offset(inset, inset),
                        size = arcSize,
                        style = Stroke(stroke, cap = StrokeCap.Round)
                    )
                }
            }
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = timeText,
                    style = MaterialTheme.typography.displayMedium,
                    fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold,
                    color = if (running) accentColor else MaterialTheme.colorScheme.onSurface
                )
                Text(
                    text = "MINUTES",
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }

        Spacer(Modifier.height(16.dp))

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically
        ) {
            if (secondsLeft != totalSeconds) {
                IconButton(
                    onClick = {
                        endAt = 0L
                        secondsLeft = totalSeconds
                    },
                    modifier = Modifier.size(48.dp)
                ) {
                    Icon(Icons.Outlined.Replay, contentDescription = "Réinitialiser le minuteur")
                }
            }
            Spacer(Modifier.width(16.dp))
            FilledIconButton(
                onClick = {
                    if (running) {
                        endAt = 0L
                    } else {
                        if (secondsLeft <= 0) secondsLeft = totalSeconds
                        endAt = System.currentTimeMillis() + secondsLeft * 1000L
                    }
                },
                modifier = Modifier.size(64.dp)
            ) {
                Icon(
                    imageVector = if (running) Icons.Outlined.Pause else Icons.Outlined.PlayArrow,
                    contentDescription = if (running) "Mettre en pause" else "Lancer le sprint",
                    modifier = Modifier.size(28.dp)
                )
            }
        }
    }
}

