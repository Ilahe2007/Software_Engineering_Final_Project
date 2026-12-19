"""Limits on how often one IP address may call the login, register and password endpoints.

Design pattern: Decorator, like @login_required. A view is wrapped with
@rate_limited("login") and the decorator answers 429 Too Many Requests, with a
Retry-After header, once that IP has used up its attempts in the time window.

This complements the account lockout in service.py. The lockout stops guessing
one account's password; this limit stops one IP from trying passwords across
many accounts or creating accounts in bulk.

The counters live in the memory of the app process. That is correct while
gunicorn runs a single worker process (see the Dockerfile); with several worker
processes each would keep its own counters.

Which IP is counted:
    Behind a hosting proxy (Render) the connection comes from the proxy, so
    TRUSTED_PROXY_HOPS=1 makes request.remote_addr the last X-Forwarded-For entry,
    the one the proxy itself added. Earlier entries are ignored: a client can send them.

    The website (frontend/) calls this API from its own server, so every visitor
    would otherwise share that server's IP. The frontend therefore sends the
    visitor's IP in X-Client-IP, together with X-Proxy-Secret. The header is used
    only when the secret matches FLASK_PROXY_SECRET; anyone else is counted by
    the IP of the connection.
"""
import hmac
import ipaddress
import math
import threading
import time
from collections import deque
from functools import wraps

from flask import current_app, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

CLIENT_IP_HEADER = "X-Client-IP"
PROXY_SECRET_HEADER = "X-Proxy-Secret"
MIN_PROXY_SECRET_BYTES = 32
# Above this many tracked IPs per endpoint, IPs with no recent attempts are forgotten.
PRUNE_ABOVE_KEYS = 10_000


def parse_limit(text):
    """'10/60' -> (10, 60): at most 10 attempts in any 60 seconds."""
    try:
        attempts, seconds = (int(part) for part in str(text).split("/"))
    except ValueError:
        raise ValueError(f"Rate limit '{text}' must look like 'attempts/seconds', e.g. '10/60'.")
    if attempts < 1 or seconds < 1:
        raise ValueError(f"Rate limit '{text}' needs at least 1 attempt and 1 second.")
    return attempts, seconds


class SlidingWindowLimiter:
    """Remembers the times of recent attempts per (endpoint name, IP)."""

    def __init__(self, limits, clock=time.monotonic):
        self.limits = {name: parse_limit(value) for name, value in limits.items()}
        self._clock = clock
        self._lock = threading.Lock()
        self._attempts = {name: {} for name in self.limits}

    def hit(self, name, key):
        """Count one attempt. Returns 0 if it is allowed, else the seconds to wait."""
        max_attempts, window = self.limits[name]
        now = self._clock()
        with self._lock:
            per_key = self._attempts[name]
            times = per_key.setdefault(key, deque())
            while times and times[0] <= now - window:
                times.popleft()
            if len(times) >= max_attempts:
                return max(1, math.ceil(times[0] + window - now))
            times.append(now)
            if len(per_key) > PRUNE_ABOVE_KEYS:
                self._prune(per_key, now - window)
            return 0

    @staticmethod
    def _prune(per_key, cutoff):
        for key in [key for key, times in per_key.items() if not times or times[-1] <= cutoff]:
            del per_key[key]


def client_ip():
    """The IP to count: the visitor's IP from the frontend server, or the connection's IP."""
    secret = current_app.config.get("FLASK_PROXY_SECRET")
    sent_secret = request.headers.get(PROXY_SECRET_HEADER, "")
    forwarded = request.headers.get(CLIENT_IP_HEADER, "").strip()
    if secret and forwarded and hmac.compare_digest(sent_secret.encode(), secret.encode()):
        try:
            return str(ipaddress.ip_address(forwarded))
        except ValueError:
            pass
    return request.remote_addr or "unknown"


def rate_limited(name):
    """Allow at most RATE_LIMITS[name] calls of the view per IP."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            limiter = current_app.extensions.get("rate_limiter")
            if limiter is not None:
                wait = limiter.hit(name, client_ip())
                if wait:
                    response = jsonify(
                        error="Too Many Requests",
                        message=f"Too many attempts from your network. Try again in {wait} seconds.",
                    )
                    response.status_code = 429
                    response.headers["Retry-After"] = str(wait)
                    return response
            return view(*args, **kwargs)

        return wrapper

    return decorator


def init_rate_limiter(app):
    secret = app.config.get("FLASK_PROXY_SECRET")
    if secret and len(secret.encode()) < MIN_PROXY_SECRET_BYTES:
        raise RuntimeError(
            f"FLASK_PROXY_SECRET must be at least {MIN_PROXY_SECRET_BYTES} bytes. "
            'Generate one with: python -c "import secrets; print(secrets.token_hex(32))"'
        )
    hops = app.config.get("TRUSTED_PROXY_HOPS", 0)
    if hops:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=0, x_host=0, x_port=0, x_prefix=0)
    if app.config.get("RATE_LIMIT_ENABLED"):
        app.extensions["rate_limiter"] = SlidingWindowLimiter(app.config["RATE_LIMITS"])
