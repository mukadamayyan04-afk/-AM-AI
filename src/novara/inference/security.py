"""Small dependency-free API security primitives."""
import hmac
import os
import threading
import time

class SlidingWindowLimiter:
    def __init__(self, limit=30, window_seconds=60):
        self.limit = int(limit); self.window = float(window_seconds)
        if self.limit < 1 or self.window <= 0:
            raise ValueError("Rate limit and window must be positive")
        self._events = {}; self._lock = threading.Lock()
    def allow(self, key, now=None):
        now = time.monotonic() if now is None else float(now)
        with self._lock:
            recent = [stamp for stamp in self._events.get(key, []) if now - stamp < self.window]
            allowed = len(recent) < self.limit
            if allowed: recent.append(now)
            self._events[key] = recent
            return allowed

def bearer_token_matches(header, expected):
    if not expected or not isinstance(header, str) or not header.startswith("Bearer "):
        return False
    supplied = header[7:].strip()
    return bool(supplied) and hmac.compare_digest(supplied, expected)

def validate_server_security(api_key=None, allow_unauthenticated=False, host=None):
    host = host or os.getenv("NOVARA_HOST", "127.0.0.1")
    if host not in {"127.0.0.1", "localhost", "::1"} and not api_key and not allow_unauthenticated:
        raise RuntimeError("Non-local binding requires NOVARA_API_KEY; refusing insecure startup")
    if not api_key and not allow_unauthenticated and host in {"127.0.0.1", "localhost", "::1"}:
        return "local_only"
    if not api_key and allow_unauthenticated:
        return "explicit_unauthenticated"
    return "bearer_auth"