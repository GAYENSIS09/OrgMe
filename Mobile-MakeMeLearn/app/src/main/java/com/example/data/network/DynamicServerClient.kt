package com.example.data.network

import com.example.data.model.ApprovalRead
import com.example.data.model.RunEvent
import com.squareup.moshi.Moshi
import com.squareup.moshi.kotlin.reflect.KotlinJsonAdapterFactory
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.job
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.logging.HttpLoggingInterceptor
import org.json.JSONArray
import org.json.JSONObject
import retrofit2.Retrofit
import retrofit2.converter.moshi.MoshiConverterFactory
import java.io.BufferedReader
import java.io.IOException
import java.io.InputStreamReader
import java.util.concurrent.TimeUnit

class DynamicServerClient {

    private val _expiredSessions = MutableSharedFlow<String>(extraBufferCapacity = 1)
    val expiredSessions: SharedFlow<String> = _expiredSessions.asSharedFlow()

    @Volatile
    private var currentBaseUrl: String = DEFAULT_BASE_URL

    @Volatile
    private var currentAuthToken: String = ""

    private val moshi: Moshi = Moshi.Builder()
        .addLast(KotlinJsonAdapterFactory())
        .build()

    private val authInterceptor = Interceptor { chain ->
        val original = chain.request()
        val builder = original.newBuilder()
        val token = currentAuthToken.trim()
        if (token.isNotEmpty()) {
            val headerVal = if (token.startsWith("Bearer ", ignoreCase = true)) token else "Bearer $token"
            builder.header("authorization", headerVal)
        }
        chain.proceed(builder.build())
    }

    private val expiredSessionInterceptor = Interceptor { chain ->
        val request = chain.request()
        val response = chain.proceed(request)
        val authorization = request.header("authorization").orEmpty()
        val token = authorization
            .takeIf { it.startsWith("Bearer ", ignoreCase = true) }
            ?.substringAfter(' ')
            ?.trim()
            .orEmpty()
        val path = request.url.encodedPath
        val isAuthHandshake = path.endsWith("/auth/dev-login") ||
            path.endsWith("/auth/oidc/exchange") || path.endsWith("/auth/config") ||
            path.endsWith("/auth/logout")
        if (response.code == 401 && token.isNotBlank() &&
            token == currentAuthToken && !isAuthHandshake
        ) {
            _expiredSessions.tryEmit(token)
        }
        response
    }

    private val loggingInterceptor = HttpLoggingInterceptor().apply {
        level = HttpLoggingInterceptor.Level.BASIC
    }

    val okHttpClient: OkHttpClient = OkHttpClient.Builder()
        .addInterceptor(authInterceptor)
        .addInterceptor(expiredSessionInterceptor)
        .addInterceptor(loggingInterceptor)
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .writeTimeout(60, TimeUnit.SECONDS)
        .build()

    @Volatile
    private var apiService: MakeMeLearnApiService = buildService(DEFAULT_BASE_URL)

    fun updateConfig(baseUrl: String, authToken: String) {
        val normalized = normalizeUrl(baseUrl)
        currentAuthToken = authToken
        if (normalized != currentBaseUrl) {
            currentBaseUrl = normalized
            apiService = buildService(normalized)
        }
    }

    fun getService(): MakeMeLearnApiService = apiService

    fun getCurrentBaseUrl(): String = currentBaseUrl

    private fun buildService(baseUrl: String): MakeMeLearnApiService {
        return Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(okHttpClient)
            .addConverterFactory(MoshiConverterFactory.create(moshi).asLenient())
            .build()
            .create(MakeMeLearnApiService::class.java)
    }

    fun streamRunEvents(runId: String): Flow<RunEvent> = flow {
        val seen = mutableSetOf<String>()
        var attempt = 0
        while (true) {
            currentCoroutineContext().ensureActive()
            val request = Request.Builder()
                .url("${currentBaseUrl}api/v1/agents/runs/$runId/events")
                .header("Accept", "text/event-stream")
                .build()
            val call = okHttpClient.newCall(request)
            val cancellation = currentCoroutineContext().job.invokeOnCompletion { call.cancel() }
            var terminal = false
            var received = false
            try {
                call.execute().use { response ->
                    if (!response.isSuccessful) {
                        throw IOException("Le serveur a renvoyé ${response.code}")
                    }
                    val body = response.body ?: throw IOException("Réponse SSE vide")
                    BufferedReader(InputStreamReader(body.byteStream())).use { reader ->
                        var eventName = ""
                        val data = StringBuilder()
                        while (true) {
                            val line = reader.readLine() ?: break
                            when {
                                line.isEmpty() -> {
                                    val event = parseRunEvent(eventName, data.toString())
                                    if (event != null && seen.add(event.dedupeKey)) {
                                        received = true
                                        emit(event)
                                    }
                                    if (event?.isTerminal == true) {
                                        terminal = true
                                        return@use
                                    }
                                    eventName = ""
                                    data.setLength(0)
                                }
                                line.startsWith(":") -> Unit
                                line.startsWith("event:") ->
                                    eventName = line.removePrefix("event:").trim()
                                line.startsWith("data:") -> {
                                    if (data.isNotEmpty()) data.append('\n')
                                    data.append(
                                        line.removePrefix("data:").removePrefix(" ").trimEnd()
                                    )
                                }
                            }
                        }
                    }
                }
                if (received) attempt = 0
            } catch (error: IOException) {
                currentCoroutineContext().ensureActive()
                attempt += 1
                if (attempt > MAX_SSE_RECONNECT_ATTEMPTS) {
                    emit(streamErrorEvent(error.message))
                    return@flow
                }
                delay(SSE_RECONNECT_DELAYS_MS[(attempt - 1).coerceAtMost(SSE_RECONNECT_DELAYS_MS.lastIndex)])
                continue
            } finally {
                cancellation.dispose()
            }
            if (terminal) return@flow
            // An EOF without a terminal event means a proxy or the network dropped the
            // stream. Reconnect: the backend replays from the start, and `seen` removes
            // the duplicate frames.
            attempt += 1
            if (attempt > MAX_SSE_RECONNECT_ATTEMPTS) {
                emit(streamErrorEvent("Le flux d'exécution s'est interrompu."))
                return@flow
            }
            delay(SSE_RECONNECT_DELAYS_MS[(attempt - 1).coerceAtMost(SSE_RECONNECT_DELAYS_MS.lastIndex)])
        }
    }.flowOn(Dispatchers.IO)

    private fun streamErrorEvent(detail: String?): RunEvent = RunEvent(
        type = "stream_error",
        data = mapOf(
            "error" to (detail?.takeIf { it.isNotBlank() }
                ?: "La connexion au flux d'exécution a été interrompue.")
        ),
        raw = detail.orEmpty()
    )

    private fun parseRunEvent(eventName: String, payload: String): RunEvent? {
        if (payload.isBlank()) return null
        val json = runCatching { JSONObject(payload) }.getOrNull() ?: return null
        val type = (json.opt("type") as? String)?.takeIf { it.isNotBlank() }
            ?: eventName.takeIf { it.isNotBlank() }
            ?: return null
        val dataJson = json.opt("data") as? JSONObject
        val approvals = dataJson?.optJSONArray("approvals")?.let { array ->
            val adapter = moshi.adapter(ApprovalRead::class.java)
            (0 until array.length()).mapNotNull { index ->
                array.optJSONObject(index)?.let { item ->
                    runCatching { adapter.fromJson(item.toString()) }.getOrNull()
                }
            }
        }.orEmpty()
        return RunEvent(
            type = type,
            data = dataJson?.toMap().orEmpty(),
            at = (json.opt("at") as? String)?.takeIf { it.isNotBlank() },
            approvals = approvals,
            raw = payload
        )
    }

    private fun JSONObject.toMap(): Map<String, Any?> {
        val result = linkedMapOf<String, Any?>()
        val iterator = keys()
        while (iterator.hasNext()) {
            val key = iterator.next()
            result[key] = when (val value = opt(key)) {
                is JSONObject -> value.toMap()
                is JSONArray -> value.toList()
                JSONObject.NULL -> null
                else -> value
            }
        }
        return result
    }

    private fun JSONArray.toList(): List<Any?> = (0 until length()).map { index ->
        when (val value = opt(index)) {
            is JSONObject -> value.toMap()
            is JSONArray -> value.toList()
            JSONObject.NULL -> null
            else -> value
        }
    }

    companion object {
        const val DEFAULT_BASE_URL = "https://aloof-scallop-drainage.ngrok-free.dev/"

        private const val MAX_SSE_RECONNECT_ATTEMPTS = 4
        private val SSE_RECONNECT_DELAYS_MS = longArrayOf(750L, 1_500L, 3_000L)

        fun normalizeUrl(raw: String): String {
            val trimmed = raw.trim().ifEmpty { DEFAULT_BASE_URL }
            val withScheme = if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
                trimmed
            } else {
                "http://$trimmed"
            }
            return if (withScheme.endsWith("/")) withScheme else "$withScheme/"
        }
    }
}
