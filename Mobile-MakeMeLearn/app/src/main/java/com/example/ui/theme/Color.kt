package com.example.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.ui.graphics.Color

/*
 * Editorial Paper Palette — raw values.
 *
 * These literals are only used to build the Material color schemes. Components must
 * consume the theme-aware aliases below (Accent, Muted, Line, …) so every surface keeps
 * the same contrast whether the notebook is opened in daylight or at night.
 */

// Light — darker kraft-stone backdrop + warm vellum surfaces, never stark white.
val PaperBackdropBase = Color(0xFFC8BBAA)
val PaperBackdropDeepBase = Color(0xFFBDAD9A)
val PaperBase = Color(0xFFE5D9C7)
val PaperDeepBase = Color(0xFFD9CCB7)
val PaperCardBase = Color(0xFFEDE3D2)
val InkBase = Color(0xFF191512)
val InkSoftBase = Color(0xFF352F29)
val MutedBase = Color(0xFF5A5147)
val FaintBase = Color(0xFF7D7265)
val LineBase = Color(0xFFB5A58F)
val LineStrongBase = Color(0xFF988770)

val AccentBase = Color(0xFFB0491E)
val AccentSoftBase = Color(0xFFE7C7B3)
val SageBase = Color(0xFF47634E)
val SageSoftBase = Color(0xFFC9D8CC)
val WarnBase = Color(0xFF9E6418)
val WarnSoftBase = Color(0xFFE7CFA4)
val DangerBase = Color(0xFF9E3F34)
val DangerSoftBase = Color(0xFFEACBC7)

// Warm Espresso Dark counterpart — deep obsidian-espresso backdrop + lifted warm surfaces.
val EspressoBackgroundBase = Color(0xFF120F0C)
val EspressoSurfaceBase = Color(0xFF211C17)
val EspressoSurfaceHighBase = Color(0xFF2C251F)
val EspressoLineBase = Color(0xFF42372E)
val EspressoTextBase = Color(0xFFEFE6D6)
val EspressoTextMutedBase = Color(0xFFB5A99B)
val EspressoAccentBase = Color(0xFFE68658)
val EspressoSageBase = Color(0xFF8BB296)

// Theme-aware notebook ruling colors.
val NotebookRuleLight = Color(0x0D1A1613)
val NotebookRuleDark = Color(0x0DFFFFFF)
val NotebookRuleDefault = Color(0x091E1A17)

/*
 * Theme-aware aliases.
 *
 * A composable getter lets every existing call site keep its short name while the value
 * follows MaterialTheme. This is what removes the pale-on-pale text that appeared in the
 * dark scheme: Muted, Line, Accent and friends now swap with the active palette.
 */

val PaperBackdrop: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.background

val PaperBackdropDeep: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.surfaceContainerHighest

val Paper: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.surfaceContainerLow

val PaperDeep: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.surfaceVariant

val PaperCard: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.surfaceContainerLowest

val Ink: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.onSurface

val InkSoft: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.86f)

val Muted: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.onSurfaceVariant

val Faint: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.onSurfaceVariant.copy(alpha = 0.74f)

val Line: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.outline

val LineStrong: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.outlineVariant

val Accent: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.tertiary

val AccentSoft: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.primaryContainer

val Sage: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.secondary

val SageSoft: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.secondaryContainer

val Warn: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.onTertiaryContainer

val WarnSoft: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.tertiaryContainer

val Danger: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.error

val DangerSoft: Color
    @Composable @ReadOnlyComposable
    get() = MaterialTheme.colorScheme.errorContainer
