package com.example.ui.screens

import android.util.Patterns
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.PersonAdd
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.example.data.model.PreferenceInput
import com.example.data.model.PreferenceUpdate
import com.example.data.model.ProfileInput
import com.example.data.model.SkillInput
import com.example.data.model.UserRegister
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import com.example.ui.components.EditorialKicker
import com.example.ui.components.SectionHeader
import com.example.ui.components.StudioCard
import com.example.ui.components.StudyActivityHeatmap
import com.example.ui.components.StudyCompositionDonut
import com.example.ui.components.StudyMomentumSplineChart
import com.example.ui.components.WeeklyStudyBarsChart
import com.example.ui.components.WindowWidthTier
import com.example.ui.components.dailyMinutesForLastDays
import com.example.ui.components.goalDomainSlices
import com.example.ui.components.studyWeekSnapshot
import com.example.ui.state.MakeMeLearnUiState
import com.example.ui.theme.Muted
import java.time.DateTimeException
import java.time.ZoneId

@Composable
fun ProfileScreen(
    state: MakeMeLearnUiState,
    widthTier: WindowWidthTier,
    onToggleDarkTheme: (Boolean) -> Unit,
    onRegisterUser: (UserRegister) -> Unit,
    onUpdatePreferences: (PreferenceUpdate) -> Unit,
    onSignOut: () -> Unit,
    modifier: Modifier = Modifier
) {
    val isWide = widthTier != WindowWidthTier.Compact

    LazyColumn(
        modifier = modifier.fillMaxSize(),
        contentPadding = PaddingValues(
            horizontal = if (widthTier == WindowWidthTier.Compact) 18.dp else 24.dp,
            vertical = 20.dp
        ),
        verticalArrangement = Arrangement.spacedBy(20.dp)
    ) {
        item {
            EditorialKicker("IDENTITE & REGLAGES")
            Text(
                "Profil et préférences",
                style = MaterialTheme.typography.displaySmall,
                modifier = Modifier.semantics { heading() }
            )
        }
        item {
            StudioCard {
                Text("Session", style = MaterialTheme.typography.titleMedium)
                Text(
                    state.serverConfig.userEmail,
                    style = MaterialTheme.typography.bodyMedium,
                    color = Muted
                )
                OutlinedButton(
                    onClick = onSignOut,
                    modifier = Modifier.fillMaxWidth().testTag("sign_out_button")
                ) {
                    Text("Se déconnecter", color = MaterialTheme.colorScheme.error)
                }
            }
        }
        item {
            val weekSnapshot = remember(state.calendarEvents, state.preferences.weeklyGoalMinutes) {
                studyWeekSnapshot(
                    events = state.calendarEvents,
                    weeklyGoalMinutes = state.preferences.weeklyGoalMinutes
                )
            }
            val heatmapMinutes = remember(state.calendarEvents) {
                dailyMinutesForLastDays(state.calendarEvents, days = 56)
            }
            Column(verticalArrangement = Arrangement.spacedBy(18.dp)) {
                StudyMomentumSplineChart(
                    dailyMinutes = weekSnapshot.dailyMinutes,
                    todayIndex = weekSnapshot.todayIndex,
                    weeklyGoalMinutes = state.preferences.weeklyGoalMinutes
                )
                if (isWide) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(18.dp),
                        verticalAlignment = Alignment.Top
                    ) {
                        WeeklyStudyBarsChart(
                            snapshot = weekSnapshot,
                            kicker = "Rythme",
                            title = "Votre semaine d'étude",
                            modifier = Modifier.weight(1f)
                        )
                        StudyCompositionDonut(
                            slices = goalDomainSlices(state.goals),
                            centerValue = "${state.goals.size}",
                            centerLabel = "objectifs",
                            kicker = "Équilibre",
                            title = "Domaines travaillés",
                            modifier = Modifier.weight(1f)
                        )
                    }
                } else {
                    WeeklyStudyBarsChart(
                        snapshot = weekSnapshot,
                        kicker = "Rythme",
                        title = "Votre semaine d'étude"
                    )
                    StudyCompositionDonut(
                        slices = goalDomainSlices(state.goals),
                        centerValue = "${state.goals.size}",
                        centerLabel = "objectifs",
                        kicker = "Équilibre",
                        title = "Domaines travaillés"
                    )
                }
                StudyActivityHeatmap(
                    dailyMinutes = heatmapMinutes,
                    todayIndex = weekSnapshot.todayIndex
                )
            }
        }
        item {
            if (isWide) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(20.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Column(
                        modifier = Modifier.weight(1f),
                        verticalArrangement = Arrangement.spacedBy(18.dp)
                    ) {
                        AppearanceCard(state, onToggleDarkTheme)
                        UserRegisterCard(state, onRegisterUser)
                    }
                    Column(
                        modifier = Modifier.weight(1f),
                        verticalArrangement = Arrangement.spacedBy(18.dp)
                    ) {
                        PreferencesEditorCard(state.preferences, onUpdatePreferences)
                    }
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(18.dp)) {
                    AppearanceCard(state, onToggleDarkTheme)
                    UserRegisterCard(state, onRegisterUser)
                    PreferencesEditorCard(state.preferences, onUpdatePreferences)
                }
            }
        }
    }
}

@Composable
private fun AppearanceCard(
    state: MakeMeLearnUiState,
    onToggleDarkTheme: (Boolean) -> Unit
) {
    StudioCard(accentBorder = true) {
        SectionHeader(title = "Apparence", icon = Icons.Outlined.Tune)
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text("Mode nuit Espresso", style = MaterialTheme.typography.titleSmall)
                Text("Bascule entre Parchemin kraft (#C8BBAA) et Espresso sombre", style = MaterialTheme.typography.bodySmall, color = Muted)
            }
            Switch(
                checked = state.serverConfig.darkTheme,
                onCheckedChange = onToggleDarkTheme,
                modifier = Modifier.testTag("dark_theme_switch")
            )
        }
    }
}

@Composable
private fun UserRegisterCard(
    state: MakeMeLearnUiState,
    onRegisterUser: (UserRegister) -> Unit
) {
    var email by remember(state.serverConfig.userEmail) { mutableStateOf(state.serverConfig.userEmail) }
    var fullName by remember(state.serverConfig.userName) { mutableStateOf(state.serverConfig.userName) }
    var profession by remember { mutableStateOf("") }
    var academicLevel by remember { mutableStateOf("") }
    var skillName by remember { mutableStateOf("") }
    var bio by remember { mutableStateOf("") }

    StudioCard {
        SectionHeader(title = "Profil apprenant", icon = Icons.Outlined.PersonAdd)
        Spacer(Modifier.height(10.dp))
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(value = fullName, onValueChange = { fullName = it }, label = { Text("Nom complet") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(
                value = email,
                onValueChange = { email = it },
                label = { Text("Adresse e-mail") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                isError = email.isNotBlank() && !Patterns.EMAIL_ADDRESS.matcher(email).matches(),
                supportingText = {
                    if (email.isNotBlank() && !Patterns.EMAIL_ADDRESS.matcher(email).matches()) {
                        Text("Vérifiez le format de l’adresse e-mail.")
                    }
                },
                modifier = Modifier.fillMaxWidth()
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(value = profession, onValueChange = { profession = it }, label = { Text("Profession") }, singleLine = true, modifier = Modifier.weight(1f))
                OutlinedTextField(value = academicLevel, onValueChange = { academicLevel = it }, label = { Text("Niveau") }, singleLine = true, modifier = Modifier.weight(1f))
            }
            OutlinedTextField(value = skillName, onValueChange = { skillName = it }, label = { Text("Competence principale") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(value = bio, onValueChange = { bio = it }, label = { Text("Bio / objectifs généraux") }, modifier = Modifier.fillMaxWidth())
            Button(
                onClick = {
                    val skills = if (skillName.isNotBlank()) listOf(SkillInput(name = skillName.trim())) else emptyList()
                    onRegisterUser(
                        UserRegister(
                            email = email.trim(),
                            fullName = fullName.trim(),
                            profile = ProfileInput(
                                academicLevel = academicLevel.trim(),
                                profession = profession.trim(),
                                bio = bio.trim(),
                                skills = skills
                            ),
                            preferences = state.preferences
                        )
                    )
                },
                enabled = email.isNotBlank() &&
                    Patterns.EMAIL_ADDRESS.matcher(email).matches() &&
                    fullName.isNotBlank(),
                shape = CircleShape,
                modifier = Modifier.fillMaxWidth().testTag("register_user_button")
            ) {
                Text("Enregistrer le profil")
            }
        }
    }
}

@Composable
private fun PreferencesEditorCard(
    prefs: PreferenceInput,
    onUpdatePreferences: (PreferenceUpdate) -> Unit
) {
    var language by remember(prefs.language) { mutableStateOf(prefs.language) }
    var tone by remember(prefs.tone) { mutableStateOf(prefs.tone) }
    var timezone by remember(prefs.timezone) { mutableStateOf(prefs.timezone) }
    var weeklyGoal by remember(prefs.weeklyGoalMinutes) { mutableStateOf(prefs.weeklyGoalMinutes.toString()) }
    var minSession by remember(prefs.minSessionMin) { mutableStateOf(prefs.minSessionMin.toString()) }
    var maxSession by remember(prefs.maxSessionMin) { mutableStateOf(prefs.maxSessionMin.toString()) }
    var reminders by remember(prefs.remindersEnabled) { mutableStateOf(prefs.remindersEnabled) }
    var motivation by remember(prefs.motivationOptIn) { mutableStateOf(prefs.motivationOptIn) }
    val minValue = minSession.toIntOrNull()
    val maxValue = maxSession.toIntOrNull()
    val weeklyValue = weeklyGoal.toIntOrNull()
    val timezoneIsValid = isValidTimeZone(timezone)
    val numberError = when {
        minValue == null || minValue < 5 -> "La durée minimale doit être d’au moins 5 minutes."
        maxValue == null || maxValue > 480 || maxValue < minValue ->
            "La durée maximale doit être supérieure au minimum et ne pas dépasser 480 minutes."
        weeklyValue == null || weeklyValue !in 30..10_080 ->
            "L’objectif hebdomadaire doit être compris entre 30 et 10 080 minutes."
        else -> null
    }

    StudioCard {
        SectionHeader(title = "Préférences d’étude", icon = Icons.Outlined.Tune)
        Spacer(Modifier.height(10.dp))
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = language,
                    onValueChange = { language = it },
                    label = { Text("Langue de réponse") },
                    placeholder = { Text("fr") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
                OutlinedTextField(
                    value = tone,
                    onValueChange = { tone = it },
                    label = { Text("Ton de réponse") },
                    placeholder = { Text("neutral") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
            }
            OutlinedTextField(
                value = timezone,
                onValueChange = { timezone = it },
                label = { Text("Fuseau horaire") },
                placeholder = { Text("Africa/Dakar") },
                supportingText = { Text("Identifiant IANA, par exemple Africa/Dakar ou Europe/Paris.") },
                isError = !timezoneIsValid,
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
            TextButton(onClick = { timezone = ZoneId.systemDefault().id }) {
                Text("Utiliser le fuseau de cet appareil")
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = minSession,
                    onValueChange = { minSession = it },
                    label = { Text("Min. (min)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    isError = minValue == null || minValue < 5,
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
                OutlinedTextField(
                    value = maxSession,
                    onValueChange = { maxSession = it },
                    label = { Text("Max. (min)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    isError = maxValue == null || maxValue > 480 || (minValue != null && maxValue < minValue),
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
                OutlinedTextField(
                    value = weeklyGoal,
                    onValueChange = { weeklyGoal = it },
                    label = { Text("Semaine") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    isError = weeklyValue == null || weeklyValue !in 30..10_080,
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
            }
            numberError?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Rappels actives", style = MaterialTheme.typography.bodyMedium)
                Switch(checked = reminders, onCheckedChange = { reminders = it })
            }
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Messages de motivation", style = MaterialTheme.typography.bodyMedium)
                Switch(checked = motivation, onCheckedChange = { motivation = it })
            }
            Button(
                onClick = {
                    onUpdatePreferences(
                        PreferenceUpdate(
                            language = language.ifBlank { null },
                            tone = tone.ifBlank { null },
                            timezone = timezone,
                            minSessionMin = minValue,
                            maxSessionMin = maxValue,
                            weeklyGoalMinutes = weeklyValue,
                            remindersEnabled = reminders,
                            motivationOptIn = motivation
                        )
                    )
                },
                enabled = numberError == null && timezoneIsValid,
                shape = CircleShape,
                modifier = Modifier.fillMaxWidth().testTag("save_preferences_button")
            ) {
                Text("Mettre à jour les préférences")
            }
        }
    }
}

private fun isValidTimeZone(value: String): Boolean {
    if (value.isBlank()) return false
    return try {
        ZoneId.of(value)
        true
    } catch (_: DateTimeException) {
        false
    }
}

