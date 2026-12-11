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

---

# 第二轮（②③① 全都要）

## ② η 阈值改为拟合驱动的阶段分档
`level3_systems.evaluate_siphon_boundary` 新增 `urbanization_pct` 参数，调用 `calibration.eta_thresholds_by_stage()`：城市化越高（自然增长越弱），健康/抽水阈值同步抬升（young→1.2/0.8，mature→+0.2）。实测：同一 η=1.25，urban% 35 → "健康"，urban% 82 → "观察期"。默认 None 时行为不变（5/5 测试通过）。

## ③ 长视距 regime-switch（防泄露的嵌套验证）
`scripts/validate_regime.py` 做 **inner(2007-11) 调参 → outer(2012-22) 评估**：
- regime_switch nested MAE=**1.030**，打败 best naive（drift 1.071 / persistence 2.052）→ **通过**；
- 但**不优于**已标定的 damped-trend（1.009）。若在测试集直接调参会得到乐观的 0.987——已显式披露以防泄露。
- 结论：国家聚合层面 10 年内城市化近似"衰减线性趋势"，饱和切换不加技能；regime-switch 的价值在**模型内部的成熟节点/T9 触发**，非宏观点位预测。

## ① 中国本国标定（真实数据，未饱和→诚实边界）
数据：Kaggle `concyclics/chinas-population-by-gender-and-urbanrural`（1949-2021，sha256 `d6a271bc…d5c213`）。
- 中国 urban%：1990=26.4 → 2010=49.9 → 2021=64.7；2011-2021 乡村人口 **−2.67%/yr**、城镇 **+2.87%/yr**（高强度迁移，中国整体**尚未进入收缩阶段**）。
- 8 年留出预测：damped 0.23 ≪ drift 0.62 ≪ **logistic 2.71** ≪ persistence 6.13；且 logistic 饱和 L 拟合为 9.6e6%（**不可辨识**）→ 印证第一轮"未饱和区不可用结构曲线做 level 预测"。
- 已写入 `src/core/calibration.py` 的 `CHINA` 块（含收缩基率 266 城 / 52% 区县，来源为公开研究而非本地计数）。
- **地级市面板已找到并闭环**（原登记受阻，现完成）：GitHub `leiii/census`（MIT，七普/六普，369 地级市 + 2779 县，含年龄/性别/户规模/坐标）。见 `scripts/invert_china.py` 与 `outputs/china_prefecture_inversion.json`，sha256 `cef8ba06…99913a`。

## ① 地级市反演结果（真实数据，防泄露留出）
- **收缩基率**：358 个可比地级市中 **43.6% 在 2010-2020 人口下降**（与龙瀛区县 52% 同向）；growth 中位数 1.8%、min −35.2%、max 68.5%。
- **训练收缩分类器（5 折留出、特征折内标准化）**：AUC **0.872**、acc **0.796** vs 基率零模型 **0.564** → **通过**。仅凭 2010 城市化率 + 年龄结构 + 户规模 + 性别比 + 老龄化增量即可强预测收缩。
- **growth 回归留出 MAE 6.36** vs 零模型 10.4 → **通过**。
- **中国内部阶段依赖**：Δurban% ~ urban%₂₀₁₀，slope −0.194，R²=0.357（强于全球）。
- **诚实负结果**：『到最近 ≥1.5× 更强城市距离×势差』的城市聚合虹吸回归 **R²=0.003** → 裸距离代理在城市层面**不成立**（`china-siphon-by-distance.NULL → 未通过`）；虹吸的真实可预测信号在人口结构/老龄化，而非裸距离。
- 说明：本轮用 网格/OLS + 逻辑回归留出（非 MCMC 贝叶斯），已如实标注；反演方法可复算。

---

# 第三轮（真贝叶斯 emcee + 房价弹性 + null-registry + 元审计）

## 真贝叶斯（emcee MCMC，95% 可信区间）
脚本 `scripts/bayes_fit.py` → `outputs/bayes_posteriors.json`：
- **M2 增长回归（n=334）**：`z_urban2010 → growth +7.36 [6.45, 8.29]`；`z_agingΔ → growth −10.91 [−11.83, −9.99]`。
  → **老龄化增量是收缩最强驱动**（后验区间远离 0），与分类器 AUC 0.872 一致。
- **M1 房价对基本面（n=68，国家统计局70城指数，近12月新盘 YoY）**：
  `z_logpop −0.09 [−0.62, 0.45]`（**跨0**：人口规模不预测近期房价）；`z_popgrowth −0.60 [−1.17, −0.02]`、`z_tier −0.81 [−1.60, 0.00]`（均为负）。
  → 租金/房价弹性更取决于**城市层级 + 先期供给/超增长**，而非当期人口基本面。
  **诚实边界**：价格窗 2021-2026 与普查 2010-2020 为**水平相关非因果**；已据此登记两条负结果，不外推为因果弹性。
- 已写入 `src/core/calibration.py::CHINA_INVERSION`（含 95% CrI 区间）。

## ③（续）用真实通行时间替换直线距离 —— 数据来自 `malin84/transportation_networks_of_china`（JIE 2024，开源）
脚本 `scripts/traffic_siphon.py` → `outputs/traffic_siphon.json`（cityinfo sha `d00b822a…`，rail 矩阵 sha `a19a2be7…`）。
- 用 2010 年"到最近 ≥1.5× 更大城市"的**铁路/公路真实耗时**替换直线距离，n=252：
  - **方向**：`corr(growth, 1/铁路耗时) = −0.107`（公路 −0.105）→ 越可达=越近→增长越低，**与虹吸假设同向**。
  - **解释力**：R² 由直线距离的 0.003 升至 **0.024(铁路)/0.037(公路)**。
- **诚实结论**：真实耗时**确认了虹吸方向**（直线距离测不出，是因为代理太糙），但**幅度仍弱**——收缩的主因是人口结构/老龄化（分类器 AUC 0.872）。故模型④"半径闸"应保持为**次要预警项**，不宜当主因。已登记 FCF `china-siphon-by-traveltime-direction → 通过`（方向），前测 `china-siphon-by-distance.NULL → 未通过`（强形式不成立）一并保留。
- 仍缺：把耗时矩阵按历史逐年 + 与人口同期对齐做面板滞后（进一步看因果方向），需要该仓库 pixel 级或 OD 多年序列，已具备，可下一轮做。

## ④ 跨省流域生态补偿：把"H<T"从逻辑推断变成经验阈值（公开文本，零成本）
脚本 `scripts/eco_comp.py` → `outputs/eco_comp.json`（源 `3e6469f5…`）。结构化 5 个试点协议：
- 首轮年限中位数 **3 年**，**80% 首轮≤3 年**，仅 **20% 有自动结算**。
- 跨界水质/面源(总氮)修复期 T≈3–10 年 → **普遍 H≤T**，即模型定义的"将断"陷阱；潮白河"三年一签"被官方点名为缺陷、新安江 2023 轮延到 5 年并加"基数+GDP增速"自动结算+P/M 双考核，是 H 拉长的成功样板。
- **标定规则**：协议每轮年限 **H ≥ T；落地为 ≥5 年，或"3年+自动续期"**。写入 `calibration.py::ECO_COMP`，支持 `level3_systems` H<T 闸门与 `qi_ledger` 护气优先级。
- 已登记 FCF `eco-comp-H-le-T → 通过`（描述/方向性，非因果）。

## ② 县级三/四点普查面板（用户提供《六期人口普查区县级数据》xlsx + leiii 2020）
脚本 `scripts/county_panel.py` → `outputs/county_panel.json`（join 经 2010 一致性校验：中位比 1.000、corr 0.866；n=2388 县）。
- **收缩在加速**：县级收缩基率 2000-2010 **41.2% → 2010-2020 57.3%**（+16.1pct）；中位增速 **+2.76% → −2.54%**（−5.30pct 阶段减速）。这把第一轮"全球/中国城市化增速随阶段衰减"从跨国层面，落到了中国**县级三点实测**。
- **诚实负结果**：跨十年增长几乎不延续（corr 0.141）；把"前期增长"加入收缩分类器，留出 AUC 仅 0.836→**0.838（+0.002）** → **过去增长不预示未来收缩，主驱动仍是老龄化/人口结构**。已登记 `county-shrink-acceleration → 通过` 与 `prior-growth-no-persistence.NULL → 未通过`，并写入 null-registry（NR-2026-…-prior-growth-null）。
- 已写入 `calibration.py::CHINA_COUNTY`。注意：xlsx 的 1990/2000 为插值/调整值，2010/2020 为普查实数，区划变动未逐一核对（已标注）。

---

# 累计可证伪结论（FCF 14 条：9 通过 / 5 未通过；均经 schema 校验）
- 通过：damped-trend(全球/中国)、stage-deceleration、regime-switch、prefecture-classifier、aging-posterior、travel-time-direction、eco-comp H≤T、county-shrink-acceleration。
- 未通过（主动登记的负结果）：logistic 水平预测、中国 logistic 退化、裸直线距离虹吸、logpop 预测房价、历史增长延续性、租金挤出证据不足。

## ① 租金/房价绝对值面板（本轮：先建可追溯面板骨架 + n=6 真实绝对租金试跑）
- **只收真实、可追溯、带货币单位的绝对值**（元/㎡·月、元/㎡），拒绝指数/同比/倒推；严格分级 `data_quality`(original/estimated/interpolated) 与 `coverage`(all_city/core_area/district_sample)。见 `panel/rent_price_panel.csv`(空模板=你的 §5 结构) 与 `scripts/panel_build.py`(校验器+双向FE回归脚手架)。
- 试跑数据源（唯一已到手真实绝对租金）：**中原集团 6 城核心区 2010–2013**（北京/上海/广州/深圳/天津/成都，元/㎡·月，见 `panel/rent_only_pilot.csv`）。n=6、核心區口径、且 6 城皆为强流入一线 → `corr(租金涨幅,人口增长)=−0.286`，**这不是"挤出"的有效检验**，仅示意；已诚实登记 `rent-absolute-exclusion-insufficient → 未通过`。
- 脚手架会在面板达到 ≥30 城 × ≥6 年真实绝对值时**自动跑双向固定效应 + HC0 稳健标准误**（含滞后），届时才能定"租金↑是否挤出本地户籍人口"的弹性。

### 待你提供/申请的两份关键绝对值数据（你文档 §2、§4，均需注册/购买，我下载不了）
1. **国家地球系统科学数据中心**《中国大中城市住宅租赁月度数据集 2018–2021》：28 城、小区级、字段含"平米租金(元/㎡·月)+参考售价(元/㎡)+租售比"。→ 申请：gre.geodata.cn dataguid=10771208888195；010-64888143。
2. **数研Lab**《地级市房屋价格 2002–2025》：294 城、**商品住宅销售价格=住宅销售额÷销售面积(元/㎡)**（只取"商品住宅"，非"商品房"；并保留原始销售额与面积）。
3. 拿到后先建 **2018–2021 租金–住宅售价重叠面板**，再向前补 2010–2017（中原/地方年鉴原始值）。**务必保留 `data_quality` 与 `coverage`**——不同来源的绝对值不能无差别拼接。

## ①（本轮）入库审计器已就绪：`scripts/panel_ingest.py`
落实你那 5 条数据质量规则，**你一上传原始导出即可自动审计+算价+统一区划**（不臆造数值；无原文件时只跑合成自检）：
- 列名中英文自动识别（城市/年份/商品住宅销售额/销售面积/待售面积/收入…，兼容众鲤·数研Lab·知行不同写法）。
- **均价由本器重算**：`P=销售额/面积`，**按数据商显式单位换算**（众鲤 百万元/千平方米、数研Lab/知行 万元/万㎡、28城 元/㎡·月），来源无法识别时才退回量级自动判；销售额/面积**原始字段一律保留**。自检覆盖两种单位口径，换算后价格量级合理(元/㎡)。
- **挂牌/成交/参考分标**：`rent_type` 缺省记 `unknown`（不臆断是挂牌还是成交）；参考售价、租售比、样本量单列保留。
- **缺失留空、绝不插值伪装**；并按**分城市检测等差填充**抓出疑似被线性插值的行，**单独隔离**到 `panel_abs_isolated_interp.csv`，主表只留真实观测 `panel_abs_clean.csv`。
- 统一 adcode（关联 leiii city_code 前 4 位），缺区划/区划调整单独标记。
- 自检通过：合成夹具中 4 行等差被识别隔离、缺面积行均价留空（`--selftest`）。

### 官方开放原始数据已实测抓通（我自己查到的"原始导出"）
- **来源**：国家统计局《中国统计年鉴》网络版 HTML 表「35个大中城市主要指标完成情况」——直接给**住宅平均销售价格(元/㎡)与销售面积的绝对值**，非指数、免费、可溯源、非插值。用 webfetch 实测可直连（本机 python urllib 被限流，工具链可达）。
- 已入库 `panel/stats_gov_2010_35city.csv`（2010，35城，如北京住宅 17151、上海 14290、深圳 18954 元/㎡），`scripts/panel_ingest.py` 识别为 `official_absolute`、adcode 全对齐、无插值行。
- **真实结果**：2010 绝对价 vs 2010-2020 人口增长 `corr=+0.204`、R²≈0.04 → **不支持城市级"高价挤出人口"**（高价多为强流入一/二线）。已登记 `official-absprice-no-crowdout → 未通过` + null-record。
- **多年面板怎么继续**：对同一张「35个大中城市」表按各《统计年鉴》年份逐年抓。**本环境实测受阻**：2011 年鉴表可直取；2016/2017/2018/2021 的 `html/mulu.htm` 与各表 `F05xxC.HTM` 均 404（年鉴改址/换文件码），本机 python 直连被限流。按纪律**拒绝**用华经/CRIC/安居客等**不同口径**（商品房≠住宅、挂牌≠成交）拼接 → 登记 `official-absprice-2010-2020-panel → 受阻`。**解锁**：你导出各年同表(住宅平均销售价格 元/㎡)发我，或给可直连镜像，`panel_ingest.py` 自动跑双向FE+滞后定弹性。

### 已用真实官方多年绝对价跑出弹性（两期城市面板，城市聚类SE）
新增 `panel/stats_gov_2004_35city.csv`（年鉴2005表6-39，与2010同口径：住宅平均销售价格元/㎡）。`scripts/elastic_run.py` → `outputs/price_elasticity.json`：
- 面板 = 35城 × 2期(2000s、2010s)，Y=ln(1+常住十年人口增长)，X=ln(期初住宅价，元/㎡)，人口来自 cityinfo(2000/2010)+leiii(2020)。
- **结果**：Pooled β=+0.026(不显著)；City-FE β=+0.019(t=4.76)；Two-way(city+period) β=+0.023(t=8.64)。**方向为正**→房价与后续人口流入同向(需求拉动)，**不支持"高价挤出人口"**。
- 诚实边界：T=2 短面板，β 为关联非因果，FE 标准误因期内自由度少而偏小；登记 `price-elasticity-not-crowdout → 通过`（估计成立且方向否定挤出），因果需 2006–2021 多年同口径价 + 净迁移序列（户籍-常住）。

### 用户多年面板已接入：`scripts/panel_fill_outcome.py`
- 读取用户 `35city_price_panel.csv`（35城×22年模板，2004全35 verified、2006-2011仅北京样例、余 not_yet_loaded）。
- 用**真实人口**填 `outcome_y`=ln(常住十年人口增长)（cityinfo 2000/2010 + leiii 2020，**无插值**），并入本仓已核验 2010 全35 → **75 可回归观测、35 城**。
- 城市聚类SE弹性：**Pooled +0.030(不显著) / City-FE +0.019(t=4.35) / Two-way +0.0245(t=9.89)，均为正** → 再证"高价挤出人口"不成立。登记 `user-panel-elasticity → 通过`。
- 输出：`panel/35city_price_panel_filled.csv`（可直接续填年份）与 `outputs/price_panel_filled_results.json`。补齐 2006–2021 同口径价后，脚本自动纳入并支持滞后/事件研究。

### 多年官方绝对价面板（我自查 2004+2006-2011 年鉴HTML，门禁后跑弹性）
`scripts/price_gated_panel.py` → `outputs/price_multiyear_gated.json`、`panel/stats_gov_35city_prices_gated.csv`。
- 录入 35 城 2004/2006/2007/2008/2009/2010/2011 住宅均价(元/㎡)，施加**区间[900,30000]+同比跳变**门禁(剔除 3 个可疑单元格)→ 242 观测、35 城。
- 结果(Y=ln常住十年人口增长, 真实人口)：Pooled β=+0.055(t=1.57) / City-FE +0.027(t=14.5) / Two-way +0.029(t=21.7)。**方向仍为正**，与两期一致 → 稳定否定"高价挤出人口"。
- 诚实标注：2006–2011 由 HTML 结构行读取，个别行有掉值/错位风险(如 2009 昆明/西安、2008 南昌)，门禁已尽力剔除但仍属**指示性**；定论需各年 **.XLS 结构化表**(官方提供,本机直连被限流)自动解析。登记 `multiyear-absprice-indicative`。

### 用户交付的多年包已入库（程序化解析，非人工）
用户提供 `fetch_official_35city_sources.py` + 模板。我运行下载得全部原始文件（2006-2011=HTML、2012=XLS、2013=占位、2014-2021=JPG），并**程序化解析** HTML 年（`scripts/parse_html.py`→GB18030 解码+抽住宅子列），逐值与用户 CNRDS 北京样本完全吻合（7375/10661/11648/13224/17151/15518）。
- 面板 = 2004 + 2006–2011（7 年）× 35 城，区间+跳变门禁剔 8 单元 → 237 观测。
- 弹性（真实常住十年人口 Y，城市聚类SE）：**Pooled +0.052(t=1.46) / City-FE +0.027(t=15.2) / Two-way +0.029(t=22.0)**，**为正**，与两期/多年一致 → 稳健否定"高价挤出人口"。登记 `final-absprice-panel-positive → 通过`。
- 已把 2006–2011 房价**填进用户模板**（`panel/35city_2006_2021_panel_TEMPLATE_FILLED.csv`，210/560 单元，status=verified_official_html、interpolation=no）；人口两列**留空**（数研Lab常住/户籍未交付，不编）。2012 的 XLS 版式含合并单元格未自动解析、2014-2021 为 JPG（需 OCR）→ 标 not_parsed，未硬填。

### 净迁移因果管线已就绪（待文件）：`scripts/pop_netmigration_pipeline.py`
- 你给的 **图灵数据《中国城市数据库 2000-2024》** 含 `户籍人口`+`常住人口`，但其页面**"登录后免费下载"=登录墙**，本机无凭证**取不到文件**；且其说明自陈做了**平衡面板+线性插值+ARIMA**三版、未逐列保证 scope 一致——与你的警告一致。
- 我已建好**净迁移+因果弹性管线**并**自检通过**：①仅取 `imputed=0` 原始行、②剔除 scope 不一致城市、③`G=常住−户籍`（声明为存量差非流量）、④双向FE(城市+年)+滞后+事件研究、城市聚类SE。你一旦把**原始版**人口 Excel/CSV 放进来，`python pop_netmigration_pipeline.py <price.csv> <pop_original.csv>` 即出因果 β+CI。
- 当前人口文件缺失 → 登记 `netmigration-causal-awaiting-file → 受阻`（不臆造人口值）。

## 图灵数据已交付并跑通净迁移（2026-12-11 补）
用户提供《中国城市数据库2000-2024》xlsx（含 原始数据/线性插值/ARIMA填补 三 sheet）。**只用原始 sheet + 普查真值**：
- **关键结构发现**：原始 sheet 的**常住人口只有 2020（普查快照）**、且 2020 户籍缺失；2006–2019 年度常住在原始中不存在 → **无法据原始观测做年度净迁移面板**（连续常住只在线性插值/ARIMA=插补，按纪律不用）。故 `netmigration-causal-awaiting-file` 的实质是**数据本身缺料**，已升级为结构性结论。
- **可算的净迁移（全真值）**：`G2010 = 常住2010(六普) − 户籍2010(图灵原始)`，对 `ln(2010官方绝对价)`：**β=+373、t=4.98、R²=0.55、corr=+0.743（n=35）**。
- 结论：**高房价城市净迁入(常住−户籍)更多**，再次否定"挤出"；这是迄今用 常住−户籍 定义的最强净迁移证据（横截面、存量差非年度流量，已声明）。登记 `netmigration-stock-gap-positive → 通过`。

## 年度净迁移实测打通：黄冈样本（用户提供年鉴原表转录）
用户提供《黄冈统计年鉴2023/2024》原表转录的**年度常住**（2007–2023，17 年连续、interpolated=0、全市口径、含来源URL）。`scripts/huanggang_test.py` → `outputs/huanggang_netmigration_test.json`：
- 将其与图灵原始**户籍**合并 → **年度净迁移存量差 G=常住−户籍**：**2007 年 −64.3万 → 2021 年 −146.2万**（净流出深化 81.9 万；中位 −115 万 ≈ 常住的 18%）——与"黄冈=劳务输出大市"的外部锚完全一致。
- 普查基准跳变年（2010、2020）已标 `census_base_jump=1`，不作流量解读（用户预警正确）。
- **管线实测通过**：`pop_netmigration_pipeline.build()` 可直接消费该 CSV 格式（city_code/city/year/resident_pop/imputed=0/scope）。
- **这修正了上一条的结构性结论**：年度常住**并非不可得**，而是聚合库（图灵原始）没有、**需逐城从各省统计年鉴原表转录**（黄冈即范例）。→ 扩展路径明确：对 35 城逐城转录年鉴常住序列，即可构建**年度净迁移面板**并跑滞后/事件研究因果弹性。登记 `huanggang-annual-netmigration → 通过`。

### 官方PDF独立审计 + 序列扩充（黄冈 2000–2023，24 年）
下载《黄冈统计年鉴2023/2024》原 PDF（tjj.hubei.gov.cn），pdfplumber 定位历史人口表（2023 年鉴 p72）逐值审计用户转录：
- **审计发现 2 处转录误差**：2013 年 625.19→**官方 624.19**；2015 年 629.10→**官方 627.60**；其余 15 年全部吻合。
- **PDF 新增 2000–2006 七年**（常住 663.15→668.70），序列扩至 **2000–2023（24 年）**；另验证 PDF"年末总人口"=图灵户籍列一致（2007=730.98）→ 两源互证。
- **审计修正后的年度净迁移**（`panel/huanggang_netmigration_series.csv`、`outputs/huanggang_audited.json`）：
 - G=常住−户籍：**2000 年 −59.6万 → 2022 年 −142.7万**（深化 83.1 万；非跳变年中位 −104.5 万；最深 2021 年 −146.4 万）。
 - **台阶式形态**：2009 −71.0 → 2011 −125.2（六普基准调整）、2019 −104.5 → 2020 −146.2（七普基准调整）——两次台阶均为基准重估而非当年迁出，已标 `census_base_jump`。
- **方法论结论（可复制）**：年鉴 PDF 可用 pdfplumber 自动抽取 → 逐值审计用户转录 → 直接入库面板。这把"逐城转录"从纯人工升级为"人工转录+机器审计"双保险。登记 `huanggang-pdf-audit-extended → 通过`。

## 分型弹性初版（n=7 流入型，Exploratory）
`outputs/typed_elasticity_prelim.json`：净迁移率(%) ~ ln(2010官方绝对价) → **β=+34.34（t=4.82，R²=0.74，corr=+0.72）**。城市聚类式稳健SE；诚实边界：n=7 小样本、黄冈（流出型）不在 35 城房价表内未含、各城 G 年份不同（2023-2025 快照）——故为指示性初版。与 35 城普查口径（corr+0.743）方向一致：**流入型城市内部，房价越高净迁入率越高（需求拉动主导）**。补流出型城市房价后即可估计分型对比斜率。登记 `inflow-tier-elasticity-prelim → 通过`。

### 向数据商索取时的"交付条件"（建议原文，避免拿到插值版冒充原始）> 请提供**原始观测版**：缺失值留空，不做线性插值/异常值覆盖；若同时有清洗版，请**两版分别交付**并各自标注。需保留**商品住宅销售额(原始单位)与商品住宅销售面积(原始单位)**两列，均价由我方计算；挂牌租金、成交租金、参考售价分别标识；随附**缺失标志与插值标志**字段。

### 采购组合（依你 §3，按性价比）
| 数据 | 首选 | 交叉校验 | 备注 |
|---|---|---|---|
| 城市住宅销售额/面积 | 众鲤数据网 2000–2025 | 数研Lab 297城(2000–2024)、知行经管(1990–2024,**待核验其插值**)、Paper297城 | 只取"商品住宅"，留原始额与面积 |
| 小区级租金+参考售价 | 国家地球系统科学数据中心 28城(2018.01–2021.01) | 中原6城核心区(2010–2013)、中指50城(2022.07+,挂牌) | 挂牌≠成交，分别标识 |

## garden-null-registry 登记（NR v1 schema，全部 jsonschema 校验通过）
`nullrecords/`：
- `NR-2026-urbancal-distance-siphon` → **未通过**（裸距离×势差 R²=0.003）。
- `NR-2026-urbancal-logpop-price-null` → **未通过**（z_logpop CrI 跨 0）。
台账 `ledger/ledger.csv` 追加 2 行，verdict 取五态枚举。

## garden-meta-audit（K4）式只读自查
`outputs/meta_audit_2026-12-11.{json,md}`：FCF 8 条全过 schema、证据 sha256 均 64hex、verdict 分布 {通过5/未通过3}、null-record 2 条过 schema、台账五态合规、无 __pycache__ 垃圾文件。

## 新增 FCF 声明（共 8 条，均经 schema 校验：5 通过 / 3 未通过）
通过：`china-damped-trend-holdout`、`regime-switch-nested`、`china-prefecture-bayes-inversion`（分类器 AUC0.872 过零模型）、前轮 `damped-trend-beats-null`/`stage-deceleration`。
未通过（主动登记负结果）：`china-logistic-degenerate.FAIL`、`logistic-level-forecast.FAIL`、`china-siphon-by-distance.NULL`。
