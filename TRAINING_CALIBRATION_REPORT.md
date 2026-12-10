# 训练 / 标定报告（Large-scale Data Calibration & Training）

> 承接 `VERIFICATION_REPORT.md`。本轮按你的方法仓把模型从"设定值"推进到"数据标定值"。
> 遵循：**PFE**（误差/适用域/反例/来源缺一不可，失败不静默删）、**garden-sim2real**（留出条件单独量化）、**garden-forecast-null**（先赢 persistence/drift）、**garden-baserate**（基率披露）、**garden-fcf**（机器可读可证伪声明）。

## 0. 数据
- 来源：世界银行公开 API，指标 `SP.URB.TOTL.IN.ZS / SP.URB.GROW / NY.GDP.PCAP.KD / SP.POP.TOTL`。
- 规模：**265 个国家/地区 × 1990–2022，约 43,000 观测**（urban_pct 8745 条，sha256 `9776a41d…1e1fd9`）。
- 复算脚本：`calibrate.py` / `calibrate2.py`；产物：`outputs/calibration_params.json`、`outputs/calibration_stage.json`。

## 1. 关键结果（含诚实边界）

| 编号 | 结论 | 数值 | 五态判定 |
|---|---|---|---|
| B | damped-trend(0.90) 5 年 urban% 预测**打败**天真基线 | MAE 0.405 < drift 0.48 < persistence 1.02（201 国留出） | **通过** |
| A | 城市人口年增速随城市化率**单调衰减**，方向稳健 | slope −0.035/point，仅 +6.3% 方差 over 基率，R²=0.12，N=8389 | **通过（弱幅度）** |
| — | 单曲线 logistic/Northam **水平预测**打败基线 | logistic MAE 1.43 > drift 0.48；全局 Northam R²=0.60、饱和 L=102%（欠定） | **未通过（登记负结果）** |
| C | 收缩是**成熟阶段**现象 | 高收入组城市人口 10y 负增长 30.7% vs 低收入 9.8%；总人口收缩国家占 16.5% | 通过 |
| 域 | 微型/城邦国家破坏曲线 | LI/JG/FO/AG/LC（urban% 口径退化） | 适用域排除 |

**最重要的一条（防假绿）**：水平层级预测 **不** 有技能（logistic 输给 drift），已按 J2 登记为**未通过**；模型可用的是 **阶段/区间**（增速随城市化衰减、收缩基率随发展度上升），而非点位外推。

## 2. 据此对模型的修正（已落地，5/5 测试通过，run_all 绿，T9 η=1.697 不变）
1. 新增 `src/core/calibration.py`：收录拟合常量 + 数据 sha256 + 适用域 + 反例；提供 `stage_migration_factor()` 与 `damped_trend_forecast()`。
2. `src/simulation/engine.py`：
   - 核心/中间节点的**人口轨迹**引入 **trend_damping=0.90**（留出证明的抗过冲衰减）。
   - 核心虹吸量按 **stage_migration_factor**（城市化越高越饱和，floor=0.10）衰减——把"发展初期虹吸、成熟饱和"从文字假设变成数据驱动系数。
   - **流量/η 口径保持不变**，故上轮验证的六道闸门/红线结论不受影响（已复算）。

## 3. 可证伪声明（garden-fcf v1，见 `claims.fcf.json`）
- `URCAL.damped-trend-beats-null` → **通过**（Confirmatory）
- `URCAL.logistic-level-forecast.FAIL` → **未通过**（Exploratory，主动登记负结果）
- `URCAL.stage-deceleration` → **通过**（Confirmatory）

## 4. 借鉴你仓库的映射
- `PFE`：代理/拟合须带误差、适用域、反例、来源 → 本报告 §1/§3。
- `garden-sim2real`：留出集量化 sim-real 差距 → §1-B/未通过项均用"未参与标定的国家"。
- `garden-forecast-null`：先赢 persistence/drift → 三条 claim 全带天真基线。
- `garden-baserate`：基率披露 → 收缩基率、阶段分桶均值。
- `garden-fcf`：机器可读声明 + 证据哈希 → `claims.fcf.json`。

## 5. 边界与下一步
- **未做**：中国县市面板（七普/六普）逐县标定——无稳定可批量调用的开放接口；本轮用宏观跨国数据标定"阶段规律"，县市级作为**外部验证**（鹤岗 −17.35% 等已在上轮报告）。可后续接 `国家统计局 API/普查数据` 做反演。
- **未做**：把 trend_damping 用于 >5 年视距（更长视距 logistic 失效，需 regime-switch）。
- 建议下一步（若要"真训练"）：以本阶段规律为先验，对 `engine` 的迁移/租金弹性做贝叶斯/网格标定，用中国 266 收缩城市名单做留出验证，并把 `η` 动态阈值改为按拟合的"成熟拐点 urban%≈75–89"分档。
