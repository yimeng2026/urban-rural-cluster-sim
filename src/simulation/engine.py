"""
城市群动态仿真引擎 (Stock-Flow System Dynamics + Multi-Node Network ABM)
工程架构借鉴 GitHub 开源城市模型：
1. KNOWING-integrated-SD-model (配置驱动的多区域 Stock-Flow 动力学 + 行为/政策响应杠杆)
2. UDST/urbansim & Mesa (多节点空间交互、人口迁移、可达性、租金/土地市场反馈与调度步进)

严格实现《可以.docx》动态平衡方程：
    X_{t+1} = X_t + sum(I_i) - sum(O_j) + F(X_t, R_t) + epsilon_t
包含：正反馈造血环 + 负反馈调节环(四类阀门+观察期延迟) + 三种回流断裂模拟 + 虹吸净流向 η_t 实时监测。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional
import numpy as np
import pandas as pd

from ..core.calibration import CALIB, stage_migration_factor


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

    def __init__(self, scenario_name: str, seed: int = 42):
        self.scenario_name = scenario_name
        self.rng = np.random.default_rng(seed)
        self.nodes: Dict[str, ClusterNodeState] = {}
        self.edges: List[ClusterEdgeFlow] = []
        self.valves = ValveRegulators()
        self.history: List[Dict[str, object]] = []
        self.events_log: List[str] = []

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
                edge.capacity_c *= 0.65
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
            eps = float(self.rng.normal(0.0, 0.002))

            if node.role == "core":
                # 核心城：从腹地/中间镇虹吸劳动力，若无回补则加速失衡
                siphon_in = sum(e.capacity_c * 1.2 for e in in_edges if e.e_unit_id in ("E2", "E1"))
                rent_pressure = max(0.0, (node.rent_index - 115.0) * 0.002)
                # 数据标定：成熟区(高城市化/可达)迁移趋于饱和 + 趋势须衰减，防过冲
                stage = max(0.10, stage_migration_factor(node.service_access_rate * 100.0))
                pop_delta = siphon_in * CALIB.trend_damping * stage - node.population * rent_pressure + node.population * eps
                node.population = max(1000.0, node.population + pop_delta)
                node.fiscal_balance += siphon_in * 0.8 - self.valves.input_valve * 15.0
                total_extract_s += siphon_in * 1.5

            elif node.role == "middle_town":
                # 中间镇：T2 的"接"或 T9 的"中心镇"
                cap_factor = self.valves.capacity_valve
                # 若无租金闸门 (price_valve < 0.5)，人口集中立刻推高租金挤出原住民
                rent_growth = 0.015 * (1.0 - min(0.95, self.valves.price_valve * 0.8))
                node.rent_index = max(80.0, node.rent_index * (1.0 + rent_growth))
                squeeze_out = max(0.0, (node.rent_index - 125.0) * 0.004) if self.valves.price_valve < 0.6 else 0.0

                # 可达性与服务吸引
                attract = (node.service_access_rate * 0.6 + cap_factor * 0.4) * len(in_edges) * 18.0
                # 反过冲：人口增量按留出标定的衰减系数推进（流量口径 total_output_o 保持原值，不影响 η 判定）
                node.population = max(500.0, node.population + attract * CALIB.trend_damping - node.population * squeeze_out + node.population * eps)
                node.service_access_rate = min(0.98, max(0.25, node.service_access_rate + 0.006 * (cap_factor - 0.8)))
                # 负反馈调节环：空置率上升时投入阀门收紧则回落
                node.vacancy_rate = min(0.60, max(0.03, node.vacancy_rate + 0.005 * (self.valves.input_valve - 1.0) - 0.004 * cap_factor))
                total_output_o += attract * 1.1

            elif node.role in ("hinterland", "upstream"):
                # 腹地/边缘村/上游水源地
                reflow_benefit = sum(
                    e.capacity_c * (1.0 - e.cost_r) * (1.0 - e.reflow_capture_leak)
                    for e in in_edges
                    if e.e_unit_id in ("E5", "E1", "E4")
                )
                drain = sum(e.capacity_c * 0.9 for e in out_edges if e.e_unit_id in ("E2", "E1"))

                # 夕张/伊春实证教训：编码"人少→税少→服务差→人更少"死亡螺旋。
                # 生存性要素一旦受损，本地留存与组织能力下降，回补效力随之被自我削弱（负反馈放大）。
                if not node.baseline_intact:
                    reflow_benefit *= max(0.2, node.org_capacity)
                if not node.baseline_intact:
                    drain *= 2.2
                    node.school_enrollment = max(5.0, node.school_enrollment * 0.97)
                    node.org_capacity = max(0.05, node.org_capacity * 0.96)
                else:
                    node.school_enrollment = max(20.0, node.school_enrollment * (1.0 - 0.003 + 0.002 * (reflow_benefit / max(1.0, drain))))

                # 按人头拨款 vs 按服务绩效拨款 (T9 阶段四核心难点)
                if not self.valves.rule_valve_perf_pay and node.role == "hinterland":
                    # 按人头拨款：村级虚报人口、阻挠集中，财政维持低效高成本
                    node.fiscal_balance -= 12.0 * (node.population / 5000.0)
                else:
                    # 按服务绩效拨款 + 腾退复垦收益回流
                    node.fiscal_balance += reflow_benefit * 0.5 - 5.5

                pop_net = (reflow_benefit * 0.4 - drain * 0.85) + node.population * eps
                node.population = max(100.0, node.population + pop_net)
                node.young_pop_share = min(0.45, max(0.05, node.young_pop_share + (0.0005 if reflow_benefit > drain else -0.0018)))
                node.eco_asset = min(200.0, max(10.0, node.eco_asset + (0.6 if reflow_benefit >= 15.0 else -0.4)))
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
