package com.example.ui.components

import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarDefaults
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.example.R
import com.example.ui.state.MainDestination
import com.example.ui.theme.Accent
import com.example.ui.theme.AccentSoft

@Composable
fun EditorialBottomNavigationBar(
    currentTab: MainDestination,
    pendingApprovalsCount: Int,
    onSelectTab: (MainDestination) -> Unit,
    modifier: Modifier = Modifier
) {
    val destinations = listOf(
        MainDestination.HOME to R.string.nav_home,
        MainDestination.PLANNING to R.string.nav_planning,
        MainDestination.ASSISTANT to R.string.nav_assistant,
        MainDestination.LEARNING to R.string.nav_learning,
        MainDestination.PROFILE to R.string.nav_profile
    )

    NavigationBar(
        modifier = modifier,
        containerColor = MaterialTheme.colorScheme.surfaceContainerLowest,
        tonalElevation = 0.dp,
        windowInsets = NavigationBarDefaults.windowInsets
    ) {
        destinations.forEach { (destination, labelId) ->
            val selected = currentTab == destination
            val label = stringResource(labelId)
            NavigationBarItem(
                selected = selected,
                onClick = { onSelectTab(destination) },
                icon = {
                    val glyph = @Composable {
                        AtelierNavGlyph(
                            destination = destination,
                            selected = selected,
                            tint = if (selected) Accent else MaterialTheme.colorScheme.onSurfaceVariant,
                            accentDot = Accent
                        )
                    }
                    if (destination == MainDestination.ASSISTANT && pendingApprovalsCount > 0) {
                        BadgedBox(
                            badge = {
                                Badge {
                                    Text(if (pendingApprovalsCount > 99) "99+" else "$pendingApprovalsCount")
                                }
                            }
                        ) {
                            glyph()
                        }
                    } else {
                        glyph()
                    }
                },
                label = {
                    Text(
                        text = label,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                },
                alwaysShowLabel = true,
                colors = NavigationBarItemDefaults.colors(
                    selectedIconColor = Accent,
                    selectedTextColor = MaterialTheme.colorScheme.onSurface,
                    indicatorColor = AccentSoft,
                    unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
                    unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant
                ),
                modifier = Modifier.testTag("nav_${destination.route}")
            )
        }
    }
}
