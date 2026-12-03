package com.example.data.model

/**
 * One event emitted by the agent run SSE endpoint.
 *
 * The backend frame carries a JSON envelope: `{"type": ..., "data": {...}, "at": ...}`.
 * Parsing it once here keeps the transport out of the UI: screens render a typed event
 * instead of a raw JSON string.
 */
data class RunEvent(
    val type: String = "",
    val data: Map<String, Any?> = emptyMap(),
    val at: String? = null,
    val approvals: List<ApprovalRead> = emptyList(),
    val raw: String = "",
) {
    val message: String? get() = data["message"] as? String
    val answer: String? get() = data["answer"] as? String
    val error: String? get() = data["error"] as? String
    val agent: String? get() = data["agent"] as? String
    val provider: String? get() = (data["to_provider"] ?: data["provider"]) as? String
    val model: String? get() = (data["to_model"] ?: data["model"]) as? String

    /** No more events will change the outcome of this run. */
    val isTerminal: Boolean get() = type in TERMINAL_TYPES

    /** Identity used to ignore events replayed after an SSE reconnect. */
    val dedupeKey: String
        get() = if (type == "connected") {
            "connected"
        } else {
            listOf(type, at.orEmpty(), message.orEmpty(), error.orEmpty()).joinToString("|")
        }

    companion object {
        private val TERMINAL_TYPES = setOf(
            "succeeded",
            "failed",
            "cancelled",
            "interrupted",
            "__end__"
        )
    }
}
