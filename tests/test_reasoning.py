"""Reasoning-effort resolution tests."""
from __future__ import annotations

import pytest

from code_factory.reasoning import (UnsupportedEffort, capabilities, resolve)

CATALOG = {
    "deepseek/deepseek-v4.1-flash-1017": {
        "mandatory": False, "default_enabled": True, "default_effort": "high",
        "supported_efforts": ["max", "high", "low", "none"]},
    "vendor/mandatory-thinker": {
        "mandatory": True, "default_enabled": True, "default_effort": "max",
        "supported_efforts": ["max"]},
}


def test_capabilities_are_read_from_the_catalog():
    info = capabilities("deepseek/deepseek-v4.1-flash-1017", CATALOG)
    assert info["default_effort"] == "high"
    assert "medium" not in info["supported_efforts"]
    assert capabilities("unknown/model", CATALOG)["supported_efforts"] == []


def test_supported_effort_passes_through():
    result = resolve("deepseek/deepseek-v4.1-flash-1017", "low", CATALOG)
    assert result["effort"] == "low"
    assert result["supported"] is True


def test_unsupported_effort_is_rejected_not_silently_defaulted():
    # The provider serves "medium" at the model default (high); that is exactly
    # the silent escalation this policy exists to prevent.
    with pytest.raises(UnsupportedEffort) as excinfo:
        resolve("deepseek/deepseek-v4.1-flash-1017", "medium", CATALOG)
    assert "does not advertise" in str(excinfo.value)
    assert "high" in str(excinfo.value)


def test_nearest_policy_chooses_the_level_below():
    result = resolve("deepseek/deepseek-v4.1-flash-1017", "medium", CATALOG,
                     policy="nearest")
    assert result["effort"] == "low"
    assert result["supported"] is False


def test_none_policy_turns_reasoning_off():
    result = resolve("deepseek/deepseek-v4.1-flash-1017", "xhigh", CATALOG,
                     policy="none")
    assert result["effort"] is None


def test_unknown_model_with_reject_policy_raises():
    with pytest.raises(UnsupportedEffort):
        resolve("unknown/model", "low", CATALOG)


def test_mandatory_reasoning_model_only_accepts_its_level():
    result = resolve("vendor/mandatory-thinker", "max", CATALOG)
    assert result["effort"] == "max"
    assert result["capabilities"]["mandatory"] is True
