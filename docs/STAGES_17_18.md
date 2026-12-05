# AM NOVARA — Stages 17–18

## Stage 17: Structured task orchestration and evaluation

- Added a strict JSON task-plan validator with a maximum of eight sequential steps.
- Added an explicit allowlist containing a bounded arithmetic calculator and text statistics tool.
- Calculator expressions are parsed as an AST and evaluated using approved numeric operators only. No dynamic eval, shell, filesystem, network, dynamic imports, or arbitrary Python execution is exposed.
- Added deterministic task-evaluation helpers that report pass counts, pass rate, and per-case outputs from a user-supplied responder.
- This is an orchestration interface, not proof of learned reasoning. A model must be trained and separately integrated to propose plans; all proposed plans must still pass validation.

## Stage 18: API hardening and release readiness

- Added constant-time bearer-token comparison, sliding-window request limiting, bounded request fields, and generic server error messages.
- Non-local binding is refused unless a bearer API key is configured or unauthenticated access is explicitly enabled. Explicit unauthenticated remote access is unsafe and not recommended.
- Added /ready for model-runtime readiness; /health remains a liveness endpoint.
- Added a password-style API-key field to the local web UI. The key is held in page memory only and is not persisted by the UI.
- Streaming responses include no-cache / proxy-buffering headers.

## Local run

Install optional server dependencies with: pip install -e '.[server]'
Set NOVARA_CHECKPOINT and NOVARA_TOKENIZER to valid absolute file paths. Set NOVARA_HOST=127.0.0.1 and run: uvicorn novara.inference.server:app --host 127.0.0.1 --port 8000

## Remote run requirements

Set NOVARA_API_KEY to a long random secret, set NOVARA_HOST=0.0.0.0, then run the server. Put the service behind a TLS-terminating reverse proxy, restrict network access, rotate secrets, and use a process supervisor. Do not commit secrets or expose the service directly to the public internet. The built-in rate limiter is per-process and in-memory; multi-worker deployments need a shared gateway limiter. Configure CORS at the trusted reverse proxy if cross-origin access is needed.

## Validation boundaries

- Unit tests cover the allowlist, calculator restrictions, plan bounds, deterministic evaluator, auth comparison, rate limiting, and refusal of unauthenticated non-local binding.
- No live remote deployment, TLS proxy, load test, multi-worker test, or actual trained-checkpoint capability benchmark is claimed.
- The current model checkpoint is still an early CPU pilot, not a production-quality conversational model. Passing software tests does not imply strong language reasoning or reliable factual answers.