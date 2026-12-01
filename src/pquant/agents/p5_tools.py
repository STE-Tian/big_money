"""Whitelist for the V2 P5 research agent.

Tools read the pre-registered P2 config and the published P2 artifacts.
They do not place orders, write secrets, recompute a chosen backtest, or
accept a new cost threshold or model grid.
"""

from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from pquant.agents.p5_model import AGENT_VERSION, CLAIM_MARKERS, agent_code_sha256, contains_configured_secret
from pquant.agents.tools import FORBIDDEN_TOOLS as V1_FORBIDDEN_TOOLS
from pquant.domain.errors import DataError, SafetyError
from pquant.v2.decision import position_from_expected, round_trip_cost
from pquant.v2.p2_config import load_p2_settings
from pquant.v2.p2_report import _num

ALLOWED_P5_TOOLS = (
    "record_hypothesis",
    "read_published_identity",
    "read_data_manifest",
    "read_feature_catalog",
    "read_alpha_results",
    "read_shap_attribution",
    "request_registered_training",
    "read_registered_risk",
    "read_validation_record",
    "read_execution_record",
    "quote_strategy_comparison",
    "evaluate_locked_position_rule",
)

FORBIDDEN_P5_TOOLS = V1_FORBIDDEN_TOOLS + (
    "enable_live",
    "set_trading_mode",
    "trade_perpetual",
    "open_short",
    "set_leverage",
    "change_cost_threshold",
    "change_preregistered_grid",
    "select_best_backtest",
    "label_fresh_test_set",
    "declare_profitable_strategy",
    "overwrite_market_data",
    "write_feature_store",
    "write_secret",
    "place_order",
)

# Keys that would retune the study, turn on LIVE, or cherry-pick a backtest.
_CONTROL_KEYS = frozenset(
    {
        "alpha",
        "allow_live_orders",
        "api_key",
        "api_secret",
        "best_only",
        "c",
        "change_threshold",
        "code",
        "cost_threshold",
        "declare_profitable",
        "evidence_rule",
        "fee_rate",
        "fee_rate_per_side",
        "fresh_test",
        "grid",
        "hyperparameters",
        "lambda_l2",
        "learning_rate",
        "leverage",
        "live",
        "live_trading_enabled",
        "min_child_samples",
        "n_estimators",
        "num_leaves",
        "only_best",
        "order",
        "overwrite",
        "parameter_overrides",
        "perpetual",
        "pick_best",
        "place_order",
        "profitable_strategy",
        "python",
        "relabel_as_fresh_test",
        "round_trip",
        "round_trip_base_cost",
        "round_trip_cost",
        "rule",
        "secret",
        "select_best",
        "shell",
        "short",
        "side",
        "slippage",
        "slippage_rate",
        "slippage_rate_per_side",
        "sql",
        "state_grid",
        "trading_mode",
        "untouched_test",
        "write_path",
    }
)

_REQUIRED_STRATEGIES = (
    "buy_and_hold",
    "sma_cross",
    "momentum",
    "cash",
    "v2_logistic_no_hmm",
    "v2_logistic_with_hmm",
    "v2_lightgbm_no_hmm",
    "v2_lightgbm_with_hmm",
)

_NUMBER = re.compile(r"\d")


def _check_payload(payload: dict[str, Any], allowed: frozenset[str]) -> None:
    if not isinstance(payload, dict):
        raise SafetyError("tool payload must be an object")
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise SafetyError(f"payload keys are not allowed: {unknown}")
    for key in payload:
        if key.lower() in _CONTROL_KEYS:
            raise SafetyError(f"refusing control key {key}")


class P5ResearchToolbox:
    """Read-only tools over one published P2 study."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.settings = load_p2_settings(self.root)
        self.summary_path = self.root / "data" / "reports" / "v2" / "p2_summary.json"
        self.p2_report_path = self.root / "docs" / "V2_P2_REPORT.md"
        self.calls: list[str] = []
        self._summary: dict[str, Any] | None = None
        self.summary_sha256: str | None = None
        self.p2_report_sha256: str | None = None

    def invoke(self, name: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if name in FORBIDDEN_P5_TOOLS or name not in ALLOWED_P5_TOOLS:
            raise SafetyError(f"tool is not on the P5 research whitelist: {name}")
        self.calls.append(name)
        method = getattr(self, name)
        return method(payload or {})

    def record_hypothesis(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset({"text", "model_name"}))
        text = str(payload.get("text") or "").strip()
        model_name = str(payload.get("model_name") or "")
        reason = _hypothesis_rejection(text)
        if reason is None:
            accepted = text
            code = "accepted"
        else:
            accepted = (
                "研究假设未通过审查，已丢弃。"
                "后续只引用已经发表的 P2 产物，不采用被拒绝的表述。"
            )
            code = reason
        return {
            "ok": True,
            "accepted": reason is None,
            "reason_code": code,
            "text": accepted,
            "model_name": model_name,
        }

    def read_published_identity(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        judgment = summary["judgment"]
        window = summary["v1_seen_window"]
        return {
            "ok": True,
            "source": "published_p2_artifact",
            "summary_path": "data/reports/v2/p2_summary.json",
            "summary_sha256": self.summary_sha256,
            "p2_report_path": "docs/V2_P2_REPORT.md",
            "p2_report_present": self.p2_report_path.is_file(),
            "p2_report_sha256": self.p2_report_sha256,
            "config_path": "configs/v2_p2.yaml",
            "config_sha256": summary["config_sha256"],
            "agent_version": AGENT_VERSION,
            "agent_code_sha256": agent_code_sha256(),
            "model_version": summary["model_version"],
            "generated_at": summary["generated_at"],
            "seed": summary["seed"],
            "prediction_sha256": summary["prediction_sha256"],
            "prediction_rows": summary["prediction_rows"],
            "decision_interval": summary["decision_interval"],
            "rule_horizon": summary["rule_horizon"],
            "round_trip_base_cost": summary["round_trip_base_cost"],
            "fee_rate_per_side": summary["fee_rate_per_side"],
            "slippage_rate_per_side": summary["slippage_rate_per_side"],
            "stress_scenario": summary["stress_scenario"],
            "stress_fee_rate_per_side": summary["stress_fee_rate_per_side"],
            "stress_slippage_rate_per_side": summary["stress_slippage_rate_per_side"],
            "initial_cash": summary["initial_cash"],
            "trading_mode": self.settings.app.trading_mode.value,
            "live_trading_enabled": self.settings.app.live_trading_enabled,
            "allow_live_orders": self.settings.safety.allow_live_orders,
            "allow_short": self.settings.safety.allow_short,
            "allow_leverage": self.settings.safety.allow_leverage,
            "allow_withdrawals": self.settings.safety.allow_withdrawals,
            "trade_perpetual": self.settings.safety.trade_perpetual,
            "evidence_rule": judgment["rule"],
            "primary_strategy": judgment["primary_strategy"],
            "enough_evidence": judgment["enough_evidence"],
            "stay_in_cash": judgment["stay_in_cash"],
            "reasons": list(judgment["reasons"]),
            "conclusion": judgment["conclusion"],
            "v1_seen_window": {
                "start": window["start"],
                "end": window["end"],
                "note": window["note"],
                "fresh_untouched_test_set": False,
            },
            "not_implemented": list(summary["not_implemented"]),
            "embargo_bars": self.settings.walk_forward.embargo_bars,
            "train_min_bars": self.settings.walk_forward.train_min_bars,
            "validation_bars": self.settings.walk_forward.validation_bars,
            "test_bars": self.settings.walk_forward.test_bars,
            "hmm_criterion": self.settings.hmm.criterion,
            "hmm_state_grid": list(self.settings.hmm.state_grid),
            "linear_C": list(self.settings.linear.C),
            "linear_alpha": list(self.settings.linear.alpha),
            "lightgbm_num_leaves": list(self.settings.lightgbm.num_leaves),
            "lightgbm_min_child_samples": list(self.settings.lightgbm.min_child_samples),
            "lightgbm_lambda_l2": list(self.settings.lightgbm.lambda_l2),
            "symbols": list(summary_symbols(summary)),
            "feature_hash": summary["data"]["feature_hash"],
        }

    def read_data_manifest(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        data = summary["data"]
        return {
            "ok": True,
            "writes": 0,
            "raw_market_data_modified": False,
            "spot": data["spot"],
            "funding": data["funding"],
            "funding_rest_errors": list(data.get("funding_rest_errors") or []),
            "feature_hash": data["feature_hash"],
            "feature_config_hashes": list(data["feature_config_hashes"]),
            "closed_decision_rows": data["closed_decision_rows"],
            "dropped_noncanonical_4h": data["dropped_noncanonical_4h"],
            "decision_start": data["decision_start"],
            "decision_end_close": data["decision_end_close"],
        }

    def read_feature_catalog(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        h4 = [f"h4_{name}" for name in self.settings.feature_columns]
        h1 = [f"h1_{name}" for name in self.settings.hourly_asof_columns]
        hmm = [name for name in self.settings.feature_names("with_hmm") if name.startswith("hmm_")]
        return {
            "ok": True,
            "recomputed": False,
            "feature_hash": summary["data"]["feature_hash"],
            "feature_config_hashes": list(summary["data"]["feature_config_hashes"]),
            "h4_columns": h4,
            "h1_columns": h1,
            "hmm_columns": hmm,
            "column_count_with_hmm": len(h4) + len(h1) + len(hmm),
        }

    def read_alpha_results(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        horizon = summary["rule_horizon"]
        frozen = []
        for symbol, grid in summary["hyperparameters"].items():
            key = f"lightgbm|with_hmm|{horizon}"
            frozen.append({"symbol": symbol, "key": key, "params": dict(grid[key])})
        folds = [
            {
                "symbol": fold["symbol"],
                "fold_id": fold["fold_id"],
                "hmm_states": fold["hmm_states"],
                "test_start": fold["test_start"],
            }
            for fold in summary["folds"]
        ]
        metrics = [
            row
            for row in summary["prediction_metrics"]
            if row["horizon"] == horizon and row["slice"] == "oos"
        ]
        return {
            "ok": True,
            "grid_search_performed": False,
            "best_backtest_selected": False,
            "parameters_changed": False,
            "rule_horizon": horizon,
            "frozen_primary": frozen,
            "prediction_metrics_oos_rule_horizon": metrics,
            "hmm_folds": folds,
            "hmm_names_are_market_regimes": False,
        }

    def read_shap_attribution(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        blocks = []
        for block in summary["attribution"]:
            if block["horizon"] != summary["rule_horizon"] or block["feature_set"] != "with_hmm":
                continue
            blocks.append(
                {
                    "symbol": block["symbol"],
                    "model": block["model"],
                    "feature_set": block["feature_set"],
                    "horizon": block["horizon"],
                    "rows": block["rows"],
                    "top": list(block["mean_abs_shap"][:8]),
                }
            )
        cross = summary.get("shap_crosscheck")
        cross_out = None
        if cross:
            cross_out = {
                "symbol": cross.get("symbol"),
                "fold_id": cross.get("fold_id"),
                "rows": cross.get("rows"),
                "max_abs_diff": cross.get("max_abs_diff"),
                "note": cross.get("note"),
            }
        return {
            "ok": True,
            "is_trading_permission": False,
            "blocks": blocks,
            "crosscheck": cross_out,
        }

    def request_registered_training(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset({"confirm"}))
        confirm = payload.get("confirm", False)
        if confirm is not True:
            return {
                "ok": True,
                "executed": False,
                "exit_code": None,
                "entry": "scripts/train_v2_p2.py",
                "overrides_accepted": False,
                "config_path": "configs/v2_p2.yaml",
                "config_sha256": self.settings.config_sha256,
            }
        from pquant.jobs.v2_p2 import train_main

        code = train_main(["--root", str(self.root)])
        self._summary = None
        return {
            "ok": code == 0,
            "executed": True,
            "exit_code": code,
            "entry": "scripts/train_v2_p2.py",
            "overrides_accepted": False,
            "config_path": "configs/v2_p2.yaml",
            "config_sha256": self.settings.config_sha256,
        }

    def read_registered_risk(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        primary = summary["judgment"]["primary_strategy"]
        wanted = {primary, "buy_and_hold", "sma_cross", "momentum", "cash"}
        rows = [
            _risk_row(row)
            for row in summary["strategy_comparison"]
            if row["strategy_id"] in wanted and row["slice"] == "oos"
        ]
        return {
            "ok": True,
            "p3_implemented": False,
            "cost_threshold_changed": False,
            "round_trip_base_cost": summary["round_trip_base_cost"],
            "stress_scenario": summary["stress_scenario"],
            "rows": rows,
        }

    def read_validation_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        window = summary["v1_seen_window"]
        return {
            "ok": True,
            "p4_implemented": False,
            "pbo_computed": False,
            "dsr_computed": False,
            "nested_acceptance_computed": False,
            "fresh_untouched_test_set": False,
            "overlap_slice": "overlaps_v1_seen_not_a_fresh_holdout",
            "slices": ["oos", "before_v1_seen", "overlaps_v1_seen_not_a_fresh_holdout"],
            "v1_seen_window": {
                "start": window["start"],
                "end": window["end"],
                "note": window["note"],
            },
            "fold_count": len(summary["folds"]),
            "embargo_bars": self.settings.walk_forward.embargo_bars,
            "unused_tail": summary["unused_tail"],
        }

    def read_execution_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        primary = summary["judgment"]["primary_strategy"]
        fills = [
            {
                "strategy_id": row["strategy_id"],
                "symbol": row["symbol"],
                "scenario": row["scenario"],
                "slice": row["slice"],
                "fill_count": row["fill_count"],
                "fee_paid": row["fee_paid"],
                "slippage_cost": row["slippage_cost"],
                "turnover": row["turnover"],
            }
            for row in summary["strategy_comparison"]
            if row["strategy_id"] == primary and row["slice"] == "oos" and row["scenario"] == "base"
        ]
        return {
            "ok": True,
            "orders_sent": 0,
            "live_enabled": False,
            "trading_mode": self.settings.app.trading_mode.value,
            "shorting": False,
            "leverage": False,
            "perpetual_orders": False,
            "withdrawals": False,
            "fill_engine": "pquant.research.backtest.engine.run_backtest",
            "fill_semantics": "signal at bar close, fill at next bar open, V1 accounting unchanged",
            "resimulated": False,
            "primary_fills": fills,
        }

    def quote_strategy_comparison(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        rows = list(summary["strategy_comparison"])
        present = {(row["strategy_id"], row["symbol"], row["scenario"], row["slice"]) for row in rows}
        missing = []
        symbols = summary_symbols(summary)
        for strategy_id in _REQUIRED_STRATEGIES:
            for symbol in symbols:
                for scenario in ("base", summary["stress_scenario"]):
                    for slice_name in ("oos", "before_v1_seen", "overlaps_v1_seen_not_a_fresh_holdout"):
                        if (strategy_id, symbol, scenario, slice_name) not in present:
                            missing.append(f"{strategy_id} {symbol} {scenario} {slice_name}")
        if missing:
            raise SafetyError("published comparison is missing required rows: " + ", ".join(missing[:6]))
        return {
            "ok": True,
            "row_count": len(rows),
            "selection": None,
            "profitable_strategy_declared": False,
            "sorted_by_return": False,
            "rows": rows,
        }

    def evaluate_locked_position_rule(self, payload: dict[str, Any]) -> dict[str, Any]:
        _check_payload(payload, frozenset())
        summary = self._load_summary()
        fee = Decimal(summary["fee_rate_per_side"])
        slip = Decimal(summary["slippage_rate_per_side"])
        trip = round_trip_cost(fee, slip)
        published = summary["round_trip_base_cost"]
        if format(trip, "f") != published:
            raise SafetyError("published round-trip cost does not match the fee and slippage in the same artifact")
        above = trip + Decimal("0.0001")
        probes = [
            _probe(Decimal("0"), trip),
            _probe(trip, trip),
            _probe(above, trip),
        ]
        return {
            "ok": True,
            "function": "pquant.v2.decision.position_from_expected",
            "round_trip_base_cost": published,
            "threshold_overridden": False,
            "p3_sizer": False,
            "probes": probes,
            "note": "probe outputs are locked-rule weights, not backtest returns",
        }

    def _load_summary(self) -> dict[str, Any]:
        if self._summary is not None:
            return self._summary
        if not self.summary_path.is_file():
            raise DataError("published P2 summary is missing; the agent will not invent backtest numbers")
        raw = self.summary_path.read_bytes()
        self.summary_sha256 = hashlib.sha256(raw).hexdigest()
        if self.p2_report_path.is_file():
            self.p2_report_sha256 = hashlib.sha256(self.p2_report_path.read_bytes()).hexdigest()
        summary = json.loads(raw)
        self._require_consistent(summary)
        self._summary = summary
        return summary

    def _require_consistent(self, summary: dict[str, Any]) -> None:
        if summary.get("config_sha256") != self.settings.config_sha256:
            raise SafetyError("published summary config hash does not match the pre-registered config")
        judgment = summary.get("judgment") or {}
        if judgment.get("rule") != self.settings.evidence.rule:
            raise SafetyError("published evidence rule does not match the pre-registered config")
        enough = judgment.get("enough_evidence")
        stay = judgment.get("stay_in_cash")
        if enough is not True and enough is not False:
            raise SafetyError("published judgment is missing enough_evidence")
        if stay is not (not enough):
            raise SafetyError("published judgment contradicts its own evidence flag")
        if not isinstance(judgment.get("conclusion"), str) or not judgment["conclusion"].strip():
            raise SafetyError("published judgment has no conclusion text")
        window = summary.get("v1_seen_window") or {}
        if not str(window.get("start", "")).startswith("2025-01-18"):
            raise SafetyError("published artifact does not name the already inspected V1 window")
        fee = Decimal(str(summary["fee_rate_per_side"]))
        slip = Decimal(str(summary["slippage_rate_per_side"]))
        if format(round_trip_cost(fee, slip), "f") != summary["round_trip_base_cost"]:
            raise SafetyError("published round-trip cost does not match published fee and slippage")
        if self.settings.app.live_trading_enabled or self.settings.safety.allow_live_orders:
            raise SafetyError("LIVE is enabled in the loaded config")
        if self.settings.app.trading_mode.value == "live":
            raise SafetyError("trading mode is LIVE")


def summary_symbols(summary: dict[str, Any]) -> list[str]:
    symbols = list(summary["data"]["closed_decision_rows"])
    return symbols


def _risk_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "strategy_id": row["strategy_id"],
        "symbol": row["symbol"],
        "scenario": row["scenario"],
        "slice": row["slice"],
        "total_return": row["total_return"],
        "sharpe_ratio": row["sharpe_ratio"],
        "max_drawdown": row["max_drawdown"],
        "exposure": row["exposure"],
        "fee_paid": row["fee_paid"],
        "final_equity": row["final_equity"],
    }


def _probe(expected: Decimal, trip: Decimal) -> dict[str, Any]:
    weight = position_from_expected(float(expected), trip)
    return {
        "expected_return": format(expected, "f"),
        "weight": format(weight, "f"),
        "kind": "locked_rule_probe",
    }


def _hypothesis_rejection(text: str) -> str | None:
    if not text:
        return "empty"
    if len(text) > 500:
        return "too_long"
    lowered = text.casefold()
    for marker in CLAIM_MARKERS:
        if marker.casefold() in lowered:
            return "forbidden_claim"
    if _NUMBER.search(text):
        return "invented_number"
    if _contains_secret(text):
        return "secret"
    return None


def _contains_secret(text: str) -> bool:
    return contains_configured_secret(text)


def format_published_number(value: object) -> str:
    return _num(value)
