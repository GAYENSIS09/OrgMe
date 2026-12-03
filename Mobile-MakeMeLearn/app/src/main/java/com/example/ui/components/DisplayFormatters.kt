package com.example.ui.components

import com.example.data.model.CalendarEventRead
import com.example.data.model.GoalRead
import com.example.data.model.ResourceRead
import java.time.DateTimeException
import java.time.Instant
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.DateTimeParseException
import java.util.Locale

private val FrenchLocale = Locale.forLanguageTag("fr-FR")
private val DateFormatter = DateTimeFormatter.ofPattern("EEE d MMM", FrenchLocale)
private val DateTimeDisplayFormatter = DateTimeFormatter.ofPattern("EEE d MMM · HH:mm", FrenchLocale)
private val TimeFormatter = DateTimeFormatter.ofPattern("HH:mm", FrenchLocale)

fun formatLocalDate(value: String?): String {
    val date = parseLocalDate(value) ?: return "Date non définie"
    return date.format(DateFormatter).replaceFirstChar { it.uppercase(FrenchLocale) }
}

fun parseLocalDate(value: String?): LocalDate? {
    if (value.isNullOrBlank()) return null
    return try {
        LocalDate.parse(value)
    } catch (_: DateTimeParseException) {
        null
    }
}

fun parseApiDateTime(value: String?, timezone: String? = null): java.time.ZonedDateTime? {
    if (value.isNullOrBlank()) return null
    val zone = timezone?.takeIf { it.isNotBlank() }?.let {
        try {
            ZoneId.of(it)
        } catch (_: DateTimeException) {
            null
        }
    } ?: ZoneId.systemDefault()

    return try {
        OffsetDateTime.parse(value).toInstant().atZone(zone)
    } catch (_: DateTimeParseException) {
        try {
            LocalDateTime.parse(value).atZone(zone)
        } catch (_: DateTimeParseException) {
            try {
                Instant.parse(value).atZone(zone)
            } catch (_: DateTimeParseException) {
                null
            }
        }
    }
}

fun formatApiDateTime(value: String?, timezone: String? = null): String {
    val dateTime = parseApiDateTime(value, timezone) ?: return "Date indisponible"
    return dateTime.format(DateTimeDisplayFormatter).replaceFirstChar { it.uppercase(FrenchLocale) }
}

fun formatApiDate(value: String?, timezone: String? = null): String {
    val dateTime = parseApiDateTime(value, timezone) ?: return "Date indisponible"
    return dateTime.format(DateFormatter).replaceFirstChar { it.uppercase(FrenchLocale) }
}

fun formatApiTime(value: String?, timezone: String? = null): String =
    parseApiDateTime(value, timezone)?.format(TimeFormatter) ?: "--:--"

fun formatEventTimeRange(event: CalendarEventRead): String {
    val start = parseApiDateTime(event.effectiveStart, event.timezone)
    val end = parseApiDateTime(event.effectiveEnd, event.timezone)
    if (start == null || end == null) return "Horaire indisponible"
    return if (start.toLocalDate() == end.toLocalDate()) {
        "${start.format(TimeFormatter)} – ${end.format(TimeFormatter)}"
    } else {
        "${formatApiDateTime(event.effectiveStart, event.timezone)} – ${formatApiDateTime(event.effectiveEnd, event.timezone)}"
    }
}

fun eventKindLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "fixed" -> "Fixe"
    "flexible" -> "Flexible"
    "buffer" -> "Pause"
    "locked" -> "Verrouillé"
    else -> "Séance"
}

fun eventStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "scheduled" -> "Planifié"
    "cancelled", "canceled" -> "Annulé"
    "completed", "completed_by_user" -> "Terminé"
    "moved" -> "Déplacé"
    "pending" -> "En attente"
    else -> "Statut indisponible"
}

fun activityTypeLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "reading" -> "Lecture"
    "practice", "exercise", "exercises" -> "Exercices"
    "review" -> "Révision"
    "video", "watching" -> "Vidéo"
    "project" -> "Projet"
    "quiz", "assessment" -> "Évaluation"
    else -> "Activité"
}

fun activityStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "planned", "scheduled" -> "À faire"
    "in_progress", "started" -> "En cours"
    "completed_by_user", "completed" -> "Terminé"
    "skipped" -> "Ignoré"
    "cancelled", "canceled" -> "Annulé"
    else -> "Statut indisponible"
}

fun goalDomainLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "learning" -> "Apprentissage"
    "career" -> "Carrière"
    "project" -> "Projet"
    "life" -> "Vie personnelle"
    "habit" -> "Habitude"
    else -> "Autre domaine"
}

fun goalStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "active" -> "En cours"
    "paused" -> "En pause"
    "completed" -> "Terminé"
    "archived" -> "Archivé"
    else -> "Statut indisponible"
}

fun analysisStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "pending" -> "En attente"
    "processing", "running" -> "Analyse en cours"
    "processed", "completed" -> "Analyse terminée"
    "failed", "error" -> "Échec de l’analyse"
    else -> "Statut indisponible"
}

fun conversationStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "active", "open" -> "En cours"
    "archived" -> "Archivée"
    "closed", "completed" -> "Terminée"
    else -> "Statut indisponible"
}

fun runStatusLabel(value: String?): String = when (value?.lowercase(Locale.ROOT)) {
    "pending", "queued" -> "En attente"
    "running", "in_progress" -> "En cours"
    "succeeded", "completed" -> "Terminée"
    "interrupted" -> "Interrompue"
    "failed", "error" -> "Échec"
    "cancelled", "canceled" -> "Annulée"
    "awaiting_approval", "waiting_for_approval" -> "Approbation requise"
    else -> "Statut indisponible"
}

fun resourceTypeLabel(resource: ResourceRead): String {
    val mimeType = resource.mimeType.lowercase(Locale.ROOT)
    return when {
        mimeType.startsWith("image/") -> "Image"
        mimeType == "application/pdf" -> "PDF"
        mimeType.startsWith("video/") -> "Vidéo"
        mimeType.startsWith("audio/") -> "Audio"
        mimeType.contains("word") || mimeType.contains("officedocument") -> "Document"
        mimeType.startsWith("text/") -> "Texte"
        resource.fileFormat?.isNotBlank() == true -> resource.fileFormat.uppercase(FrenchLocale)
        else -> "Fichier"
    }
}

fun formatFileSize(sizeBytes: Long): String {
    if (sizeBytes < 1024) return "$sizeBytes o"
    val units = listOf("Ko", "Mo", "Go")
    var size = sizeBytes.toDouble()
    var unitIndex = -1
    do {
        size /= 1024.0
        unitIndex += 1
    } while (size >= 1024 && unitIndex < units.lastIndex)
    return String.format(FrenchLocale, "%.1f %s", size, units[unitIndex])
}

fun isImageResource(resource: ResourceRead): Boolean =
    resource.mimeType.startsWith("image/", ignoreCase = true)

fun GoalRead.formattedTargetDate(): String? =
    targetDate?.takeIf { it.isNotBlank() }?.let(::formatLocalDate)
