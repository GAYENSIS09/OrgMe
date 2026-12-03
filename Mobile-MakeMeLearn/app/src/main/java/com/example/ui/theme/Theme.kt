package com.example.ui.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

private val EditorialPaperLightScheme = lightColorScheme(
    primary = InkBase,
    onPrimary = PaperCardBase,
    primaryContainer = AccentSoftBase,
    onPrimaryContainer = AccentBase,
    secondary = SageBase,
    onSecondary = PaperCardBase,
    secondaryContainer = SageSoftBase,
    onSecondaryContainer = SageBase,
    tertiary = AccentBase,
    onTertiary = PaperCardBase,
    tertiaryContainer = WarnSoftBase,
    onTertiaryContainer = WarnBase,
    background = PaperBackdropBase,
    onBackground = InkBase,
    surface = PaperBackdropBase,
    onSurface = InkBase,
    surfaceVariant = PaperDeepBase,
    onSurfaceVariant = MutedBase,
    surfaceContainerLowest = PaperCardBase,
    surfaceContainerLow = PaperBase,
    surfaceContainer = PaperDeepBase,
    surfaceContainerHigh = Color(0xFFD2C4AF),
    surfaceContainerHighest = PaperBackdropDeepBase,
    outline = LineBase,
    outlineVariant = LineStrongBase,
    error = DangerBase,
    onError = PaperCardBase,
    errorContainer = DangerSoftBase,
    onErrorContainer = DangerBase
)

private val EditorialEspressoDarkScheme = darkColorScheme(
    primary = EspressoTextBase,
    onPrimary = EspressoBackgroundBase,
    primaryContainer = Color(0xFF3E241A),
    onPrimaryContainer = EspressoAccentBase,
    secondary = EspressoSageBase,
    onSecondary = EspressoBackgroundBase,
    secondaryContainer = Color(0xFF213125),
    onSecondaryContainer = Color(0xFFA9CDB1),
    tertiary = EspressoAccentBase,
    onTertiary = EspressoBackgroundBase,
    tertiaryContainer = Color(0xFF3A2D1A),
    onTertiaryContainer = Color(0xFFF3C87D),
    background = EspressoBackgroundBase,
    onBackground = EspressoTextBase,
    surface = EspressoBackgroundBase,
    onSurface = EspressoTextBase,
    surfaceVariant = EspressoSurfaceHighBase,
    onSurfaceVariant = Color(0xFFC4B7A7),
    surfaceContainerLowest = EspressoSurfaceBase,
    surfaceContainerLow = Color(0xFF191511),
    surfaceContainer = EspressoSurfaceHighBase,
    surfaceContainerHigh = Color(0xFF342B24),
    surfaceContainerHighest = Color(0xFF0C0A08),
    outline = Color(0xFF54463A),
    outlineVariant = Color(0xFF6B5A4B),
    error = Color(0xFFF08A80),
    onError = EspressoBackgroundBase,
    errorContainer = Color(0xFF47201C),
    onErrorContainer = Color(0xFFFFDAD6)
)

val MakeMeLearnShapes = Shapes(
    extraSmall = RoundedCornerShape(8.dp),
    small = RoundedCornerShape(12.dp),
    medium = RoundedCornerShape(16.dp),
    large = RoundedCornerShape(20.dp),
    extraLarge = RoundedCornerShape(28.dp)
)

@Composable
fun MakeMeLearnTheme(
    darkTheme: Boolean = false,
    content: @Composable () -> Unit
) {
    val colorScheme = if (darkTheme) EditorialEspressoDarkScheme else EditorialPaperLightScheme
    MaterialTheme(
        colorScheme = colorScheme,
        typography = MakeMeLearnTypography,
        shapes = MakeMeLearnShapes,
        content = content
    )
}
