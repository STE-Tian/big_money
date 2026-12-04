# Big Money V2 P5 研究 Agent 报告

本报告由研究 Agent 的离线流程写成。数据来源是 P2 已发表结果，不是本次重新训练，也不是模型现编的数字。假设文字来自模型 `deterministic-offline-p5`。特征、训练、仓位、成交和风控数字只来自白名单工具读到的那些产物。
这次没有调用外部大模型，也没有读取 API 密钥。

研究问题：根据已有 P2 结果，是否存在可交易优势？

## 来源

- 摘要文件 `data/reports/v2/p2_summary.json`，哈希 `c892eb0758e3903ef3bf6c2223512bcb8b76ad2cd24123455e61ef04c2346147`。
- 预测研究报告 `docs/V2_P2_REPORT.md` 存在：是。哈希 `7c39cd8f63c5821ad624d383fd19379bcf37de9a87babd9a1d7a87a189d951b8`。
- 预先登记配置 `configs/v2_p2.yaml`，哈希 `aec583d668362b1808d95eacbb048c555b6dca08a8bc011749aeba293ec0554d`。
- 代码版本 `v2.p5`，Agent 代码哈希 `97124c21232eb8306f9d2c66fa94d88cc78f7c05e8e09d0d4decce7ca3acc592`。模型版本 `v2.p2`。随机种子 `157`。
- 摘要生成时间 2026-11-27T14:58:09.155431+00:00。预测表哈希 `9d4055dd4c4f684dd23c238a983436e085770b67115b13c263eac005e2a88e3a`，行数 284832。
- 数据来源是已发表结果。Agent 没有为了这份报告改写原始行情。

## 假设

根据已经发表的预测研究结果，核对预先登记规则下有没有足够的交易优势。不调整成本门槛，不挑选最好看的回测，不把已经看过的窗口当成新的测试集。

## 预先登记配置

决策周期 4h，规则期限 24h。基准单边手续费 0.001，单边滑点 0.0005，往返成本 0.0030。压力场景 `stress_2`，单边手续费 0.002，单边滑点 0.002。初始资金 10000。
证据规则 `lightgbm_with_hmm_positive_net_both_symbols`，主策略 `v2_lightgbm_with_hmm`。交易模式 `research`。LIVE 打开：否。允许实盘订单：否。允许做空：否。允许杠杆：否。允许提现：否。交易永续：否。
滚动训练最少 2190 根，验证 540 根，测试 540 根，Embargo 6 根。HMM 准则 bic，状态网格 2, 3, 4。Logistic 的 C 网格 0.1, 1, 10，Ridge 的 alpha 网格 0.1, 1, 10。LightGBM 的 num_leaves 15, 31，min_child_samples 50, 200，lambda_l2 1, 10。
这些网格和成本门槛来自预先登记文件。本次调用没有收到替换值。

## 数据

工具记录的写入次数是 0。原始行情没有被改写。

| 序列 | 行数 | 状态 | 数据集哈希 | 起点 | 终点 |
| --- | ---: | --- | --- | --- | --- |
| BTCUSDT_1h | 60497 | qualified | `2c00e980c50f718f41e8943a387633a6c138e95227985cc219330831f992caac` | 2020-01-01T00:00:00+00:00 | 2026-11-26T23:59:59.999000+00:00 |
| BTCUSDT_4h | 15131 | qualified | `59cd04922d8e1f44e19e6322af1aabeb48c8f62c7bc1a6529475d4b56741341c` | 2020-01-01T00:00:00+00:00 | 2026-11-26T23:59:59.999000+00:00 |
| ETHUSDT_1h | 60497 | qualified | `fdf603bd08a14401bd9f7462cffe170b41ced4af2a10dff80ef2bbf769721430` | 2020-01-01T00:00:00+00:00 | 2026-11-26T23:59:59.999000+00:00 |
| ETHUSDT_4h | 15131 | qualified | `48f8c33c3926dec05aaaf120ce1e4d2f2589fe45c6f70d9ae207d725b410e2bc` | 2020-01-01T00:00:00+00:00 | 2026-11-26T23:59:59.999000+00:00 |

| 资金费率 | 行数 | 缺口 | 状态 | 数据集哈希 | 第一条 | 最后一条 |
| --- | ---: | ---: | --- | --- | --- | --- |
| BTCUSDT | 7488 | 0 | qualified | `6b62d27533fb1c87c8532bf672ddec45ddfe163392a059ad92c98bdd5d7772ea` | 2020-01-01T00:00:00+00:00 | 2026-10-31T16:00:00+00:00 |
| ETHUSDT | 7488 | 0 | qualified | `d9de0043b86e0d084987f3e2cde6197da971865be4e9009fd39f2b7bf73d4233` | 2020-01-01T00:00:00+00:00 | 2026-10-31T16:00:00+00:00 |

资金费率 REST 错误原文（没有绕过）：

- BTCUSDT: HTTP 451 from fapi.binance.com fundingRate. Public funding REST is unavailable from this location. The collector does not bypass that restriction. Published data.binance.vision fundingRate archives are used when they exist.
- ETHUSDT: HTTP 451 from fapi.binance.com fundingRate. Public funding REST is unavailable from this location. The collector does not bypass that restriction. Published data.binance.vision fundingRate archives are used when they exist.

特征表哈希 `5efb7df2b861501d897fc51af59fe22c3c0c911aa6106d2b8c0d089371e1fa75`。
- BTCUSDT：规范收盘决策样本 15122 根，2020-01-01T00:00:00+00:00 至 2026-11-26T23:59:59.999000+00:00。非规范 4h 收盘已排除 9 根。
- ETHUSDT：规范收盘决策样本 15122 根，2020-01-01T00:00:00+00:00 至 2026-11-26T23:59:59.999000+00:00。非规范 4h 收盘已排除 9 根。

## 特征

本次没有重算特征。特征哈希 `5efb7df2b861501d897fc51af59fe22c3c0c911aa6106d2b8c0d089371e1fa75`。带未标注状态概率的列数是 29。
4h 列：h4_taker_imbalance, h4_taker_imbalance_roll, h4_taker_buy_exceeds_sell_roll, h4_taker_imbalance_quote, h4_taker_imbalance_quote_roll, h4_log_return, h4_volume_ratio, h4_price_volume_divergence, h4_price_up_volume_not, h4_price_volume_corr, h4_funding_rate, h4_funding_rate_times_return, h4_price_down_funding_high, h4_eth_btc_log_return, h4_eth_btc_relative_strength, h4_btc_up_ethbtc_weak, h4_btc_up_ethbtc_weak_roll, h4_realized_vol, h4_realized_vol_annualized。
1h 对齐列：h1_log_return, h1_taker_imbalance, h1_taker_imbalance_roll, h1_volume_ratio, h1_price_volume_corr, h1_realized_vol。
未标注状态概率列：hmm_state_prob_0, hmm_state_prob_1, hmm_state_prob_2, hmm_state_prob_3。这些序号不是牛市或熊市。

## 模型

Alpha 角色只读取已经冻结的 Logistic、LightGBM 和未标注 HMM 结果。重新搜索网格：否。按收益挑选回测：否。参数被改写：否。
训练入口 `scripts/train_v2_p2.py` 这次执行了：否。调用时不能附带新的网格或成本。配置哈希 `aec583d668362b1808d95eacbb048c555b6dca08a8bc011749aeba293ec0554d`。

冻结后的主模型参数（规则期限、带 HMM）：

- BTCUSDT `lightgbm|with_hmm|24h`：lambda_l2=10, min_child_samples=50, num_leaves=31
- ETHUSDT `lightgbm|with_hmm|24h`：lambda_l2=10, min_child_samples=50, num_leaves=15

HMM 不直接预测收益。状态个数是训练集上按预先登记准则选的，列名不是市场制度。摘要里的折数是 44。
各折选出的状态数：4。

规则期限上的样本外预测质量。方向准确率不是交易目标。

| 符号 | 模型 | 特征 | 计分样本 | MAE | 方向准确率 | Brier | 超过往返成本的比例 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| BTCUSDT | lightgbm | no_hmm | 11844 | 0.0204127 | 0.500507 | 0.257351 | 0.355876 |
| BTCUSDT | lightgbm | with_hmm | 11844 | 0.0204395 | 0.504728 | 0.258229 | 0.363306 |
| BTCUSDT | logistic | no_hmm | 11844 | 0.0198922 | 0.499156 | 0.252488 | 0.344985 |
| BTCUSDT | logistic | with_hmm | 11844 | 0.0199676 | 0.496285 | 0.253212 | 0.367612 |
| ETHUSDT | lightgbm | no_hmm | 11844 | 0.0271403 | 0.492908 | 0.255446 | 0.378926 |
| ETHUSDT | lightgbm | with_hmm | 11844 | 0.027089 | 0.504813 | 0.256044 | 0.378926 |
| ETHUSDT | logistic | no_hmm | 11844 | 0.0269069 | 0.497383 | 0.251976 | 0.451621 |
| ETHUSDT | logistic | with_hmm | 11844 | 0.0269178 | 0.494765 | 0.251938 | 0.428994 |

## 特征贡献

下面是规则期限上、带 HMM 的 LightGBM 平均绝对树 SHAP。它不是交易许可。

SHAP 对照：BTCUSDT 第 0 折，64 行，最大绝对差 0。shap.TreeExplainer versus LightGBM pred_contrib on the mean regressor

### BTCUSDT lightgbm（11868 行）

| 特征 | 平均绝对贡献 |
| --- | ---: |
| h4_funding_rate | 0.00139051 |
| h4_eth_btc_relative_strength | 0.00114644 |
| h1_realized_vol | 0.00112101 |
| h1_taker_imbalance_roll | 0.00101427 |
| h4_price_volume_corr | 0.000997203 |
| h4_taker_imbalance_roll | 0.00076471 |
| h4_eth_btc_log_return | 0.000738252 |
| h4_realized_vol | 0.000694603 |

### ETHUSDT lightgbm（11868 行）

| 特征 | 平均绝对贡献 |
| --- | ---: |
| h4_price_volume_corr | 0.00138852 |
| h4_eth_btc_relative_strength | 0.00131673 |
| h4_funding_rate | 0.000912797 |
| h1_realized_vol | 0.000828684 |
| h4_taker_imbalance_roll | 0.000787585 |
| hmm_state_prob_0 | 0.000683011 |
| h4_eth_btc_log_return | 0.000671664 |
| h4_taker_imbalance_quote_roll | 0.000662757 |

## 同口径对照

下表是工具返回的已发表对照，没有按收益重排，也没有删掉现金、买入持有、SMA 或动量。工具返回的行数是 96。是否把其中一行选成策略：否。
买入持有、SMA、动量和现金来自 V1 策略，和 Logistic、LightGBM 使用同一段样本外、同一套下一根开盘成交。HMM 的状态概率只作为 LightGBM 的输入列，没有单独一条以牛熊命名的收益曲线。

### 全部滚动样本外，基准成本

| 策略 | 符号 | 成本 | 总收益 | Sharpe | 最大回撤 | 期末权益 | 手续费 | 成交笔数 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| buy_and_hold | BTCUSDT | base | 0.396735 | 0.386201 | -0.770434 | 13967.3 | 9.99001 | 1 |
| buy_and_hold | ETHUSDT | base | 0.222905 | 0.415325 | -0.811181 | 12229 | 9.99001 | 1 |
| sma_cross | BTCUSDT | base | -0.172633 | 0.0774519 | -0.683977 | 8273.67 | 1779.11 | 269 |
| sma_cross | ETHUSDT | base | -0.225056 | 0.139465 | -0.746421 | 7749.44 | 2363.78 | 276 |
| momentum | BTCUSDT | base | -0.596902 | -0.296016 | -0.67765 | 4030.98 | 4177.28 | 721 |
| momentum | ETHUSDT | base | -0.0483775 | 0.221626 | -0.587606 | 9516.23 | 6627.72 | 696 |
| cash | BTCUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| cash | ETHUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| v2_logistic_no_hmm | BTCUSDT | base | -0.973807 | -1.52988 | -0.978501 | 261.93 | 5891.01 | 2672 |
| v2_logistic_no_hmm | ETHUSDT | base | -0.979552 | -1.05132 | -0.988661 | 204.479 | 8793.6 | 2290 |
| v2_logistic_with_hmm | BTCUSDT | base | -0.986273 | -1.77188 | -0.987794 | 137.269 | 5750.56 | 2520 |
| v2_logistic_with_hmm | ETHUSDT | base | -0.982063 | -1.10892 | -0.990705 | 179.371 | 8559.27 | 2214 |
| v2_lightgbm_no_hmm | BTCUSDT | base | -0.989548 | -2.08499 | -0.990981 | 104.516 | 5607.02 | 3260 |
| v2_lightgbm_no_hmm | ETHUSDT | base | -0.98465 | -1.22675 | -0.991356 | 153.505 | 7331.69 | 2894 |
| v2_lightgbm_with_hmm | BTCUSDT | base | -0.988317 | -1.98747 | -0.989631 | 116.831 | 4716.48 | 3091 |
| v2_lightgbm_with_hmm | ETHUSDT | base | -0.972897 | -1.04104 | -0.984396 | 271.027 | 6604.86 | 2634 |

### 已查看窗口之前的样本外，基准成本

| 策略 | 符号 | 成本 | 总收益 | Sharpe | 最大回撤 | 期末权益 | 手续费 | 成交笔数 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| buy_and_hold | BTCUSDT | base | 0.821525 | 0.563419 | -0.770434 | 18215.2 | 9.99001 | 1 |
| buy_and_hold | ETHUSDT | base | 0.726796 | 0.567953 | -0.811181 | 17268 | 9.99001 | 1 |
| sma_cross | BTCUSDT | base | -0.207425 | 0.0308423 | -0.683977 | 7925.75 | 1161.91 | 187 |
| sma_cross | ETHUSDT | base | -0.175534 | 0.144291 | -0.690539 | 8244.66 | 1836.44 | 195 |
| momentum | BTCUSDT | base | -0.315424 | -0.0675584 | -0.672418 | 6845.76 | 3100.68 | 511 |
| momentum | ETHUSDT | base | 0.0880987 | 0.293955 | -0.587606 | 10881 | 4142.08 | 459 |
| cash | BTCUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| cash | ETHUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| v2_logistic_no_hmm | BTCUSDT | base | -0.935688 | -1.42496 | -0.955962 | 643.124 | 5601.09 | 1993 |
| v2_logistic_no_hmm | ETHUSDT | base | -0.908334 | -0.783138 | -0.944598 | 916.656 | 8478.31 | 1645 |
| v2_logistic_with_hmm | BTCUSDT | base | -0.935777 | -1.40963 | -0.946761 | 642.231 | 5526.85 | 1880 |
| v2_logistic_with_hmm | ETHUSDT | base | -0.871813 | -0.644157 | -0.926324 | 1281.87 | 8281.7 | 1595 |
| v2_lightgbm_no_hmm | BTCUSDT | base | -0.956099 | -1.78242 | -0.961394 | 439.008 | 5398.65 | 2397 |
| v2_lightgbm_no_hmm | ETHUSDT | base | -0.950234 | -1.14547 | -0.969496 | 497.655 | 7109.46 | 2081 |
| v2_lightgbm_with_hmm | BTCUSDT | base | -0.963043 | -1.85632 | -0.965556 | 369.568 | 4544.39 | 2275 |
| v2_lightgbm_with_hmm | ETHUSDT | base | -0.919258 | -0.919486 | -0.961873 | 807.418 | 6263.22 | 1895 |

### 与已经看过的窗口重叠的样本外，基准成本。这不是未触碰测试集

| 策略 | 符号 | 成本 | 总收益 | Sharpe | 最大回撤 | 期末权益 | 手续费 | 成交笔数 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| buy_and_hold | BTCUSDT | base | -0.234355 | -0.158868 | -0.534474 | 7656.45 | 9.99001 | 1 |
| buy_and_hold | ETHUSDT | base | -0.29287 | 0.018221 | -0.680294 | 7071.3 | 9.99001 | 1 |
| sma_cross | BTCUSDT | base | 0.0357351 | 0.21263 | -0.360749 | 10357.4 | 762.637 | 81 |
| sma_cross | ETHUSDT | base | -0.0183417 | 0.183284 | -0.462784 | 9816.58 | 658.001 | 80 |
| momentum | BTCUSDT | base | -0.380343 | -1.01163 | -0.441878 | 6196.57 | 1644.99 | 209 |
| momentum | ETHUSDT | base | -0.0325622 | 0.168143 | -0.577407 | 9674.38 | 2415.69 | 226 |
| cash | BTCUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| cash | ETHUSDT | base | 0 |  | 0 | 10000 | 0 | 0 |
| v2_logistic_no_hmm | BTCUSDT | base | -0.592111 | -2.24182 | -0.605451 | 4078.89 | 4504.62 | 678 |
| v2_logistic_no_hmm | ETHUSDT | base | -0.771369 | -1.91934 | -0.816535 | 2286.31 | 3535.24 | 646 |
| v2_logistic_with_hmm | BTCUSDT | base | -0.786263 | -3.27837 | -0.807729 | 2137.37 | 3483.21 | 640 |
| v2_logistic_with_hmm | ETHUSDT | base | -0.856583 | -2.59282 | -0.8888 | 1434.17 | 2229.32 | 620 |
| v2_lightgbm_no_hmm | BTCUSDT | base | -0.761097 | -3.54915 | -0.779875 | 2389.03 | 4772.9 | 864 |
| v2_lightgbm_no_hmm | ETHUSDT | base | -0.683857 | -1.4814 | -0.725158 | 3161.43 | 4586.97 | 814 |
| v2_lightgbm_with_hmm | BTCUSDT | base | -0.683397 | -2.73092 | -0.705901 | 3166.03 | 4653.52 | 815 |
| v2_lightgbm_with_hmm | ETHUSDT | base | -0.655962 | -1.4411 | -0.655962 | 3440.38 | 4346.74 | 740 |

### 全部滚动样本外，压力成本

| 策略 | 符号 | 成本 | 总收益 | Sharpe | 最大回撤 | 期末权益 | 手续费 | 成交笔数 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| buy_and_hold | BTCUSDT | stress_2 | 0.393252 | 0.385357 | -0.770434 | 13932.5 | 19.9601 | 1 |
| buy_and_hold | ETHUSDT | stress_2 | 0.219855 | 0.414693 | -0.811181 | 12198.6 | 19.9601 | 1 |
| sma_cross | BTCUSDT | stress_2 | -0.577686 | -0.272424 | -0.748345 | 4223.14 | 2553.43 | 269 |
| sma_cross | ETHUSDT | stress_2 | -0.611307 | -0.126983 | -0.854105 | 3886.93 | 3570.45 | 276 |
| momentum | BTCUSDT | stress_2 | -0.933535 | -1.22524 | -0.937535 | 664.653 | 4159.68 | 721 |
| momentum | ETHUSDT | stress_2 | -0.832971 | -0.442168 | -0.900554 | 1670.29 | 6230.5 | 696 |
| cash | BTCUSDT | stress_2 | 0 |  | 0 | 10000 | 0 | 0 |
| cash | ETHUSDT | stress_2 | 0 |  | 0 | 10000 | 0 | 0 |
| v2_logistic_no_hmm | BTCUSDT | stress_2 | -0.999967 | -4.61908 | -0.999969 | 0.329306 | 4935.78 | 2672 |
| v2_logistic_no_hmm | ETHUSDT | stress_2 | -0.999933 | -2.97547 | -0.99995 | 0.667292 | 7304.36 | 2290 |
| v2_logistic_with_hmm | BTCUSDT | stress_2 | -0.999975 | -4.59302 | -0.999975 | 0.252456 | 4798.83 | 2520 |
| v2_logistic_with_hmm | ETHUSDT | stress_2 | -0.999929 | -2.98246 | -0.99995 | 0.70784 | 7071.77 | 2214 |
| v2_lightgbm_no_hmm | BTCUSDT | stress_2 | -0.999997 | -6.0006 | -0.999997 | 0.0305464 | 4391.8 | 3260 |
| v2_lightgbm_no_hmm | ETHUSDT | stress_2 | -0.999989 | -3.75953 | -0.999993 | 0.110675 | 6029.89 | 2894 |
| v2_lightgbm_with_hmm | BTCUSDT | stress_2 | -0.999995 | -5.64231 | -0.999995 | 0.0518789 | 3990.5 | 3091 |
| v2_lightgbm_with_hmm | ETHUSDT | stress_2 | -0.999963 | -3.37422 | -0.999976 | 0.374276 | 5653.56 | 2634 |

已查看窗口的起点是 2025-01-18T00:00:00+00:00，终点是 2026-11-27T00:00:00+00:00。2025-01-18 through 2026-11-26 was already inspected in the V1 backtest. It is not a fresh untouched V2 test set. True forward evidence still requires later paper trading.
2025-01-18 至 2026-11-26 不是全新、未触碰测试集。重叠切片里某一格收益为正，也不构成新策略。

## 风险

P3 的动态仓位、波动率目标和回撤状态机是否已经实现：否。成本门槛是否被改过：否。沿用的往返成本是 0.0030。
- BTCUSDT 主策略在全部样本外的基准成本下，总收益 -0.988317，Sharpe -1.98747，最大回撤 -0.989631，手续费 4716.48，期末权益 116.831。买入持有总收益 0.396735，现金总收益 0。压力成本下主策略总收益 -0.999995。
- ETHUSDT 主策略在全部样本外的基准成本下，总收益 -0.972897，Sharpe -1.04104，最大回撤 -0.984396，手续费 6604.86，期末权益 271.027。买入持有总收益 0.222905，现金总收益 0。压力成本下主策略总收益 -0.999963。

## 验证

P4 的 PBO、DSR 和嵌套验收没有计算。PBO：否。DSR：否。是否把已查看窗口当成全新未使用的测试集：否。
重叠切片的名称是 `overlaps_v1_seen_not_a_fresh_holdout`。
未通过的预先登记条件，原文如下：

- BTCUSDT: base-cost out-of-sample total return is not positive
- BTCUSDT: base-cost out-of-sample return does not beat buy-and-hold
- BTCUSDT: base-cost out-of-sample Sharpe is not positive
- BTCUSDT: stress_2 total return is not positive
- BTCUSDT: out-of-sample return before 2025-01-18 is not positive
- ETHUSDT: base-cost out-of-sample total return is not positive
- ETHUSDT: base-cost out-of-sample return does not beat buy-and-hold
- ETHUSDT: base-cost out-of-sample Sharpe is not positive
- ETHUSDT: stress_2 total return is not positive
- ETHUSDT: out-of-sample return before 2025-01-18 is not positive

- BTCUSDT：完整测试折之后未使用 494 根，第一根未使用开盘时间 2026-09-05T16:00:00+00:00。
- ETHUSDT：完整测试折之后未使用 494 根，第一根未使用开盘时间 2026-09-05T16:00:00+00:00。

## 执行

执行角色没有发送订单。订单数 0。LIVE：否。交易模式 `research`。做空：否。杠杆：否。永续订单：否。
成交语义引用 `pquant.research.backtest.engine.run_backtest`：signal at bar close, fill at next bar open, V1 accounting unchanged。这次是否重新模拟成交：否。下面的成交笔数是已发表对照里的数字。
- BTCUSDT v2_lightgbm_with_hmm base oos：成交 3091 笔，手续费 4716.48，滑点成本 2358.24。
- ETHUSDT v2_lightgbm_with_hmm base oos：成交 2634 笔，手续费 6604.86，滑点成本 3302.43。

## 锁定的仓位规则

仓位由 `pquant.v2.decision.position_from_expected` 计算。往返成本固定为 0.0030，调用方是否改了门槛：否。权重只有 0 或 1。这不是 P3 的连续仓位。
- 探针输入预期收益 0，锁定规则返回权重 0。这是规则函数的返回值，不是新的回测收益。
- 探针输入预期收益 0.0030，锁定规则返回权重 0。这是规则函数的返回值，不是新的回测收益。
- 探针输入预期收益 0.0031，锁定规则返回权重 1。这是规则函数的返回值，不是新的回测收益。

## 结论

当前没有足够证据证明存在可交易的优势，因此保持现金。预先登记的证据规则没有被满足。2025-01-18 至 2026-11-26 已经在 V1 中被查看，不能称为 V2 的全新、未触碰测试集。预测准确率不是目标。真正的前向样本仍要等后续模拟盘。

足够证据：否。研究结论是否保持现金：是。
在这条预先登记规则下，研究结论保持现金。Agent 没有用别的回测替换它。
这条结论不是未来收益保证，也不是实盘许可。

## 这次没有做

预测研究摘要里的未实现清单原文如下。本报告不改写那份摘要。
其中关于研究 Agent 的那一行是那次训练记录自己的清单。当前这份报告是后来加上的研究 Agent。

- P3 mean-variance sizing, volatility targeting, drawdown state machine, CVaR, and circuit breakers
- P4 PBO, DSR, nested walk-forward acceptance gates, and bootstrap
- P5 agent extensions
- P6 paper trading and live trading
- LSTM and Transformer models
- EWMA/GARCH as a volatility model
- shorting, leverage, withdrawals, and perpetual orders

研究 Agent 另外明确不做：LIVE 保持关闭，不发送订单，不改预先登记网格和成本门槛，不把挑出来的最好回测写成可交易优势，不交易永续，不做空，不加杠杆。

工具调用顺序：record_hypothesis, request_registered_training, read_published_identity, read_data_manifest, read_feature_catalog, read_alpha_results, read_shap_attribution, read_registered_risk, read_validation_record, read_execution_record, quote_strategy_comparison, evaluate_locked_position_rule。
