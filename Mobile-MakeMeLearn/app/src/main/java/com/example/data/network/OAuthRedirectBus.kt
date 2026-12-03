package com.example.data.network

import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.asSharedFlow

/**
 * Relais interne du retour OIDC : MainActivity reçoit le deep link, le ViewModel le consomme.
 * Ce canal n'expose aucun détail technique à l'utilisateur.
 */
object OAuthRedirectBus {
    private val _redirect = MutableSharedFlow<String>(extraBufferCapacity = 1)
    val redirect: SharedFlow<String> = _redirect.asSharedFlow()

    fun send(uri: String) {
        _redirect.tryEmit(uri)
    }
}
