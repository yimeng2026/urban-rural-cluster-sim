"""
二级模型库 (全部34个模型: A1-A8, B1-B8, C1-C6, D1-D6, E1-E6)
同时保留原报告的 (算子, 尺度, 难度, 死法) 与《可以.docx》的 M-E-M 结构化重构、冲突类型与涌现检验。
"""

from dataclasses import dataclass, field
from typing import Dict, List
from ..core.primitives import Operator, Scale, validate_unit_combination
from ..core.board_weiqi import TopologyShape


@dataclass
class Level2Model:
    code: str
    name: str
    family: str             # A更新型 / B生长型 / C韧性型 / D循环型 / E治理型
    original_formula: str   # 如 "U3+U4"
    operator: Operator
    scale: Scale
    difficulty: str         # 低 / 中 / 高
    kernel_gain: str
    death_mode: str         # 抽掉内核后的死法
    # 重构后的 M-E-M 结构
    m_units: List[str]
    e_units: List[str]
    recommended_shape: TopologyShape
    interaction_type: str   # 互补 / 保险 / 激活 / 涌现 / 需防排斥 / 需防寄生
    required_prerequisites: List[str] = field(default_factory=list)
    requires_property_tool: bool = False  # 是否把租金/补偿/确权作为必需配件

    def audit_structure(self) -> Dict[str, object]:
        """调用三条判定规则检验该二级模型的结构完备度"""
        return validate_unit_combination(self.m_units, self.e_units)


LEVEL2_MODELS: Dict[str, Level2Model] = {
    # A 族 · 更新型 (8个)
    "A1": Level2Model("A1", "无车生活单元", "A更新型", "U3+U4", Operator.PARALLEL, Scale.BLOCK, "低",
                      "15分钟解决去哪、超级街区解决怎么去", "交通转移型失败：绕行车流外溢邻街",
                      ["M3", "M4", "M1", "M6", "M9"], ["E2", "E3", "E7", "E8"],
                      TopologyShape.RING, "互补+激活", ["邻街流量监测"], True),
    "A2": Level2Model("A2", "包容性生活圈", "A更新型", "U3+U5", Operator.PARALLEL, Scale.BLOCK, "中",
                      "非正规住区纳入15分钟半径+同步租金闸门", "化妆式改造：只翻立面地价涨原住民被挤出",
                      ["M5", "M3", "M6", "M1", "M9"], ["E3", "E5", "E7", "E8"],
                      TopologyShape.NESTED, "需防时序颠倒(确权->服务->租金闸门)", ["确权前置", "租金闸门"], True),
    "A3": Level2Model("A3", "凉爽街区", "A更新型", "U4+U7", Operator.PARALLEL, Scale.BLOCK, "低",
                      "树冠遮阴降温->空调负荷下降->峰值用电下降", "盆景式示范：示范段做完即停全城热岛照旧",
                      ["M4", "M7", "M1", "M5", "M9"], ["E1", "E3", "E4", "E7"],
                      TopologyShape.GRID, "激活+节能闭环", ["耗水耗能进采购验收合同"], False),
    "A4": Level2Model("A4", "渐进产权更新体", "A更新型", "U5+U6", Operator.PARALLEL, Scale.BLOCK, "中",
                      "确权+滚动资金池，未来增值提前贴现", "基金挪用：无独立托管资金池变提款机",
                      ["M5", "M6", "M2", "M3", "M9"], ["E1", "E5", "E6", "E7"],
                      TopologyShape.RING, "互补(确权+资金池)", ["隔离账户", "独立审计"], True),
    "A5": Level2Model("A5", "重建即规划", "A更新型", "U8+R3", Operator.PARALLEL, Scale.TOWN, "中",
                      "德国法条锁定抵抗灾后抢工期乱建压力", "原样重演：原地原样重建下次灾害同址重来",
                      ["M8", "M11", "M2", "M5", "M9"], ["E3", "E6", "E7", "E8"],
                      TopologyShape.NESTED, "制度硬约束", ["法定图则前置", "禁止重建特区"], False),
    "A6": Level2Model("A6", "法定片区更新", "A更新型", "R3+R5", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "中",
                      "村级申请保动力+片区统一品牌防单村独美", "换届散伙：片区靠人情维系换书记即散",
                      ["M11", "M13", "M1", "M3", "M6"], ["E1", "E5", "E6", "E8"],
                      TopologyShape.RING, "互补(自下而上+法定锁定)", ["利益分配法定协议"], True),
    "A7": Level2Model("A7", "集市型街区", "A更新型", "U4⊗R1", Operator.GRAFT, Scale.BLOCK, "低",
                      "城市出路权、乡村出产品，砍掉批发环节", "品牌收编：摊位被连锁与二贩子占满",
                      ["M4", "M9", "M1", "M6", "M3"], ["E1", "E3", "E4", "E8"],
                      TopologyShape.GRAFT, "涌现(固定时段+质量追溯+摊位费反哺)", ["准入清单", "跨尺度结算E1"], True),
    "A8": Level2Model("A8", "都市农业环", "A更新型", "U3+R4", Operator.PARALLEL, Scale.TOWN, "高",
                      "生活圈外缘连片农地，土地整理解决碎片化", "农地被蚕食：无产权保护十年内被建成区吞掉",
                      ["M3", "M12", "M9", "M2", "M6"], ["E1", "E3", "E5", "E7"],
                      TopologyShape.RING, "需防蚕食", ["永久农地法定边界", "重划补偿基金"], True),

    # B 族 · 生长型 (8个)
    "B1": Level2Model("B1", "远程品牌村", "B生长型", "R1→R6", Operator.SERIES, Scale.VILLAGE_CLUSTER, "低",
                      "产品品牌接上数字游民传播节点", "人来两周就走或依赖单一平台流",
                      ["M9", "M14", "M1", "M5", "M3"], ["E1", "E2", "E3", "E7"],
                      TopologyShape.CHAIN, "串联+远程引征子", ["多渠道备份防单平台锁死"], False),
    "B2": Level2Model("B2", "区域公用品牌体", "B生长型", "R1+R5", Operator.PARALLEL, Scale.REGION, "中",
                      "单村品牌升级为县域公用品牌，核心在准入退出", "公地悲剧/寄生品牌：劣质品搭便车毁掉品牌",
                      ["M9", "M13", "M1", "M5", "M3"], ["E1", "E4", "E6", "E8"],
                      TopologyShape.STAR, "需防寄生(谁定准入谁得溢价)", ["严格准入退出与质量追溯"], False),
    "B3": Level2Model("B3", "竞赛型产业化", "B生长型", "R2+R1", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "低",
                      "竞争性分配奖渠道不发现金，留20%保底名额", "强者恒强弱村放弃或变平均撒钱",
                      ["M10", "M9", "M1", "M5", "M3"], ["E1", "E4", "E7", "E8"],
                      TopologyShape.GRID, "激励+底线兜底", ["20%后进保底线", "规则公开"], False),
    "B4": Level2Model("B4", "新村民落户体", "B生长型", "R6+U5", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "中",
                      "解决租房合法性与子女入学，人来了能落下", "新老居民争公共资源冲突",
                      ["M14", "M5", "M3", "M1", "M9"], ["E2", "E3", "E5", "E8"],
                      TopologyShape.GRID, "互补+需防资源挤占", ["租房确权", "学位扩容"], True),
    "B5": Level2Model("B5", "产地数字孪生", "B生长型", "U2+R1", Operator.PARALLEL, Scale.REGION, "高",
                      "产能预测+溯源+冷链调度，溯源本身成溢价", "退化为扫码摆设，认证成本压死小农",
                      ["M2", "M9", "M1", "M5", "M3"], ["E1", "E4", "E6", "E7"],
                      TopologyShape.STAR, "激活+需防小农挤出", ["跨部门数据打通", "公用品牌分摊认证费"], False),
    "B6": Level2Model("B6", "规模化品牌农业体", "B生长型", "R4+R1", Operator.PARALLEL, Scale.REGION, "高",
                      "并地解决碎片化+品牌解决溢价", "钉子户僵局十年或并地后利润被外部品牌拿走",
                      ["M12", "M9", "M6", "M2", "M3"], ["E1", "E5", "E7", "E8"],
                      TopologyShape.GRID, "互补(并地+品牌)", ["重划补偿前置", "认证成本统一分摊"], True),
    "B7": Level2Model("B7", "城乡双栖体", "B生长型", "U3+R6", Operator.PARALLEL, Scale.REGION, "中",
                      "工作日进城、周末返乡，一套设施服务两拨人", "无社保入学与交通衔接，变两处空房",
                      ["M3", "M14", "M5", "M1", "M9"], ["E2", "E3", "E5", "E7"],
                      TopologyShape.RING, "跨尺度中介(E2+E3)", ["可携带社保与入学", "高频通勤"], False),
    "B8": Level2Model("B8", "校地共生体", "B生长型", "U2⊗R6", Operator.GRAFT, Scale.TOWN, "中",
                      "实验室驻场乡村，学生得课题村庄得技术", "论文发完人走茶凉，能力未留存本地",
                      ["M2", "M14", "M9", "M5", "M3"], ["E4", "E6", "E2", "E7"],
                      TopologyShape.GRAFT, "涌现(驻场知识转化)", ["E4接收方能力积累条款"], False),

    # C 族 · 韧性型 (6个)
    "C1": Level2Model("C1", "水账本城市", "C韧性型", "U7+U2", Operator.PARALLEL, Scale.TOWN, "中",
                      "每平米绿地耗水可测可调，水成可核算资产", "节水停在口号，各部门各算各账",
                      ["M7", "M2", "M3", "M6", "M9"], ["E3", "E4", "E5", "E7"],
                      TopologyShape.GRID, "激活(计量+推演)", ["跨部门统一水账本"], False),
    "C2": Level2Model("C2", "公平重建体", "C韧性型", "U8+U5", Operator.PARALLEL, Scale.BLOCK, "高",
                      "重建不排除非正规居民，确权与服务同步", "按产权划线排除弱势群体导致二次流离",
                      ["M8", "M5", "M3", "M1", "M9"], ["E5", "E7", "E8", "E3"],
                      TopologyShape.NESTED, "底线兜底", ["非正规住区同步确权"], True),
    "C3": Level2Model("C3", "韧性街道骨架", "C韧性型", "U4+U8", Operator.PARALLEL, Scale.BLOCK, "低",
                      "平时慢行、灾时疏散，防灾设施日常化", "防灾设施闲置老化，灾时堵死",
                      ["M4", "M8", "M5", "M1", "M9"], ["E3", "E7", "E4", "E8"],
                      TopologyShape.GRID, "保险+复用", ["日常维护纳入市政经常账"], False),
    "C4": Level2Model("C4", "透明锦标赛", "C韧性型", "U1+R2", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "低",
                      "数据公开让村庄竞赛可监督可比较", "评优黑箱导致公信力崩塌",
                      ["M1", "M10", "M3", "M5", "M9"], ["E4", "E8", "E1", "E7"],
                      TopologyShape.GRID, "涌现(公开排名+申诉+重算)", ["统一口径数据+申诉通道"], False),
    "C5": Level2Model("C5", "合规推演体", "C韧性型", "R3+U2", Operator.PARALLEL, Scale.TOWN, "高",
                      "方案先过模型算后果，再过法条说不", "模型沦为汇报PPT，事后追责无用",
                      ["M11", "M2", "M5", "M3", "M9"], ["E4", "E6", "E7", "E8"],
                      TopologyShape.NESTED, "事前拦截", ["决策引用证据强制留痕"], False),
    "C6": Level2Model("C6", "双源备份体", "C韧性型", "U7⇄U2", Operator.HEDGE, Scale.TOWN, "中",
                      "水/电/数据异构双备份，互为接管", "同构备份(共电源/共平台/共运维)同时失效",
                      ["M7", "M2", "M3", "M5", "M9"], ["E3", "E4", "E7", "E6"],
                      TopologyShape.GRID, "保险(必须通过去根与五同测试)", ["故障独立性+切换容量+切换演练"], False),

    # D 族 · 循环型 (6个)
    "D1": Level2Model("D1", "生态流量体", "D循环型", "R5+R6", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "中",
                      "生态产品+外部流量导入解没人来", "流量退潮后一地鸡毛，无本地产业托底",
                      ["M13", "M14", "M3", "M5", "M1"], ["E1", "E2", "E7", "E5"],
                      TopologyShape.RING, "需防流量退潮", ["本地产业托底", "风险共济储备"], False),
    "D2": Level2Model("D2", "生态农业综合体", "D循环型", "R5+R4", Operator.PARALLEL, Scale.VILLAGE_CLUSTER, "中",
                      "农遗保护+连片土地整理实现循环农业", "地块碎片化无法形成生态水肥闭环",
                      ["M13", "M12", "M9", "M7", "M3"], ["E1", "E5", "E7", "E3"],
                      TopologyShape.RING, "互补(连片+片区)", ["利益相关者补偿协议"], True),
    "D3": Level2Model("D3", "旱作景观经济", "D循环型", "U7+R5", Operator.PARALLEL, Scale.REGION, "中",
                      "低耗水植被成为景观与经济资产", "只换草坪不改商业模式，缺乏收益回流",
                      ["M7", "M13", "M9", "M3", "M5"], ["E1", "E5", "E7", "E3"],
                      TopologyShape.RING, "互补", ["节水指标进合同+特色产品变现"], False),
    "D4": Level2Model("D4", "城乡消费环", "D循环型", "U3+R5", Operator.PARALLEL, Scale.REGION, "低",
                      "城市菜场直连乡村产地，砍掉中间三层", "只单向采购无稳定结算与质量追溯，不成环",
                      ["M3", "M13", "M9", "M1", "M5"], ["E1", "E3", "E4", "E7"],
                      TopologyShape.RING, "跨尺度连接(M9-E1-M3)", ["账期与最低结算保障"], False),
    "D5": Level2Model("D5", "气候智能农业", "D循环型", "R1+U7", Operator.PARALLEL, Scale.REGION, "中",
                      "品种灌溉按气候指标重排，碳水足迹成溢价", "认证成本压垮小农",
                      ["M9", "M7", "M1", "M5", "M3"], ["E1", "E4", "E7", "E8"],
                      TopologyShape.CHAIN, "激活", ["公用品牌统一分摊认证成本"], False),
    "D6": Level2Model("D6", "废弃物回流体", "D循环型", "U2⊗R4", Operator.GRAFT, Scale.REGION, "高",
                      "城市餐厨->乡村堆肥->农产品回城(追踪+承载)", "污染失控或过量施用毁坏农田",
                      ["M2", "M12", "M7", "M9", "M3"], ["E1", "E3", "E4", "E7"],
                      TopologyShape.RING, "涌现(物质能量闭环)", ["全流程追踪+土地承载上限"], True),

    # E 族 · 治理型 (6个)
    "E1": Level2Model("E1", "参与式数据治理", "E治理型", "U1+U4", Operator.PARALLEL, Scale.TOWN, "中",
                      "先让人看见数据，再让市民议事决定", "顺序颠倒变成少数人情绪表决",
                      ["M1", "M4", "M3", "M5", "M9"], ["E4", "E6", "E7", "E8"],
                      TopologyShape.GRID, "激活(先公开后议事)", ["统一口径公开平台"], False),
    "E2": Level2Model("E2", "两级筛选制", "E治理型", "R3+R2", Operator.PARALLEL, Scale.TOWN, "低",
                      "申请制过滤不想干的+竞赛制筛出真能干的", "上级硬塞指标导致基层躺平或造假",
                      ["M11", "M10", "M1", "M5", "M3"], ["E4", "E6", "E7", "E8"],
                      TopologyShape.NESTED, "互补(筛选+激励)", ["申诉机制与20%保底"], False),
    "E3": Level2Model("E3", "片区法定化", "E治理型", "R5+R3", Operator.PARALLEL, Scale.REGION, "中",
                      "用法律给片区组织上锁，防换届散伙", "换书记就散伙，前期联结归零",
                      ["M13", "M11", "M6", "M3", "M1"], ["E1", "E5", "E6", "E7"],
                      TopologyShape.NESTED, "延H核心(法定锁定)", ["人大/法定规划批复"], False),
    "E4": Level2Model("E4", "滚动重划体", "E治理型", "U6+R4", Operator.PARALLEL, Scale.TOWN, "高",
                      "用土地基金把一次性巨额补偿摊成长期支付", "现金流断裂导致重划烂尾",
                      ["M6", "M12", "M2", "M3", "M9"], ["E1", "E5", "E6", "E7"],
                      TopologyShape.RING, "互补(解决赔不起)", ["独立托管基金"], True),
    "E5": Level2Model("E5", "底账治理", "E治理型", "U2+U5", Operator.PARALLEL, Scale.TOWN, "低",
                      "先摸清人口/产权/管线/隐患底账再更新", "无底账盲动，更新即违约或挖断管线",
                      ["M2", "M5", "M1", "M3", "M9"], ["E4", "E5", "E6", "E7"],
                      TopologyShape.GRID, "基础前置", ["全要素普查+跨部门数据打通"], True),
    "E6": Level2Model("E6", "指标合约体", "E治理型", "U1⊗R3", Operator.GRAFT, Scale.VILLAGE_CLUSTER, "中",
                      "把考核从检查变成交易：达标换资源与自主权", "指标设计不当诱导基层数据造假",
                      ["M1", "M11", "M9", "M3", "M5"], ["E4", "E5", "E6", "E8"],
                      TopologyShape.GRAFT, "涌现(契约式治理)", ["第三方核验防造假"], False),
}
