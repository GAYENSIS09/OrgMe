package com.example

import android.content.Context
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.example.data.network.DynamicServerClient
import com.example.ui.components.WindowWidthTier
import com.example.ui.components.widthTierFor
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class ExampleRobolectricTest {

    @Test
    fun `read string from context`() {
        val context = ApplicationProvider.getApplicationContext<Context>()
        val appName = context.getString(R.string.app_name)
        assertEquals("MakeMeLearn", appName)
    }

    @Test
    fun `normalizeUrl formats host and trailing slash`() {
        assertEquals("http://10.0.2.2:8000/", DynamicServerClient.normalizeUrl("10.0.2.2:8000"))
        assertEquals("https://api.makemelearn.dev/", DynamicServerClient.normalizeUrl("https://api.makemelearn.dev"))
    }

    @Test
    fun `widthTierFor classifies responsive breakpoints`() {
        assertEquals(WindowWidthTier.Compact, widthTierFor(412.dp))
        assertEquals(WindowWidthTier.Medium, widthTierFor(700.dp))
        assertEquals(WindowWidthTier.Expanded, widthTierFor(960.dp))
    }
}
