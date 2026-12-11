# -*- coding: utf-8 -*-
"""④ 跨省流域横向生态补偿：把公开协议条款结构化，反推模型"H(协议半衰期/每轮年限)"经验阈值。
   数据均为公开报道(生态环境部/财政部/发改委/地方公报，及本项目前两轮检索)，逐项标注来源；
   出资口径存在报道差异的，标记 note 不作精确化（遵守不臆造计数原则）。"""
import json, hashlib, statistics

# 每条：basin, 起始年, 首轮年限, 后续年限, 出资(亿/年, 含口径), 考核水质线, 是否自动结算/挂钩, 成效, source
ECO = [
 {"basin":"新安江(皖-浙)","start":2012,"first_round_yr":3,"later_round_yr":"2023-2027轮延长到5","fund":"皖浙各1亿/年+中央(累计中央及浙江补安徽约37亿;另有口径称首轮15亿/次轮21亿含中央)","assess":"出境断面Ⅱ类(P值高锰酸盐/氨氮/总磷/总氮)","auto":"是:第三轮起'基数+两省GDP增速'挂钩, 第四轮加M值(产业人才)","outcome":"2012-2021连续10年达标,千岛湖Ⅰ类","source":"生态环境部/黄山市政府/合作区2023-2027方案"},
 {"basin":"东江(赣-粤)","start":2016,"first_round_yr":3,"later_round_yr":"续签","fund":"赣粤各1亿/年","assess":"庙咀里/兴宁电站断面Ⅲ类","auto":"否(到期重谈)","outcome":"水质稳定达标","source":"财政部/发改委试点(2016首批)"},
 {"basin":"九洲江(桂-粤)","start":2015,"first_round_yr":3,"later_round_yr":"续签","fund":"桂粤各3亿+中央专项9亿","assess":"跨界断面水质","auto":"否","outcome":"下游水质改善","source":"跨省流域补偿试点(2015)"},
 {"basin":"赤水河(云-贵-川)","start":2018,"first_round_yr":5,"later_round_yr":"2023第二轮提到更高/年","fund":"三省共约2亿/年(云/贵/川出资比1:5:4或2000万/1亿/8000万,报道口径不一)","assess":"按水质3:4:3清算","auto":"部分(按水质分账)","outcome":"多省共保试点","source":"云贵川横向补偿协议"},
 {"basin":"潮白河/密云水库(京-冀)","start":2018,"first_round_yr":3,"later_round_yr":"三轮均3年(2018/2020/2024)","fund":"北京为主,资金每轮上浮(最新一期2026-2030北京≤3亿/年+冀1亿)","assess":"入库水质+出境水量+项目绩效,二轮加总氮","auto":"否:'三年一签'致上游长期规划资金预期不稳(被点名为缺陷)","outcome":"密云2020蓄水量时隔22年重回30亿m³","source":"京冀三轮协议/首都都市圈生态协同研究2026"},
]

first=[r["first_round_yr"] for r in ECO if isinstance(r["first_round_yr"],(int,float))]
med_first=statistics.median(first)
# 修复期 T 经验：水环境/面源污染(总氮)治理周期通常≥3-5年; 生态恢复更久
T_low, T_high = 3, 10
auto = sum(1 for r in ECO if str(r["auto"]).startswith("是"))
short_H = sum(1 for r in ECO if isinstance(r["first_round_yr"],(int,float)) and r["first_round_yr"]<=3)

concl = {
  "n_basins": len(ECO),
  "first_round_yr_values": first,
  "median_first_round_yr": med_first,
  "share_first_round_le_3yr": round(short_H/len(ECO)*100,1),
  "share_with_auto_settle": round(auto/len(ECO)*100,1),
  "H_T_finding": f"多数首轮协议 H≈3年；而跨界水质/面源(总氮)修复期 T≈{T_low}-{T_high}年 → 普遍 H≤T，正是模型定义的'将断'结构性陷阱(潮白河'三年一签'被点名为缺陷即为证)。",
  "calibrated_recommendation": "把'每轮年限 H ≥ 修复期 T'落到经验值：**≥5年，或'3年+自动续期'条款**（新安江2023轮已延到5年并加'基数+GDP增速'自动结算+P/M双考核，是 H 拉长的成功样板）。",
  "evidence_model_link": "支持 level3_systems H<T 闸门 + qi_ledger 护气优先级'延H>缩T>换根>加钱'。",
}
out={"records":ECO,"conclusion":concl,
     "source_note":"全部为公开报道/政府公报；出资存在口径差异者已标 note，未做精确化。",
     "disclaimer":"协议'签订年/生效年'与年限口径以原文为准；本表用于经验阈值标定，非官方汇总。"}
json.dump(out,open("D:/_urbansim_work/urban_rural_cluster_sim/outputs/eco_comp.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print(json.dumps(concl,ensure_ascii=False,indent=2))
print("SAVED outputs/eco_comp.json  sha:",hashlib.sha256(open('D:/_urbansim_work/urban_rural_cluster_sim/outputs/eco_comp.json','rb').read()).hexdigest()[:16])
