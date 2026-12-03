package com.example.ui.components

import android.text.method.LinkMovementMethod
import android.widget.TextView
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.viewinterop.AndroidView
import io.noties.markwon.Markwon
import io.noties.markwon.ext.tables.TablePlugin

private class MarkdownTextView(context: android.content.Context) : TextView(context) {
    var renderedMarkdown: String? = null
}

@Composable
fun MarkdownMessageContent(
    markdown: String,
    textColor: Color,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val markwon = remember(context) {
        Markwon.builder(context)
            .usePlugin(TablePlugin.create(context))
            .build()
    }

    AndroidView(
        modifier = modifier.fillMaxWidth(),
        factory = { viewContext ->
            MarkdownTextView(viewContext).apply {
                textSize = 16f
                setTextColor(textColor.toArgb())
                setLineSpacing(2f, 1.12f)
                setPadding(0, 0, 0, 0)
                movementMethod = LinkMovementMethod.getInstance()
            }
        },
        update = { textView ->
            textView.setTextColor(textColor.toArgb())
            if (textView.renderedMarkdown != markdown) {
                markwon.setMarkdown(textView, markdown)
                textView.renderedMarkdown = markdown
            }
        }
    )
}
