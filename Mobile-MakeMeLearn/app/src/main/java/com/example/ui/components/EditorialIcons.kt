package com.example.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.example.ui.state.MainDestination
import com.example.ui.theme.Accent
import com.example.ui.theme.Ink
import com.example.ui.theme.PaperCard
import com.example.ui.theme.Sage
import com.example.ui.theme.Warn

/**
 * Bespoke Editorial Crest / Monogram Logo for MakeMeLearn:
 * Deep espresso medallion framed with terracotta ring, angled manuscript pages,
 * and a rising compass-nib spark in burnished ochre & terracotta.
 */
@Composable
fun MakeMeLearnLogoMark(
    size: Dp = 40.dp,
    modifier: Modifier = Modifier
) {
    val ringColor = Accent
    val pageColor = PaperCard
    val crestBg = Ink
    val sparkColor = Warn

    Canvas(modifier = modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        val cx = w / 2f
        val cy = h / 2f
        val r = minOf(w, h) / 2f

        // Deep espresso disk
        drawCircle(color = crestBg, radius = r - 1.dp.toPx(), center = Offset(cx, cy))

        // Fine inner terracotta orbital ring
        drawCircle(
            color = ringColor.copy(alpha = 0.85f),
            radius = r - 3.5.dp.toPx(),
            center = Offset(cx, cy),
            style = Stroke(width = 1.4.dp.toPx())
        )

        // Open architectural manuscript pages
        val leftPage = Path().apply {
            moveTo(cx - 1.5.dp.toPx(), cy + 6.5.dp.toPx())
            lineTo(cx - w * 0.27f, cy + 4.dp.toPx())
            lineTo(cx - w * 0.27f, cy - 6.dp.toPx())
            cubicTo(
                cx - w * 0.14f, cy - 8.5.dp.toPx(),
                cx - 3.dp.toPx(), cy - 5.dp.toPx(),
                cx - 1.5.dp.toPx(), cy - 2.5.dp.toPx()
            )
            close()
        }
        val rightPage = Path().apply {
            moveTo(cx + 1.5.dp.toPx(), cy + 6.5.dp.toPx())
            lineTo(cx + w * 0.27f, cy + 4.dp.toPx())
            lineTo(cx + w * 0.27f, cy - 6.dp.toPx())
            cubicTo(
                cx + w * 0.14f, cy - 8.5.dp.toPx(),
                cx + 3.dp.toPx(), cy - 5.dp.toPx(),
                cx + 1.5.dp.toPx(), cy - 2.5.dp.toPx()
            )
            close()
        }
        drawPath(leftPage, color = pageColor)
        drawPath(rightPage, color = pageColor.copy(alpha = 0.88f))

        // Rising terracotta & gold compass nib above spine
        val nib = Path().apply {
            moveTo(cx, cy - h * 0.30f)
            lineTo(cx + w * 0.11f, cy - 1.5.dp.toPx())
            lineTo(cx, cy + 3.dp.toPx())
            lineTo(cx - w * 0.11f, cy - 1.5.dp.toPx())
            close()
        }
        drawPath(nib, color = ringColor)
        drawCircle(color = sparkColor, radius = 2.dp.toPx(), center = Offset(cx, cy - 1.5.dp.toPx()))
    }
}

/**
 * Artistic Astrolabe / Atelier Agent Crest replacing generic cosmic avatars.
 */
@Composable
fun AtelierAgentCrest(
    size: Dp = 46.dp,
    modifier: Modifier = Modifier
) {
    val bg = Ink
    val primaryRing = Accent
    val secondaryRing = Sage
    val sparkColor = PaperCard

    Canvas(modifier = modifier.size(size)) {
        val w = this.size.width
        val h = this.size.height
        val cx = w / 2f
        val cy = h / 2f
        val r = minOf(w, h) / 2f

        drawCircle(color = bg, radius = r - 1.dp.toPx(), center = Offset(cx, cy))
        drawCircle(
            color = primaryRing,
            radius = r - 3.dp.toPx(),
            center = Offset(cx, cy),
            style = Stroke(width = 1.6.dp.toPx())
        )
        drawCircle(
            color = secondaryRing.copy(alpha = 0.75f),
            radius = r * 0.62f,
            center = Offset(cx, cy),
            style = Stroke(
                width = 1.2.dp.toPx(),
                pathEffect = PathEffect.dashPathEffect(floatArrayOf(4.dp.toPx(), 3.dp.toPx()))
            )
        )

        // Four-point compass star + editorial center dot
        val star = Path().apply {
            val outer = r * 0.56f
            val inner = r * 0.17f
            moveTo(cx, cy - outer)
            lineTo(cx + inner, cy - inner)
            lineTo(cx + outer, cy)
            lineTo(cx + inner, cy + inner)
            lineTo(cx, cy + outer)
            lineTo(cx - inner, cy + inner)
            lineTo(cx - outer, cy)
            lineTo(cx - inner, cy - inner)
            close()
        }
        drawPath(star, color = sparkColor)
        drawCircle(color = primaryRing, radius = r * 0.11f, center = Offset(cx, cy))
    }
}

/**
 * Framed dual-ring editorial medallion for SectionHeader, MetricTile, and Feature cards.
 */
@Composable
fun EditorialIconMedallion(
    icon: ImageVector,
    accentColor: Color,
    containerColor: Color = accentColor.copy(alpha = 0.14f),
    size: Dp = 36.dp,
    iconSize: Dp = 18.dp,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .size(size)
            .clip(CircleShape)
            .background(containerColor)
            .border(1.2.dp, accentColor.copy(alpha = 0.45f), CircleShape),
        contentAlignment = Alignment.Center
    ) {
        Icon(
            imageVector = icon,
            contentDescription = null,
            tint = accentColor,
            modifier = Modifier.size(iconSize)
        )
    }
}

/**
 * Custom architectural vector-drawn Canvas glyphs for the editorial navigation tabs
 * so navigation icons have authentic geometric craft rather than generic stock outlines.
 */
@Composable
fun AtelierNavGlyph(
    destination: MainDestination,
    selected: Boolean,
    tint: Color,
    accentDot: Color? = null,
    modifier: Modifier = Modifier
) {
    val dotColor = accentDot ?: Accent
    Canvas(modifier = modifier.size(22.dp)) {
        val w = size.width
        val h = size.height
        val stroke = Stroke(
            width = if (selected) 2.dp.toPx() else 1.55.dp.toPx(),
            cap = StrokeCap.Round,
            join = StrokeJoin.Round
        )

        when (destination) {
            MainDestination.HOME -> {
                // Architectural atelier roof + pillar doorway
                val roof = Path().apply {
                    moveTo(w * 0.14f, h * 0.46f)
                    lineTo(w * 0.50f, h * 0.16f)
                    lineTo(w * 0.86f, h * 0.46f)
                    lineTo(w * 0.78f, h * 0.46f)
                    lineTo(w * 0.78f, h * 0.84f)
                    lineTo(w * 0.22f, h * 0.84f)
                    lineTo(w * 0.22f, h * 0.46f)
                    close()
                }
                if (selected) {
                    drawPath(roof, color = tint.copy(alpha = 0.14f))
                }
                drawPath(roof, color = tint, style = stroke)
                drawLine(
                    color = if (selected) dotColor else tint,
                    start = Offset(w * 0.50f, h * 0.54f),
                    end = Offset(w * 0.50f, h * 0.84f),
                    strokeWidth = 2.dp.toPx(),
                    cap = StrokeCap.Round
                )
            }

            MainDestination.PLANNING -> {
                // Editorial timetable grid with terracotta highlight block
                drawRoundRect(
                    color = if (selected) tint.copy(alpha = 0.10f) else Color.Transparent,
                    topLeft = Offset(w * 0.14f, h * 0.22f),
                    size = Size(w * 0.72f, h * 0.64f),
                    cornerRadius = CornerRadius(3.5.dp.toPx(), 3.5.dp.toPx())
                )
                drawRoundRect(
                    color = tint,
                    topLeft = Offset(w * 0.14f, h * 0.22f),
                    size = Size(w * 0.72f, h * 0.64f),
                    cornerRadius = CornerRadius(3.5.dp.toPx(), 3.5.dp.toPx()),
                    style = stroke
                )
                drawLine(tint, Offset(w * 0.14f, h * 0.44f), Offset(w * 0.86f, h * 0.44f), strokeWidth = 1.5.dp.toPx())
                drawLine(tint, Offset(w * 0.34f, h * 0.13f), Offset(w * 0.34f, h * 0.28f), strokeWidth = 1.7.dp.toPx(), cap = StrokeCap.Round)
                drawLine(tint, Offset(w * 0.66f, h * 0.13f), Offset(w * 0.66f, h * 0.28f), strokeWidth = 1.7.dp.toPx(), cap = StrokeCap.Round)
                drawRoundRect(
                    color = if (selected) dotColor else tint.copy(alpha = 0.75f),
                    topLeft = Offset(w * 0.48f, h * 0.54f),
                    size = Size(w * 0.26f, h * 0.20f),
                    cornerRadius = CornerRadius(2.dp.toPx(), 2.dp.toPx())
                )
            }

            MainDestination.LEARNING -> {
                // Open codex / dual pages + bookmark ribbon
                val book = Path().apply {
                    moveTo(w * 0.50f, h * 0.28f)
                    cubicTo(w * 0.35f, h * 0.18f, w * 0.18f, h * 0.22f, w * 0.12f, h * 0.28f)
                    lineTo(w * 0.12f, h * 0.78f)
                    cubicTo(w * 0.22f, h * 0.73f, w * 0.38f, h * 0.74f, w * 0.50f, h * 0.82f)
                    cubicTo(w * 0.62f, h * 0.74f, w * 0.78f, h * 0.73f, w * 0.88f, h * 0.78f)
                    lineTo(w * 0.88f, h * 0.28f)
                    cubicTo(w * 0.82f, h * 0.22f, w * 0.65f, h * 0.18f, w * 0.50f, h * 0.28f)
                    close()
                }
                if (selected) {
                    drawPath(book, color = tint.copy(alpha = 0.13f))
                }
                drawPath(book, color = tint, style = stroke)
                drawLine(tint, Offset(w * 0.50f, h * 0.28f), Offset(w * 0.50f, h * 0.82f), strokeWidth = 1.5.dp.toPx())
                if (selected) {
                    drawCircle(color = dotColor, radius = 2.1.dp.toPx(), center = Offset(w * 0.70f, h * 0.48f))
                }
            }

            MainDestination.PROFILE -> {
                // Editorial seal frame + portrait silhouette
                drawCircle(
                    color = if (selected) tint.copy(alpha = 0.13f) else Color.Transparent,
                    radius = w * 0.38f,
                    center = Offset(w * 0.50f, h * 0.50f)
                )
                drawCircle(
                    color = tint,
                    radius = w * 0.38f,
                    center = Offset(w * 0.50f, h * 0.50f),
                    style = stroke
                )
                drawCircle(
                    color = if (selected) dotColor else tint,
                    radius = w * 0.13f,
                    center = Offset(w * 0.50f, h * 0.41f),
                    style = if (selected) Stroke(width = 2.dp.toPx()) else stroke
                )
                val shoulders = Path().apply {
                    moveTo(w * 0.28f, h * 0.77f)
                    cubicTo(w * 0.32f, h * 0.60f, w * 0.68f, h * 0.60f, w * 0.72f, h * 0.77f)
                }
                drawPath(shoulders, color = tint, style = stroke)
            }

            MainDestination.ASSISTANT -> {
                // Compass star emblem
                val star = Path().apply {
                    moveTo(w * 0.50f, h * 0.10f)
                    lineTo(w * 0.60f, h * 0.40f)
                    lineTo(w * 0.90f, h * 0.50f)
                    lineTo(w * 0.60f, h * 0.60f)
                    lineTo(w * 0.50f, h * 0.90f)
                    lineTo(w * 0.40f, h * 0.60f)
                    lineTo(w * 0.10f, h * 0.50f)
                    lineTo(w * 0.40f, h * 0.40f)
                    close()
                }
                drawPath(star, color = tint)
            }
        }
    }
}

