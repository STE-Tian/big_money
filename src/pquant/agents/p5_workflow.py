"""LangGraph workflow for the V2 P5 research agent.

Roles run in a fixed order. Each role calls the P5 tool whitelist.
The model may only propose a hypothesis. The report is rendered from tool results.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from pquant.agents.p5_model import HypothesisModel, resolve_model
from pquant.agents.p5_report import MISSING_ARTIFACT_REPORT, public_question, render_p5_report
from pquant.agents.p5_tools import P5ResearchToolbox
from pquant.domain.errors import DataError


class P5State(TypedDict, total=False):
    question: str
    model_name: str
    offline: bool
    node_status: dict[str, str]
    tool_trace: dict[str, Any]
    errors: list[str]
    report: str


def build_p5_graph(tools: P5ResearchToolbox, model: HypothesisModel, *, retrain: bool = False):
    def supervisor(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        proposed = model.propose(state.get("question") or "")
        trace["record_hypothesis"] = tools.invoke(
            "record_hypothesis",
            {"text": proposed, "model_name": model.name},
        )
        trace["request_registered_training"] = tools.invoke(
            "request_registered_training",
            {"confirm": retrain},
        )
        status["supervisor"] = "ok"
        return {
            "model_name": model.name,
            "offline": model.name == "deterministic-offline-p5",
            "node_status": status,
            "tool_trace": trace,
        }

    def data(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_published_identity"] = tools.invoke("read_published_identity", {})
        trace["read_data_manifest"] = tools.invoke("read_data_manifest", {})
        status["data"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def feature(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_feature_catalog"] = tools.invoke("read_feature_catalog", {})
        status["feature"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def alpha(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_alpha_results"] = tools.invoke("read_alpha_results", {})
        trace["read_shap_attribution"] = tools.invoke("read_shap_attribution", {})
        status["alpha"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def risk(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_registered_risk"] = tools.invoke("read_registered_risk", {})
        status["risk"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def validation(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_validation_record"] = tools.invoke("read_validation_record", {})
        status["validation"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def execution(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["read_execution_record"] = tools.invoke("read_execution_record", {})
        trace["quote_strategy_comparison"] = tools.invoke("quote_strategy_comparison", {})
        trace["evaluate_locked_position_rule"] = tools.invoke("evaluate_locked_position_rule", {})
        status["execution"] = "ok"
        return {"node_status": status, "tool_trace": trace}

    def supervisor_report(state: P5State) -> P5State:
        status = dict(state.get("node_status") or {})
        trace = dict(state.get("tool_trace") or {})
        trace["tool_order"] = list(tools.calls)
        question = public_question(state.get("question") or "")
        text = render_p5_report(trace, question, model.name)
        status["report"] = "ok"
        return {
            "question": question,
            "node_status": status,
            "tool_trace": trace,
            "report": text,
        }

    graph = StateGraph(P5State)
    graph.add_node("supervisor", supervisor)
    graph.add_node("data", data)
    graph.add_node("feature", feature)
    graph.add_node("alpha", alpha)
    graph.add_node("risk", risk)
    graph.add_node("validation", validation)
    graph.add_node("execution", execution)
    graph.add_node("supervisor_report", supervisor_report)
    graph.set_entry_point("supervisor")
    graph.add_edge("supervisor", "data")
    graph.add_edge("data", "feature")
    graph.add_edge("feature", "alpha")
    graph.add_edge("alpha", "risk")
    graph.add_edge("risk", "validation")
    graph.add_edge("validation", "execution")
    graph.add_edge("execution", "supervisor_report")
    graph.add_edge("supervisor_report", END)
    return graph.compile()


def run_p5_research(
    question: str,
    root: Path | None = None,
    model: HypothesisModel | None = None,
    retrain: bool = False,
) -> dict[str, Any]:
    """Run the P5 roles and return the report.

    ``retrain`` calls the existing ``scripts/train_v2_p2.py`` entry with the
    pre-registered config and no parameter payload. The default leaves the
    published artifacts untouched.
    """
    resolved = resolve_model(model)
    if not question or not str(question).strip():
        return _rejected(resolved.name, "研究问题为空。")
    if len(question) > 500:
        return _rejected(resolved.name, "研究问题过长。")
    tools = P5ResearchToolbox(Path(root) if root is not None else _default_root())
    try:
        result = build_p5_graph(tools, resolved, retrain=retrain).invoke(
            {
                "question": question.strip(),
                "model_name": resolved.name,
                "offline": resolved.name == "deterministic-offline-p5",
                "node_status": {},
                "tool_trace": {},
                "errors": [],
                "report": "",
            }
        )
    except DataError as exc:
        return _rejected(resolved.name, str(exc), report=MISSING_ARTIFACT_REPORT)
    payload = dict(result)
    payload["ok"] = not payload.get("errors") and bool(payload.get("report"))
    payload["model_name"] = resolved.name
    return payload


def _default_root() -> Path:
    from pquant.config.loader import project_root

    return project_root()


def _rejected(model_name: str, error: str, report: str = MISSING_ARTIFACT_REPORT) -> dict[str, Any]:
    return {
        "ok": False,
        "model_name": model_name,
        "offline": model_name == "deterministic-offline-p5",
        "node_status": {},
        "tool_trace": {},
        "errors": [error],
        "report": report,
    }
