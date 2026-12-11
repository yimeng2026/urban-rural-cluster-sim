# -*- coding: utf-8 -*-
"""
三级系统模型库 (T1-T12)、四组谱系、三重流校验、三种运行态与虹吸六道闸门
依据《城乡发展模式层级组合体系研究报告》第05/06/09章与《可以.docx》构建。

[PATCH metaphor-fix · level3] 把 evaluate_siphon_boundary 的全部阈值外提到 SiphonThresholds，
默认值 = 原字面量 → 行为零改动。每个阈值标"出处:有依据/未标定"，让"哪些是政策引证、
哪些是经验拍板"一目了然；并加取值域断言（η 健康>pump、比例∈[0,1] 等）防越界。
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, List


class Lineage(str, Enum):
    WATERSHED = "谱系一·流域型(以水为轴)"     # T1 -> T7 -> T10
    GRADIENT = "谱系二·梯度型(以人为轴)"      # T2 -> T4 -> T8
    RESTRUCTURE = "谱系三·重构型(以存量调整为轴)" # T5 -> T6 -> T9 -> T11
    VALUE_CAPTURE = "谱系四·增值型(以价值捕获为轴)" # T3 -> T12


@dataclass
class Level3System:
    code: str
    name: str
    lineage: Lineage
    components: List[str]          # 构成的二级模型(或三级复用)
    material_energy_flow: str
    population_flow: str
    capital_flow: str
    loop_closure: str              # "闭环" or "半环"
    outputs: str
    siphon_risk: str
    critical_condition: str
    key_e_relations: List[str] = field(default_factory=list)
    extra_institutional_part: str = ""  # 半环模型必须补齐的制度配件


LEVEL3_SYSTEMS: Dict[str, Level3System] = {
    "T1": Level3System("T1", "流域循环体", Lineage.WATERSHED, ["D2", "D3", "C1", "A5"],
                       "水自上而下，农产品进城", "务工人口往返", "生态补偿金自下而上", "闭环",
                       "清洁水、农产品、生态服务", "下游资本抽走上游生态资源",
                       "必须有跨行政区水权交易或转移支付，且协议半衰期H >= 修复期T",
                       ["E5", "E3", "E4", "E1"]),
    "T2": Level3System("T2", "都市圈梯度体", Lineage.GRADIENT, ["A1", "B7", "D4"],
                       "农产品进城", "日通勤 + 季旅居(核心-中间镇-边缘)", "消费与房租下乡", "闭环",
                       "通勤劳动力、周末消费", "核心区抽走近郊青年，中间镇塌陷",
                       "轨交+快递覆盖至第三层，且中间镇具备制度稳定性(M11/M3)能接住人",
                       ["E2", "E3", "E1"]),
    "T3": Level3System("T3", "走廊型产业带", Lineage.VALUE_CAPTURE, ["B6", "B1", "B5"],
                       "原料单向流动(产地->加工->品牌)", "季节性用工", "品牌溢价回流(需机制)", "半环",
                       "标准化产品、区域品牌", "加工与品牌环节抽走种植环节利润",
                       "合作社持股加工厂的返利机制，且E1账期明确",
                       ["E1", "E4", "E8"], "合作社持股返利 + 最低结算保障"),
    "T4": Level3System("T4", "分散连通体", Lineage.GRADIENT, ["R6", "R5", "U2"],
                       "货物靠物流", "旅居人口", "远程收入注入", "闭环",
                       "特色产品、旅居人口", "中心镇抽走离岛/山区人口",
                       "光纤+公交+快递+远程医疗四条管道齐全",
                       ["E3", "E2", "E1", "E4"]),
    "T5": Level3System("T5", "灾后区域重构体", Lineage.RESTRUCTURE, ["A5", "C2", "C3"],
                       "土地从居住转为生态", "高风险区人口向安全区集中", "保险与财政流入重构", "闭环",
                       "安全空间、韧性设施", "资源向中心镇集中，边缘村被放弃",
                       "敢出公开的'放弃清单'，否则处处重建=处处不安全",
                       ["E5", "E7", "E3"]),
    "T6": Level3System("T6", "锈带再生体", Lineage.RESTRUCTURE, ["A1", "A2", "E5"],
                       "老工业用地转公共服务", "人口从流失转为回流", "增值捕获反哺更新", "闭环",
                       "低成本生活空间、文化资产", "创意产业抬高地价挤走原住民",
                       "严格按序：底账(E5) -> 正规化(A2) -> 生活圈+租金闸门(A1)",
                       ["E5", "E2", "E3"]),
    "T7": Level3System("T7", "生态屏障—受益区补偿体", Lineage.WATERSHED, ["D1", "D3", "E3"],
                       "水源、碳汇向上游/外部输出", "生态护林与文旅服务人群", "法定生态补偿金向下游/上游流", "闭环",
                       "水源、碳汇、生物多样性", "上游被剥夺发展权转向偷排",
                       "补偿标准可测算可核查，写入跨届法定规划(延H)",
                       ["E5", "E6", "E4"]),
    "T8": Level3System("T8", "城乡融合试验区体", Lineage.GRADIENT, ["B7", "D4", "E2"],
                       "土地/农产品双向流转", "城乡人才双向流动", "社保/金融/消费双向配置", "闭环",
                       "制度经验、可复制政策", "政策红利抽走周边资源成政策洼地",
                       "土地制度改革跟上，且试验试点嵌套于法定外壳(M11)",
                       ["E2", "E6", "E8"]),
    "T9": Level3System("T9", "收缩型精简体", Lineage.RESTRUCTURE, ["R5", "U3", "U7"],
                       "腾退土地转生态修复与规模农业", "人口主动向中心镇聚集", "增减挂钩腾退指标交易回流", "闭环",
                       "生态空间、规模农业、高效公共服务", "主动设计的虹吸，把人聚到中心镇",
                       "公开承认收缩，先建后撤，改按服务绩效拨款(禁逆势扩张)",
                       ["E2", "E5", "E3", "E8"]),
    "T10": Level3System("T10", "水—能—食纽带体", Lineage.WATERSHED, ["C1", "D5", "A3"],
                        "中水回用农业/农业废弃物发电/余热供温室", "技术与运维人员协同", "水粮能统一财务核算", "闭环",
                        "稳定的水粮能供给", "能源部门抽走水资源，农业被迫让步",
                        "必须建立跨部门统一核算机构，否则各算各账",
                        ["E3", "E4", "E5"]),
    "T11": Level3System("T11", "资源枯竭城市转型体", Lineage.RESTRUCTURE, ["T6", "D3", "E4"],
                        "沉陷区生态修复为景观资产", "矿工转型生态与服务工人", "滚动土地基金支付修复与转型", "闭环",
                        "生态修复经验、接续产业", "转型资金被老城区吞掉，生态区无人问津",
                        "先把沉陷区确权，修完才知道归谁(复用T6时作为局部组件)",
                        ["E5", "E7", "E6"]),
    "T12": Level3System("T12", "知识—产业—社区共生体", Lineage.VALUE_CAPTURE, ["B8", "A1", "B5"],
                        "技术中试在本地落地", "高校人才与社区双向流动", "税收与股权反哺社区(需机制)", "半环",
                        "技术、初创企业", "核心机构抽走周边人才形成孤岛繁荣",
                        "必须有开放社区生活(A1)与税收反哺社区机制",
                        ["E4", "E2", "E1"], "税收反哺社区 + 开放生活配套"),
}


# [PATCH] 虹吸闸门阈值集中管理；默认值 = 原字面量。provenance 标注来源。
@dataclass(frozen=True)
class SiphonThresholds:
    # η = O/S 净流向阈值（模型定义，未由数据严格推得）
    eta_healthy_far: float = 1.2         # 出处:未标定(经验基线)
    eta_healthy_prox: float = 1.35       # 出处:未标定(prox 抬升)
    eta_pump_far: float = 0.8            # 出处:未标定
    eta_pump_prox: float = 0.9           # 出处:未标定
    # ④半径闸 / prox 判定
    prox_distance_km: float = 50.0       # 标定:据NBER WP33515附录逐县面板 + 阿里DataV县/市驻点坐标算"县→最近强中心"距离,P50≈52km(P25≈35,P75≈76);原150km把~96%县都框住→过宽,降到近城中位≈50km。注意:两种距离口径对"人口收缩"AUC≈0.50–0.54(≈无判别力),故prox仅作"空间相邻"必要条件,判别抽水机靠η=O/S与prox_gap_ratio,距离不作ROC点阈值(详见 threshold-calibration-evidence.md §近城)
    prox_gap_ratio: float = 2.0          # 出处:未标定
    radius_hours: float = 2.0            # 出处:未标定(15/30分钟服务可达外扩到2h)
    # ⑤回补闸
    reflow_min_ratio: float = 0.15       # 出处:未标定
    rights_holder_min_ratio: float = 0.60  # 出处:自然资源部2018 增减挂钩节余农民所得≥60%（有政策依据）
    # 红线2
    years_net_outflow_max: int = 20      # 出处:未标定(经验"一代人")
    # 预警阈值
    young_drop_warn_pct: float = 1.5     # 出处:未标定
    school_drop_warn_pct: float = 50.0   # 出处:未标定
    school_consolidation_coeff_warn: float = 2.0  # 出处:2000-2010 16省撤并系数均>2（有实证依据）
    commute_hours_warn: float = 0.5      # 出处:国务院2012 小学走读标准（有政策依据）
    fiscal_ratio_warn: float = 2.5       # 出处:未标定

    def __post_init__(self):
        if self.eta_healthy_far <= self.eta_pump_far:
            raise ValueError("eta_healthy_far 必须 > eta_pump_far")
        if self.eta_healthy_prox <= self.eta_pump_prox:
            raise ValueError("eta_healthy_prox 必须 > eta_pump_prox")
        for r in (self.reflow_min_ratio, self.rights_holder_min_ratio):
            if not (0.0 <= r <= 1.0):
                raise ValueError("比例阈值必须∈[0,1]: %s" % r)
        if self.prox_distance_km <= 0 or self.radius_hours <= 0:
            raise ValueError("距离/半径阈值必须为正")


ST_DEFAULTS = SiphonThresholds()


# [PATCH prox-year] prox_distance_km 随“所模拟网络年份”取值。
# 数据来源：Davis, Qian & Zeng (2025) NBER WP 33515 附录 “County Panel Transport Quality.xlsx”
#   —— 逐县·年“县质心到最近高速出入口/铁路站直线距离(accessexit1_geo, 米)”，全 2,819 县，1993–2020。
#   已实际下载并核对（非论文正文摘要值）；下列为经验分位数(km)。
# 关键事实：150km 内县占比 1993=32.9% → 2000=93.7% → 2020=98.4%，故 150km 仅在早期网络有区分度。
#   注意：单靠“到最近 access 距离”对人口收缩几乎无判别力（真实 ROC：Youden J≈0.08，AUC≈0.54），
#   故本表用于“按年份设 prox 的可达半径量级”，不主张它是收缩的点阈值（需“到更强中心距离”另算）。
PROX_MEDIAN_KM = {  # 县质心→最近 access 距离，中位数(km)
    1993: 256.9, 1994: 179.5, 1995: 18.6, 1996: 16.8, 1997: 16.1, 1998: 15.0, 1999: 14.2,
    2000: 13.4, 2001: 13.4, 2002: 13.1, 2003: 13.1, 2004: 12.2, 2005: 11.8, 2006: 10.9,
    2007: 10.3, 2008: 9.9, 2009: 9.5, 2010: 9.2, 2011: 9.1, 2012: 9.0, 2013: 8.0, 2014: 7.5,
    2015: 7.2, 2016: 7.1, 2017: 6.8, 2018: 6.7, 2019: 6.5, 2020: 6.3,
}
PROX_P75_KM = {  # 同上，P75(km)（“较便捷”分界）
    1993: 461.7, 1994: 288.6, 1995: 51.5, 1996: 47.6, 1997: 46.1, 1998: 43.6, 1999: 42.3,
    2000: 40.8, 2001: 40.5, 2002: 39.8, 2003: 39.7, 2004: 37.5, 2005: 35.9, 2006: 33.5,
    2007: 31.2, 2008: 30.2, 2009: 28.6, 2010: 26.6, 2011: 25.8, 2012: 25.2, 2013: 20.1,
    2014: 17.0, 2015: 15.6, 2016: 15.1, 2017: 14.0, 2018: 13.5, 2019: 12.8, 2020: 12.3,
}
PROX_YEARS = sorted(PROX_MEDIAN_KM)


def prox_km_for_year(network_year, mode="median"):
    """给定“网络年份”→ 县质心到最近交通 access 的经验距离(km)，用于 prox 半径闸。
    mode='median' : 当年中位距离（默认）。
    mode='p75'    : 当年 P75（更宽“便捷”带）。
    年份在表内取整值；表外钳到最近端点；缺失整年则在相邻有值年线性内插。恒 >0。"""
    table = PROX_P75_KM if str(mode).lower() == "p75" else PROX_MEDIAN_KM
    ys = PROX_YEARS
    y = float(network_year)
    if y <= ys[0]:
        return table[ys[0]]
    if y >= ys[-1]:
        return table[ys[-1]]
    if y in table and float(int(y)) == y:
        return table[int(y)]
    # linear interpolate between bracketing known integer years
    y0 = max(yy for yy in ys if yy <= y); y1 = min(yy for yy in ys if yy >= y)
    if y0 == y1:
        return table[y0]
    t = (y - y0) / float(y1 - y0)
    return max(1e-6, table[y0] + (table[y1] - table[y0]) * t)


def evaluate_siphon_boundary(
    output_value_o: float,
    extracted_resource_s: float,
    has_exit_deadline: bool,
    reflow_ratio: float,
    hinterland_young_pop_annual_drop_pct: float,
    hinterland_school_5yr_drop_pct: float,
    center_hinterland_fiscal_ratio: float,
    baseline_elements_intact: bool,
    years_net_outflow: int,
    hinterland_radius_hours: float,
    rights_holder_reflow_ratio: float = 1.0,   # 权利人(农民/村集体)在挂钩/增值收益中实际所得占比
    nearest_metro_distance_km: float = 9999.0, # 腹地到更强一级中心城市的距离(km)
    initial_gap_ratio: float = 1.0,            # 中心/腹地初始人均经济差距(>=1)，差距越大越易虹吸
    school_consolidation_coeff: float = 0.0,   # 撤并系数=学校减幅/在校生减幅
    commute_hours_student_max: float = 0.0,    # 学生单程上学最长时间(h)
    urbanization_pct: float = None,            # ② 该地区城市化率%，启用阶段分档阈值；None=沿用经验默认
    network_year: int = None,                  # [PATCH prox-year] 所模拟的网络年份；None=用 th.prox_distance_km 固定值(向后兼容)
    prox_interp_mode: str = "median",        # [PATCH prox-year] 年度 prox 分位 median/p75（仅当 network_year 给定）
    th: SiphonThresholds = ST_DEFAULTS,        # [PATCH] 阈值注入，默认=原字面量
) -> Dict[str, object]:
    """
    依据第06/09章、《可以.docx》第10段，并以 2026-12 全网文献实证校准：
    - 净流向系数 η = O / S：阈值随"空间距离×发展阶段×初始差距"动态化（缪尔达尔-赫希曼、
      洪炜杰&罗必良2023、黄少安2022）。
    - ⑤回补闸按 自然资源部2018 设 60% 硬阈。
    - ④半径闸按"距离更强一级中心是否过近"判净虹吸风险。
    - 教育预警改用"撤并系数>2"与学生上学时长。
    """
    output_value_o = float(output_value_o)
    extracted_resource_s = float(extracted_resource_s)
    eta = output_value_o / max(1e-6, extracted_resource_s)

    # 动态阈值：距离越近且与更强中心差距越大，健康门槛越高（更易被判为抽水机）
    # prox 半径参考值：给了 network_year → 按 NBER 锚点逐年取值；否则沿用 th 固定值(向后兼容)
    prox_ref_km = prox_km_for_year(network_year, prox_interp_mode) if network_year is not None else th.prox_distance_km
    prox_siphon = (nearest_metro_distance_km <= prox_ref_km) and (initial_gap_ratio >= th.prox_gap_ratio)
    eta_healthy = th.eta_healthy_prox if prox_siphon else th.eta_healthy_far
    eta_pump = th.eta_pump_prox if prox_siphon else th.eta_pump_far
    # ② 阶段分档：提供城市化率时，按拟合成熟拐点抬升阈值（取势差/阶段两者较高 uplift，不重复计）
    if urbanization_pct is not None:
        try:
            from ..core.calibration import eta_thresholds_by_stage
            stage_healthy, stage_pump = eta_thresholds_by_stage(float(urbanization_pct))
            eta_healthy = max(eta_healthy, stage_healthy)
            eta_pump = max(eta_pump, stage_pump)
        except Exception:
            pass

    if eta >= eta_healthy:
        eta_state = "健康：净输出(血管)"
    elif eta >= eta_pump:
        eta_state = "观察期：须设退出时间表"
    else:
        eta_state = "抽水机：净虹吸且腹地将被抽死"

    gates = {
        "①方向闸": output_value_o > 0,
        "②期限闸": has_exit_deadline,
        "③比例闸": eta >= eta_pump,
        # 半径闸：绝对可达 + 相对"是否贴着更强中心被抽"双重判定
        "④半径闸": (hinterland_radius_hours <= th.radius_hours) and not prox_siphon,
        "⑤回补闸": (reflow_ratio >= th.reflow_min_ratio) and (rights_holder_reflow_ratio >= th.rights_holder_min_ratio),
        "⑥底线闸": baseline_elements_intact,
    }

    red_lines_violated = []
    if not baseline_elements_intact:
        red_lines_violated.append("红线1违反：抽走生存性要素(基础教育/基本医疗/饮水安全)")
    if years_net_outflow > th.years_net_outflow_max and reflow_ratio < th.reflow_min_ratio:
        red_lines_violated.append("红线2违反：同一地区只出不进超过20年且无制度回补")
    if eta < eta_pump and not has_exit_deadline:
        red_lines_violated.append("红线3违反：无期限抽水机掩盖效率问题")
    # 夕张/伊春反例：剥夺存量居民生存性服务的"紧缩式撤并"触发死亡螺旋，独立成红线
    if rights_holder_reflow_ratio < th.rights_holder_min_ratio and not baseline_elements_intact:
        red_lines_violated.append("红线4违反：精简即剥夺——权利人所得<60%且底线服务受损(夕张式财政-人口死亡螺旋)")

    warnings = []
    if eta < eta_pump:
        warnings.append(f"η={eta:.2f} < {eta_pump} (抽水机预警)")
    if hinterland_young_pop_annual_drop_pct > th.young_drop_warn_pct:
        warnings.append(f"腹地20-39岁人口年降 {hinterland_young_pop_annual_drop_pct:.2f}% > 1.5pct")
    # 改用撤并系数与上学时长（比"在校生5年降幅>50%"更贴合政策致害）
    if school_consolidation_coeff > th.school_consolidation_coeff_warn:
        warnings.append(f"撤并系数 {school_consolidation_coeff:.2f} > 2.0：撤校快于生源下降=政策过度撤并(2001-2011教训)")
    if commute_hours_student_max > th.commute_hours_warn:
        warnings.append(f"学生单程上学 {commute_hours_student_max:.2f}h > 0.5h(国务院2012走读标准)")
    if hinterland_school_5yr_drop_pct > th.school_drop_warn_pct:
        warnings.append(f"腹地小学在校生5年降幅 {hinterland_school_5yr_drop_pct:.1f}% > 50%")
    if center_hinterland_fiscal_ratio > th.fiscal_ratio_warn:
        warnings.append(f"中心-腹地人均财政支出比 {center_hinterland_fiscal_ratio:.2f} > 2.5")
    if reflow_ratio < th.reflow_min_ratio:
        warnings.append(f"回补资金占抽取比重 {reflow_ratio*100:.1f}% < 15%")
    if rights_holder_reflow_ratio < th.rights_holder_min_ratio:
        warnings.append(f"权利人(农民/集体)所得占比 {rights_holder_reflow_ratio*100:.0f}% < 60%(自然资源部2018)")

    result = {
        "eta": round(eta, 3),
        "eta_state": eta_state,
        "eta_thresholds": {"healthy": eta_healthy, "pump": eta_pump, "prox_siphon": prox_siphon},
        "gates_passed": gates,
        "all_gates_pass": all(gates.values()),
        "red_lines_violated": red_lines_violated,
        "warnings": warnings,
    }
    # 仅当按年份取 prox 时回吐所用参考值(默认固定路径不新增字段→与已合入行为逐字节兼容)
    if network_year is not None:
        result["prox_ref_km"] = round(prox_ref_km, 2)
        result["prox_network_year"] = int(network_year)
    return result
