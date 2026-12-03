package com.example.data.preferences

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.example.data.model.UserRead
import com.example.data.network.DynamicServerClient
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "makemelearn_prefs")

/**
 * Configuration persistée de l'app.
 *
 * Le jeton d'accès reste un détail d'implémentation : il est obtenu par le backend
 * (/auth/dev-login ou /auth/oidc/exchange) puis injecté automatiquement dans les
 * requêtes. Aucun écran ne le saisit ni ne l'affiche.
 */
data class ServerConfig(
    val baseUrl: String = DynamicServerClient.DEFAULT_BASE_URL,
    val authToken: String = "",
    val userId: String = "",
    val userEmail: String = "",
    val userName: String = "",
    val activeThreadId: String = "",
    val darkTheme: Boolean = false,
    val oidcCodeVerifier: String = "",
    val oidcState: String = "",
    val oidcNonce: String = ""
)

class AppPreferencesStore(private val context: Context) {

    private object Keys {
        val BASE_URL = stringPreferencesKey("base_url")
        val AUTH_TOKEN = stringPreferencesKey("auth_token")
        val USER_ID = stringPreferencesKey("user_id")
        val USER_EMAIL = stringPreferencesKey("user_email")
        val USER_NAME = stringPreferencesKey("user_name")
        val ACTIVE_THREAD_ID = stringPreferencesKey("active_thread_id")
        val DARK_THEME = booleanPreferencesKey("dark_theme")
        val OIDC_CODE_VERIFIER = stringPreferencesKey("oidc_code_verifier")
        val OIDC_STATE = stringPreferencesKey("oidc_state")
        val OIDC_NONCE = stringPreferencesKey("oidc_nonce")
    }

    val configFlow: Flow<ServerConfig> = context.dataStore.data.map { prefs ->
        ServerConfig(
            baseUrl = prefs[Keys.BASE_URL] ?: DynamicServerClient.DEFAULT_BASE_URL,
            authToken = prefs[Keys.AUTH_TOKEN] ?: "",
            userId = prefs[Keys.USER_ID] ?: "",
            userEmail = prefs[Keys.USER_EMAIL] ?: "",
            userName = prefs[Keys.USER_NAME] ?: "",
            activeThreadId = prefs[Keys.ACTIVE_THREAD_ID] ?: "",
            darkTheme = prefs[Keys.DARK_THEME] ?: false,
            oidcCodeVerifier = prefs[Keys.OIDC_CODE_VERIFIER] ?: "",
            oidcState = prefs[Keys.OIDC_STATE] ?: "",
            oidcNonce = prefs[Keys.OIDC_NONCE] ?: ""
        )
    }

    suspend fun saveSession(token: String, user: UserRead) {
        context.dataStore.edit { prefs ->
            prefs[Keys.AUTH_TOKEN] = token.trim()
            prefs[Keys.USER_ID] = user.id
            prefs[Keys.USER_EMAIL] = user.email
            prefs[Keys.USER_NAME] = user.fullName
        }
    }

    suspend fun clearSession() {
        context.dataStore.edit { prefs ->
            prefs.remove(Keys.AUTH_TOKEN)
            prefs.remove(Keys.USER_ID)
            prefs.remove(Keys.USER_EMAIL)
            prefs.remove(Keys.USER_NAME)
            prefs.remove(Keys.ACTIVE_THREAD_ID)
            prefs.remove(Keys.OIDC_CODE_VERIFIER)
            prefs.remove(Keys.OIDC_STATE)
            prefs.remove(Keys.OIDC_NONCE)
        }
    }

    suspend fun saveUser(id: String, email: String, fullName: String) {
        context.dataStore.edit { prefs ->
            prefs[Keys.USER_ID] = id
            prefs[Keys.USER_EMAIL] = email
            prefs[Keys.USER_NAME] = fullName
        }
    }

    suspend fun saveActiveThreadId(threadId: String) {
        context.dataStore.edit { prefs ->
            prefs[Keys.ACTIVE_THREAD_ID] = threadId
        }
    }

    suspend fun saveOidcChallenge(codeVerifier: String, state: String, nonce: String) {
        context.dataStore.edit { prefs ->
            prefs[Keys.OIDC_CODE_VERIFIER] = codeVerifier
            prefs[Keys.OIDC_STATE] = state
            prefs[Keys.OIDC_NONCE] = nonce
        }
    }

    suspend fun clearOidcChallenge() {
        context.dataStore.edit { prefs ->
            prefs.remove(Keys.OIDC_CODE_VERIFIER)
            prefs.remove(Keys.OIDC_STATE)
            prefs.remove(Keys.OIDC_NONCE)
        }
    }

    suspend fun setDarkTheme(enabled: Boolean) {
        context.dataStore.edit { prefs ->
            prefs[Keys.DARK_THEME] = enabled
        }
    }
}
