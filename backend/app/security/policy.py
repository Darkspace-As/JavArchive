"""Explicit private HTTPS configuration; never trust arbitrary forwarded headers."""
import os
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    hosts: tuple[str, ...]
    secure_cookie: bool


def load_policy():
    raw = os.getenv("APP_SECURE_COOKIE", "false").lower()
    if raw not in ("true", "false"):
        raise RuntimeError("APP_SECURE_COOKIE must be true or false")
    secure = raw == "true"
    extra = tuple(dict.fromkeys(x.strip().lower() for x in
                                os.getenv("APP_PRIVATE_HOSTS", "").split(",") if x.strip()))
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", h)
           or ".." in h or "." not in h for h in extra):
        raise RuntimeError("APP_PRIVATE_HOSTS requires explicit DNS names")
    if extra and not secure:
        raise RuntimeError("Private hosts require secure cookies and HTTPS")
    return Policy(("localhost", "127.0.0.1", *extra), secure)


policy = load_policy()
