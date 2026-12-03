package com.example.ui

import androidx.test.core.app.ActivityScenario
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.assertion.ViewAssertions.matches
import androidx.test.espresso.matcher.ViewMatchers.isDisplayed
import androidx.test.espresso.matcher.ViewMatchers.withId
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.example.MainActivity
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class MainActivityEspressoTest {
    @Test
    fun mainActivityLaunchesAndDisplaysItsContentView() {
        ActivityScenario.launch(MainActivity::class.java).use {
            onView(withId(android.R.id.content)).check(matches(isDisplayed()))
        }
    }
}
