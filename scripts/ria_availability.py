# -*- coding: utf-8 -*-
"""方向4:区县级医疗数据可得性普查 v0.1(2026-12-12)
   方法:对三类候选来源做公开颗粒度实测(样本:榆次区/和平县/江川区/长沙县/全国年鉴)。
   结论分级:available(可直接采集)/ scattered(逐县政务页可得,需人工)/ blocked(无公开渠道)。"""
import json,os
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
rep={
 "date":"2026-12-12",
 "sources":[
  {"name":"《中国卫生健康统计年鉴》","granularity":"全国/省级为主,部分地市级","status":"scattered",
   "note":"县级床位/医师无系统公开表;地市级部分指标可查"},
  {"name":"县级妇幼保健院机构公开信息(政府网站/人大报告/院务公开)","granularity":"县(区)级逐点","status":"available",
   "evidence":[
     "和平县妇幼:卫生技术人员204/执业49+助理10/注册护士116/实有床位130/设置床位150(口径差须标)",
     "榆次区:妇幼人员668/危重救治中心38+2床/年出生人口序列2019-2023(8420→5676)/建卡6837/访视5676",
     "江川区:编制床位21/实际开放20/职工102/卫生技术86",
     "长沙县:床位175/医师75/护士95/年门诊136752"],
   "caliber_warnings":["编制床位≠实有床位≠实际开放床位(三套口径并存,逐条标注)","在编≠聘用≠在职职工","年度不同(2023/2025)"]},
  {"name":"县级统计公报(卫健章节)","granularity":"县(区)级逐年","status":"scattered",
   "note":"卫生机构数/床位数常见,人员与项目完成率罕见"},
  {"name":"基本公共卫生服务考核/妇幼年报","granularity":"机构级","status":"blocked",
   "note":"孕产妇系统管理率县级值仅个别省年鉴公布(如西藏84.2%经18省矩阵)"}],
 "verdict":{
   "county_ledger_feasible":"部分可行",
   "recommended_fields":[
     "county","facility_name","编制床位","实有床位","实际开放床位","卫生技术人员","执业医师","执业助理医师","注册护士",
     "年出生人口序列(5年)","建卡人数","访视人数","危重救治中心床位数","数据来源URL","数据年份","口径标注"],
   "collection_cost":"每县0.5-2小时(政务页检索+人工核对);首批建议10县试点(优先122重度县中的县)",
   "blocking_items":["孕产妇系统管理率无县级公开值(仅省级)","分娩量县级罕见","设备配置率县级无公开"]},
 "next_step":"从514县台账的重度县中抽10县做首批试点采集,验证字段完整率≥70%后再扩",
 "discipline":"与人口线同规:逐条标源+口径标注;合成测试集(10例)仅用于规则验证,不得计算真实断链率"}
p=os.path.join(REPO,'outputs','ria_data_availability.json')
json.dump(rep,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(json.dumps(rep['verdict'],ensure_ascii=False,indent=1))
print('SAVED',p)
