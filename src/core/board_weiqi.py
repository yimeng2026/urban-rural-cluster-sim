# -*- coding: utf-8 -*-
"""
以棋铸结构模块 (Board, Hand Budget, True/False Eye, 5-Move Sequence, 7 Bad Moves, 3 Stress Tests)
依据《可以.docx》第8段、第9段实现。

[PATCH metaphor-fix · board] 形式化"真眼"：原 check_true_eyes 只信抽样布尔 survives_single_node_removal；
新增——当提供 support_graph(邻接表)时，用 Tarjan 割点判定回路支撑子图是否 2-顶点连通(无割点)，
即"去掉任意一个节点后仍连通"，这才是"去根不死"的严格对应。无图时回退旧布尔(向后兼容)。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

from .qi_ledger import QiLedger


# [PATCH] 图论：割点 + 2-顶点连通(纯 Python，无第三方依赖)
def _articulation_points(adj: Dict[str, List[str]]) -> set:
    """Tarjan 求无向图割点。"""
    disc: Dict[str, int] = {}
    low: Dict[str, int] = {}
    parent: Dict[str, Optional[str]] = {}
    ap: set = set()
    timer = [0]

    def dfs(u: str):
        children = 0
        disc[u] = low[u] = timer[0]
        timer[0] += 1
        for v in adj.get(u, []):
            if v not in disc:
                parent[v] = u
                children += 1
                dfs(v)
                low[u] = min(low[u], low[v])
                if parent.get(u) is None and children > 1:
                    ap.add(u)
                if parent.get(u) is not None and low[v] >= disc[u]:
                    ap.add(u)
            elif v != parent.get(u):
                low[u] = min(low[u], disc[v])

    for node in adj:
        if node not in disc:
            parent[node] = None
            dfs(node)
    return ap


def is_biconnected(adj: Dict[str, List[str]], nodes: Optional[List[str]] = None) -> bool:
    """子图(限定 nodes 导出)是否 2-顶点连通：连通 且 无割点 且 节点数>=3(能成环)。
    等价于'删除任意单个节点后仍连通'——即'去根即活'的严格形式化。"""
    nodeset = set(nodes) if nodes is not None else set(adj)
    if len(nodeset) < 3:
        return False
    sub = {u: [v for v in adj.get(u, []) if v in nodeset] for u in nodeset}
    # 连通性
    start = next(iter(nodeset))
    seen: set = set()
    stack = [start]
    while stack:
        x = stack.pop()
        if x in seen:
            continue
        seen.add(x)
        for y in sub.get(x, []):
            if y not in seen:
                stack.append(y)
    if len(seen) != len(nodeset):
        return False
    return len(_articulation_points(sub)) == 0


class TopologyShape(str, Enum):
    PARALLEL = "并"     # 各自独立：高抗协同失效，效率低，最怕协调成本低效
    RING = "环"         # 首尾闭合：单断不死，双断才死，最怕单点断
    GRID = "格"         # 多路冗余：断两三条仍活，协调成本高，最怕单点断
    CHAIN = "链"        # 串联：省气效率高，单点断即断尾，最怕协调崩/单点断
    STAR = "星"         # 轮辐：有强中心，效率最高，枢纽即单点
    NESTED = "嵌套"     # 制度包内含试点：外层必须先活，最怕外部规则否决
    GRAFT = "嫁接"      # 产生新物种：必须新增眼或气，最怕退潮


class MovePhase(str, Enum):
    LAYOUT = "布局期"     # 结构可改：只做前四手，不做第五手
    MIDGAME = "中盘期"    # 结构改动付代价：补气、弃子、转换
    ENDGAME = "官子期"    # 几乎不可逆：只调边际(班次、价格、准入)


@dataclass
class HandBudget:
    """手数预算 N = min(年度可支配建设资金/单项目年均资金需求, 组织带宽, 审批带宽)"""
    annual_disposable_capital: float   # 万元
    avg_project_annual_cost: float     # 万元
    org_bandwidth: int                 # 管委会能同时盯住的项目数
    approval_bandwidth: int            # 一年能走完供地/环评/施工许可的批次
    active_projects_count: int = 0

    @property
    def max_hands(self) -> int:
        cap_hands = int(self.annual_disposable_capital // max(1.0, self.avg_project_annual_cost))
        return max(0, min(cap_hands, self.org_bandwidth, self.approval_bandwidth))

    @property
    def is_overcommitted(self) -> bool:
        return self.active_projects_count > self.max_hands

    @property
    def excess_hands(self) -> int:
        return max(0, self.active_projects_count - self.max_hands)


@dataclass
class BoardBlock:
    """棋盘上的棋块（对应一组 M+E 构成的局部形态）"""
    block_id: str
    name: str
    shape: TopologyShape
    m_units: List[str]
    e_units: List[str]
    qi_ledger: QiLedger
    internal_loops: List[Dict[str, object]] = field(default_factory=list)
    yin_zheng_zi: List[Dict[str, str]] = field(default_factory=list)   # 远程引征子(品牌/渠道/政策试点/专家)
    ko_chips: Dict[str, List[str]] = field(default_factory=dict)       # 劫材分类: 必争/可让/可共
    discard_list: List[str] = field(default_factory=list)              # 弃子清单(可弃单元与退出成本)
    support_graph: Dict[str, List[str]] = field(default_factory=dict)  # [PATCH] 邻接表，供真眼2-连通判定

    # 五手定式执行状态 (必须按序)
    move_1_buqi_done: bool = False       # 第一手：补气手
    move_2_zuoyan_done: bool = False     # 第二手：做眼手
    move_3_jiekou_done: bool = False     # 第三手：定接口手
    move_4_jiecai_done: bool = False     # 第四手：补劫材手
    move_5_dingxing_done: bool = False   # 第五手：定形手（硬件/道路/楼宇/园区）

    def check_true_eyes(self) -> Dict[str, object]:
        """
        真眼与假眼：去根测试。
        移除任一共享节点/资金/指令链，内部闭环是否依然闭合；两眼同根计一眼。
        [PATCH] 若提供 support_graph 且 loop 含 nodes，则用 2-顶点连通(无割点)严格判定“去根存活”，
        否则回退原布尔字段 survives_single_node_removal（向后兼容）。
        """
        true_eyes = 0
        false_eyes = 0
        seen_roots = set()
        details = []
        for loop in self.internal_loops:
            root = loop.get("funding_or_authority_root", "unknown")
            if self.support_graph and loop.get("nodes"):
                survives_removal = is_biconnected(self.support_graph, loop["nodes"])
            else:
                survives_removal = bool(loop.get("survives_single_node_removal", False))
            has_local_reflow = bool(loop.get("has_local_reflow", False))
            if survives_removal and has_local_reflow:
                if root in seen_roots:
                    false_eyes += 1
                    details.append(f"{loop.get('name')}: 假眼(与已有眼同根: {root})")
                else:
                    seen_roots.add(root)
                    true_eyes += 1
                    details.append(f"{loop.get('name')}: 真眼(去根测试通过, 独立根={root})")
            else:
                false_eyes += 1
                details.append(f"{loop.get('name')}: 假眼(去根即死或无本地回流)")

        return {
            "true_eyes": true_eyes,
            "false_eyes": false_eyes,
            "details": details,
        }

    def check_five_move_sequence(self, current_phase: MovePhase) -> Dict[str, object]:
        """校验五手定式与三段时序是否颠倒"""
        violations = []
        if self.move_5_dingxing_done and not (
            self.move_1_buqi_done and self.move_2_zuoyan_done and self.move_3_jiekou_done and self.move_4_jiecai_done
        ):
            violations.append("时序颠倒致命错：在补气/做眼/定接口/补劫材之前先落了第五手(定形手/硬件工程)")
        if current_phase == MovePhase.LAYOUT and self.move_5_dingxing_done:
            violations.append("布局期禁忌：在布局期做了官子的事（过早定形）")
        return {
            "sequence_valid": len(violations) == 0,
            "violations": violations,
            "completed_moves": [
                self.move_1_buqi_done,
                self.move_2_zuoyan_done,
                self.move_3_jiekou_done,
                self.move_4_jiecai_done,
                self.move_5_dingxing_done,
            ],
        }


def detect_seven_bad_moves(
    block: BoardBlock,
    budget: HandBudget,
    context_flags: Optional[Dict[str, bool]] = None,
) -> List[Dict[str, str]]:
    """
    七条恶手自动检测（《可以.docx》第9段第八节）：
    1. 自填眼位  2. 空三角  3. 愚形重复  4. 送吃  5. 接不归  6. 落后手  7. 贪目失势
    """
    flags = context_flags or {}
    bad_moves: List[Dict[str, str]] = []

    qi_summary = block.qi_ledger.run_five_sameness_merge()
    eye_summary = block.check_true_eyes()

    # 1. 自填眼位
    if flags.get("used_last_backup_land_or_fund", False) or (
        eye_summary["true_eyes"] == 0 and qi_summary["independent_qi_count"] <= 1
    ):
        bad_moves.append({
            "bad_move": "自填眼位",
            "manifestation": "唯一备用点/备用气被占掉，真眼数为0且独立外气<=1",
            "consequence": "断气即死，失去缓冲余地",
        })

    # 2. 空三角
    if flags.get("unconnected_pilots_gt_2", False):
        bad_moves.append({
            "bad_move": "空三角",
            "manifestation": "三个以上互不衔接的试点，看似有势实则各自死",
            "consequence": "资源分散，无法形成闭环",
        })

    # 3. 愚形重复
    if len(qi_summary["merge_reasons"]) > 0:
        bad_moves.append({
            "bad_move": "愚形重复",
            "manifestation": f"存在同源重复配置: {qi_summary['merge_reasons'][0]}",
            "consequence": "两个名义平台/渠道争同一笔钱或同一流量，互相削弱",
        })

    # 4. 送吃
    must_ko = block.ko_chips.get("必争", [])
    if len(must_ko) > 0 and not block.move_4_jiecai_done:
        bad_moves.append({
            "bad_move": "送吃",
            "manifestation": "手无劫材却强争高争议接口",
            "consequence": "被迫不断加码，筹码耗尽",
        })

    # 5. 接不归
    if flags.get("over_subsidizing_failing_unit", False):
        bad_moves.append({
            "bad_move": "接不归",
            "manifestation": "持续加码救单个濒死项目导致其他项目烂尾",
            "consequence": "两头落空，整体失血",
        })

    # 6. 落后手
    if budget.is_overcommitted or flags.get("consecutive_reactive_spending", False):
        bad_moves.append({
            "bad_move": "落后手",
            "manifestation": f"手数超发(推进{budget.active_projects_count} > 预算{budget.max_hands})或连续被迫补救",
            "consequence": "到处半拉子，每步都在还上一手的债",
        })

    # 7. 贪目失势
    if flags.get("premature_land_or_tax_monetization", False) or not block.move_5_dingxing_done and flags.get("skip_infra_for_short_term_tax", False):
        bad_moves.append({
            "bad_move": "贪目失势",
            "manifestation": "过早变现土地、过早要税收，忽略通用设施与制度厚势",
            "consequence": "失去未来选择权，后续转型锁死",
        })

    return bad_moves


def run_three_stress_tests(block: BoardBlock) -> Dict[str, object]:
    """
    三遍压力测试（找死，不是找胜）：
    压力一：断一条主通道（划掉最粗外气）
    压力二：失一个引征子（品牌授权/渠道/试点/专家明天消失）
    压力三：对手打劫（竞争方在同一接口反复争夺）
    """
    qi_res = block.qi_ledger.run_five_sameness_merge()
    eye_res = block.check_true_eyes()
    indep_qi = qi_res["independent_qi_count"]
    true_eyes = eye_res["true_eyes"]

    # 压力一：断一条主通道
    if block.shape == TopologyShape.STAR:
        p1_status = "全盘崩溃(星形枢纽即单点)"
        p1_survives = False
        p1_action = "将星形拆分为格形(多路冗余)，或为枢纽节点增设异源备份"
    elif block.shape == TopologyShape.CHAIN and indep_qi <= 1:
        p1_status = "断尾失效(链形单点断即断尾)"
        p1_survives = False
        p1_action = "补一条不同源通道或设中间缓冲储备"
    elif indep_qi >= 2 or true_eyes >= 2:
        p1_status = "存活(剩余气或双真眼可维持底线运行)"
        p1_survives = True
        p1_action = "按切换预案维持运行，启动修复期T内恢复"
    else:
        p1_status = "死亡(单点依赖，无备用气也无双真眼)"
        p1_survives = False
        p1_action = "布局期必须补气或做真眼，严禁拖到中盘"

    # 压力二：失一个引征子
    unverified_yzz = [y for y in block.yin_zheng_zi if not y.get("has_alternative", False)]
    if len(block.yin_zheng_zi) == 0:
        p2_status = "无远程引征子依赖（本地闭环为主）"
        p2_survives = True
    elif len(unverified_yzz) > 0:
        p2_status = f"断裂高危：失去[{unverified_yzz[0].get('name')}]后无替代引征子"
        p2_survives = False
    else:
        p2_status = "抗失引征子(均有本地替代或第二渠道)"
        p2_survives = True

    # 压力三：对手打劫
    total_ko = sum(len(v) for v in block.ko_chips.values())
    if total_ko == 0:
        p3_status = "无劫材储备：不可争争议接口，否则被迫盲目加码耗尽筹码"
        p3_survives = False
    elif "必争" in block.ko_chips and "可让" in block.ko_chips:
        p3_status = f"可打劫(已分类劫材共{total_ko}枚，含可让筹码用于换势)"
        p3_survives = True
    else:
        p3_status = "劫材未分类(需区分必争/可让/可共，并设期限闸防无限打劫)"
        p3_survives = False

    return {
        "block_name": block.name,
        "shape": block.shape.value,
        "stress_1_cut_main_channel": {"survives": p1_survives, "status": p1_status, "action": p1_action},
        "stress_2_lose_yinzhengzi": {"survives": p2_survives, "status": p2_status},
        "stress_3_opponent_ko": {"survives": p3_survives, "status": p3_status},
        "overall_pass": p1_survives and p2_survives and p3_survives,
    }
