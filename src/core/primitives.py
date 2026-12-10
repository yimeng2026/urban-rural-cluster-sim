"""
核心原语与单元卡模块 (Layer 1: M1-M14 节点单元, E1-E8 关系单元, 八栏单元卡与三条判定规则)
严格依据《城乡发展模式层级组合体系研究报告》与《可以.docx》理论重构构建。
"""

from __future__ import annotations
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field


class Scale(str, Enum):
    BLOCK = "街区级"          # < 5 km²
    VILLAGE_CLUSTER = "村落群级"  # 5–50 km²
    TOWN = "城镇级"           # 50–500 km²
    REGION = "区域级"         # > 500 km²


class Operator(str, Enum):
    SERIES = "→"       # 串联：功能接力，共享通道
    PARALLEL = "+"     # 并联：同空间叠加
    NESTED = "[]"      # 嵌套：外层制度包内层试点
    GRAFT = "⊗"        # 嫁接：异质逻辑杂交产生新规则
    HEDGE = "⇄"        # 对冲：异构双备份，互为接管


class FunctionCategory(str, Enum):
    INFO_DECISION = "信息与决策"    # M1, M2, M7
    SPACE_SERVICE = "空间与服务"    # M3, M4, M8
    PROPERTY_VALUE = "产权与增值"   # M5, M6, M12
    INDUSTRY_INCOME = "产业与收入"  # M9, M10, M11, M13, M14
    CONNECT_EXCHANGE = "连接与交换" # E1, E2, E3, E4
    RISK_ORDER = "风险与秩序"       # E5, E6, E7, E8


class UnitCard(BaseModel):
    """八栏单元卡：将'模型'从修辞变成可交接、可核查、可停掉的合同"""
    unit_id: str
    name: str
    unit_type: str  # "M" or "E"
    function_category: FunctionCategory

    # 八栏必填字段
    func_proposition: Optional[str] = Field(None, description="1. 功能命题：使什么行为发生，不做什么")
    actor_structure: Optional[str] = Field(None, description="2. 主体结构：谁决策、谁执行、谁出钱、谁受益、谁承担失败")
    inputs_dependencies: Optional[List[str]] = Field(None, description="3. 输入与依赖：缺了什么就不成立")
    outputs_reflow: Optional[str] = Field(None, description="4. 输出与回流：产出给谁，收益是否回到供给方")
    funding_resources: Optional[str] = Field(None, description="5. 资金与资源：一次性成本、经常成本、收入来源")
    feedback_metrics: Optional[List[str]] = Field(None, description="6. 反馈与指标：可观测中间变量+纠错动作")
    conflicts_exclusions: Optional[List[str]] = Field(None, description="7. 排斥与冲突：与谁争预算、空间、时间或逻辑")
    failure_exit: Optional[str] = Field(None, description="8. 失效信号与退出：什么信号说明失效，如何收缩")

    # 额外工程字段
    key_indicators: List[str] = Field(default_factory=list)
    typical_failure_signal: str = ""

    def check_completeness(self) -> Tuple[bool, List[str]]:
        """规则一：缺栏降级。八栏缺任一项，不得称'模型单元'，只能降级为'项目/设施/意向'"""
        missing = []
        fields = [
            ("func_proposition", "1.功能命题"),
            ("actor_structure", "2.主体结构"),
            ("inputs_dependencies", "3.输入与依赖"),
            ("outputs_reflow", "4.输出与回流"),
            ("funding_resources", "5.资金与资源"),
            ("feedback_metrics", "6.反馈与指标"),
            ("conflicts_exclusions", "7.排斥与冲突"),
            ("failure_exit", "8.失效信号与退出"),
        ]
        for attr, label in fields:
            val = getattr(self, attr)
            if val is None or (isinstance(val, (str, list)) and len(val) == 0):
                missing.append(label)
        return len(missing) == 0, missing


# ---------------------------------------------------------------------------
# M1 - M14 节点最小单元库 (十四张合同)
# ---------------------------------------------------------------------------
M_UNITS: Dict[str, UnitCard] = {
    "M1": UnitCard(
        unit_id="M1", name="公开—行动—反馈", unit_type="M",
        function_category=FunctionCategory.INFO_DECISION,
        func_proposition="让数据变成使用者可据以行动的信息；不做仅展示的政绩大屏",
        actor_structure="数据局/主管部门公开；市民/企业行动；第三方/议事会监督",
        inputs_dependencies=["统一口径数据", "公开渠道", "使用者的行动能力"],
        outputs_reflow="行为改变 -> 服务改进 -> 合法性提升，结果重新进入数据",
        funding_resources="经常性数据维护预算 + 公开平台运维",
        feedback_metrics=["数据被使用次数", "纠错闭环时长"],
        conflicts_exclusions=["部门数据封闭", "保密过度"],
        failure_exit="只有大屏没有投诉或选择通道 -> 降级为展示设施",
        typical_failure_signal="只有大屏，没有投诉或选择通道",
    ),
    "M2": UnitCard(
        unit_id="M2", name="证据—决策—复盘", unit_type="M",
        function_category=FunctionCategory.INFO_DECISION,
        func_proposition="方案可比、决策留痕、事后回算；不做拍脑袋审批",
        actor_structure="规划/发改部门建库；决策会记录采纳理由；评估方事后复盘",
        inputs_dependencies=["统一口径", "方案库", "决策记录制度"],
        outputs_reflow="可追溯决策 -> 方案迭代优化",
        funding_resources="模型推演与评估经常性预算",
        feedback_metrics=["决策引用证据比例", "复盘偏差率"],
        conflicts_exclusions=["长官意志抢工期", "部门各自为政"],
        failure_exit="模型只用于汇报、决策前不跑 -> 暂停增量项目审批",
        typical_failure_signal="模型只用于汇报，决策前不跑",
    ),
    "M3": UnitCard(
        unit_id="M3", name="可达性—服务配置", unit_type="M",
        function_category=FunctionCategory.SPACE_SERVICE,
        func_proposition="分人群实测可达性，据此调整服务与空间布局并复测",
        actor_structure="住建/交通测算；教育/卫健/商业配服务；居民反馈",
        inputs_dependencies=["人口与设施分布", "交通时间", "调整权限"],
        outputs_reflow="服务覆盖率提升、通勤时间节约 -> 人口稳定留存",
        funding_resources="公共服务均等化财政 + 配套运维费",
        feedback_metrics=["分人群可达率(15/30分钟)"],
        conflicts_exclusions=["纯机动车可达最大化", "M6地产溢价无租金闸门"],
        failure_exit="只建不测或只测不调 -> 冻结新区扩张，优先补服务",
        typical_failure_signal="只建不测，或只测不调",
    ),
    "M4": UnitCard(
        unit_id="M4", name="路权重配—全网反馈", unit_type="M",
        function_category=FunctionCategory.SPACE_SERVICE,
        func_proposition="局部路权再分配给慢行/公共空间，同时监测全网流量与外部性",
        actor_structure="交通/城管局调路权；传感器监测；邻街居民反馈",
        inputs_dependencies=["流量监测", "调整权限", "应急通行规则"],
        outputs_reflow="安全与慢行通行改善 -> 街区活力回流",
        funding_resources="街道微改造一次投入 + 传感器维护经常费",
        feedback_metrics=["绕行率", "事故率", "公交准点率"],
        conflicts_exclusions=["物流配送高峰", "邻街溢出拥堵"],
        failure_exit="只封路不监测邻街绕行 -> 恢复应急通道并重设信号配时",
        typical_failure_signal="只封路不监测邻街",
    ),
    "M5": UnitCard(
        unit_id="M5", name="确权—服务—参与", unit_type="M",
        function_category=FunctionCategory.PROPERTY_VALUE,
        func_proposition="产权安排、基本服务与居民话语权三位一体构成最低运行包",
        actor_structure="自然资源局确权；城建配水电；社区议事会参与",
        inputs_dependencies=["产权政策", "服务供给能力", "居民参与渠道"],
        outputs_reflow="合法身份 -> 社区自主投入更新 -> 稳定预期",
        funding_resources="确权行政成本 + 基础设施兜底资金",
        feedback_metrics=["发证率与服务接入率同步率"],
        conflicts_exclusions=["只刷立面不确权", "M10强竞赛拉大差距"],
        failure_exit="只发证不配服务或只刷立面 -> 停止形象工程，补齐水电底线",
        typical_failure_signal="只发证不配服务，或只刷立面",
    ),
    "M6": UnitCard(
        unit_id="M6", name="增值捕获—独立托管", unit_type="M",
        function_category=FunctionCategory.PROPERTY_VALUE,
        func_proposition="公共行动形成的土地增值依法部分回收，进入独立审计资金池回投原地区",
        actor_structure="土地基金独立托管；财政/审计监督；原住区/公共设施受益",
        inputs_dependencies=["估值能力", "法律依据", "隔离账户", "独立审计"],
        outputs_reflow="基础设施与保障资金 -> 持续自我造血",
        funding_resources="土地基金滚存 + 法定增值分成",
        feedback_metrics=["捕获率", "资金回流原地区比例"],
        conflicts_exclusions=["M3无租金闸门导致绅士化", "一般财政挪用"],
        failure_exit="基金被挪用或只融资不回收 -> 冻结新发债并启动审计清算",
        typical_failure_signal="基金被挪用或只融资不回收",
    ),
    "M7": UnitCard(
        unit_id="M7", name="资源绩效标准", unit_type="M",
        function_category=FunctionCategory.INFO_DECISION,
        func_proposition="把耗水、耗能、碳排变成可测量指标并真实约束采购、验收与运营",
        actor_structure="水利/能源/住建定标；施工与园林执行；第三方计量",
        inputs_dependencies=["计量能力", "标准制定权", "合同约束力"],
        outputs_reflow="资源消耗下降、财政维护成本节约",
        funding_resources="计量改造费 + 节水节电绩效分成",
        feedback_metrics=["单位服务耗水耗能"],
        conflicts_exclusions=["传统高耗水景观审美", "低价中标"],
        failure_exit="指标写进规划但不进验收合同 -> 暂停财政绿化拨款",
        typical_failure_signal="指标写进规划但不进合同",
    ),
    "M8": UnitCard(
        unit_id="M8", name="重建并入法定规划", unit_type="M",
        function_category=FunctionCategory.SPACE_SERVICE,
        func_proposition="灾后重建或更新必须进入统一空间、基础设施与时序安排，不做绕开规划的特区",
        actor_structure="规划与人大法定审批；住建执行；公众公示监督",
        inputs_dependencies=["规划权", "时序安排", "审批约束"],
        outputs_reflow="风险不重复 + 新建项目合规",
        funding_resources="灾后重建专款 + 法定规划编制费",
        feedback_metrics=["风险不重复率", "新建项目合规率"],
        conflicts_exclusions=["灾后抢工期政治压力", "临时建筑转永久"],
        failure_exit="另设重建特区绕开规划 -> 一票否决特区财政拨款",
        typical_failure_signal="另设'重建特区'绕开规划",
    ),
    "M9": UnitCard(
        unit_id="M9", name="生产者自主+外部性供给", unit_type="M",
        function_category=FunctionCategory.INDUSTRY_INCOME,
        func_proposition="经营主体自主决策，政府只提供认证、冷链、培训、信息等公共外部性",
        actor_structure="农户/合作社/企业决策并承担盈亏；政府提供公共平台",
        inputs_dependencies=["经营主体能力", "公共外部性供给"],
        outputs_reflow="产品、品牌与真实经营收入回流本地主体",
        funding_resources="公共外部性财政补贴(非直接代营)",
        feedback_metrics=["经营主体留存率", "成本收益比"],
        conflicts_exclusions=["政府代选产业", "包定价与包销"],
        failure_exit="政府越界代营或补贴一停即垮 -> 剥离行政代营，转交合作社",
        typical_failure_signal="政府代选产业、包定价包销",
    ),
    "M10": UnitCard(
        unit_id="M10", name="透明竞争分配", unit_type="M",
        function_category=FunctionCategory.INDUSTRY_INCOME,
        func_proposition="资源与可核验表现挂钩，规则公开可申诉，并保留参与底线",
        actor_structure="主管部门设规则；村社/企业竞争；第三方核验",
        inputs_dependencies=["可比数据", "规则公开", "参与底线(如20%保底)"],
        outputs_reflow="有效激励与合理差距 -> 主动能力提升",
        funding_resources="竞争性奖补资金池(奖渠道不发平均现金)",
        feedback_metrics=["规则公开度", "申诉处理率"],
        conflicts_exclusions=["同空间内与M5绝对平均兜底直接硬叠加"],
        failure_exit="评优不透明或差距过大导致后进村放弃 -> 强制公开指标与申诉",
        typical_failure_signal="评优不透明，或差距过大",
    ),
    "M11": UnitCard(
        unit_id="M11", name="法定稳定+自下而上申请", unit_type="M",
        function_category=FunctionCategory.INDUSTRY_INCOME,
        func_proposition="用相对稳定的法定规则限制短期翻烧饼，由地方自主申请过滤被动参与者",
        actor_structure="人大/上位法锁定规则；基层/村庄自愿申报",
        inputs_dependencies=["法定化程序", "地方申请意愿"],
        outputs_reflow="政策连续性 + 主动参与热情",
        funding_resources="跨年度稳定专项资金",
        feedback_metrics=["规则修订频率", "申请通过率"],
        conflicts_exclusions=["上级强派指标", "换届改规划"],
        failure_exit="上级下指标统一图纸 -> 退回自下而上申报评审",
        typical_failure_signal="上级下指标、统一图纸",
    ),
    "M12": UnitCard(
        unit_id="M12", name="同意—补偿—重划", unit_type="M",
        function_category=FunctionCategory.PROPERTY_VALUE,
        func_proposition="利益相关者表决参与、受损有可解释补偿算法、争议处理后再实施土地重划",
        actor_structure="自然资源局组织；利益相关者投票；第三方估值与仲裁",
        inputs_dependencies=["权属底账", "可接受的补偿标准", "申诉机制"],
        outputs_reflow="连片土地整理 + 可接受的收益分配",
        funding_resources="重划专项周转金/土地基金",
        feedback_metrics=["协议签订率", "申诉处理时长"],
        conflicts_exclusions=["无资金池强推", "少数受损者无救济"],
        failure_exit="强推或补偿不足导致钉子户僵局 -> 暂停重划，补足补偿资金池",
        typical_failure_signal="强推或补偿不足导致僵局",
    ),
    "M13": UnitCard(
        unit_id="M13", name="片区协作—收益联结", unit_type="M",
        function_category=FunctionCategory.INDUSTRY_INCOME,
        func_proposition="多村共享品牌与设施，明确出资、收益、贡献与退出规则",
        actor_structure="片区联合合作社/平台公司；各村按股/贡献分红；县域统筹",
        inputs_dependencies=["片区组织", "利益分配协议"],
        outputs_reflow="抗风险能力增强 + 共同收益留存",
        funding_resources="成员村入股 + 县域基础设施统筹",
        feedback_metrics=["成员留存率", "分配执行率"],
        conflicts_exclusions=["单村爆红独吃", "与M10跨层混用争客源"],
        failure_exit="只有组团之名靠人情维系 -> 签订法定分红协议或解散重组",
        typical_failure_signal="只有组团之名，靠人情维系",
    ),
    "M14": UnitCard(
        unit_id="M14", name="连接性+基本服务包", unit_type="M",
        function_category=FunctionCategory.INDUSTRY_INCOME,
        func_proposition="光纤/公交/快递/远程医疗连接与住房、入学等基本服务组合，替代区位劣势",
        actor_structure="交通/通信/卫健提供管道；社区提供合法租房与入学资格",
        inputs_dependencies=["网络", "交通", "生活配套(租房/医疗/教育)"],
        outputs_reflow="远程工作与旅居人口实质性留存",
        funding_resources="连接管道基建 + 基本服务运营补贴",
        feedback_metrics=["停留时长", "季节使用率", "新村民转化率"],
        conflicts_exclusions=["新老居民争公共资源"],
        failure_exit="只拉网线不管生活配套(人来两周就走) -> 补齐租房与医疗包",
        typical_failure_signal="只拉网线不管生活配套",
    ),
}


# ---------------------------------------------------------------------------
# E1 - E8 关系最小单元库 (六张合同)
# ---------------------------------------------------------------------------
E_UNITS: Dict[str, UnitCard] = {
    "E1": UnitCard(
        unit_id="E1", name="交换与结算", unit_type="E",
        function_category=FunctionCategory.CONNECT_EXCHANGE,
        func_proposition="持续交换产品/服务与支付对价，明确价格、质量、违约与账期规则",
        actor_structure="供给方(产地/村)；需求方(城市/企业)；结算平台/担保方",
        inputs_dependencies=["物流通道", "结算平台", "合同账期与质量标准"],
        outputs_reflow="货款按期回流供给方，形成造血闭环",
        funding_resources="交易流水抽成/结算保证金",
        feedback_metrics=["年交易额", "回款账期(天)", "违约率"],
        conflicts_exclusions=["单向赊销", "平台垄断压价"],
        failure_exit="单向外流或长期欠款 -> 触发最低结算保障或切换备用渠道",
        typical_failure_signal="单向外流、欠款",
    ),
    "E2": UnitCard(
        unit_id="E2", name="迁移与回流", unit_type="E",
        function_category=FunctionCategory.CONNECT_EXCHANGE,
        func_proposition="人口/劳动力周期性或季节性流动，伴随住房、社保、教育与收入回流",
        actor_structure="输出地；输入地；交通与社保跨区接续机构",
        inputs_dependencies=["通勤/交通班次", "可携带社保与入学资格", "住房"],
        outputs_reflow="劳动力价值实现 + 消费/技能/收入回流两地",
        funding_resources="通勤运营补贴 + 公共服务成本分担",
        feedback_metrics=["通勤时间", "双栖留存率", "青壮年净流出率"],
        conflicts_exclusions=["户籍/入学壁垒", "中心区单向抽走青年"],
        failure_exit="输出地失血(连续净流出无回补)或输入地拥堵 -> 启动回补或限流",
        typical_failure_signal="输出地失血、输入地拥堵",
    ),
    "E3": UnitCard(
        unit_id="E3", name="设施接入与容量分配", unit_type="E",
        function_category=FunctionCategory.CONNECT_EXCHANGE,
        func_proposition="路网/管网/数字网跨界接入，明确准入优先序、扩容出资与故障抢修责任",
        actor_structure="设施运营方；接入节点各方；联合调度中心",
        inputs_dependencies=["物理管网/路网容量", "维护预算", "异构备用通道"],
        outputs_reflow="稳定承载力与可预期接入服务",
        funding_resources="接入费 + 经常性维护预算",
        feedback_metrics=["通道饱和度", "断线修复期T"],
        conflicts_exclusions=["跨区审批卡顿", "容量被单一节点挤占"],
        failure_exit="接而不通或超载 -> 限制新接入并启动容量扩容/备用切换",
        typical_failure_signal="接而不通、超载",
    ),
    "E4": UnitCard(
        unit_id="E4", name="信息传递与学习", unit_type="E",
        function_category=FunctionCategory.CONNECT_EXCHANGE,
        func_proposition="统一数据口径与溯源接口，使接收方能验证信息并转化为决策改进与能力积累",
        actor_structure="数据产生方；平台/高校；使用方",
        inputs_dependencies=["数据接口", "统一口径标准", "能力培训"],
        outputs_reflow="知识与技术落地，接收方自主能力提升",
        funding_resources="接口维护费 + 驻场培训经费",
        feedback_metrics=["口径一致率", "能力留存率"],
        conflicts_exclusions=["口径漂移", "人员更替导致断档"],
        failure_exit="沦为单向报表或扫码摆设 -> 启动双轨过渡与口径版本锁定",
        typical_failure_signal="报表化、口径冲突",
    ),
    "E5": UnitCard(
        unit_id="E5", name="转移支付与补偿", unit_type="E",
        function_category=FunctionCategory.RISK_ORDER,
        func_proposition="资金或指标从受益方流向受损/保护方，有法定依据、核算公式与绩效复核",
        actor_structure="支付方(下游/中心)；受偿方(上游/腹地)；跨区核算机构",
        inputs_dependencies=["测算标准", "法定/协议刚性", "跨换届有效期"],
        outputs_reflow="发展权补偿到位，保护行为可持续",
        funding_resources="法定生态补偿金/增减挂钩交易收益",
        feedback_metrics=["补偿到位率", "协议半衰期H vs 修复期T"],
        conflicts_exclusions=["象征性临时拨款", "换届违约"],
        failure_exit="象征性拨款或H<T导致长期将断 -> 写入法定规划并设日落复核",
        typical_failure_signal="象征性拨款、依赖抬头",
    ),
    "E6": UnitCard(
        unit_id="E6", name="授权与委托治理", unit_type="E",
        function_category=FunctionCategory.RISK_ORDER,
        func_proposition="部分规划/运营/监管权委托联合机构或第三方，同时保留问责与收回条款",
        actor_structure="委托方(政府/村社)；受托运营方；第三方审计",
        inputs_dependencies=["授权合同", "监督与审计能力", "第二受托备用方"],
        outputs_reflow="专业化运营效率提升且不失控",
        funding_resources="委托代理费 + 绩效奖励",
        feedback_metrics=["履约评估分", "代理能力衰减度"],
        conflicts_exclusions=["委托方架空", "受托方单一垄断绑架"],
        failure_exit="失控或空心化 -> 触发阶段性评估与收回/切换第二受托方",
        typical_failure_signal="失控或空心化",
    ),
    "E7": UnitCard(
        unit_id="E7", name="风险共济与相互保险", unit_type="E",
        function_category=FunctionCategory.RISK_ORDER,
        func_proposition="多节点共同储备资金/物资/备用能力，事先约定损失分担与触发条件",
        actor_structure="参与节点共同出资；储备管理委员会；独立审计",
        inputs_dependencies=["共同储备池", "明确的触发条款", "退出清算规则"],
        outputs_reflow="单点冲击下维持底线生存能力",
        funding_resources="成员定期保费/风险准备金",
        feedback_metrics=["储备覆盖倍数", "赔付响应时间"],
        conflicts_exclusions=["只共享收益不共担损失", "逆向选择/道德风险"],
        failure_exit="成员大规模退出或储备被挪用 -> 触发储备清算与强制底线兜底",
        typical_failure_signal="只共享收益不共担损失",
    ),
    "E8": UnitCard(
        unit_id="E8", name="竞争、排他与退出", unit_type="E",
        function_category=FunctionCategory.RISK_ORDER,
        func_proposition="规范多节点对市场/人才/财政的争夺，设定准入排序、排斥边界与失败者有序退出",
        actor_structure="竞争各方；规则裁判方；底线保障方",
        inputs_dependencies=["准入与退出规则", "劫材分类(必争/可让/可共)", "底线保护"],
        outputs_reflow="良性竞争筛选效率，同时不造成生存性要素毁灭",
        funding_resources="退出补偿与转型安置基金",
        feedback_metrics=["恶性补贴战频次", "失败者有序退出率"],
        conflicts_exclusions=["地方保护主义", "无底线抽走生存性要素"],
        failure_exit="出现恶性内卷或生存要素被抽空 -> 触发期限闸与底线熔断",
        typical_failure_signal="恶性竞争、生存性要素被抽走",
    ),
}


def validate_unit_combination(
    m_ids: List[str],
    e_ids: List[str],
    custom_cards: Optional[Dict[str, UnitCard]] = None,
) -> Dict[str, object]:
    """
    执行《可以.docx》第7段的三条判定规则：
    规则一：缺栏降级（校验每张单元卡是否八栏齐全）
    规则二：最小覆盖（六类功能缺一类在3-5年内出现对应病症）
    规则三：数量上限（主单元一般不超过 5M + 4E）
    """
    catalog = {**M_UNITS, **E_UNITS}
    if custom_cards:
        catalog.update(custom_cards)

    missing_cards: Dict[str, List[str]] = {}
    covered_categories: Set[FunctionCategory] = set()
    unknown_ids: List[str] = []

    for uid in m_ids + e_ids:
        card = catalog.get(uid)
        if card is None:
            unknown_ids.append(uid)
            continue
        ok, missing = card.check_completeness()
        if not ok:
            missing_cards[uid] = missing
        else:
            covered_categories.add(card.function_category)

    all_cats = set(FunctionCategory)
    missing_cats = sorted([c.value for c in (all_cats - covered_categories)])

    # 病症映射
    pathology_map = {
        FunctionCategory.INFO_DECISION.value: "拍脑袋、重复建设、报表永远比现实好看",
        FunctionCategory.SPACE_SERVICE.value: "通勤过长、有业无居、人气虚假",
        FunctionCategory.PROPERTY_VALUE.value: "配套无人付费、升值被截留、征拆僵局",
        FunctionCategory.INDUSTRY_INCOME.value: "有城无产、靠补贴维持",
        FunctionCategory.CONNECT_EXCHANGE.value: "孤岛、物流成本高、知识进不去",
        FunctionCategory.RISK_ORDER.value: "单点失败即崩溃、恶性竞争、退出无门",
    }
    predicted_pathologies = [pathology_map[c] for c in missing_cats]

    exceeds_limit = (len(m_ids) > 5) or (len(e_ids) > 4)

    return {
        "valid_model": (len(missing_cards) == 0 and len(missing_cats) == 0 and not exceeds_limit and len(unknown_ids) == 0),
        "unknown_ids": unknown_ids,
        "rule1_incomplete_cards": missing_cards,
        "rule2_covered_categories": sorted([c.value for c in covered_categories]),
        "rule2_missing_categories": missing_cats,
        "rule2_predicted_pathologies": predicted_pathologies,
        "rule3_counts": {"M": len(m_ids), "E": len(e_ids)},
        "rule3_exceeds_limit_5M_4E": exceeds_limit,
    }
