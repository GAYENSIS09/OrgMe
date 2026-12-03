package com.example.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.example.ui.theme.Accent
import com.example.ui.theme.Sage

/**
 * Langage visuel commun aux visualisations éditoriales.
 *
 * Chaque primitive est sans état (state hoisting), utilise MaterialTheme et possède
 * une sémantique TalkBack : elles peuvent être prévisualisées et testées isolément.
 */

/** Cadre éditorial : coin supérieur droit généreux, en-tête discrets, séparation fine. */
@Composable
fun ChartFrame(
    kicker: String,
    title: String,
    modifier: Modifier = Modifier,
    trailing: @Composable (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(
            topStart = 16.dp,
            topEnd = 40.dp,
            bottomStart = 20.dp,
            bottomEnd = 16.dp
        ),
        color = MaterialTheme.colorScheme.surfaceContainerLowest,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = kicker.uppercase(),
                    style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.tertiary
                )
                trailing?.invoke()
            }
            Spacer(Modifier.height(4.dp))
            Text(
                text = title,
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onSurface,
                modifier = Modifier.semantics { heading() }
            )
            Spacer(Modifier.height(12.dp))
            HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.55f))
            Spacer(Modifier.height(16.dp))
            content()
        }
    }
}

/** Légende à deux entrées : trait plein = données réelles, trait pointillé = cible. */
@Composable
fun ChartLegend(
    actualLabel: String,
    targetLabel: String,
    modifier: Modifier = Modifier
) {
    val accent = Accent
    val sage = Sage
    Row(
        modifier = modifier,
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        LegendSwatch(color = accent, dashed = false)
        Text(
            actualLabel,
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        LegendSwatch(color = sage, dashed = true)
        Text(
            targetLabel,
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun LegendSwatch(color: Color, dashed: Boolean) {
    Canvas(modifier = Modifier.size(width = 22.dp, height = 8.dp)) {
        drawLine(
            color = color,
            start = Offset(0f, size.height / 2f),
            end = Offset(size.width, size.height / 2f),
            strokeWidth = 2.dp.toPx(),
            cap = StrokeCap.Round,
            pathEffect = if (dashed) {
                PathEffect.dashPathEffect(floatArrayOf(4.dp.toPx(), 3.dp.toPx()))
            } else null
        )
    }
}

/** Pastille de variation (ex. « +12 min »), verte si positive, ardoise si négative. */
@Composable
fun ChartDeltaBadge(deltaMinutes: Int, modifier: Modifier = Modifier) {
    val positive = deltaMinutes >= 0
    val tint = if (positive) Sage else Accent
    Surface(
        modifier = modifier,
        shape = CircleShape,
        color = tint.copy(alpha = 0.14f),
        border = BorderStroke(1.dp, tint.copy(alpha = 0.35f))
    ) {
        Text(
            text = "${if (positive) "+" else ""}$deltaMinutes min",
            style = MaterialTheme.typography.labelSmall,
            color = tint,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
        )
    }
}

/**
 * Barre de progression « cahier » : piste arrondie, graduation et pastille de fin.
 * Remplace les LinearProgressIndicator génériques des cartes de synthèse.
 */
@Composable
fun EditorialTickBar(
    fraction: Float,
    color: Color,
    modifier: Modifier = Modifier,
    tickCount: Int = 10,
    contentLabel: String? = null
) {
    val filled = fraction.coerceIn(0f, 1f)
    val tickColor = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.2f)
    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(12.dp)
            .semantics { if (contentLabel != null) contentDescription = contentLabel }
    ) {
        val barHeight = 6.dp.toPx()
        val y = (size.height - barHeight) / 2f + 3.dp.toPx()
        val radius = CornerRadius(barHeight / 2f, barHeight / 2f)

        drawRoundRect(
            color = color.copy(alpha = 0.16f),
            topLeft = Offset(0f, y),
            size = Size(size.width, barHeight),
            cornerRadius = radius
        )
        drawRoundRect(
            color = color,
            topLeft = Offset(0f, y),
            size = Size(size.width * filled, barHeight),
            cornerRadius = radius
        )
        repeat(tickCount + 1) { i ->
            val x = size.width * i / tickCount.toFloat()
            drawLine(
                color = tickColor,
                start = Offset(x, 0f),
                end = Offset(x, 3.dp.toPx()),
                strokeWidth = 1.dp.toPx()
            )
        }
        drawCircle(
            color = color,
            radius = 4.dp.toPx(),
            center = Offset(size.width * filled, y + barHeight / 2f)
        )
    }
}

/** Légende d'intensité de la heatmap : cinq nuances, du vide au plus fort. */
@Composable
fun ChartIntensityLegend(modifier: Modifier = Modifier) {
    val sage = Sage
    Row(
        modifier = modifier,
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(
            "Faible",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        (1..4).forEach { level ->
            Box(
                modifier = Modifier
                    .size(12.dp)
                    .clip(RoundedCornerShape(3.dp))
                    .background(sage.copy(alpha = 0.25f * level))
            )
        }
        Text(
            "Forte",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

/**
 * Rail de jours sous la courbe : cibles tactiles de 48 dp, état sélectionné explicite.
 * [onSelect] nulle → rail purement descriptif (utilisé comme gouttière de la heatmap).
 */
@Composable
fun ChartDayRail(
    labels: List<String>,
    selectedIndex: Int,
    modifier: Modifier = Modifier,
    onSelect: ((Int) -> Unit)? = null
) {
    val accent = Accent
    Row(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        labels.forEachIndexed { index, label ->
            val selected = index == selectedIndex
            val cellModifier = if (onSelect != null) {
                Modifier
                    .size(48.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .clickable { onSelect(index) }
            } else Modifier
                .width(28.dp)
                .height(40.dp)
            Box(
                modifier = cellModifier.then(
                    if (selected) Modifier
                        .clip(RoundedCornerShape(12.dp))
                        .background(accent.copy(alpha = 0.14f))
                    else Modifier
                ),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelLarge,
                    color = if (selected) accent else MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.semantics {
                        if (onSelect != null) {
                            contentDescription = "Afficher $label"
                            stateDescription = if (selected) "Sélectionné" else "Non sélectionné"
                        } else if (selected) {
                            contentDescription = "$label, sélectionné"
                        }
                    }
                )
            }
        }
    }
}
