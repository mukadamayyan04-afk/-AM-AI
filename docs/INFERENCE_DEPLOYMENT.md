# Stage 9 — Inference and deployment

## Native runtime

    python -m novara.inference.export --checkpoint runs/novara-base/best.pt --tokenizer artifacts/novara-bpe.json --output dist/novara --version 0.1.0
    python -m novara.inference.cli --checkpoint dist/novara/model.pt --tokenizer dist/novara/tokenizer.json --prompt "Hello"

## API and chat UI

Install optional server dependencies and set checkpoint paths:

    pip install -e '.[server]'
    export NOVARA_CHECKPOINT=dist/novara/model.pt
    export NOVARA_TOKENIZER=dist/novara/tokenizer.json
    uvicorn novara.inference.server:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/. API endpoints: GET /health, GET /v1/models, POST /v1/chat/completions with prompt, max_new_tokens, temperature, top_k, and stream.

Keep the server bound to localhost unless authentication, rate limiting, request limits, TLS, and deployment hardening are added. This is a local development interface, not a public multi-user production service.

## CPU/GPU and quantization

The runtime automatically selects CUDA when available, otherwise CPU. Set NOVARA_DEVICE=cpu or cuda to override. NOVARA_QUANTIZE=1 enables dynamic INT8 linear quantization on CPU only; benchmark quality, speed, and memory before adopting it. It is not a trained low-bit checkpoint and is not supported on CUDA in this implementation.

## Version registry and export

The local JSON model registry stores immutable version entries with SHA-256 hashes and an active-version pointer. The native export bundle contains model checkpoint, tokenizer, config, and SHA-256 manifest. It is a portable NOVARA bundle, not ONNX, GGUF, TensorRT, or a mobile binary.