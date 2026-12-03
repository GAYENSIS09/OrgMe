package com.example.ui.components

import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Pause
import androidx.compose.material.icons.outlined.PlayArrow
import androidx.compose.material.icons.outlined.Replay
import androidx.compose.material.icons.outlined.Timer
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft
import com.example.ui.theme.Line
import com.example.ui.theme.LineStrong
import com.example.ui.theme.Muted
import com.example.ui.theme.PaperCard
import com.example.ui.theme.Sage
import com.example.ui.theme.SageSoft
import com.example.ui.theme.Warn
import kotlinx.coroutines.delay
import kotlin.math.roundToInt

/**
 * Inspired by Best-Flutter-UI-Templates FitnessApp MediterraneanDietView:
 * Animated circular progress arc + stacked metric breakdown.
 */
@Composable
fun AnimatedStudyArcGauge(
    completedMinutes: Int,
    goalMinutes: Int,
    goalsCount: Int,
    eventsCount: Int,
    modifier: Modifier = Modifier
) {
    val safeGoal = goalMinutes.coerceAtLeast(1)
    val rawRatio = (completedMinutes.toFloat() / safeGoal).coerceIn(0f, 1f)
    val animatedRatio by animateFloatAsState(
        targetValue = rawRatio,
        animationSpec = spring(stiffness = Spring.StiffnessLow),
        label = "study_arc"
    )
    val trackColor = MaterialTheme.colorScheme.outline.copy(alpha = 0.45f)
    val arcStartColor = Accent
    val arcEndColor = Sage

    ChartFrame(
        modifier = modifier,
        kicker = "Objectif hebdomadaire",
        title = "Progression de la semaine",
        trailing = {
            Text(
                "$completedMinutes / ${safeGoal} min",
                style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    ) {
        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val stackVertically = maxWidth < 310.dp

            val gaugeRing: @Composable () -> Unit = {
                Box(
                    modifier = Modifier.size(116.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Canvas(modifier = Modifier.size(116.dp)) {
                        val strokePx = 11.dp.toPx()
                        val inset = strokePx / 2f
                        val arcSize = Size(size.width - strokePx, size.height - strokePx)
                        drawArc(
                            color = trackColor,
                            startAngle = 140f,
                            sweepAngle = 260f,
                            useCenter = false,
                            topLeft = Offset(inset, inset),
                            size = arcSize,
                            style = Stroke(width = strokePx, cap = StrokeCap.Round)
                        )
                        drawArc(
                            brush = Brush.sweepGradient(listOf(arcStartColor, arcEndColor, arcStartColor)),
                            startAngle = 140f,
                            sweepAngle = 260f * animatedRatio,
                            useCenter = false,
                            topLeft = Offset(inset, inset),
                            size = arcSize,
                            style = Stroke(width = strokePx, cap = StrokeCap.Round)
                        )
                    }
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(
                            text = "${(animatedRatio * 100).roundToInt()}%",
                            style = MaterialTheme.typography.headlineMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Text(
                            text = "${completedMinutes}m",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }

            val barsBlock: @Composable (Modifier) -> Unit = { mod ->
                Column(
                    modifier = mod,
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    EditorialMiniBarRow(
                        label = "Objectifs actifs",
                        valueText = "$goalsCount parcours",
                        fraction = (goalsCount / 5f).coerceIn(0f, 1f),
                        barColor = Accent
                    )
                    EditorialMiniBarRow(
                        label = "Séances agenda",
                        valueText = "$eventsCount prévues",
                        fraction = (eventsCount / 8f).coerceIn(0f, 1f),
                        barColor = Sage
                    )
                }
            }

            if (stackVertically) {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(16.dp)
                ) {
                    gaugeRing()
                    barsBlock(Modifier.fillMaxWidth())
                }
            } else {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(18.dp)
                ) {
                    gaugeRing()
                    barsBlock(Modifier.weight(1f))
                }
            }
        }
    }
}

@Composable
private fun EditorialMiniBarRow(
    label: String,
    valueText: String,
    fraction: Float,
    barColor: Color
) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(label, style = MaterialTheme.typography.bodySmall, color = Muted)
            Text(valueText, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurface)
        }
        EditorialTickBar(
            fraction = fraction,
            color = barColor,
            contentLabel = "$label : $valueText"
        )
    }
}

/**
 * Inspired by Best-Flutter-UI-Templates MealsListView:
 * Asymmetric rounded-corner card (topEnd = 48.dp) with an overlapping top badge icon.
 */
@Composable
fun OverlappingFeatureCard(
    title: String,
    subtitle: String,
    metric: String,
    metricUnit: String,
    icon: ImageVector,
    containerColor: Color,
    accentColor: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .width(156.dp)
            .padding(top = 18.dp)
    ) {
        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .clip(
                    RoundedCornerShape(
                        topStart = 14.dp,
                        topEnd = 48.dp,
                        bottomStart = 14.dp,
                        bottomEnd = 14.dp
                    )
                )
                .clickable(onClick = onClick),
            shape = RoundedCornerShape(
                topStart = 14.dp,
                topEnd = 48.dp,
                bottomStart = 14.dp,
                bottomEnd = 14.dp
            ),
            color = containerColor,
            border = BorderStroke(1.dp, accentColor.copy(alpha = 0.28f))
        ) {
            Column(
                modifier = Modifier.padding(start = 14.dp, end = 14.dp, top = 32.dp, bottom = 14.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.onSurface,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = subtitle,
                    style = MaterialTheme.typography.bodySmall,
                    color = Muted,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.height(34.dp)
                )
                Row(verticalAlignment = Alignment.Bottom) {
                    Text(
                        text = metric,
                        style = MaterialTheme.typography.headlineSmall,
                        color = accentColor
                    )
                    if (metricUnit.isNotBlank()) {
                        Spacer(Modifier.width(4.dp))
                        Text(
                            text = metricUnit,
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted,
                            modifier = Modifier.padding(bottom = 2.dp)
                        )
                    }
                }
            }
        }

        // Overlapping Floating Dual-Ring Medallion Badge
        Box(
            modifier = Modifier
                .padding(start = 14.dp)
                .offset(y = (-16).dp)
                .size(42.dp)
                .clip(CircleShape)
                .background(MaterialTheme.colorScheme.surfaceContainerLowest)
                .border(1.5.dp, accentColor.copy(alpha = 0.6f), CircleShape)
                .padding(3.dp)
                .clip(CircleShape)
                .background(accentColor.copy(alpha = 0.12f)),
            contentAlignment = Alignment.Center
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = accentColor,
                modifier = Modifier.size(20.dp)
            )
        }
    }
}

/**
 * Interactive 25-minute Study Sprint / Focus Timer inspired by FocusFlow & FitnessApp controls.
 */
@Composable
fun FocusSprintCard(
    onSprintCompleted: () -> Unit,
    modifier: Modifier = Modifier
) {
    val totalSeconds = 25 * 60
    var secondsLeft by remember { mutableIntStateOf(totalSeconds) }
    var running by remember { mutableStateOf(false) }

    LaunchedEffect(running) {
        while (running && secondsLeft > 0) {
            delay(1000L)
            secondsLeft -= 1
            if (secondsLeft == 0) {
                running = false
                onSprintCompleted()
            }
        }
    }

    val mins = (secondsLeft / 60).toString().padStart(2, '0')
    val secs = (secondsLeft % 60).toString().padStart(2, '0')
    val progress = 1f - (secondsLeft.toFloat() / totalSeconds)

    Surface(
        modifier = modifier
            .fillMaxWidth()
            .animateContentSize(),
        shape = MaterialTheme.shapes.medium,
        color = MaterialTheme.colorScheme.surfaceContainerLowest,
        border = BorderStroke(1.dp, Line)
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(36.dp)
                            .clip(CircleShape)
                            .background(if (running) AccentSoft else SageSoft),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = Icons.Outlined.Timer,
                            contentDescription = null,
                            tint = if (running) Accent else Sage,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                    Spacer(Modifier.width(12.dp))
                    Column {
                        Text("Sprint de concentration", style = MaterialTheme.typography.titleSmall)
                        Text(
                            text = if (running) "Session active • 25 min" else "Prêt pour un bloc d'étude",
                            style = MaterialTheme.typography.bodySmall,
                            color = Muted
                        )
                    }
                }
                Text(
                    text = "$mins:$secs",
                    style = MaterialTheme.typography.headlineMedium,
                    color = if (running) Accent else MaterialTheme.colorScheme.onSurface
                )
            }
            if (progress > 0f) {
                Spacer(Modifier.height(10.dp))
                EditorialTickBar(
                    fraction = progress,
                    color = Accent,
                    contentLabel = "Progression du sprint : ${(progress * 100).roundToInt()} %"
                )
            }
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = { running = !running },
                    shape = CircleShape,
                    contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (running) Accent else MaterialTheme.colorScheme.primary
                    )
                ) {
                    Icon(
                        imageVector = if (running) Icons.Outlined.Pause else Icons.Outlined.PlayArrow,
                        contentDescription = null,
                        modifier = Modifier.size(16.dp)
                    )
                    Spacer(Modifier.width(6.dp))
                    Text(if (running) "Pause" else "Démarrer 25m")
                }
                IconButton(
                    onClick = {
                        running = false
                        secondsLeft = totalSeconds
                    },
                    modifier = Modifier
                        .size(48.dp)
                        .border(1.dp, LineStrong, CircleShape)
                ) {
                    Icon(Icons.Outlined.Replay, contentDescription = "Réinitialiser", tint = Muted)
                }
            }
        }
    }
}

