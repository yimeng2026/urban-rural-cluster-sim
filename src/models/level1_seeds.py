"""
一级种子模型库 (U1-U8, R1-R6) 及其向 M1-M14 / E1-E8 原子单元的剥离映射
"""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class Level1Seed:
    code: str
    case_name: str
    category: str  # "城市" or "乡村"
    mechanism_kernel: str
    mapped_m_units: List[str]
    mapped_e_units: List[str]
    dual_attribute_bridge: bool = False  # R5, R6 具备乡村与区域双重属性


LEVEL1_SEEDS: Dict[str, Level1Seed] = {
    "U1": Level1Seed("U1", "赫尔辛基", "城市", "数据向市民公开 -> 节能从政府任务变社会自发", ["M1"], ["E4"]),
    "U2": Level1Seed("U2", "新加坡", "城市", "跨部门数据强制打通 + 决策必须过模型推演", ["M2"], ["E4", "E6"]),
    "U3": Level1Seed("U3", "15分钟城市", "城市", "可达率做成可测KPI + 同步装租金闸门", ["M3", "M6"], ["E3"]),
    "U4": Level1Seed("U4", "超级街区", "城市", "路权再分配 + 传感器反馈闭环", ["M4", "M1"], ["E3"]),
    "U5": Level1Seed("U5", "卡利", "城市", "确权 + 基本服务 + 居民话语权三位一体", ["M5"], ["E7"]),
    "U6": Level1Seed("U6", "蒙巴萨", "城市", "渐进式更新 + 土地基金把未来增值提前贴现", ["M6"], ["E5"]),
    "U7": Level1Seed("U7", "维塔库拉", "城市", "把耗水量变成可考核指标，倒逼绿化标准改写", ["M7"], ["E8"]),
    "U8": Level1Seed("U8", "都拉斯", "城市", "重建并入总体土地利用规划，不做重建特区", ["M8"], ["E7"]),
    "R1": Level1Seed("R1", "一村一品", "乡村", "农户/农协是经营主体，政府只提供外部性", ["M9"], ["E1"]),
    "R2": Level1Seed("R2", "新村运动", "乡村", "竞争性分配：先给材料不给钱，干得好下轮多拿", ["M10"], ["E8"]),
    "R3": Level1Seed("R3", "德国村庄更新", "乡村", "法条锁定方向 + 自下而上申请制", ["M11"], ["E6"]),
    "R4": Level1Seed("R4", "荷兰土地整理", "乡村", "利益相关者表决 + 土地重划补偿算法", ["M12"], ["E5"]),
    "R5": Level1Seed("R5", "余村", "乡村", "片区组团 + 县域统筹的利益联结", ["M13"], ["E1", "E5"], dual_attribute_bridge=True),
    "R6": Level1Seed("R6", "神山町", "乡村", "用连接性(光纤/公交/快递)替代资源禀赋", ["M14"], ["E2", "E3"], dual_attribute_bridge=True),
}
