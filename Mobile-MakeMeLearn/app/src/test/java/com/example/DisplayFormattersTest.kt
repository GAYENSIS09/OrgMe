package com.example

import com.example.data.model.CalendarEventRead
import com.example.ui.components.eventStatusLabel
import com.example.ui.components.formatApiDateTime
import com.example.ui.components.formatEventTimeRange
import com.example.ui.components.formatFileSize
import com.example.ui.components.formatLocalDate
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DisplayFormattersTest {
    @Test
    fun formatsDateAndTimestampForFrenchUi() {
        assertEquals("Lun. 16 mars", formatLocalDate("2026-03-16"))
        assertEquals("Lun. 16 mars · 08:00", formatApiDateTime("2026-03-16T08:00:00Z", "Africa/Dakar"))
        assertEquals("Date non définie", formatLocalDate("not-a-date"))
    }

    @Test
    fun formatsCalendarRangeUsingEventTimezone() {
        val event = CalendarEventRead(
            startAt = "2026-03-16T08:00:00Z",
            endAt = "2026-03-16T09:30:00Z",
            timezone = "Africa/Dakar"
        )

        assertEquals("08:00 – 09:30", formatEventTimeRange(event))
    }

    @Test
    fun translatesTechnicalStatesAndFileSizes() {
        assertEquals("Annulé", eventStatusLabel("cancelled"))
        assertEquals("Statut indisponible", eventStatusLabel("unknown_state"))
        assertTrue(formatFileSize(1_048_576).contains("Mo"))
    }
}
