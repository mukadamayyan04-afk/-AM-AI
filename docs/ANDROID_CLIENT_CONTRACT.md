# AM NOVARA Android Client Contract

This document defines the stable HTTP contract for a native Android client. It is a client integration specification, not a claim that an Android APK has been built or tested.

## Base URL and transport

- Local emulator: use the emulator host bridge for the development machine; physical Android devices use the host's LAN address.
- Production or shared-network deployments must use HTTPS and a configured bearer token.
- Never embed a long-lived server API key in an APK. Prefer a user-authenticated backend or short-lived scoped tokens.
- The server's default bind is loopback. Non-local binding refuses startup without authentication unless unauthenticated access is explicitly enabled.

## Endpoints

- `GET /health`: process health; does not prove a model checkpoint is loaded.
- `GET /ready`: model readiness; returns 503 when checkpoint/tokenizer/runtime cannot load.
- `GET /v1/models`: authenticated model listing.
- `POST /v1/chat/completions`: bounded text generation from a prompt string or structured message array.\n- `POST /v1/chat/messages`: structured multi-turn chat with optional request-scoped reference documents.\n- `POST /v1/chat/batch`: static batch generation for up to eight equal-token-length prompts; this is not continuous batching.\n- `POST /v1/memory`, `GET /v1/memory`, `GET /v1/memory/{key}`, `DELETE /v1/memory/{key}`, `DELETE /v1/memory`: local-only explicit-consent memory operations.

Request example:

```json
{
  "prompt": "[USER]\nHello\n",
  "max_new_tokens": 128,
  "temperature": 0.8,
  "top_k": 40,
  "stream": true
}
```

Streaming uses Server-Sent Events with JSON `choices[0].delta.content` chunks and a final `data: [DONE]`. Non-streaming returns `choices[0].message.content`.

## Android implementation notes

- Use OkHttp or Ktor with connection/read timeouts.
- Parse SSE incrementally; do not assume one network read equals one event.
- Cancel the HTTP call when the user cancels generation or leaves the chat.
- Keep conversation history on-device unless the user explicitly opts into a remote memory feature.
- Handle 401 (credentials), 429 (backoff), and 503 (model unavailable) separately.
- Never log bearer tokens, private prompts, or memory contents.
- Show a clear offline/server-unavailable state; do not silently fabricate model responses.

## Compatibility and limitations

- The current server accepts a single prompt string, not structured message arrays.
- The current runtime is a local PyTorch checkpoint runtime; it is not yet an Android-native on-device inference engine.
- This contract requires device/network integration tests before claiming Android readiness.


## Expanded client state and decoding contract

The chat request may include the following optional decoding fields when the deployed server version supports them:

- `top_p`: nucleus sampling threshold in (0, 1].
- `repetition_penalty`: repetition adjustment in [0.5, 2].
- `seed`: optional non-negative integer for reproducible sampling.
- `stream`: true for SSE, false for one JSON response.

Treat these as generation controls, not quality guarantees. A seed is intended to make the sampling path reproducible under the same model/runtime/device conditions; it does not promise bit-identical results across hardware or software versions.

## Suggested UI states

1. Idle / ready
2. Connecting
3. Streaming
4. Completed
5. Cancelled by user
6. Interrupted / partial response
7. Authentication required (401)
8. Rate limited (429)
9. Model unavailable (503)

Do not convert partial SSE output into a completed assistant message after a network interruption. Preserve it as interrupted content and offer an explicit retry action.

## Security checklist

- Use HTTPS outside loopback development.
- Store user credentials with platform-backed secure storage; never hardcode service secrets in the APK.
- Do not enable unauthenticated public binding.
- Redact authorization headers and user prompt bodies from telemetry.
- Apply bounded retry with exponential backoff and cancellation.
- Treat retrieved documents and tool outputs as untrusted content.

This contract is documentation only. It does not establish that a Kotlin client, APK, emulator test, physical-device test, or mobile inference backend exists.
