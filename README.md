# 城乡发展模式层级组合与城市群动态仿真工程 (`urban_rural_cluster_sim`)

本工程严格依据《城乡发展模式层级组合体系研究报告.pdf》与《可以.docx》的理论重构，结合 GitHub 开源城市与区域仿真模型架构（[UDST/urbansim](https://github.com/UDST/urbansim)、[martnzach-wq/KNOWING-integrated-SD-model](https://github.com/martnzach-wq/KNOWING-integrated-SD-model)、[EMob-Lab/MnMS](https://github.com/EMob-Lab/MnMS)）工程化实现。

## 工程结构

- `src/core/primitives.py`：`M1–M14` 节点最小单元、`E1–E8` 关系最小单元、八栏单元卡与三条组合判定规则（缺栏降级、六类功能最小覆盖、`<=5M+4E` 上限）。
- `src/core/qi_ledger.py`：四参数气账（容量 `C`、成本 `R`、修复期 `T`、半衰期 `H`）、同源五测试（查钱/查权/查线/查人/查时）、有效气算术（串气/并气/交叉气）与护气优先级（延 `H` > 缩 `T` > 换根 > 加钱）。
- `src/core/board_weiqi.py`：手数预算 `N`、真/假眼去根测试、五手定式顺序校验、七条恶手自动检测、三遍压力测试（断主通道/失引征子/对手打劫）。
- `src/models/level1_seeds.py`：`U1–U8` 与 `R1–R6` 一级种子模型向 `M/E` 原子单元的剥离映射。
- `src/models/level2_catalog.py`：全部 **34 个二级模型**（`A1–A8, B1–B8, C1–C6, D1–D6, E1–E6`）及其 `M-E-M` 结构化重构与审计。
- `src/models/level3_systems.py`：全部 **12 个三级系统**（`T1–T12`）、四组谱系、三重流闭环/半环校验、净流向系数 $\eta = O/S$ 与虹吸六道闸门。
- `src/models/diagnostic.py`：六维本地适配诊断、四条否决红线与推荐映射表。
- `src/simulation/engine.py`：配置驱动的多节点 Stock-Flow 动力学仿真引擎（$X_{t+1} = X_t + \sum I_i - \sum O_j + F(X_t, R_t) + \varepsilon_t$）。
- `src/simulation/experiments.py`：T9 五年四闸门对比、T2 梯度连续与断裂、T1/T7 `H<T` 陷阱与修复、星形 vs 格形三遍压力测试、全量二级/三级模型审计。

## 快速运行

```bash
python3 run_all.py
python3 -m unittest discover -s tests -v
```

## 实证验证与修正

本仓库随附 [`VERIFICATION_REPORT.md`](VERIFICATION_REPORT.md)：以中外历史与当代城乡发展案例（国家发改委收缩城市四类诱因、鹤岗/玉门/淮北、新安江与潮白河跨省生态补偿、2001–2011 撤点并校、增减挂钩/重庆地票、韧性城市冗余设计、夕张市破产反例等）逐条验证模型的 8 组可证伪假设，并据结论修正了：

- ⑤回补闸（新增"权利人所得 ≥ 60%"硬门）
- ④半径闸（绝对可达 → 叠加"势差/贴大都市"净虹吸判定）
- η 阈值（固定 → 距离×阶段×初始差距 动态）
- 教育预警（在校生降幅 → 撤并系数>2 + 上学时长>0.5h）
- 新增"红线4：精简即剥夺"与引擎中的夕张式"财政–人口死亡螺旋"负反馈

## 数据标定 / 训练（大规模真实数据）

见 [`TRAINING_CALIBRATION_REPORT.md`](TRAINING_CALIBRATION_REPORT.md)：用世界银行 265 国 × 1990–2022（≈43k 观测）对模型做经验标定，遵循 `PFE`/`garden-sim2real`/`garden-forecast-null`/`garden-baserate`/`garden-fcf` 纪律。

- **通过**：damped-trend(0.90) 5 年 urban% 留出预测打败 drift(0.48)/persistence(1.02)；城市人口增速随城市化率单调衰减（成熟拐点 ≈ urban% 88.7）。
- **未通过（主动登记负结果）**：单曲线 logistic/Northam 的水平外推不beat 天真基线——故模型用于"阶段/区间"而非"点位预测"。
- 已据此在 `src/core/calibration.py` + `src/simulation/engine.py` 落地趋势衰减与阶段迁移饱和。
- 复算：`scripts/wb_fetch.py` → `scripts/calibrate.py` / `scripts/calibrate2.py`；声明：`claims.fcf.json`（经 garden-fcf v1 schema 校验）。

### 第二轮（①②③）
- **②** `evaluate_siphon_boundary(..., urbanization_pct=)`：η 阈值按拟合成熟拐点分档（calibration 驱动）。
- **③** `scripts/validate_regime.py`：10 年视距 regime-switch，inner 调参→outer 留出，防泄露；打败 naive 但不优于 damped-trend。
- **①** 中国本国标定（Kaggle 1949-2021 真实序列，见 `outputs/china_calibration.json`、`src/core/calibration.py::CHINA`）；**地级市七普/六普反演已完成**：`leiii/census`(MIT) 358 城，收缩分类器 5 折留出 AUC 0.872、acc 0.796>基率 0.564（见 `scripts/invert_china.py`、`outputs/china_prefecture_inversion.json`）；裸距离虹吸代理 R²=0.003 → 主动登记为未通过。
- `claims.fcf.json` 现共 26 条（18 通过 / 6 未通过 / 2 受阻）；**正式版弹性论文 `PAPER_netmigration_elasticity.md`**：12城HC0稳健 β=+32.76(t=3.36)，剔京沪+38.05(t=3.67)，水平值+590.6万(t=4.30)——四种设定否定挤出；多年官方绝对价面板已程序化解析入库（2004+2006-2011，弹性 β 为正、否定挤出），用户模板房价列已填 210/560、人口列留空待数研Lab（不编）；`nullrecords/`(NR v1)、`ledger/ledger.csv`、`outputs/meta_audit_2026-12-11.*`；真贝叶斯 `scripts/bayes_fit.py`、真实通行时间 `scripts/traffic_siphon.py`、生态补偿 `scripts/eco_comp.py`、县级面板 `scripts/county_panel.py`、官方绝对价面板 `panel/stats_gov_2004_35city.csv`+`stats_gov_2010_35city.csv`、**两期城市面板弹性(聚类SE)** `scripts/elastic_run.py`+`panel_fill_outcome.py`(接入用户 `35city_price_panel.csv`→`35city_price_panel_filled.csv`)；**入库审计器 `scripts/panel_ingest.py`**。

## 🔗 关联项目（千界花园）

| 项目 | 关系 |
|---|---|
| [evidence-schema](https://github.com/yimeng2026/evidence-schema) | 阈值标定与证据格式（prox 150→50、逐年 access 分位） |
| [garden-simulator](https://github.com/yimeng2026/garden-simulator) | 模型/仿真引擎来源 |
| [garden-registry](https://github.com/yimeng2026/garden-registry) | 运营登记与开工判定 |
| [garden-null-registry](https://github.com/yimeng2026/garden-null-registry) | 距离-收缩 null 登记（§近城） |

**完整目录**：[garden-index](https://github.com/yimeng2026/garden-index)

---

**跨线连接层**：[映射表](https://github.com/yimeng2026/garden-crosswalk) · [领域模板](https://github.com/yimeng2026/garden-templates) · [端到端演示](https://github.com/yimeng2026/garden-demo) · [总索引](https://github.com/yimeng2026/garden-index)

## 工具包（方向6 · 可复用规程）

本项目沉淀的领域无关数据治理制度已打包：见 [`TOOLKIT.md`](TOOLKIT.md)。
- 新领域接入教程：[`docs/toolkit_quickstart.md`](docs/toolkit_quickstart.md)（以县域教育资源审计为例，六步 30 分钟）
- 许可：代码 MIT，数据与文档 CC BY 4.0 署名（见 `LICENSE`）；无偿公开模板，供他人申请复用，本人不申请专利、不持权益。
- 实战检验：14 县试点（覆盖率 71.4%）、两次 AI 农场文拦截、四处双源冲突留痕、一次引擎 bug 回灌发现、一次自我更正。

| [garden-cea](https://github.com/yimeng2026/garden-cea) | 产业园区迁移与城乡模式耦合（算力余热园区等直接相关） |
