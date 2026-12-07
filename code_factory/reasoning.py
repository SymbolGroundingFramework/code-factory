"""Reasoning-effort resolution against the provider's advertised capabilities.

Measured facts (OpenRouter live catalogue, 2026-12-07, and direct calls):

- `deepseek/deepseek-v4.1-flash-1017` advertises `supported_efforts` of
  ["max", "high", "low", "none"] with `default_effort: "high"` and
  `default_enabled: true`. **`medium` is not supported.**
- Sending an unsupported effort does **not** error. A request for `medium`
  returned the same reasoning-token count as sending no reasoning field at all
  (11 tokens), while `none` returned 0. So an unsupported level is silently
  served at the model default — which for this model is `high`, the expensive end.
- A request with no reasoning field also reasons (11 tokens), which is why the
  factory's existing `{"enabled": false}` is the right default: it is the only
  form that suppresses reasoning.

Hence this module: resolve the requested level against the advertised list and
apply an explicit policy, rather than letting the provider silently escalate.
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

CATALOG_URL = "https://openrouter.ai/api/v1/models"
CACHE_PATH = Path.home() / ".dsh" / "openrouter-models.json"
CACHE_TTL_SECONDS = 24 * 3600

EFFORT_ORDER = ["none", "minimal", "low", "medium", "high", "xhigh", "max"]


class UnsupportedEffort(RuntimeError):
    """The model does not advertise the requested reasoning effort."""


def _load_cache(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if time.time() - data.get("fetched_at", 0) > CACHE_TTL_SECONDS:
        return None
    return data


def fetch_catalog(path: Path = CACHE_PATH, url: str = CATALOG_URL,
                  refresh: bool = False) -> dict:
    """Model id -> reasoning metadata, cached for a day."""
    if not refresh:
        cached = _load_cache(path)
        if cached:
            return cached["models"]
    request = urllib.request.Request(url, headers={"User-Agent": "dsh-factory/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    models = {}
    for item in payload.get("data", []):
        reasoning = item.get("reasoning") or {}
        models[item["id"]] = {
            "mandatory": bool(reasoning.get("mandatory")),
            "default_enabled": bool(reasoning.get("default_enabled")),
            "default_effort": reasoning.get("default_effort"),
            "supported_efforts": list(reasoning.get("supported_efforts") or []),
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fetched_at": time.time(), "models": models},
                               indent=2), encoding="utf-8")
    return models


def capabilities(model_id: str, models: dict) -> dict:
    info = models.get(model_id) or {}
    return {
        "supported_efforts": info.get("supported_efforts", []),
        "default_effort": info.get("default_effort"),
        "default_enabled": info.get("default_enabled", True),
        "mandatory": info.get("mandatory", False),
    }


def _nearest(requested: str, supported: list[str]) -> str | None:
    """Closest supported level at or below the request, else the closest above."""
    if not supported:
        return None
    target = EFFORT_ORDER.index(requested) if requested in EFFORT_ORDER else 0
    ordered = sorted(supported, key=lambda item: EFFORT_ORDER.index(item)
                     if item in EFFORT_ORDER else 0)
    below = [item for item in ordered
             if EFFORT_ORDER.index(item) <= target]
    return below[-1] if below else ordered[0]


def resolve(model_id: str, requested: str, models: dict,
            policy: str = "reject") -> dict:
    """Decide what to send.

    policy "reject"  raise when unsupported (the default; no silent escalation)
    policy "nearest" substitute the closest supported level, reported as such
    policy "none"    fall back to no reasoning at all
    """
    info = capabilities(model_id, models)
    supported = info["supported_efforts"]
    if requested in supported:
        return {"model": model_id, "requested": requested, "effort": requested,
                "supported": True, "policy": policy,
                "capabilities": info}
    if policy == "reject":
        raise UnsupportedEffort(
            f"{model_id} does not advertise reasoning effort {requested!r}; "
            f"supported: {supported or 'unknown'} (default behaviour would be "
            f"{info['default_effort']!r}, which is not what was asked for)")
    if policy == "nearest":
        chosen = _nearest(requested, supported)
        if chosen is None:
            raise UnsupportedEffort(
                f"{model_id} advertises no reasoning efforts at all")
        return {"model": model_id, "requested": requested, "effort": chosen,
                "supported": False, "policy": policy,
                "capabilities": info}
    if policy == "none":
        return {"model": model_id, "requested": requested, "effort": None,
                "supported": False, "policy": policy,
                "capabilities": info}
    raise ValueError(f"unknown unsupported_effort policy: {policy!r}")
