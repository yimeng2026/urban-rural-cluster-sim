"""
第08章 本地适配诊断工具：六维打分 -> 四条否决红线 -> 推荐映射表
"""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class LocalDiagnosticInput:
    region_name: str
    pop_trend_score: float         # 0-5: 近10年常住与户籍人口净变化 (<2分进重构型,禁梯度型)
    fiscal_score: float            # 0-5: 自有财力占比 (<2分只上低难度)
    org_score: float               # 0-5: 村集体经营性收入与合作社活跃度 (<2分农户主体空转)
    property_clarity_score: float  # 0-5: 确权登记比例与闲置资产可处置度 (<2分先做E5)
    connectivity_score: float      # 0-5: 光纤/公交/快递/远程医疗齐几项 (<3项R6不可用)
    market_distance_score: float   # 0-5: 到最近地级市时间与冷链条件 (>3小时弃鲜品)
    has_cross_region_coord: bool   # 是否有跨区协调机制
    has_abandoned_industry: bool = False
    has_university_rd: bool = False
    has_bulk_agri_processing: bool = False
    disaster_prone: bool = False
    upstream_watershed: bool = False


def run_local_diagnostic(inp: LocalDiagnosticInput) -> Dict[str, object]:
    total_score = (
        inp.pop_trend_score
        + inp.fiscal_score
        + inp.org_score
        + inp.property_clarity_score
        + inp.connectivity_score
        + inp.market_distance_score
    )

    vetoed_models: List[str] = []
    veto_reasons: List[str] = []

    if inp.property_clarity_score < 2.0:
        vetoed_models.extend(["A4", "A8", "B6", "D2", "D6", "E4"])
        veto_reasons.append("红线1[无产权基础]：禁止所有重划类(U6/R4系)，必须先做E5底账")
    if inp.org_score < 2.0:
        vetoed_models.extend(["B1", "B2", "B3", "C4", "D5"])
        veto_reasons.append("红线2[无组织主体]：禁止农户主体类(R1/R2系)")
    if inp.pop_trend_score < 2.0:
        vetoed_models.extend(["T2", "T4", "T8"])
        veto_reasons.append("红线3[人口持续外流]：禁止梯度型三级系统(T2/T4/T8)")
    if not inp.has_cross_region_coord:
        vetoed_models.extend(["T1", "T7", "T10"])
        veto_reasons.append("红线4[无跨区协调机制]：禁止流域型三级系统(T1/T7/T10)")

    # 画像匹配
    if total_score < 12.0:
        rec_t = "暂不启动三级系统（总分<12分，本年度只做E5底账治理）"
        rec_l2 = ["E5"]
        profile = "基础条件极弱区"
    elif inp.pop_trend_score < 2.0 and inp.has_abandoned_industry:
        profile = "人口外流 + 废弃工业地"
        rec_t = "T6 / T11"
        rec_l2 = ["E5", "A2", "D3"]
    elif inp.pop_trend_score < 2.0 and inp.fiscal_score < 2.5:
        profile = "人口外流 + 财政弱"
        rec_t = "T9"
        rec_l2 = ["E5", "C4", "A6"]
    elif inp.disaster_prone:
        profile = "灾害或矿损多发"
        rec_t = "T5 / T11"
        rec_l2 = ["A5", "C2", "C3"]
    elif inp.upstream_watershed:
        profile = "上游水源地 / 生态屏障"
        rec_t = "T7 / T1"
        rec_l2 = ["D2", "E3", "D5"]
    elif inp.has_university_rd:
        profile = "有高校院所 + 产业诉求"
        rec_t = "T12"
        rec_l2 = ["B8", "A1", "B5"]
    elif inp.has_bulk_agri_processing:
        profile = "农业大宗产区 + 加工基础"
        rec_t = "T3"
        rec_l2 = ["E2", "B6", "B2"]
    elif inp.market_distance_score >= 3.5 and inp.pop_trend_score >= 2.5:
        profile = "近郊 + 市场距离优"
        rec_t = "T2"
        rec_l2 = ["D4", "A7", "B7"]
    else:
        profile = "偏远 + 生态好 + 连接可补"
        rec_t = "T4"
        rec_l2 = ["B1", "B4", "D1"]

    # 否决一致性闸门(2026-12-12 回灌回测发现):推荐结果若命中已被红线否决的模型,
    # 降级为 E5 底账治理(现场核验前不再推荐任何三级系统),防止"否决+推荐"自相矛盾。
    rec_models = [m.strip() for m in str(rec_t).replace("/", ",").split(",") if m.strip() in {"T1","T2","T3","T4","T5","T6","T7","T8","T9","T10","T11","T12"}]
    if rec_models and set(rec_models) & set(vetoed_models):
        profile += "｜推荐与红线冲突→降级E5"
        rec_t = "暂不启动三级系统（原推荐 %s 已被否决，现场核验前只做E5底账治理）" % rec_t
        rec_l2 = ["E5"]

    return {
        "region_name": inp.region_name,
        "total_score_30": round(total_score, 1),
        "profile": profile,
        "veto_reasons": veto_reasons,
        "vetoed_models": sorted(list(set(vetoed_models))),
        "recommended_level3": rec_t,
        "recommended_level2_sequence": rec_l2,
        "discipline": "三个二级模型必须按序落地，不可并行铺开",
    }
