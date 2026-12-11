# -*- coding: utf-8 -*-
"""
城市群动态仿真引擎 (Stock-Flow System Dynamics + Multi-Node Network ABM)
[PATCH metaphor-fix · engine] 把全部裸动力学系数外提到 EngineParams，默认值 = 原字面量，
行为零改动（用固定种子回归测试证明）。每个参数标 出处:未标定 + 建议敏感区间，供敏感性分析。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional
import numpy as np
import pandas as pd

from ..core.calibration import CALIB, stage_migration_factor


@dataclass(frozen=True)
class EngineParams:
    """全部动力学调参系数。默认值严格等于原 engine.py 字面量 → 行为不变。
    出处均为"未标定(工程直觉)"，建议后续各自标定或给敏感区间。"""
    # 结构性失效 / 半衰期衰减 (L99)
    h_decay_factor: float = 0.65              # H<T 时容量乘数   敏感[0.5,0.9]
    # 随机噪声 (L127)
    noise_sigma: float = 0.002                # 人口扰动标准差  敏感[0,0.01]
    # 核心城 core (L131-138)
    core_siphon_gain: float = 1.2             # 虹吸流入增益
    core_rent_trigger_index: float = 115.0    # 租金压力起算指数
    core_rent_coef: float = 0.002             # 租金挤出系数
    core_stage_floor: float = 0.10            # 阶段因子下限
    core_pop_floor: float = 1000.0            # 人口下限
    core_fiscal_siphon_share: float = 0.8     # 虹吸转财政比例
    core_fiscal_input_cost: float = 15.0      # 投入阀门财政成本系数
    core_extract_gain: float = 1.5            # 核心抽取计入 S 的增益
    # 中间镇 middle_town (L144-155)
    mid_rent_base_growth: float = 0.015
    mid_rent_suppress_cap: float = 0.95
    mid_rent_valve_coef: float = 0.8
    mid_rent_floor: float = 80.0
    mid_rent_extract_index: float = 125.0
    mid_rent_extract_coef: float = 0.004
    mid_rentgate_threshold: float = 0.6
    mid_attract_w_access: float = 0.6
    mid_attract_w_cap: float = 0.4
    mid_attract_unit_gain: float = 18.0
    mid_pop_floor: float = 500.0
    access_max: float = 0.98
    access_min: float = 0.25
    access_gain: float = 0.006
    access_cap_offset: float = 0.8
    vac_max: float = 0.60
    vac_min: float = 0.03
    vac_input_gain: float = 0.005
    vac_cap_coef: float = 0.004
    mid_output_gain: float = 1.1
    # 腹地/上游 hinterland,upstream (L164-188)
    hinter_drain_gain: float = 0.9
    spiral_reflow_floor: float = 0.2
    spiral_drain_mult: float = 2.2
    spiral_school_floor: float = 5.0
    spiral_school_decay: float = 0.97
    spiral_org_floor: float = 0.05
    spiral_org_decay: float = 0.96
    school_base_floor: float = 20.0
    school_decline: float = 0.003
    school_reflow_coef: float = 0.002
    percap_fiscal_rate: float = 12.0          # 按人头拨款成本率
    percap_norm_pop: float = 5000.0           # 归一化人口基数
    perf_reflow_share: float = 0.5            # 按绩效拨款回流系数
    perf_fixed_cost: float = 5.5              # 绩效制固定成本
    hinter_reflow_pop_coef: float = 0.4
    hinter_drain_pop_coef: float = 0.85
    hinter_pop_floor: float = 100.0
    young_max: float = 0.45
    young_min: float = 0.05
    young_gain_if_reflow: float = 0.0005
    young_loss_if_drain: float = -0.0018
    eco_max: float = 200.0
    eco_min: float = 10.0
    eco_gain: float = 0.6
    eco_reflow_threshold: float = 15.0
    eco_loss: float = -0.4

    # [PATCH] 取值域护栏：敏感性扫描发现 spiral_org_decay 当 ≥1 会指数发散(UNSTABLE)。
    # 对结构上有界的系数强制取值域，越界直接报错，杜绝“可调但调大就炸”的 footgun。
    _DOMAINS = {
        "h_decay_factor": (0.0, 1.0, "(0,1]"),
        "spiral_school_decay": (0.0, 1.0, "(0,1)"),
        "spiral_org_decay": (0.0, 1.0, "(0,1)"),
        "noise_sigma": (0.0, 10.0, "[0,∞)"),
        "mid_attract_w_access": (0.0, 1.0, "[0,1]"),
        "mid_attract_w_cap": (0.0, 1.0, "[0,1]"),
        "young_min": (0.0, 1.0, "[0,1]"),
        "young_max": (0.0, 1.0, "[0,1]"),
    }

    def __post_init__(self):
        for name, (lo, hi, spec) in self._DOMAINS.items():
            v = getattr(self, name)
            if name in ("h_decay_factor", "spiral_school_decay", "spiral_org_decay"):
                # 衰减/存续分数：下界开、(部分)上界开，等于 1 会“永不衰减/发散”
                if not (lo < v <= hi if name == "h_decay_factor" else lo < v < hi):
                    raise ValueError("EngineParams.%s=%s 越出取值域 %s" % (name, v, spec))
            elif v < lo or v > hi:
                raise ValueError("EngineParams.%s=%s 越出取值域 %s" % (name, v, spec))
        if self.young_min > self.young_max:
            raise ValueError("young_min>young_max")



@dataclass
class ValveRegulators:
    """四类可操作阀门 R_t，含观察期延迟(月)"""
    input_valve: float = 1.0       # 投入阀门 (土地投放/财政支出/招商力度)
    price_valve: float = 1.0       # 价格阀门 (租金闸门强度: >1表示强力控租, 0表示无租金闸门)
    capacity_valve: float = 1.0    # 容量阀门 (中心镇学位/床位/公交班次扩容系数)
    rule_valve_perf_pay: bool = False  # 规则阀门：False=按人头拨款, True=按服务绩效拨款
    observation_delay_months: int = 3  # 观察期，防止"短期没见效就继续加码"


@dataclass
class ClusterNodeState:
    """现实空间节点状态向量 X_t（可代表中心城、中间镇、边缘村/腹地、生态上游等）"""
    node_id: str
    name: str
    role: str                    # "core", "middle_town", "hinterland", "upstream"
    population: float            # 人口 (人)
    young_pop_share: float       # 20-39岁青壮年占比 [0, 1]
    fiscal_balance: float        # 财政净结余 (万元)
    debt: float                  # 累计债务 (万元)
    service_access_rate: float   # 15/30分钟服务可达率 [0, 1]
    rent_index: float            # 租金指数 (基准=100)
    vacancy_rate: float          # 住房/载体空置率 [0, 1]
    eco_asset: float             # 生态资产/复垦面积指数 [0, 200]
    org_capacity: float          # 本地组织与留存能力 [0, 1]
    school_enrollment: float     # 小学在校生指数 (基准=100)
    baseline_intact: bool = True # 生存性要素(学校/卫生室/饮水)是否完好


@dataclass
class ClusterEdgeFlow:
    """节点间关系通道 (对应 E1-E8 关系与四参数气账)"""
    edge_id: str
    source_id: str
    target_id: str
    e_unit_id: str
    capacity_c: float
    cost_r: float
    recovery_t: float
    half_life_h: float
    is_active: bool = True
    is_broken: bool = False
    broken_timer: int = 0
    settlement_delay_months: int = 1  # E1 账期延迟
    reflow_capture_leak: float = 0.0  # 回流截留率 [0, 1] (如平台/上级截留)


class UrbanRuralClusterSimulator:
    """城市群多节点 Stock-Flow 仿真器"""

    def __init__(self, scenario_name: str, seed: int = 42, params: Optional[EngineParams] = None):
        self.scenario_name = scenario_name
        self.rng = np.random.default_rng(seed)
        self.nodes: Dict[str, ClusterNodeState] = {}
        self.edges: List[ClusterEdgeFlow] = []
        self.valves = ValveRegulators()
        self.history: List[Dict[str, object]] = []
        self.events_log: List[str] = []
        self.p = params or EngineParams()   # [PATCH] 注入参数，默认=原值

    def add_node(self, node: ClusterNodeState) -> None:
        self.nodes[node.node_id] = node

    def add_edge(self, edge: ClusterEdgeFlow) -> None:
        self.edges.append(edge)

    def _apply_shock_and_recovery(self, month: int) -> None:
        for edge in self.edges:
            if edge.is_broken:
                edge.broken_timer += 1
                if edge.broken_timer >= edge.recovery_t:
                    edge.is_broken = False
                    edge.is_active = True
                    edge.broken_timer = 0
                    self.events_log.append(f"M{month:02d}: 通道 {edge.edge_id} 完成修复(T={edge.recovery_t}月)恢复通畅")

            # 检查 H < T 结构性失效：协议到期未续且修复缓慢
            if edge.half_life_h < edge.recovery_t and month > 0 and month % int(max(1, edge.half_life_h)) == 0:
                # 周期性陷入"将断状态"，通道有效率暴跌
                edge.capacity_c *= self.p.h_decay_factor          # [PATCH] 0.65
                self.events_log.append(
                    f"M{month:02d}: 通道 {edge.edge_id} 触发 H({edge.half_life_h}m)<T({edge.recovery_t}m) 协议到期衰减，容量降至 {edge.capacity_c:.1f}"
                )

    def step_month(
        self,
        month: int,
        policy_hook: Optional[Callable[["UrbanRuralClusterSimulator", int], None]] = None,
    ) -> Dict[str, object]:
        """推进一个仿真步长 (1个月)"""
        if policy_hook is not None:
            policy_hook(self, month)

        self._apply_shock_and_recovery(month)

        # 计算各节点当月流入/流出与反馈
        step_metrics: Dict[str, object] = {"month": month, "scenario": self.scenario_name}

        total_output_o = 0.0
        total_extract_s = 0.0

        for nid, node in self.nodes.items():
            # 1. 识别相连的有效通道
            in_edges = [e for e in self.edges if e.target_id == nid and e.is_active and not e.is_broken]
            out_edges = [e for e in self.edges if e.source_id == nid and e.is_active and not e.is_broken]

            # 2. 人口与经济动态 (X_{t+1} = X_t + I - O + F(X,R) + eps)
            eps = float(self.rng.normal(0.0, self.p.noise_sigma))   # [PATCH] 0.002

            if node.role == "core":
                # 核心城：从腹地/中间镇虹吸劳动力，若无回补则加速失衡
                siphon_in = sum(e.capacity_c * self.p.core_siphon_gain for e in in_edges if e.e_unit_id in ("E2", "E1"))
                rent_pressure = max(0.0, (node.rent_index - self.p.core_rent_trigger_index) * self.p.core_rent_coef)
                # 数据标定：成熟区(高城市化/可达)迁移趋于饱和 + 趋势须衰减，防过冲
                stage = max(self.p.core_stage_floor, stage_migration_factor(node.service_access_rate * 100.0))
                pop_delta = siphon_in * CALIB.trend_damping * stage - node.population * rent_pressure + node.population * eps
                node.population = max(self.p.core_pop_floor, node.population + pop_delta)
                node.fiscal_balance += siphon_in * self.p.core_fiscal_siphon_share - self.valves.input_valve * self.p.core_fiscal_input_cost
                total_extract_s += siphon_in * self.p.core_extract_gain

            elif node.role == "middle_town":
                # 中间镇：T2 的"接"或 T9 的"中心镇"
                cap_factor = self.valves.capacity_valve
                # 若无租金闸门 (price_valve < 0.5)，人口集中立刻推高租金挤出原住民
                rent_growth = self.p.mid_rent_base_growth * (1.0 - min(self.p.mid_rent_suppress_cap, self.valves.price_valve * self.p.mid_rent_valve_coef))
                node.rent_index = max(self.p.mid_rent_floor, node.rent_index * (1.0 + rent_growth))
                squeeze_out = max(0.0, (node.rent_index - self.p.mid_rent_extract_index) * self.p.mid_rent_extract_coef) if self.valves.price_valve < self.p.mid_rentgate_threshold else 0.0

                # 可达性与服务吸引
                attract = (node.service_access_rate * self.p.mid_attract_w_access + cap_factor * self.p.mid_attract_w_cap) * len(in_edges) * self.p.mid_attract_unit_gain
                # 反过冲：人口增量按留出标定的衰减系数推进（流量口径 total_output_o 保持原值，不影响 η 判定）
                node.population = max(self.p.mid_pop_floor, node.population + attract * CALIB.trend_damping - node.population * squeeze_out + node.population * eps)
                node.service_access_rate = min(self.p.access_max, max(self.p.access_min, node.service_access_rate + self.p.access_gain * (cap_factor - self.p.access_cap_offset)))
                # 负反馈调节环：空置率上升时投入阀门收紧则回落
                node.vacancy_rate = min(self.p.vac_max, max(self.p.vac_min, node.vacancy_rate + self.p.vac_input_gain * (self.valves.input_valve - 1.0) - self.p.vac_cap_coef * cap_factor))
                total_output_o += attract * self.p.mid_output_gain

            elif node.role in ("hinterland", "upstream"):
                # 腹地/边缘村/上游水源地
                reflow_benefit = sum(
                    e.capacity_c * (1.0 - e.cost_r) * (1.0 - e.reflow_capture_leak)
                    for e in in_edges
                    if e.e_unit_id in ("E5", "E1", "E4")
                )
                drain = sum(e.capacity_c * self.p.hinter_drain_gain for e in out_edges if e.e_unit_id in ("E2", "E1"))

                # 夕张/伊春实证教训：编码"人少→税少→服务差→人更少"死亡螺旋。
                # 生存性要素一旦受损，本地留存与组织能力下降，回补效力随之被自我削弱（负反馈放大）。
                if not node.baseline_intact:
                    reflow_benefit *= max(self.p.spiral_reflow_floor, node.org_capacity)
                if not node.baseline_intact:
                    drain *= self.p.spiral_drain_mult
                    node.school_enrollment = max(self.p.spiral_school_floor, node.school_enrollment * self.p.spiral_school_decay)
                    node.org_capacity = max(self.p.spiral_org_floor, node.org_capacity * self.p.spiral_org_decay)
                else:
                    node.school_enrollment = max(self.p.school_base_floor, node.school_enrollment * (1.0 - self.p.school_decline + self.p.school_reflow_coef * (reflow_benefit / max(1.0, drain))))

                # 按人头拨款 vs 按服务绩效拨款 (T9 阶段四核心难点)
                if not self.valves.rule_valve_perf_pay and node.role == "hinterland":
                    # 按人头拨款：村级虚报人口、阻挠集中，财政维持低效高成本
                    node.fiscal_balance -= self.p.percap_fiscal_rate * (node.population / self.p.percap_norm_pop)
                else:
                    # 按服务绩效拨款 + 腾退复垦收益回流
                    node.fiscal_balance += reflow_benefit * self.p.perf_reflow_share - self.p.perf_fixed_cost

                pop_net = (reflow_benefit * self.p.hinter_reflow_pop_coef - drain * self.p.hinter_drain_pop_coef) + node.population * eps
                node.population = max(self.p.hinter_pop_floor, node.population + pop_net)
                node.young_pop_share = min(self.p.young_max, max(self.p.young_min, node.young_pop_share + (self.p.young_gain_if_reflow if reflow_benefit > drain else self.p.young_loss_if_drain)))
                node.eco_asset = min(self.p.eco_max, max(self.p.eco_min, node.eco_asset + (self.p.eco_gain if reflow_benefit >= self.p.eco_reflow_threshold else self.p.eco_loss)))
                total_output_o += reflow_benefit
                total_extract_s += drain

            # 记录节点快照
            step_metrics[f"{nid}_pop"] = round(node.population, 1)
            step_metrics[f"{nid}_fiscal"] = round(node.fiscal_balance, 1)
            step_metrics[f"{nid}_access"] = round(node.service_access_rate, 3)
            step_metrics[f"{nid}_rent"] = round(node.rent_index, 1)
            step_metrics[f"{nid}_eco"] = round(node.eco_asset, 1)
            step_metrics[f"{nid}_young"] = round(node.young_pop_share, 4)

        eta_t = total_output_o / max(1e-6, total_extract_s)
        step_metrics["total_O"] = round(total_output_o, 2)
        step_metrics["total_S"] = round(total_extract_s, 2)
        step_metrics["eta"] = round(eta_t, 3)

        self.history.append(step_metrics)
        return step_metrics

    def run(
        self,
        months: int,
        policy_hook: Optional[Callable[["UrbanRuralClusterSimulator", int], None]] = None,
    ) -> pd.DataFrame:
        for m in range(1, months + 1):
            self.step_month(m, policy_hook=policy_hook)
        return pd.DataFrame(self.history)
