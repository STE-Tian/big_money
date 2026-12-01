"""Run the deterministic LangGraph research workflow on local data."""

from __future__ import annotations

import streamlit as st

from pquant.agents.p5_workflow import run_p5_research
from pquant.agents.tools import ResearchToolbox
from pquant.agents.workflow import run_research
from pquant.config.settings import Settings
from pquant.services.market import load_candles, load_quality


def render(settings: Settings) -> None:
    st.caption("Agent 只能调用研究工具白名单。它不能下单、读取密钥，也不能执行生成的代码。")
    objective = st.text_input("研究问题", value="比较 BTC 与 ETH 上的基准策略")
    symbols = st.multiselect("标的", settings.universe_symbols, default=list(settings.universe_symbols))
    strategies = st.multiselect(
        "策略",
        ["buy_and_hold", "sma_cross", "momentum", "cash"],
        default=["buy_and_hold", "sma_cross"],
    )
    if st.button("运行研究流程"):
        candles = {}
        quality = {}
        for symbol in symbols:
            rows = load_candles(settings, symbol, settings.market_data.intervals[0])
            if rows:
                candles[symbol] = rows
                report = load_quality(settings, symbol, settings.market_data.intervals[0])
                if report:
                    quality[symbol] = report
        if not candles:
            st.info("暂无结果")
        else:
            tools = ResearchToolbox(settings, candles, quality)
            result = run_research(
                tools,
                {
                    "objective": objective,
                    "symbols": symbols,
                    "timeframe": settings.market_data.intervals[0],
                    "strategy_ids": strategies,
                    "fee_scenario": "base",
                    "slippage_scenario": "base",
                    "validation_scheme": "time_split",
                    "experiment_budget": min(10, max(1, len(symbols) * len(strategies))),
                },
            )
            st.write("节点状态")
            st.json(result.get("node_status") or {})
            st.write("run_id")
            st.write(result.get("run_ids") or "暂无结果")
            st.text(result.get("report") or "暂无结果")
    st.divider()
    st.subheader("V2 P5 离线研究")
    st.caption(
        "根据已发表的 P2 结果写研究报告。默认不调用外部模型，不重训，不改预先登记门槛，也不下单。"
    )
    p5_question = st.text_input(
        "P2 研究问题",
        value="根据已有 P2 结果，是否存在可交易优势？",
        key="p5_question",
    )
    if st.button("生成离线研究报告"):
        p5 = run_p5_research(p5_question, root=settings.root)
        st.write("节点状态")
        st.json(p5.get("node_status") or {})
        st.text(p5.get("report") or "暂无结果")
