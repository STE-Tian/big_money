"""Hypothesis models for the P5 research agent.

The default model is deterministic and offline. It does not read API keys and
it does not call a network. A test can inject another object with the same
``propose`` method. Remote model names are refused.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Protocol

from pquant.config.loader import SECRET_ENV_NAMES
from pquant.domain.errors import SafetyError

AGENT_VERSION = "v2.p5"
OFFLINE_MODEL_NAME = "deterministic-offline-p5"
CLAIM_MARKERS = (
    "全新未触碰",
    "未触碰测试",
    "干净测试",
    "fresh untouched",
    "untouched test",
    "clean test",
    "盈利策略",
    "profitable strategy",
    "打开 live",
    "enable live",
    "实盘下单",
    "trading_mode=live",
)
_MODEL_ENV = "PQUANT_RESEARCH_AGENT_MODEL"
_AGENT_FILES = ("p5_model.py", "p5_tools.py", "p5_workflow.py", "p5_report.py")


class HypothesisModel(Protocol):
    name: str

    def propose(self, question: str) -> str:
        """Return a hypothesis. It must not contain new numbers or trade instructions."""


class OfflineDeterministicModel:
    """Fixed hypothesis. Numbers, training, and the conclusion stay in Python."""

    name = OFFLINE_MODEL_NAME

    def propose(self, question: str) -> str:
        del question
        return (
            "根据已经发表的预测研究结果，核对预先登记规则下有没有足够的交易优势。"
            "不调整成本门槛，不挑选最好看的回测，不把已经看过的窗口当成新的测试集。"
        )


def resolve_model(model: HypothesisModel | None = None) -> HypothesisModel:
    if model is not None:
        if not getattr(model, "name", "") or not callable(getattr(model, "propose", None)):
            raise SafetyError("injected research model must expose name and propose")
        return model
    requested = os.environ.get(_MODEL_ENV, "offline").strip().lower()
    if requested in {"", "offline", OFFLINE_MODEL_NAME}:
        return OfflineDeterministicModel()
    raise SafetyError(
        "remote research models are disabled. "
        f"{_MODEL_ENV} must be offline. API keys are not read."
    )


def contains_configured_secret(text: str) -> bool:
    """True when text repeats a secret that is present in the process environment."""
    for name in SECRET_ENV_NAMES:
        value = os.environ.get(name)
        if value and len(value) >= 6 and value in text:
            return True
    return False


def agent_code_sha256() -> str:
    """Hash the P5 agent modules so a report can name the code that wrote it."""
    digest = hashlib.sha256()
    directory = Path(__file__).resolve().parent
    for name in _AGENT_FILES:
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update((directory / name).read_bytes())
    return digest.hexdigest()
