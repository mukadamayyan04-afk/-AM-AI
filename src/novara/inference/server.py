"""Optional FastAPI API with bearer auth, bounded requests and safe defaults."""
import json
import os
from pathlib import Path
from .runtime import NovaraRuntime
from .security import SlidingWindowLimiter, bearer_token_matches, validate_server_security

_RUNTIME = None

def get_runtime():
    global _RUNTIME
    if _RUNTIME is None:
        checkpoint = os.environ.get("NOVARA_CHECKPOINT")
        tokenizer = os.environ.get("NOVARA_TOKENIZER")
        if not checkpoint or not tokenizer:
            raise RuntimeError("Set NOVARA_CHECKPOINT and NOVARA_TOKENIZER")
        _RUNTIME = NovaraRuntime(checkpoint, tokenizer, os.environ.get("NOVARA_DEVICE", "auto"),
                                 os.environ.get("NOVARA_QUANTIZE", "0") == "1")
    return _RUNTIME

def create_app(runtime=None, api_key=None, allow_unauthenticated=None, rate_limit=None):
    try:
        from fastapi import FastAPI, HTTPException, Request
        from fastapi.responses import HTMLResponse, StreamingResponse
        from pydantic import BaseModel, Field
    except ImportError as exc:
        raise RuntimeError("Install server extras: pip install -e '.[server]'") from exc

    key = api_key if api_key is not None else os.getenv("NOVARA_API_KEY")
    open_access = (os.getenv("NOVARA_ALLOW_UNAUTHENTICATED", "0") == "1"
                   if allow_unauthenticated is None else bool(allow_unauthenticated))
    host = os.getenv("NOVARA_HOST", "127.0.0.1")
    security_mode = validate_server_security(key, open_access, host)
    limiter = SlidingWindowLimiter(limit=rate_limit or int(os.getenv("NOVARA_RATE_LIMIT", "30")),
                                   window_seconds=60)
    app = FastAPI(title="AM NOVARA API", version="0.2.0")

    def rt():
        return runtime if runtime is not None else get_runtime()

    def authorize(request):
        if key and not bearer_token_matches(request.headers.get("authorization"), key):
            raise HTTPException(status_code=401, detail="Valid bearer token required",
                                headers={"WWW-Authenticate": "Bearer"})
        if not limiter.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(status_code=429, detail="Rate limit exceeded; retry later")

    class ChatRequest(BaseModel):
        prompt: str = Field(min_length=1, max_length=12000)
        max_new_tokens: int = Field(default=128, ge=1, le=1024)
        temperature: float = Field(default=0.8, gt=0.0, le=2.0)
        top_k: int = Field(default=40, ge=0, le=500)
        top_p: float = Field(default=1.0, gt=0.0, le=1.0)
        repetition_penalty: float = Field(default=1.0, ge=0.5, le=2.0)
        seed: int | None = Field(default=None, ge=0)
        stream: bool = True

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "AM NOVARA", "security": security_mode}

    @app.get("/ready")
    def ready():
        try:
            engine = rt()
            return {"status": "ready", "device": str(engine.device),
                    "quantized": bool(getattr(engine, "quantized", False))}
        except Exception:
            raise HTTPException(status_code=503, detail="Model runtime is not ready")

    @app.get("/v1/models")
    def models(request: Request):
        authorize(request)
        return {"data": [{"id": "am-novara", "object": "model"}]}

    @app.get("/", response_class=HTMLResponse)
    def ui():
        page = Path(__file__).resolve().parents[3] / "web" / "index.html"
        if not page.is_file():
            raise HTTPException(status_code=404, detail="Web UI is not packaged")
        return HTMLResponse(page.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

    @app.post("/v1/chat/completions")
    def chat(req: ChatRequest, request: Request):
        authorize(request)
        try:
            engine = rt()
        except Exception:
            raise HTTPException(status_code=503, detail="Model runtime is not ready")
        args = {"max_new_tokens": req.max_new_tokens, "temperature": req.temperature,
                "top_k": req.top_k, "top_p": req.top_p,
                "repetition_penalty": req.repetition_penalty, "seed": req.seed}
        if req.stream:
            def events():
                try:
                    for piece in engine.stream(req.prompt, **args):
                        yield "data: " + json.dumps({"choices": [{"delta": {"content": piece}}]}) + "\n\n"
                    yield "data: [DONE]\n\n"
                except Exception:
                    yield "data: " + json.dumps({"error": "Generation failed"}) + "\n\n"
            return StreamingResponse(events(), media_type="text/event-stream",
                                     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        try:
            result = engine.generate(req.prompt, **args)
            return {"choices": [{"message": {"role": "assistant", "content": result}}]}
        except Exception:
            raise HTTPException(status_code=500, detail="Generation failed")

    return app

app = create_app()