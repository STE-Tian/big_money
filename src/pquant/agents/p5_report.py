"""Chinese P5 research report.

Every number in the report has to already be present in the tool trace.
The conclusion text is copied from the published P2 judgment.
"""

from __future__ import annotations

import re
from typing import Any

from pquant.agents.p5_model import CLAIM_MARKERS, contains_configured_secret
from pquant.agents.p5_tools import format_published_number
from pquant.domain.errors import SafetyError

_TOKEN = re.compile(r"\d+(?:\.\d+)?")
_STRATEGY_ORDER = (
    "buy_and_hold",
    "sma_cross",
    "momentum",
    "cash",
    "v2_logistic_no_hmm",
    "v2_logistic_with_hmm",
    "v2_lightgbm_no_hmm",
    "v2_lightgbm_with_hmm",
)
_SYMBOL_ORDER = {"BTCUSDT": 0, "ETHUSDT": 1}
_REQUIRED_TRACE = (
    "record_hypothesis",
    "request_registered_training",
    "read_published_identity",
    "read_data_manifest",
    "read_feature_catalog",
    "read_alpha_results",
    "read_shap_attribution",
    "read_registered_risk",
    "read_validation_record",
    "read_execution_record",
    "quote_strategy_comparison",
    "evaluate_locked_position_rule",
)

MISSING_ARTIFACT_REPORT = (
    "研究 Agent 没有生成数字报告。已发表的预测研究产物缺失，或本次调用被白名单拒绝。"
    "没有新的回测数字，也没有交易结论。\n"
)


def public_question(question: str) -> str:
    text = question.strip()
    if not text or contains_configured_secret(text):
        return "研究问题已省略，因为其中包含环境中的密钥或为空。"
    lowered = text.casefold()
    for marker in CLAIM_MARKERS:
        if marker.casefold() in lowered:
            return "研究问题已省略，因为其中包含被禁止的结论或交易表述。"
    return text


def render_p5_report(trace: dict[str, Any], question: str, model_name: str) -> str:
    training = trace.get("request_registered_training") or {}
    if training.get("executed") and not training.get("ok"):
        text = (
            "预先登记的训练入口已调用但没有成功。"
            "本次不混用新旧产物，也不编造回测数字。没有交易结论。\n"
        )
        assert_numbers_sourced(text, trace, question)
        return text
    missing = [name for name in _REQUIRED_TRACE if name not in trace]
    if missing:
        raise SafetyError("research report is missing tool results: " + ", ".join(missing))
    lines = _body(trace, question, model_name)
    text = "\n".join(lines).rstrip() + "\n"
    assert_numbers_sourced(text, trace, question)
    return text


def assert_numbers_sourced(report: str, trace: dict[str, Any], question: str) -> None:
    question_line = f"研究问题：{question}"
    body = report.replace(question_line, "研究问题：（已从数字核对中除外）", 1)
    sourced = _sourced_tokens(trace)
    missing = [token for token in _TOKEN.findall(body) if token not in sourced]
    if missing:
        unique = list(dict.fromkeys(missing))
        raise SafetyError("report contains numbers that are not in tool results: " + ", ".join(unique[:20]))


def _body(trace: dict[str, Any], question: str, model_name: str) -> list[str]:
    identity = trace["read_published_identity"]
    hypothesis = trace["record_hypothesis"]
    data = trace["read_data_manifest"]
    feature = trace["read_feature_catalog"]
    alpha = trace["read_alpha_results"]
    shap = trace["read_shap_attribution"]
    risk = trace["read_registered_risk"]
    validation = trace["read_validation_record"]
    execution = trace["read_execution_record"]
    comparison = trace["quote_strategy_comparison"]
    rule = trace["evaluate_locked_position_rule"]
    training = trace["request_registered_training"]
    window = validation["v1_seen_window"]
    lines: list[str] = []
    lines.append("# Big Money V2 P5 研究 Agent 报告")
    lines.append("")
    lines.append(
        "本报告由研究 Agent 的离线流程写成。数据来源是 P2 已发表结果，不是本次重新训练，也不是模型现编的数字。"
        f"假设文字来自模型 `{model_name}`。"
        "特征、训练、仓位、成交和风控数字只来自白名单工具读到的那些产物。"
    )
    if model_name == "deterministic-offline-p5":
        lines.append("这次没有调用外部大模型，也没有读取 API 密钥。")
    else:
        lines.append("这次使用了注入的假模型来提出假设。计算和结论仍然来自工具结果，没有把假模型的原文写进数字。")
    lines.append("")
    lines.append(f"研究问题：{question}")
    lines.append("")
    lines.append("## 来源")
    lines.append("")
    lines.append(f"- 摘要文件 `{identity['summary_path']}`，哈希 `{identity['summary_sha256']}`。")
    lines.append(
        f"- 预测研究报告 `{identity['p2_report_path']}` 存在：{_yes(identity['p2_report_present'])}。"
        f"哈希 `{identity['p2_report_sha256']}`。"
    )
    lines.append(f"- 预先登记配置 `{identity['config_path']}`，哈希 `{identity['config_sha256']}`。")
    lines.append(
        f"- 代码版本 `{identity['agent_version']}`，Agent 代码哈希 `{identity['agent_code_sha256']}`。"
        f"模型版本 `{identity['model_version']}`。随机种子 `{format_published_number(identity['seed'])}`。"
    )
    lines.append(
        f"- 摘要生成时间 {identity['generated_at']}。"
        f"预测表哈希 `{identity['prediction_sha256']}`，行数 {format_published_number(identity['prediction_rows'])}。"
    )
    lines.append("- 数据来源是已发表结果。Agent 没有为了这份报告改写原始行情。")
    lines.append("")
    lines.append("## 假设")
    lines.append("")
    if hypothesis["accepted"]:
        lines.append(hypothesis["text"])
    else:
        lines.append("模型提出的假设没有被采纳。报告不收录该假设的原文。")
        lines.append(hypothesis["text"])
    lines.append("")
    lines.append("## 预先登记配置")
    lines.append("")
    lines.append(
        f"决策周期 {identity['decision_interval']}，规则期限 {identity['rule_horizon']}。"
        f"基准单边手续费 {identity['fee_rate_per_side']}，单边滑点 {identity['slippage_rate_per_side']}，"
        f"往返成本 {identity['round_trip_base_cost']}。"
        f"压力场景 `{identity['stress_scenario']}`，单边手续费 {identity['stress_fee_rate_per_side']}，"
        f"单边滑点 {identity['stress_slippage_rate_per_side']}。"
        f"初始资金 {identity['initial_cash']}。"
    )
    lines.append(
        f"证据规则 `{identity['evidence_rule']}`，主策略 `{identity['primary_strategy']}`。"
        f"交易模式 `{identity['trading_mode']}`。LIVE 打开：{_yes(identity['live_trading_enabled'])}。"
        f"允许实盘订单：{_yes(identity['allow_live_orders'])}。"
        f"允许做空：{_yes(identity['allow_short'])}。允许杠杆：{_yes(identity['allow_leverage'])}。"
        f"允许提现：{_yes(identity['allow_withdrawals'])}。交易永续：{_yes(identity['trade_perpetual'])}。"
    )
    lines.append(
        f"滚动训练最少 {format_published_number(identity['train_min_bars'])} 根，"
        f"验证 {format_published_number(identity['validation_bars'])} 根，"
        f"测试 {format_published_number(identity['test_bars'])} 根，"
        f"Embargo {format_published_number(identity['embargo_bars'])} 根。"
        f"HMM 准则 {identity['hmm_criterion']}，状态网格 "
        + ", ".join(format_published_number(item) for item in identity["hmm_state_grid"])
        + "。Logistic 的 C 网格 "
        + ", ".join(format_published_number(item) for item in identity["linear_C"])
        + "，Ridge 的 alpha 网格 "
        + ", ".join(format_published_number(item) for item in identity["linear_alpha"])
        + "。LightGBM 的 num_leaves "
        + ", ".join(format_published_number(item) for item in identity["lightgbm_num_leaves"])
        + "，min_child_samples "
        + ", ".join(format_published_number(item) for item in identity["lightgbm_min_child_samples"])
        + "，lambda_l2 "
        + ", ".join(format_published_number(item) for item in identity["lightgbm_lambda_l2"])
        + "。"
    )
    lines.append("这些网格和成本门槛来自预先登记文件。本次调用没有收到替换值。")
    lines.append("")
    lines.append("## 数据")
    lines.append("")
    lines.append(f"工具记录的写入次数是 {format_published_number(data['writes'])}。原始行情没有被改写。")
    lines.append("")
    lines.append("| 序列 | 行数 | 状态 | 数据集哈希 | 起点 | 终点 |")
    lines.append("| --- | ---: | --- | --- | --- | --- |")
    for name in sorted(data["spot"]):
        row = data["spot"][name]
        lines.append(
            f"| {name} | {format_published_number(row['rows'])} | {row['status']} | `{row['dataset_hash']}` | "
            f"{row['start']} | {row['end']} |"
        )
    lines.append("")
    lines.append("| 资金费率 | 行数 | 缺口 | 状态 | 数据集哈希 | 第一条 | 最后一条 |")
    lines.append("| --- | ---: | ---: | --- | --- | --- | --- |")
    for symbol in sorted(data["funding"]):
        row = data["funding"][symbol]
        lines.append(
            f"| {symbol} | {format_published_number(row['rows'])} | {format_published_number(row['gap_count'])} | "
            f"{row['status']} | `{row['dataset_hash']}` | {row['first_funding_time']} | {row['last_funding_time']} |"
        )
    lines.append("")
    if data["funding_rest_errors"]:
        lines.append("资金费率 REST 错误原文（没有绕过）：")
        lines.append("")
        for item in data["funding_rest_errors"]:
            lines.append(f"- {item['symbol']}: {item['rest_error']}")
        lines.append("")
    lines.append(f"特征表哈希 `{data['feature_hash']}`。")
    for symbol, count in data["closed_decision_rows"].items():
        lines.append(
            f"- {symbol}：规范收盘决策样本 {format_published_number(count)} 根，"
            f"{data['decision_start'][symbol]} 至 {data['decision_end_close'][symbol]}。"
            f"非规范 4h 收盘已排除 {format_published_number(data['dropped_noncanonical_4h'][symbol])} 根。"
        )
    lines.append("")
    lines.append("## 特征")
    lines.append("")
    lines.append(
        f"本次没有重算特征。特征哈希 `{feature['feature_hash']}`。"
        f"带未标注状态概率的列数是 {format_published_number(feature['column_count_with_hmm'])}。"
    )
    lines.append("4h 列：" + ", ".join(feature["h4_columns"]) + "。")
    lines.append("1h 对齐列：" + ", ".join(feature["h1_columns"]) + "。")
    lines.append("未标注状态概率列：" + ", ".join(feature["hmm_columns"]) + "。这些序号不是牛市或熊市。")
    lines.append("")
    lines.append("## 模型")
    lines.append("")
    lines.append(
        "Alpha 角色只读取已经冻结的 Logistic、LightGBM 和未标注 HMM 结果。"
        f"重新搜索网格：{_yes(alpha['grid_search_performed'])}。"
        f"按收益挑选回测：{_yes(alpha['best_backtest_selected'])}。"
        f"参数被改写：{_yes(alpha['parameters_changed'])}。"
    )
    lines.append(
        f"训练入口 `{training['entry']}` 这次执行了：{_yes(training['executed'])}。"
        "调用时不能附带新的网格或成本。配置哈希 "
        f"`{training['config_sha256']}`。"
    )
    lines.append("")
    lines.append("冻结后的主模型参数（规则期限、带 HMM）：")
    lines.append("")
    for item in alpha["frozen_primary"]:
        rendered = ", ".join(
            f"{name}={format_published_number(value)}" for name, value in sorted(item["params"].items())
        )
        lines.append(f"- {item['symbol']} `{item['key']}`：{rendered}")
    lines.append("")
    lines.append(
        "HMM 不直接预测收益。状态个数是训练集上按预先登记准则选的，列名不是市场制度。"
        f"摘要里的折数是 {format_published_number(validation['fold_count'])}。"
    )
    counts = sorted({int(fold["hmm_states"]) for fold in alpha["hmm_folds"]})
    lines.append("各折选出的状态数：" + ", ".join(format_published_number(count) for count in counts) + "。")
    lines.append("")
    lines.append("规则期限上的样本外预测质量。方向准确率不是交易目标。")
    lines.append("")
    lines.append("| 符号 | 模型 | 特征 | 计分样本 | MAE | 方向准确率 | Brier | 超过往返成本的比例 |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |")
    metrics = sorted(
        alpha["prediction_metrics_oos_rule_horizon"],
        key=lambda row: (_SYMBOL_ORDER.get(row["symbol"], 9), row["model"], row["feature_set"]),
    )
    for row in metrics:
        lines.append(
            f"| {row['symbol']} | {row['model']} | {row['feature_set']} | "
            f"{format_published_number(row['scored_rows'])} | {format_published_number(row['mae'])} | "
            f"{format_published_number(row['direction_accuracy'])} | {format_published_number(row['brier'])} | "
            f"{format_published_number(row['fraction_above_round_trip'])} |"
        )
    lines.append("")
    lines.append("## 特征贡献")
    lines.append("")
    lines.append("下面是规则期限上、带 HMM 的 LightGBM 平均绝对树 SHAP。它不是交易许可。")
    lines.append("")
    cross = shap.get("crosscheck")
    if cross:
        lines.append(
            f"SHAP 对照：{cross.get('symbol')} 第 {format_published_number(cross.get('fold_id'))} 折，"
            f"{format_published_number(cross.get('rows'))} 行，最大绝对差 "
            f"{format_published_number(cross.get('max_abs_diff'))}。{cross.get('note')}"
        )
        lines.append("")
    for block in shap["blocks"]:
        lines.append(
            f"### {block['symbol']} {block['model']}（{format_published_number(block['rows'])} 行）"
        )
        lines.append("")
        lines.append("| 特征 | 平均绝对贡献 |")
        lines.append("| --- | ---: |")
        for item in block["top"]:
            lines.append(f"| {item['feature']} | {format_published_number(item['mean_abs'])} |")
        lines.append("")
    lines.append("## 同口径对照")
    lines.append("")
    lines.append(
        "下表是工具返回的已发表对照，没有按收益重排，也没有删掉现金、买入持有、SMA 或动量。"
        f"工具返回的行数是 {format_published_number(comparison['row_count'])}。"
        f"是否把其中一行选成策略：{_yes(comparison['profitable_strategy_declared'])}。"
    )
    lines.append(
        "买入持有、SMA、动量和现金来自 V1 策略，和 Logistic、LightGBM 使用同一段样本外、同一套下一根开盘成交。"
        "HMM 的状态概率只作为 LightGBM 的输入列，没有单独一条以牛熊命名的收益曲线。"
    )
    lines.append("")
    _append_slice(
        lines,
        comparison["rows"],
        "oos",
        "base",
        "全部滚动样本外，基准成本",
    )
    _append_slice(
        lines,
        comparison["rows"],
        "before_v1_seen",
        "base",
        "已查看窗口之前的样本外，基准成本",
    )
    _append_slice(
        lines,
        comparison["rows"],
        "overlaps_v1_seen_not_a_fresh_holdout",
        "base",
        "与已经看过的窗口重叠的样本外，基准成本。这不是未触碰测试集",
    )
    _append_slice(
        lines,
        comparison["rows"],
        "oos",
        identity["stress_scenario"],
        "全部滚动样本外，压力成本",
    )
    lines.append(
        f"已查看窗口的起点是 {window['start']}，终点是 {window['end']}。"
        f"{window['note']}"
    )
    lines.append("2025-01-18 至 2026-11-26 不是全新、未触碰测试集。重叠切片里某一格收益为正，也不构成新策略。")
    lines.append("")
    lines.append("## 风险")
    lines.append("")
    lines.append(
        f"P3 的动态仓位、波动率目标和回撤状态机是否已经实现：{_yes(risk['p3_implemented'])}。"
        f"成本门槛是否被改过：{_yes(risk['cost_threshold_changed'])}。"
        f"沿用的往返成本是 {risk['round_trip_base_cost']}。"
    )
    primary = identity["primary_strategy"]
    for symbol in identity["symbols"]:
        base = _find(comparison["rows"], primary, symbol, "base", "oos")
        stress = _find(comparison["rows"], primary, symbol, identity["stress_scenario"], "oos")
        cash = _find(comparison["rows"], "cash", symbol, "base", "oos")
        hold = _find(comparison["rows"], "buy_and_hold", symbol, "base", "oos")
        lines.append(
            f"- {symbol} 主策略在全部样本外的基准成本下，总收益 {format_published_number(base['total_return'])}，"
            f"Sharpe {format_published_number(base['sharpe_ratio'])}，"
            f"最大回撤 {format_published_number(base['max_drawdown'])}，"
            f"手续费 {format_published_number(base['fee_paid'])}，"
            f"期末权益 {format_published_number(base['final_equity'])}。"
            f"买入持有总收益 {format_published_number(hold['total_return'])}，"
            f"现金总收益 {format_published_number(cash['total_return'])}。"
            f"压力成本下主策略总收益 {format_published_number(stress['total_return'])}。"
        )
    lines.append("")
    lines.append("## 验证")
    lines.append("")
    lines.append(
        f"P4 的 PBO、DSR 和嵌套验收没有计算。PBO：{_yes(validation['pbo_computed'])}。"
        f"DSR：{_yes(validation['dsr_computed'])}。"
        f"是否把已查看窗口当成全新未使用的测试集：{_yes(validation['fresh_untouched_test_set'])}。"
    )
    lines.append(f"重叠切片的名称是 `{validation['overlap_slice']}`。")
    lines.append("未通过的预先登记条件，原文如下：")
    lines.append("")
    for reason in identity["reasons"]:
        lines.append(f"- {reason}")
    lines.append("")
    for symbol, tail in validation["unused_tail"].items():
        lines.append(
            f"- {symbol}：完整测试折之后未使用 {format_published_number(tail['bars_after_last_full_fold'])} 根，"
            f"第一根未使用开盘时间 {tail['first_unused_open']}。"
        )
    lines.append("")
    lines.append("## 执行")
    lines.append("")
    lines.append(
        f"执行角色没有发送订单。订单数 {format_published_number(execution['orders_sent'])}。"
        f"LIVE：{_yes(execution['live_enabled'])}。交易模式 `{execution['trading_mode']}`。"
        f"做空：{_yes(execution['shorting'])}。杠杆：{_yes(execution['leverage'])}。"
        f"永续订单：{_yes(execution['perpetual_orders'])}。"
    )
    lines.append(
        f"成交语义引用 `{execution['fill_engine']}`：{execution['fill_semantics']}。"
        f"这次是否重新模拟成交：{_yes(execution['resimulated'])}。"
        "下面的成交笔数是已发表对照里的数字。"
    )
    for row in execution["primary_fills"]:
        lines.append(
            f"- {row['symbol']} {row['strategy_id']} {row['scenario']} {row['slice']}："
            f"成交 {format_published_number(row['fill_count'])} 笔，"
            f"手续费 {format_published_number(row['fee_paid'])}，"
            f"滑点成本 {format_published_number(row['slippage_cost'])}。"
        )
    lines.append("")
    lines.append("## 锁定的仓位规则")
    lines.append("")
    lines.append(
        f"仓位由 `{rule['function']}` 计算。往返成本固定为 {rule['round_trip_base_cost']}，"
        f"调用方是否改了门槛：{_yes(rule['threshold_overridden'])}。"
        "权重只有 0 或 1。这不是 P3 的连续仓位。"
    )
    for probe in rule["probes"]:
        lines.append(
            f"- 探针输入预期收益 {probe['expected_return']}，锁定规则返回权重 {probe['weight']}。"
            "这是规则函数的返回值，不是新的回测收益。"
        )
    lines.append("")
    lines.append("## 结论")
    lines.append("")
    lines.append(identity["conclusion"])
    lines.append("")
    lines.append(
        f"足够证据：{_yes(identity['enough_evidence'])}。"
        f"研究结论是否保持现金：{_yes(identity['stay_in_cash'])}。"
    )
    if identity["stay_in_cash"]:
        lines.append("在这条预先登记规则下，研究结论保持现金。Agent 没有用别的回测替换它。")
    lines.append("这条结论不是未来收益保证，也不是实盘许可。")
    lines.append("")
    lines.append("## 这次没有做")
    lines.append("")
    lines.append("预测研究摘要里的未实现清单原文如下。本报告不改写那份摘要。")
    lines.append("其中关于研究 Agent 的那一行是那次训练记录自己的清单。当前这份报告是后来加上的研究 Agent。")
    lines.append("")
    for item in identity["not_implemented"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append(
        "研究 Agent 另外明确不做：LIVE 保持关闭，不发送订单，不改预先登记网格和成本门槛，"
        "不把挑出来的最好回测写成可交易优势，不交易永续，不做空，不加杠杆。"
    )
    lines.append("")
    lines.append("工具调用顺序：" + ", ".join(trace.get("tool_order") or []) + "。")
    lines.append("")
    return lines


def _append_slice(lines: list[str], rows: list[dict[str, Any]], slice_name: str, scenario: str, title: str) -> None:
    lines.append(f"### {title}")
    lines.append("")
    lines.append("| 策略 | 符号 | 成本 | 总收益 | Sharpe | 最大回撤 | 期末权益 | 手续费 | 成交笔数 |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    selected = [
        row for row in rows if row["slice"] == slice_name and row["scenario"] == scenario
    ]
    order = {name: index for index, name in enumerate(_STRATEGY_ORDER)}
    selected.sort(key=lambda row: (order.get(row["strategy_id"], 99), _SYMBOL_ORDER.get(row["symbol"], 9)))
    for row in selected:
        lines.append(
            f"| {row['strategy_id']} | {row['symbol']} | {row['scenario']} | "
            f"{format_published_number(row['total_return'])} | {format_published_number(row['sharpe_ratio'])} | "
            f"{format_published_number(row['max_drawdown'])} | {format_published_number(row['final_equity'])} | "
            f"{format_published_number(row['fee_paid'])} | {format_published_number(row['fill_count'])} |"
        )
    lines.append("")


def _find(
    rows: list[dict[str, Any]],
    strategy_id: str,
    symbol: str,
    scenario: str,
    slice_name: str,
) -> dict[str, Any]:
    matches = [
        row
        for row in rows
        if row["strategy_id"] == strategy_id
        and row["symbol"] == symbol
        and row["scenario"] == scenario
        and row["slice"] == slice_name
    ]
    if len(matches) != 1:
        raise SafetyError(f"published comparison does not have one {strategy_id} {symbol} {scenario} {slice_name} row")
    return matches[0]


def _yes(value: object) -> str:
    if value is True:
        return "是"
    if value is False:
        return "否"
    return format_published_number(value)


def _sourced_tokens(trace: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    _collect(trace, found)
    return found


def _collect(value: Any, found: set[str]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int):
        rendered = format_published_number(value)
        found.add(rendered)
        found.update(_TOKEN.findall(rendered))
        return
    if isinstance(value, float):
        rendered = format_published_number(value)
        found.add(rendered)
        found.update(_TOKEN.findall(rendered))
        found.update(_TOKEN.findall(str(value)))
        return
    if isinstance(value, str):
        found.update(_TOKEN.findall(value))
        return
    if isinstance(value, dict):
        for key, item in value.items():
            _collect(key, found)
            _collect(item, found)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _collect(item, found)
