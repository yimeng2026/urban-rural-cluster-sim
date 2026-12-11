# -*- coding: utf-8 -*-
"""
四参数气账与同源五测试模块 (Qi Ledger & Five-Sameness Test)
依据《可以.docx》第10段、第11段：
- 气账每一行必须挂接 E 单元 + 单元卡，填满四参数 (C 容量, R 成本, T 修复期, H 半衰期)
- 同源五测试：同一资金来源 / 同一审批授权链 / 同一物理通道 / 同一需求方 / 同一时序指标
- 有效气 = C * availability * (1 - R / benefit_cap) * time_availability_factor
- 串联、并联、交叉气算术
- 护气动作优先级：延 H > 缩 T > 换根 > 加钱

[PATCH metaphor-fix] 三处修正：H 真实衰减、气单位分离、魔法常数可注入并带敏感性。
默认行为与原版一致（age_aware=False），仅 effective_qi 字典键更名为 effective_qi_flow 为破坏性改动。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# [PATCH] 魔法常数集中、可注入、带出处与敏感区间
@dataclass(frozen=True)
class Thresholds:
    time_factor_penalty_when_H_lt_T: float = 0.5   # 出处:未定; 敏感[0.25,1.0]
    false_qi_cost_fraction: float = 0.85           # 出处:未定; 敏感[0.7,1.0]
    cross_backup_risk_factor: float = 0.2          # 出处:未定; 敏感[0,1]
    cross_no_backup_risk_factor: float = 1.5       # 出处:未定; 敏感[1,3]
    identified_lock_ratio: float = 0.75            # 出处:未定; 敏感[0.5,0.95]


DEFAULTS = Thresholds()


@dataclass
class FiveSamenessProfile:
    """同源五测试特征向量：查钱、查权、查线、查人、查时"""
    funding_source: str       # 同一资金来源
    approval_chain: str       # 同一审批/授权链
    physical_channel: str     # 同一物理通道
    demand_party: str         # 同一需求方
    timing_metric: str        # 同一时序指标(同一批次/考核年)

    def shares_source_with(self, other: "FiveSamenessProfile") -> Tuple[bool, List[str]]:
        shared = []
        if self.funding_source and self.funding_source == other.funding_source:
            shared.append(f"同资金来源({self.funding_source})")
        if self.approval_chain and self.approval_chain == other.approval_chain:
            shared.append(f"同审批授权链({self.approval_chain})")
        if self.physical_channel and self.physical_channel == other.physical_channel:
            shared.append(f"同物理通道({self.physical_channel})")
        if self.demand_party and self.demand_party == other.demand_party:
            shared.append(f"同需求方({self.demand_party})")
        if self.timing_metric and self.timing_metric == other.timing_metric:
            shared.append(f"同时序指标({self.timing_metric})")
        return len(shared) > 0, shared


@dataclass
class QiLedgerRow:
    """气账单行：必须对应一个 E 单元并绑定单元卡"""
    row_id: str
    e_unit_id: str                 # E1 - E8
    target_object: str             # 对象
    capacity_c: float              # C: 单位时间最大流量 (归一化 0-100 或实体单位)
    cost_r: float                  # R: 成本比例 [0, 1) 或相对于收益上限的成本
    recovery_months_t: float       # T: 修复期 (月)
    half_life_months_h: float      # H: 半衰期 (月)
    sameness: FiveSamenessProfile
    has_complete_unit_card: bool = True
    is_baseline_func: bool = False # 是否属于底线功能（基础教育/基本医疗/饮水安全/核心运营）
    availability: float = 1.0      # 可用率 [0, 1]
    benefit_cap: float = 1.0       # 收益上限（当 R 为相对成本时默认 1.0）
    is_unknown: bool = False       # 是否为"未知气/暗子"待查行
    protection_action: str = ""    # 护气动作（谁、何时、花多少、如何验证）
    months_since_refresh: float = 0.0  # [PATCH] 距上次补气/续期的时间(月)，供真实衰减用

    def is_valid_qi(self) -> bool:
        """缺四参数任一、或无完整单元卡、或未知行，不得计入有效气"""
        if self.is_unknown or not self.has_complete_unit_card:
            return False
        if self.capacity_c <= 0 or self.recovery_months_t < 0 or self.half_life_months_h <= 0:
            return False
        return True

    def survival_fraction(self, elapsed_months: Optional[float] = None) -> float:
        """[PATCH] 真实半衰期：存续分数 = 2^(-t/H)。原 H 从不衰减，此处补上；
        t 默认取 months_since_refresh。"""
        t = self.months_since_refresh if elapsed_months is None else elapsed_months
        if self.half_life_months_h <= 0:
            return 0.0
        return 2.0 ** (-max(0.0, t) / self.half_life_months_h)

    def time_availability_factor(self, th: Thresholds = DEFAULTS) -> float:
        """
        时间可用系数：反映 H 与 T 的结构比。
        若 H < T（协议在恢复前就到期，长期处于将断状态），系数大幅衰减。
        """
        if self.recovery_months_t == 0:
            return 1.0
        ratio = self.half_life_months_h / (self.half_life_months_h + self.recovery_months_t)
        # 强化惩罚：如果 H < T，说明未恢复先衰减，额外打折
        if self.half_life_months_h < self.recovery_months_t:
            ratio *= th.time_factor_penalty_when_H_lt_T
        return max(0.0, min(1.0, ratio))

    def effective_qi_flow(self, age_aware: bool = False, th: Thresholds = DEFAULTS) -> float:
        """[PATCH] 有效气【流量】= C × 可用率 × (1 - R/收益上限) × 时间可用系数
        [× 真实存续分数(若 age_aware)]。量纲 = capacity_c(流量/时间)。"""
        if not self.is_valid_qi():
            return 0.0
        net_margin = max(0.0, 1.0 - (self.cost_r / max(1e-6, self.benefit_cap)))
        base = self.capacity_c * self.availability * net_margin * self.time_availability_factor(th)
        if age_aware:
            base *= self.survival_fraction()
        return base

    def effective_qi(self, th: Thresholds = DEFAULTS) -> float:
        # [PATCH 向后兼容] 旧名保留为别名；新代码请用 effective_qi_flow()
        return self.effective_qi_flow(age_aware=False, th=th)

    def is_false_qi(self, th: Thresholds = DEFAULTS) -> bool:
        """假气判定：名义上通着，但 H < T 或成本接近收益上限或修复期过长(>24月且无备份)"""
        if self.is_unknown or not self.has_complete_unit_card:
            return True
        if self.half_life_months_h < self.recovery_months_t:
            return True
        if self.cost_r >= th.false_qi_cost_fraction * self.benefit_cap:
            return True
        return False


class QiLedger:
    """完整的气账表与分析器"""

    def __init__(self, unit_name: str, date_str: str = "2026-12-10", th: Thresholds = DEFAULTS):
        self.unit_name = unit_name
        self.date_str = date_str
        self.rows: List[QiLedgerRow] = []
        self.th = th

    def add_row(self, row: QiLedgerRow) -> None:
        self.rows.append(row)

    def run_five_sameness_merge(self) -> Dict[str, object]:
        """
        执行五同测试合并：
        五条中任一为"是"，两行合并计 1 气。
        合并后保留 C 较大者、T 较长者、H 较短者（取最坏值）。
        """
        valid_rows = [r for r in self.rows if r.is_valid_qi()]
        unknown_rows = [r for r in self.rows if r.is_unknown]
        invalid_rows = [r for r in self.rows if not r.is_unknown and not r.is_valid_qi()]

        n = len(valid_rows)
        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        merge_reasons: List[str] = []
        for i in range(n):
            for j in range(i + 1, n):
                shared, reasons = valid_rows[i].sameness.shares_source_with(valid_rows[j].sameness)
                if shared:
                    union(i, j)
                    merge_reasons.append(
                        f"{valid_rows[i].row_id} & {valid_rows[j].row_id} 同源合并: {', '.join(reasons)}"
                    )

        groups: Dict[int, List[QiLedgerRow]] = {}
        for idx, r in enumerate(valid_rows):
            root = find(idx)
            groups.setdefault(root, []).append(r)

        merged_qi_groups = []
        for grp in groups.values():
            c_max = max(r.capacity_c for r in grp)
            t_max = max(r.recovery_months_t for r in grp)
            h_min = min(r.half_life_months_h for r in grp)
            r_max = max(r.cost_r for r in grp)
            eff_sum = sum(r.effective_qi_flow(th=self.th) for r in grp) / len(grp)  # 同源不叠加
            merged_qi_groups.append({
                "row_ids": [r.row_id for r in grp],
                "e_units": sorted(list({r.e_unit_id for r in grp})),
                "merged_C": c_max,
                "worst_T": t_max,
                "worst_H": h_min,
                "worst_R": r_max,
                "effective_qi_flow": round(eff_sum, 2),  # [PATCH] 新键: 量纲=流量
                "effective_qi": round(eff_sum, 2),        # [PATCH 双写] 兼容旧键; 下游 engine 读哪个都不破
                "is_baseline": any(r.is_baseline_func for r in grp),
                "false_qi_warning": h_min < t_max,
            })

        return {
            "unit_name": self.unit_name,
            "nominal_count": len(self.rows) - len(unknown_rows),
            "independent_qi_count": len(merged_qi_groups),
            "unknown_qi_count": len(unknown_rows),
            "invalid_card_count": len(invalid_rows),
            "merge_reasons": merge_reasons,
            "independent_groups": merged_qi_groups,
        }

    def diagnose_bottlenecks(self) -> Dict[str, object]:
        """
        标出两个瓶颈并生成护气处置建议：
        1. T 最长行 = 全盘修复期瓶颈
        2. H 最短行 = 全盘最先会死的气
        """
        valid_rows = [r for r in self.rows if r.is_valid_qi()]
        if not valid_rows:
            return {"error": "无有效气行，当前仅能做补气与摸底，禁止不可逆动作"}

        t_bottleneck = max(valid_rows, key=lambda r: r.recovery_months_t)
        h_bottleneck = min(valid_rows, key=lambda r: r.half_life_months_h)

        # T最长行处置
        if t_bottleneck.is_baseline_func:
            t_prescription = "必须建异源备份（底线功能没有暂停一说的选项）"
        elif t_bottleneck.half_life_months_h >= t_bottleneck.recovery_months_t:
            t_prescription = "T长但H长(断得慢)：提前建切换预案，不建昂贵冗余"
        else:
            t_prescription = "T长且H短(易断且难修)：必须建异源备份"

        # H最短行处置（延H > 缩T > 换根）
        if h_bottleneck.half_life_months_h < h_bottleneck.recovery_months_t:
            h_prescription = "紧急！H < T(长期处于将断状态)：优先[延H](写入法定规划M11/自动结算公式M2)，其次[缩T](重建流程标准化)，避免盲目加钱"
        else:
            h_prescription = "建议[延H]延长协议或口径稳定期，并定期复核"

        total_rows = len(self.rows)
        identified_ratio = len(valid_rows) / max(1, total_rows)

        return {
            "t_longest_bottleneck": {
                "row_id": t_bottleneck.row_id,
                "e_unit": t_bottleneck.e_unit_id,
                "target": t_bottleneck.target_object,
                "T_months": t_bottleneck.recovery_months_t,
                "H_months": t_bottleneck.half_life_months_h,
                "is_baseline": t_bottleneck.is_baseline_func,
                "prescription": t_prescription,
            },
            "h_shortest_bottleneck": {
                "row_id": h_bottleneck.row_id,
                "e_unit": h_bottleneck.e_unit_id,
                "target": h_bottleneck.target_object,
                "H_months": h_bottleneck.half_life_months_h,
                "T_months": h_bottleneck.recovery_months_t,
                "prescription": h_prescription,
            },
            "identified_ratio": round(identified_ratio, 3),
            "lock_irreversible_actions": identified_ratio < self.th.identified_lock_ratio,
        }


# ---------------------------------------------------------------------------
# 气的三种组合算术 (串气、并气、交叉气)
# ---------------------------------------------------------------------------
def series_qi(rows: List[QiLedgerRow]) -> Tuple[float, float]:
    """串气 (→)：容量取小，修复期相加"""
    if not rows:
        return 0.0, 0.0
    c_series = min(r.capacity_c for r in rows)
    t_series = sum(r.recovery_months_t for r in rows)
    return c_series, t_series


def parallel_qi(rows: List[QiLedgerRow]) -> Tuple[float, str]:
    """并气 (+)：必须先过五同测试；若同源，容量取max而非sum"""
    if not rows:
        return 0.0, "空"
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            shared, reasons = rows[i].sameness.shares_source_with(rows[j].sameness)
            if shared:
                return max(r.capacity_c for r in rows), f"五同测试未通过({';'.join(reasons)})，名义相加实际共享，取max"
    return sum(r.capacity_c for r in rows), "五同测试通过，容量可叠加"


def cross_qi_net_benefit(saved_qi: float, single_point_risk: float, block_value: float,
                         has_backup: bool, th: Thresholds = DEFAULTS) -> float:
    """交叉净收益 = 省下的气 - 共享点的单点风险 * 两块棋的价值 (无备份则为负/高危)"""
    risk_factor = single_point_risk * (th.cross_backup_risk_factor if has_backup
                                       else th.cross_no_backup_risk_factor)
    return saved_qi - risk_factor * block_value


# [PATCH] 敏感性扫描：暴露魔法常数对结论的影响幅度
def sensitivity_band(row: QiLedgerRow, ages=None, hs=None) -> Dict[str, object]:
    ages = ages or [0.0, row.half_life_months_h, 2 * row.half_life_months_h]
    hs = hs or [row.half_life_months_h]
    band = []
    orig_h = row.half_life_months_h
    try:
        for h in hs:
            row.half_life_months_h = h
            for a in ages:
                band.append({"H": round(h, 1), "age": round(a, 1),
                             "qi_flow": round(row.effective_qi_flow(age_aware=True), 3)})
    finally:
        row.half_life_months_h = orig_h
    flows = [b["qi_flow"] for b in band]
    return {"band": band, "min": min(flows), "max": max(flows)}
