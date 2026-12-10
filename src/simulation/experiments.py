"""
多规则推演实验套件 (Multi-Rule Deduction Experiments)
运行：
1. T9 收缩型精简体 5年(60个月) 正常四闸门 vs 违背规则(先撤后建+无租金闸门+按人头拨款)
2. T2 都市圈梯度体 梯度连续 vs 中间镇断裂
3. T1/T7 流域生态补偿 H<T 陷阱 vs 延H法定化修复
4. 同子不同形(星形 vs 格形) 棋盘推演 + 七条恶手 + 三遍压力测试
5. 全量 34个二级模型 & 12个三级模型 批量结构审计与本地适配诊断
"""

from __future__ import annotations
from typing import Dict, Tuple
import pandas as pd

from .engine import ClusterEdgeFlow, ClusterNodeState, UrbanRuralClusterSimulator, ValveRegulators
from ..core.qi_ledger import FiveSamenessProfile, QiLedger, QiLedgerRow
from ..core.board_weiqi import (
    BoardBlock, HandBudget, MovePhase, TopologyShape,
    detect_seven_bad_moves, run_three_stress_tests,
)
from ..models.level2_catalog import LEVEL2_MODELS
from ..models.level3_systems import LEVEL3_SYSTEMS, evaluate_siphon_boundary
from ..models.diagnostic import LocalDiagnosticInput, run_local_diagnostic


def _build_t9_base(name: str) -> UrbanRuralClusterSimulator:
    sim = UrbanRuralClusterSimulator(name, seed=101)
    sim.add_node(ClusterNodeState(
        node_id="town", name="中心镇", role="middle_town",
        population=12000, young_pop_share=0.28, fiscal_balance=200.0,
        debt=50.0, service_access_rate=0.55, rent_index=100.0,
        vacancy_rate=0.18, eco_asset=60.0, org_capacity=0.65, school_enrollment=100.0
    ))
    sim.add_node(ClusterNodeState(
        node_id="village", name="撤并/保留村腹地", role="hinterland",
        population=18000, young_pop_share=0.16, fiscal_balance=50.0,
        debt=20.0, service_access_rate=0.35, rent_index=85.0,
        vacancy_rate=0.35, eco_asset=80.0, org_capacity=0.45, school_enrollment=100.0
    ))
    sim.add_edge(ClusterEdgeFlow("E2_pop", "village", "town", "E2", capacity_c=45.0, cost_r=0.20, recovery_t=6.0, half_life_h=48.0))
    sim.add_edge(ClusterEdgeFlow("E5_quota", "town", "village", "E5", capacity_c=35.0, cost_r=0.15, recovery_t=6.0, half_life_h=48.0))
    sim.add_edge(ClusterEdgeFlow("E3_bus", "town", "village", "E3", capacity_c=40.0, cost_r=0.18, recovery_t=4.0, half_life_h=60.0))
    return sim


def run_experiment_t9_5year() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, object]]:
    """实验1：T9 收缩型精简体 60个月(5年) 规范执行 vs 违背规则对比"""
    # 方案A：严格执行 G1-G4 闸门
    sim_ok = _build_t9_base("T9_规范四闸门")

    def hook_ok(s: UrbanRuralClusterSimulator, m: int) -> None:
        if m == 12:  # G1 摸底与三类村名单公开
            s.events_log.append("M12 [G1放行]: 三类村名单公开，财政对照表出具")
        elif m == 13:  # 阶段二：先建后撤 + 租金闸门 + 30分钟接驳
            s.valves.capacity_valve = 1.35
            s.valves.price_valve = 1.15  # 开启租金闸门
        elif m == 30:  # G2 验收
            s.nodes["town"].service_access_rate = max(s.nodes["town"].service_access_rate, 0.85)
            s.events_log.append("M30 [G2放行]: 中心镇设施先投用，30分钟可达率>=75%")
        elif m == 31:  # 阶段三：自愿腾退 + 增减挂钩指标回流
            for e in s.edges:
                if e.edge_id == "E5_quota":
                    e.capacity_c = 55.0
        elif m == 49:  # 阶段四：G4 法定化 + 改按服务绩效拨款
            s.valves.rule_valve_perf_pay = True
            s.events_log.append("M49 [G4转向]: 财政从按人头拨款转向按服务绩效拨款")

    df_ok = sim_ok.run(60, policy_hook=hook_ok)

    # 方案B：违背禁忌（逆势扩张 + 先撤后建 + 不设租金闸门 + 不改拨款方式）
    sim_bad = _build_t9_base("T9_违背禁忌(逆势扩张)")

    def hook_bad(s: UrbanRuralClusterSimulator, m: int) -> None:
        if m == 6:  # 未公开名单先大搞新区建设
            s.valves.input_valve = 1.6
        elif m == 14:  # 先撤后建：撤点并校走在扩容前面，且不设租金闸门
            s.nodes["village"].baseline_intact = False
            s.valves.price_valve = 0.0  # 无租金闸门
            s.valves.capacity_valve = 0.8
            s.events_log.append("M14 [致命错]: 先撤后建导致腹地教育中断，且无租金闸门")
        elif m == 49:  # 仍然按人头拨款，改革回潮
            s.valves.rule_valve_perf_pay = False

    df_bad = sim_bad.run(60, policy_hook=hook_bad)

    siphon_ok = evaluate_siphon_boundary(
        output_value_o=df_ok["total_O"].iloc[-1],
        extracted_resource_s=df_ok["total_S"].iloc[-1],
        has_exit_deadline=True,
        reflow_ratio=0.32,
        hinterland_young_pop_annual_drop_pct=0.8,
        hinterland_school_5yr_drop_pct=18.0,
        center_hinterland_fiscal_ratio=1.6,
        baseline_elements_intact=True,
        years_net_outflow=5,
        hinterland_radius_hours=0.5,
        rights_holder_reflow_ratio=0.70,
        nearest_metro_distance_km=90.0,
        initial_gap_ratio=1.4,
        school_consolidation_coeff=1.1,
        commute_hours_student_max=0.4,
    )
    siphon_bad = evaluate_siphon_boundary(
        output_value_o=df_bad["total_O"].iloc[-1],
        extracted_resource_s=df_bad["total_S"].iloc[-1],
        has_exit_deadline=False,
        reflow_ratio=0.08,
        hinterland_young_pop_annual_drop_pct=2.4,
        hinterland_school_5yr_drop_pct=68.0,
        center_hinterland_fiscal_ratio=3.1,
        baseline_elements_intact=False,
        years_net_outflow=15,
        hinterland_radius_hours=1.5,
        rights_holder_reflow_ratio=0.30,   # 低于60%硬阈
        nearest_metro_distance_km=90.0,    # 紧贴更强中心
        initial_gap_ratio=3.2,             # 初始差距大
        school_consolidation_coeff=2.6,    # 政策过度撤并
        commute_hours_student_max=0.9,
    )
    return df_ok, df_bad, {"siphon_ok": siphon_ok, "siphon_bad": siphon_bad}


def run_experiment_t2_gradient() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """实验2：T2 都市圈梯度体（核心城-中间镇-边缘县）中间镇接住 vs 梯度断裂"""
    def make_t2(name: str, mid_t: float, mid_h: float, mid_cap: float) -> UrbanRuralClusterSimulator:
        sim = UrbanRuralClusterSimulator(name, seed=202)
        sim.add_node(ClusterNodeState("core", "核心城", "core", 80000, 0.36, 1200, 200, 0.92, 120.0, 0.08, 40, 0.90, 100))
        sim.add_node(ClusterNodeState("mid", "中间镇", "middle_town", 22000, 0.29, 300, 80, 0.72, 100.0, 0.12, 70, 0.75, 100))
        sim.add_node(ClusterNodeState("edge", "边缘县", "hinterland", 15000, 0.19, 80, 40, 0.45, 85.0, 0.25, 110, 0.55, 100))
        sim.valves = ValveRegulators(input_valve=1.0, price_valve=1.0, capacity_valve=mid_cap, rule_valve_perf_pay=True)
        sim.add_edge(ClusterEdgeFlow("E2_core_mid", "mid", "core", "E2", 30.0, 0.15, mid_t, mid_h))
        sim.add_edge(ClusterEdgeFlow("E2_mid_edge", "edge", "mid", "E2", 28.0, 0.18, mid_t, mid_h))
        sim.add_edge(ClusterEdgeFlow("E1_consume", "core", "edge", "E1", 38.0, 0.15, 6.0, 48.0))
        return sim

    sim_cont = make_t2("T2_梯度连续(中间镇稳)", mid_t=6.0, mid_h=60.0, mid_cap=1.25)
    sim_break = make_t2("T2_梯度断裂(中间镇散伙)", mid_t=36.0, mid_h=12.0, mid_cap=0.55)

    def shock_mid(s: UrbanRuralClusterSimulator, m: int) -> None:
        if m == 15:
            # 模拟第15月外部冲击/换届，切断核心-中间通勤或服务
            for e in s.edges:
                if e.edge_id == "E2_mid_edge":
                    e.is_broken = True

    return sim_cont.run(48, shock_mid), sim_break.run(48, shock_mid)


def run_experiment_t1_watershed() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """实验3：T1/T7 流域生态补偿体 H<T 陷阱 vs 延H法定化修复"""
    def make_t1(name: str, t_rec: float, h_life: float, leak: float) -> UrbanRuralClusterSimulator:
        sim = UrbanRuralClusterSimulator(name, seed=303)
        sim.add_node(ClusterNodeState("down", "下游受益城市", "core", 60000, 0.34, 900, 150, 0.90, 110, 0.10, 50, 0.85, 100))
        sim.add_node(ClusterNodeState("up", "上游水源保护区", "upstream", 14000, 0.21, 60, 30, 0.50, 88, 0.20, 130, 0.60, 100))
        sim.valves.rule_valve_perf_pay = True
        sim.add_edge(ClusterEdgeFlow("E5_comp", "down", "up", "E5", capacity_c=50.0, cost_r=0.20, recovery_t=t_rec, half_life_h=h_life, reflow_capture_leak=leak))
        sim.add_edge(ClusterEdgeFlow("E1_water", "up", "down", "E1", capacity_c=32.0, cost_r=0.10, recovery_t=6.0, half_life_h=60.0))
        return sim

    # 陷阱：H=12月 < T=36月(跨届重谈)，且有25%核算截留
    df_trap = make_t1("T1_H<T陷阱(象征性拨款)", t_rec=36.0, h_life=12.0, leak=0.25).run(60)
    # 修复：延H(写入法定规划H=120月) + 缩T(自动核算公式T=6月) + 零截留
    df_fix = make_t1("T1_延H缩T法定修复", t_rec=6.0, h_life=120.0, leak=0.0).run(60)
    return df_trap, df_fix


def run_experiment_star_vs_grid() -> Dict[str, object]:
    """实验4：同子不同形(星形 vs 格形) + 气账五同测试 + 七条恶手 + 三遍压力测试"""
    def build_ledger(is_star: bool) -> QiLedger:
        ledger = QiLedger("近郊产业组团_" + ("星形" if is_star else "格形"))
        if is_star:
            # 星形：所有渠道与资金挂在同一平台，五同测试合并后其实只有1口真气！
            ledger.add_row(QiLedgerRow("R1", "E1", "外地渠道甲", 80, 0.25, 12, 24,
                                       FiveSamenessProfile("专债A", "平台P", "主干道1", "平台流量", "2026批"), is_baseline_func=False))
            ledger.add_row(QiLedgerRow("R2", "E1", "外地渠道乙", 70, 0.30, 12, 24,
                                       FiveSamenessProfile("专债A", "平台P", "主干道2", "平台流量", "2026批"), is_baseline_func=False))
            ledger.add_row(QiLedgerRow("R3", "E6", "单一受托运营平台", 60, 0.20, 24, 36,
                                       FiveSamenessProfile("专债A", "平台P", "主干道1", "管委会", "2026批"), is_baseline_func=True))
        else:
            # 格形：拆分为互不同源的三套通道 + 异源第二受托方
            ledger.add_row(QiLedgerRow("R1", "E1", "直供商超渠道", 65, 0.20, 6, 48,
                                       FiveSamenessProfile("市场回款A", "合作社链", "高速通道1", "商超B2B", "季度批")))
            ledger.add_row(QiLedgerRow("R2", "E1", "冷链出口渠道", 55, 0.22, 9, 60,
                                       FiveSamenessProfile("外贸信用证B", "海关认证链", "铁路冷链2", "海外买方", "年度批")))
            ledger.add_row(QiLedgerRow("R3", "E6", "双受托运营方(含备份)", 60, 0.18, 6, 72,
                                       FiveSamenessProfile("经常性运营费", "人大授权链", "独立政务网", "园区企业", "五年期"), is_baseline_func=True))
        return ledger

    star_ledger = build_ledger(True)
    grid_ledger = build_ledger(False)

    star_block = BoardBlock(
        block_id="BLK_STAR", name="甲_星形单中心", shape=TopologyShape.STAR,
        m_units=["M6", "M2", "M9", "M13", "M3"], e_units=["E1", "E3", "E6"],
        qi_ledger=star_ledger,
        internal_loops=[{"name": "中心平台闭环", "funding_or_authority_root": "平台P", "survives_single_node_removal": False, "has_local_reflow": True}],
        yin_zheng_zi=[{"name": "单一平台流量引征子", "has_alternative": False}],
        ko_chips={"必争": ["招商税源接口"]},
        move_1_buqi_done=True, move_2_zuoyan_done=False, move_3_jiekou_done=True, move_4_jiecai_done=False, move_5_dingxing_done=True,
    )
    grid_block = BoardBlock(
        block_id="BLK_GRID", name="乙_格形多路冗余", shape=TopologyShape.GRID,
        m_units=["M6", "M2", "M9", "M13", "M3"], e_units=["E1", "E3", "E6"],
        qi_ledger=grid_ledger,
        internal_loops=[
            {"name": "本地消费回流眼", "funding_or_authority_root": "本地商超", "survives_single_node_removal": True, "has_local_reflow": True},
            {"name": "片区基金滚存眼", "funding_or_authority_root": "独立托管基金", "survives_single_node_removal": True, "has_local_reflow": True},
        ],
        yin_zheng_zi=[{"name": "外地冷链渠道", "has_alternative": True}],
        ko_chips={"必争": ["基础税源边界"], "可让": ["非核心配套用地"], "可共": ["职教培训接口"]},
        move_1_buqi_done=True, move_2_zuoyan_done=True, move_3_jiekou_done=True, move_4_jiecai_done=True, move_5_dingxing_done=True,
    )

    budget_star = HandBudget(annual_disposable_capital=3000, avg_project_annual_cost=800, org_bandwidth=4, approval_bandwidth=3, active_projects_count=5)
    budget_grid = HandBudget(annual_disposable_capital=3000, avg_project_annual_cost=800, org_bandwidth=4, approval_bandwidth=3, active_projects_count=3)

    return {
        "star": {
            "qi_merge": star_ledger.run_five_sameness_merge(),
            "bottlenecks": star_ledger.diagnose_bottlenecks(),
            "eyes": star_block.check_true_eyes(),
            "sequence": star_block.check_five_move_sequence(MovePhase.LAYOUT),
            "bad_moves": detect_seven_bad_moves(star_block, budget_star, {"premature_land_or_tax_monetization": True}),
            "stress_tests": run_three_stress_tests(star_block),
        },
        "grid": {
            "qi_merge": grid_ledger.run_five_sameness_merge(),
            "bottlenecks": grid_ledger.diagnose_bottlenecks(),
            "eyes": grid_block.check_true_eyes(),
            "sequence": grid_block.check_five_move_sequence(MovePhase.MIDGAME),
            "bad_moves": detect_seven_bad_moves(grid_block, budget_grid),
            "stress_tests": run_three_stress_tests(grid_block),
        },
    }


def run_catalog_audit_and_diagnostics() -> Dict[str, object]:
    """实验5：全部34个二级模型结构审计 + 全部12个三级模型校验 + 4类典型城市群本地诊断"""
    l2_audits = {code: model.audit_structure() for code, model in LEVEL2_MODELS.items()}
    l2_valid_count = sum(1 for a in l2_audits.values() if a["valid_model"])

    l3_summary = {
        code: {
            "name": sys.name,
            "lineage": sys.lineage.value,
            "loop_closure": sys.loop_closure,
            "components": sys.components,
            "extra_institutional_part": sys.extra_institutional_part,
        }
        for code, sys in LEVEL3_SYSTEMS.items()
    }

    sample_diagnostics = [
        run_local_diagnostic(LocalDiagnosticInput("示例A_人口外流弱财政县", 1.2, 1.5, 2.8, 3.0, 2.5, 2.0, True)),
        run_local_diagnostic(LocalDiagnosticInput("示例B_近郊都市圈协同区", 3.8, 3.5, 3.6, 3.8, 4.2, 4.5, True)),
        run_local_diagnostic(LocalDiagnosticInput("示例C_上游水源生态保护区", 2.4, 2.2, 3.2, 3.5, 3.0, 2.5, True, upstream_watershed=True)),
        run_local_diagnostic(LocalDiagnosticInput("示例D_基础极弱无产权区", 1.0, 1.0, 1.2, 1.0, 1.5, 1.5, False)),
    ]

    return {
        "level2_total": len(LEVEL2_MODELS),
        "level2_valid_after_MEM_reconstruction": l2_valid_count,
        "level2_audits": l2_audits,
        "level3_total": len(LEVEL3_SYSTEMS),
        "level3_summary": l3_summary,
        "sample_diagnostics": sample_diagnostics,
    }
