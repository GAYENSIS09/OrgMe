package com.example.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import com.example.data.model.AuthConfigResponse
import com.example.ui.components.EditorialKicker
import com.example.ui.components.MakeMeLearnLogoMark
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft
import com.example.ui.theme.Line
import com.example.ui.theme.Muted

/**
 * Point d'entrée de l'application.
 *
 * Aucun détail technique n'est exposé : l'utilisateur reconnaît un parcours
 * « connexion / création d'espace ». Le jeton est obtenu et stocké par le ViewModel.
 */
@Composable
fun AuthScreen(
    authConfig: AuthConfigResponse?,
    isAuthenticating: Boolean,
    authError: String?,
    onSignIn: (email: String, fullName: String) -> Unit,
    onSecureSignIn: () -> Unit,
    modifier: Modifier = Modifier
) {
    var creatingAccount by rememberSaveable { mutableStateOf(false) }
    var email by rememberSaveable { mutableStateOf("") }
    var fullName by rememberSaveable { mutableStateOf("") }
    var showValidation by rememberSaveable { mutableStateOf(false) }

    val emailValid = email.trim().contains("@") && email.trim().length >= 3
    val nameValid = fullName.trim().isNotBlank()
    val canSubmit = emailValid && (!creatingAccount || nameValid)

    Box(
        modifier = modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background),
        contentAlignment = Alignment.Center
    ) {
        Column(
            modifier = Modifier
                .widthIn(max = 460.dp)
                .fillMaxWidth()
                .padding(horizontal = 24.dp, vertical = 32.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center
        ) {
            MakeMeLearnLogoMark(size = 56.dp)
            Spacer(Modifier.height(18.dp))
            EditorialKicker("ATELIER D'ÉTUDE")
            Spacer(Modifier.height(6.dp))
            Text(
                text = if (creatingAccount) "Créons votre espace" else "Bon retour parmi nous",
                style = MaterialTheme.typography.displaySmall,
                color = MaterialTheme.colorScheme.onBackground,
                textAlign = TextAlign.Center,
                modifier = Modifier.semantics { heading() }
            )
            Spacer(Modifier.height(8.dp))
            Text(
                text = if (creatingAccount) {
                    "Quelques informations suffisent pour commencer à organiser vos études."
                } else {
                    "Retrouvez vos objectifs, votre planning et votre assistant."
                },
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                textAlign = TextAlign.Center
            )

            Spacer(Modifier.height(28.dp))

            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(
                    topStart = 20.dp,
                    topEnd = 44.dp,
                    bottomStart = 20.dp,
                    bottomEnd = 20.dp
                ),
                color = MaterialTheme.colorScheme.surfaceContainerLowest,
                border = androidx.compose.foundation.BorderStroke(1.dp, Line)
            ) {
                Column(Modifier.padding(20.dp)) {
                    authError?.let { message ->
                        Text(
                            text = message,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.error
                        )
                        Spacer(Modifier.height(10.dp))
                    }
                    when {
                        authConfig == null -> {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.Center,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                CircularProgressIndicator(
                                    modifier = Modifier.size(20.dp),
                                    strokeWidth = 2.dp,
                                    color = Accent
                                )
                                Spacer(Modifier.width(8.dp))
                                Text(
                                    "Préparation de votre espace…",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = Muted
                                )
                            }
                        }

                        authConfig.enabled && authConfig.authorizationEndpoint != null -> {
                            Text(
                                "Accédez à votre espace MakeMeLearn en toute sécurité.",
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                            Spacer(Modifier.height(18.dp))
                            Button(
                                onClick = onSecureSignIn,
                                enabled = !isAuthenticating,
                                shape = RoundedCornerShape(50),
                                modifier = Modifier.fillMaxWidth(),
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = MaterialTheme.colorScheme.primary,
                                    contentColor = MaterialTheme.colorScheme.onPrimary
                                )
                            ) {
                                if (isAuthenticating) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(18.dp),
                                        strokeWidth = 2.dp,
                                        color = MaterialTheme.colorScheme.onPrimary
                                    )
                                } else {
                                    Text("Continuer avec mon espace")
                                }
                            }
                            Spacer(Modifier.height(10.dp))
                            Text(
                                "Vous serez redirigé vers votre service de connexion, puis ramené ici automatiquement.",
                                style = MaterialTheme.typography.bodySmall,
                                color = Muted,
                                textAlign = TextAlign.Center
                            )
                        }

                        else -> {
                            OutlinedTextField(
                                value = email,
                                onValueChange = { email = it },
                                label = { Text("Adresse e-mail") },
                                placeholder = { Text("vous@exemple.com") },
                                singleLine = true,
                                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
                                isError = showValidation && !emailValid,
                                modifier = Modifier.fillMaxWidth()
                            )
                            Spacer(Modifier.height(12.dp))
                            OutlinedTextField(
                                value = fullName,
                                onValueChange = { fullName = it },
                                label = { Text("Votre nom") },
                                placeholder = { Text("Prénom Nom") },
                                singleLine = true,
                                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                                isError = showValidation && creatingAccount && !nameValid,
                                modifier = Modifier.fillMaxWidth()
                            )

                            if (showValidation && !canSubmit) {
                                Spacer(Modifier.height(8.dp))
                                Text(
                                    text = if (!emailValid) "Saisissez une adresse e-mail valide." else "Indiquez votre nom.",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.error
                                )
                            }
                            Spacer(Modifier.height(18.dp))
                            Button(
                                onClick = {
                                    showValidation = true
                                    if (canSubmit) onSignIn(email.trim(), fullName.trim())
                                },
                                enabled = !isAuthenticating,
                                shape = RoundedCornerShape(50),
                                modifier = Modifier.fillMaxWidth(),
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = MaterialTheme.colorScheme.primary,
                                    contentColor = MaterialTheme.colorScheme.onPrimary
                                )
                            ) {
                                if (isAuthenticating) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(18.dp),
                                        strokeWidth = 2.dp,
                                        color = MaterialTheme.colorScheme.onPrimary
                                    )
                                } else {
                                    Text(if (creatingAccount) "Créer mon espace" else "Se connecter")
                                }
                            }
                        }
                    }
                }
            }

            Spacer(Modifier.height(20.dp))
            TextButtonLike(
                text = if (creatingAccount) "J'ai déjà un espace" else "Je découvre MakeMeLearn",
                onClick = {
                    creatingAccount = !creatingAccount
                    showValidation = false
                }
            )
            Spacer(Modifier.height(12.dp))
            HorizontalDivider(color = Line, modifier = Modifier.fillMaxWidth(0.6f))
            Spacer(Modifier.height(12.dp))
            Text(
                text = "Vos données restent privées et synchronisées avec votre espace.",
                style = MaterialTheme.typography.bodySmall,
                color = Muted,
                textAlign = TextAlign.Center
            )
        }
    }
}

@Composable
private fun TextButtonLike(text: String, onClick: () -> Unit) {
    androidx.compose.material3.TextButton(
        onClick = onClick,
        shape = RoundedCornerShape(50),
        colors = androidx.compose.material3.ButtonDefaults.textButtonColors(
            contentColor = Accent,
            containerColor = AccentSoft.copy(alpha = 0.6f)
        )
    ) {
        Text(text, style = MaterialTheme.typography.labelLarge)
    }
}
