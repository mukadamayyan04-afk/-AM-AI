"""Optional FastAPI API with bearer auth, bounded structured chat and safe defaults."""
import json
import os
from pathlib import Path
from typing import Literal
from .runtime import NovaraRuntime
from .security import SlidingWindowLimiter, bearer_token_matches, validate_server_security
from .chat_features import prepare_chat_prompt
from .memory import LocalMemoryStore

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
    app = FastAPI(title="AM NOVARA API", version="0.3.0")

    def rt():
        return runtime if runtime is not None else get_runtime()

    def authorize(request):
        if key and not bearer_token_matches(request.headers.get("authorization"), key):
            raise HTTPException(status_code=401, detail="Valid bearer token required",
                                headers={"WWW-Authenticate": "Bearer"})
        if not limiter.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(status_code=429, detail="Rate limit exceeded; retry later")

    class ChatMessage(BaseModel):
        role: Literal["system", "user", "assistant"]
        content: str = Field(min_length=1, max_length=12000)

    class ReferenceDocument(BaseModel):
        document_id: str = Field(min_length=1, max_length=128)
        title: str = Field(min_length=1, max_length=300)
        source: str = Field(min_length=1, max_length=2000)
        text: str = Field(min_length=1, max_length=12000)

    class BatchChatRequest(BaseModel):
        prompts: list[str] = Field(min_length=1, max_length=8)
        max_new_tokens: int = Field(default=128, ge=1, le=1024)
        temperature: float = Field(default=0.8, gt=0.0, le=2.0)
        top_k: int = Field(default=40, ge=0, le=500)
        top_p: float = Field(default=1.0, gt=0.0, le=1.0)
        repetition_penalty: float = Field(default=1.0, ge=0.5, le=2.0)
        seed: int | None = Field(default=None, ge=0)

    class MemoryWrite(BaseModel):
        key: str = Field(min_length=1, max_length=128)
        value: str = Field(min_length=1, max_length=4000)
        enabled: bool

    class MemoryConsent(BaseModel):
        enabled: bool

    class ChatRequest(BaseModel):
        prompt: str | None = Field(default=None, max_length=12000)
        messages: list[ChatMessage] | None = Field(default=None, max_length=64)
        documents: list[ReferenceDocument] | None = Field(default=None, max_length=20)
        retrieval_limit: int = Field(default=4, ge=1, le=5)
        max_new_tokens: int = Field(default=128, ge=1, le=1024)
        temperature: float = Field(default=0.8, gt=0.0, le=2.0)
        top_k: int = Field(default=40, ge=0, le=500)
        top_p: float = Field(default=1.0, gt=0.0, le=1.0)
        repetition_penalty: float = Field(default=1.0, ge=0.5, le=2.0)
        seed: int | None = Field(default=None, ge=0)
        stream: bool = True

    memory_store = None

    def local_memory(request):
        nonlocal memory_store
        authorize(request)
        if security_mode != "local_only":
            raise HTTPException(status_code=403, detail="API memory is available only in local-only mode")
        if memory_store is None:
            db_path = os.getenv("NOVARA_MEMORY_DB", str(Path.home() / ".novara" / "memory.sqlite3"))
            memory_store = LocalMemoryStore(db_path)
        return memory_store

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

    @app.post("/v1/memory")
    def memory_put(req: MemoryWrite, request: Request):
        store = local_memory(request)
        try:
            return store.put("local", req.key, req.value, enabled=req.enabled)
        except (ValueError, PermissionError) as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/v1/memory")
    def memory_list(enabled: bool, request: Request):
        store = local_memory(request)
        try:
            return {"keys": store.list_keys("local", enabled=enabled)}
        except PermissionError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/v1/memory/{memory_key}")
    def memory_get(memory_key: str, enabled: bool, request: Request):
        store = local_memory(request)
        try:
            return {"memory": store.get("local", memory_key, enabled=enabled)}
        except PermissionError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.delete("/v1/memory/{memory_key}")
    def memory_delete(memory_key: str, req: MemoryConsent, request: Request):
        store = local_memory(request)
        try:
            return store.delete("local", memory_key, enabled=req.enabled)
        except PermissionError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.delete("/v1/memory")
    def memory_clear(req: MemoryConsent, request: Request):
        store = local_memory(request)
        try:
            return store.clear("local", enabled=req.enabled)
        except PermissionError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/v1/chat/batch")
    def chat_batch(req: BatchChatRequest, request: Request):
        authorize(request)
        if any(not prompt.strip() or len(prompt) > 12000 for prompt in req.prompts):
            raise HTTPException(status_code=422, detail="Each prompt must be non-empty and at most 12000 characters")
        try:
            engine = rt()
            results = engine.generate_batch(
                req.prompts, max_new_tokens=req.max_new_tokens,
                temperature=req.temperature, top_k=req.top_k, top_p=req.top_p,
                repetition_penalty=req.repetition_penalty, seed=req.seed)
            return {"choices": [{"index": i, "message": {"role": "assistant", "content": text}}
                                for i, text in enumerate(results)]}
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
        except Exception:
            raise HTTPException(status_code=503, detail="Batched inference unavailable")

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
    @app.post("/v1/chat/messages")
    def chat(req: ChatRequest, request: Request):
        authorize(request)
        if (req.prompt is None) == (req.messages is None):
            raise HTTPException(status_code=422, detail="Provide exactly one of prompt or messages")
        try:
            engine = rt()
        except Exception:
            raise HTTPException(status_code=503, detail="Model runtime is not ready")

        prompt = req.prompt
        if req.messages is not None:
            messages = [item.model_dump() if hasattr(item, "model_dump") else item.dict()
                        for item in req.messages]
            documents = [item.model_dump() if hasattr(item, "model_dump") else item.dict()
                         for item in (req.documents or [])]
            try:
                packed = prepare_chat_prompt(
                    messages, engine.tokenizer,
                    max_context_tokens=engine.config.max_seq_len,
                    reserve_new_tokens=req.max_new_tokens,
                    documents=documents,
                    retrieval_limit=req.retrieval_limit,
                )
                prompt = packed["prompt"]
            except (ValueError, TypeError) as exc:
                raise HTTPException(status_code=422, detail=str(exc))
        elif req.documents:
            raise HTTPException(status_code=422, detail="documents require structured messages")

        args = {"max_new_tokens": req.max_new_tokens, "temperature": req.temperature,
                "top_k": req.top_k, "top_p": req.top_p,
                "repetition_penalty": req.repetition_penalty, "seed": req.seed}
        if req.stream:
            def events():
                try:
                    for piece in engine.stream(prompt, **args):
                        yield "data: " + json.dumps({"choices": [{"delta": {"content": piece}}]}) + "\n\n"
                    yield "data: [DONE]\n\n"
                except Exception:
                    yield "data: " + json.dumps({"error": "Generation failed"}) + "\n\n"
            return StreamingResponse(events(), media_type="text/event-stream",
                                     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        try:
            result = engine.generate(prompt, **args)
            return {"choices": [{"message": {"role": "assistant", "content": result}}]}
        except Exception:
            raise HTTPException(status_code=500, detail="Generation failed")

    return app


app = create_app()
