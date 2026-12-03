package com.example.ui.components

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.ui.state.MainDestination
import com.example.ui.theme.MakeMeLearnTheme
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class CurvedEditorialBottomBarTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun planningAndLearningTabsDispatchTheirDestinations() {
        var currentTab by mutableStateOf(MainDestination.HOME)

        composeRule.setContent {
            MakeMeLearnTheme {
                CurvedEditorialBottomBar(
                    currentTab = currentTab,
                    pendingApprovalsCount = 0,
                    onSelectTab = { currentTab = it }
                )
            }
        }

        composeRule.onNodeWithTag("nav_planning").performClick()
        composeRule.runOnIdle {
            assertEquals(MainDestination.PLANNING, currentTab)
        }
        composeRule.onNodeWithTag("nav_planning").assertIsDisplayed()

        composeRule.onNodeWithTag("nav_learning").performClick()
        composeRule.runOnIdle {
            assertEquals(MainDestination.LEARNING, currentTab)
        }
        composeRule.onNodeWithTag("nav_learning").assertIsDisplayed()
    }
}
