package com.amnovara.client

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.TimeUnit

private data class ChatMessage(val role: String, val content: String)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { NovaraScreen() }
    }
}

@Composable
private fun NovaraScreen() {
    val messages = remember { mutableStateListOf<ChatMessage>() }
    var baseUrl by remember { mutableStateOf("https://127.0.0.1:8000") }
    var apiKey by remember { mutableStateOf("") }
    var prompt by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("Enter your NOVARA server URL") }
    var busy by remember { mutableStateOf(false) }
    var memoryConsent by remember { mutableStateOf(false) }
    var memoryKey by remember { mutableStateOf("") }
    var memoryValue by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()

    MaterialTheme(colorScheme = darkColorScheme(
        primary = Color(0xFF75B8F2),
        background = Color(0xFF080D16),
        surface = Color(0xFF101A2A)
    )) {
        Column(
            Modifier.fillMaxSize().background(Color(0xFF080D16)).padding(12.dp)
        ) {
            Text("AM NOVARA", style = MaterialTheme.typography.titleLarge, color = Color(0xFFE8EEFC))
            Spacer(Modifier.height(8.dp))
            OutlinedTextField(baseUrl, { baseUrl = it }, label = { Text("Server URL") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(apiKey, { apiKey = it }, label = { Text("Bearer API key (optional)") },
                visualTransformation = PasswordVisualTransformation(), singleLine = true, modifier = Modifier.fillMaxWidth())
            Text(status, color = Color(0xFF9FB4D1), style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(8.dp))
            LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                itemsIndexed(messages) { _, message ->
                    Column(
                        Modifier.fillMaxWidth().padding(horizontal = 4.dp),
                        horizontalAlignment = if (message.role == "user") androidx.compose.ui.Alignment.End else androidx.compose.ui.Alignment.Start
                    ) {
                        Text(
                            message.content,
                            color = Color(0xFFE8EEFC),
                            modifier = Modifier.background(
                                if (message.role == "user") Color(0xFF1C4770) else Color(0xFF18263A),
                                RoundedCornerShape(14.dp)
                            ).padding(12.dp)
                        )
                    }
                }
            }
            OutlinedTextField(
                value = prompt, onValueChange = { prompt = it },
                label = { Text("Message NOVARA") }, minLines = 2, maxLines = 4,
                modifier = Modifier.fillMaxWidth()
            )
            Button(
                enabled = !busy && prompt.isNotBlank(),
                onClick = {
                    val text = prompt.trim()
                    prompt = ""
                    messages.add(ChatMessage("user", text))
                    busy = true
                    scope.launch {
                        try {
                            streamChat(baseUrl, apiKey, messages) { delta ->
                                val last = messages.lastOrNull()
                                if (last?.role == "assistant") {
                                    messages[messages.lastIndex] = last.copy(content = last.content + delta)
                                } else {
                                    messages.add(ChatMessage("assistant", delta))
                                }
                            }
                            status = "Response complete"
                        } catch (e: Exception) {
                            status = "Request failed: ${e.message ?: "network error"}"
                        } finally { busy = false }
                    }
                },
                modifier = Modifier.fillMaxWidth()
            ) { Text(if (busy) "Generating…" else "Send") }

            Divider(Modifier.padding(vertical = 8.dp), color = Color(0xFF26344E))
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Switch(checked = memoryConsent, onCheckedChange = { memoryConsent = it })
                Spacer(Modifier.width(8.dp))
                Text("Explicit local memory consent", color = Color(0xFFE8EEFC))
            }
            OutlinedTextField(memoryKey, { memoryKey = it }, label = { Text("Memory key") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(memoryValue, { memoryValue = it }, label = { Text("Memory value") }, minLines = 1, maxLines = 2, modifier = Modifier.fillMaxWidth())
            OutlinedButton(
                enabled = memoryConsent && !busy && memoryKey.isNotBlank() && memoryValue.isNotBlank(),
                onClick = {
                    scope.launch {
                        try {
                            saveMemory(baseUrl, apiKey, memoryKey, memoryValue)
                            status = "Memory saved locally"
                        } catch (e: Exception) {
                            status = "Memory unavailable: ${e.message ?: "local-only API required"}"
                        }
                    }
                },
                modifier = Modifier.fillMaxWidth()
            ) { Text("Save memory") }
        }
    }
}

private val http = OkHttpClient.Builder()
    .connectTimeout(15, TimeUnit.SECONDS)
    .readTimeout(0, TimeUnit.MILLISECONDS)
    .build()
private val jsonType = "application/json; charset=utf-8".toMediaType()

private suspend fun streamChat(
    base: String,
    key: String,
    messages: List<ChatMessage>,
    onDelta: suspend (String) -> Unit
) = withContext(Dispatchers.IO) {
    val array = JSONArray()
    messages.filter { it.content.isNotBlank() }.forEach {
        array.put(JSONObject().put("role", it.role).put("content", it.content))
    }
    val payload = JSONObject().put("messages", array).put("max_new_tokens", 256).put("stream", true)
    val request = Request.Builder().url(base.trimEnd('/') + "/v1/chat/messages")
        .post(payload.toString().toRequestBody(jsonType))
        .apply { if (key.isNotBlank()) header("Authorization", "Bearer $key") }
        .build()
    http.newCall(request).execute().use { response ->
        if (!response.isSuccessful) error("HTTP ${response.code}")
        val source = response.body?.source() ?: error("Empty response body")
        while (!source.exhausted()) {
            val line = source.readUtf8Line() ?: break
            if (!line.startsWith("data: ")) continue
            val data = line.removePrefix("data: ").trim()
            if (data == "[DONE]") break
            val event = JSONObject(data)
            if (event.has("error")) error(event.getString("error"))
            val delta = event.optJSONArray("choices")?.optJSONObject(0)
                ?.optJSONObject("delta")?.optString("content").orEmpty()
            if (delta.isNotEmpty()) withContext(Dispatchers.Main) { onDelta(delta) }
        }
    }
}

private suspend fun saveMemory(base: String, key: String, memoryKey: String, value: String) =
    withContext(Dispatchers.IO) {
        val payload = JSONObject().put("key", memoryKey).put("value", value).put("enabled", true)
        val request = Request.Builder().url(base.trimEnd('/') + "/v1/memory")
            .post(payload.toString().toRequestBody(jsonType))
            .apply { if (key.isNotBlank()) header("Authorization", "Bearer $key") }
            .build()
        http.newCall(request).execute().use { response ->
            if (!response.isSuccessful) error("HTTP ${response.code}; local-only memory may be disabled")
        }
    }
