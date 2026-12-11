# -*- coding: utf-8 -*-
"""隐藏收缩县预警台账日历(2026-12-12,功能#2):
   输入: hidden_shrinkers_full.csv(514县,市增县减,六普→七普普查实数)。
   产出1: panel/hidden_shrinkers_ledger.csv —— 每县一行:
     风险分级(重度g<=-10%/中度-3~-10%/轻度<0) + 已验证锚点(2010六普/2020七普) +
     数据缺口期(2021-2024县级常住全国未公布=受阻) + 下一个部分锚点/决定性锚点 + 监测动作。
   产出2: outputs/hidden_shrinkers_calendar.json —— 2025-2030 聚合日历:
     每个数据事件影响多少县、能更新什么字段、决定力等级。
   锚点日历依据(不杜撰,全部为公开统计制度):
     - 每年: 公安户籍(县级可得,口径=户籍,仅佐证) | 部分省份年鉴公布分县常住(辽宁/黑龙江/山东已证实)→概率中
     - 2025: 全国1%人口抽样调查(小普查)——省级公布为主,分县大概率不公布→概率低
     - 2030: 第八次全国人口普查——分县实数,决定性
   纪律: 不预测任何人口数值;本台账只管"何时能拿到什么数据、拿到后先核对什么"。"""
import os,json,numpy as np,pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'

h=pd.read_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),encoding='utf-8-sig')
def tier(g):
    if g<=-10: return '重度'
    if g<=-3: return '中度'
    return '轻度'
h['risk_tier']=h['g_pct'].apply(tier)
# 资源型城市名单(与 county_diagnostic_feed.py 一致)
RESOURCE={'阜新','鹤岗','伊春','双鸭山','七台河','鸡西','大庆','焦作','平顶山','萍乡','新余','淄博','枣庄','包头','乌海','铜川','石嘴山','金昌','攀枝花','六盘水'}
h['province_clean']=h['province'].str.replace('省|市|自治区|回族|维吾尔|壮族|特别行政区','',regex=True)
h['resource_city']=h['city'].map(lambda c: any(k in str(c) for k in RESOURCE))
PROV_ANNUAL={'辽宁','黑龙江','山东'}   # 已证实省年鉴/第三方渠道可得分县常住的省份

def actions(r):
    a=[]
    a.append('现场核验五维(财政/组织/产权/连接/市场)——诊断当前为E5底账降级,核验后可细化T9/T6路径' if r.risk_tier=='重度' else '核验五维,确认是否触发红线3(禁梯度型)')
    if r.resource_city: a.append('资源枯竭型城市:核对 has_abandoned_industry=True → T6/T11 路径评估')
    if r.province_clean in PROV_ANNUAL: a.append('本省年鉴/渠道曾公布分县常住——每年核对一次最新常住锚点')
    a.append('每年核对公安户籍(仅户籍口径佐证,防混列)')
    if r.risk_tier=='重度': a.append('重度县优先:E5底账治理立即启动,冻结增量供地核查')
    return a

rows=[]
for r in h.itertuples():
    rows.append(dict(
        province=r.province, city=str(r.city).rstrip('市'), county=r.county,
        chg_wan_2010_2020=round(float(r.chg),2), county_decline_pct=round(float(r.g_pct),2),
        city_growth_pct=round(float(r.cg_pct),2), risk_tier=tier(r.g_pct),
        resource_city=r.resource_city,
        anchor_2010='verified', anchor_2020='verified',
        gap_2021_2024='blocked_no_county_data',
        next_partial_anchor='2025小普查(分县概率低)' if r.province not in PROV_ANNUAL else '2025小普查+年度省年鉴(概率中)',
        next_decisive_anchor='2030八普(分县实数,决定性)',
        diagnostic_status='E5降级(待现场核验)',
        monitoring_actions='; '.join(actions(r)),
    ))
led=pd.DataFrame(rows)
led['province_clean']=led['province'].str.replace('省|市|自治区|回族|维吾尔|壮族|特别行政区','',regex=True)
led_path=os.path.join(REPO,'panel','hidden_shrinkers_ledger.csv')
led.to_csv(led_path,index=False,encoding='utf-8-sig')

# 聚合日历
tier_counts=led['risk_tier'].value_counts().to_dict()
calendar=[
 {'year':'每年','event':'公安户籍(县级)','decisive':'低(仅户籍口径)','affected':len(led),'action':'混列防控:与最近普查锚点校验'},
 {'year':'每年(部分省)','event':'省年鉴分县常住(辽宁/黑龙江/山东等)','decisive':'中','affected':int((led.province_clean.isin(PROV_ANNUAL)).sum()),'action':'更新gap期锚点,重算风险分级'},
 {'year':'2025','event':'全国1%人口抽样调查(小普查)','decisive':'低-中(省级为主,分县大概率不公布)','affected':len(led),'action':'若获分县数据→全面复核514县方向;否则缺口延续'},
 {'year':'2026-2029','event':'年度公报+省年鉴(零散)','decisive':'低','affected':len(led),'action':'仅对重度县逐县跟踪'},
 {'year':'2030','event':'第八次全国人口普查','decisive':'决定性','affected':len(led),'action':'五县核对方向:延续收缩/企稳/反转——重分类全部514县'},
]
res={'date':'2026-12-12','n_counties':len(led),'risk_tier_counts':tier_counts,
 'resource_city_counties':int(led.resource_city.sum()),
 'provinces_top':led.groupby('province').size().sort_values(ascending=False).head(8).to_dict(),
 'calendar':calendar,
 'design':'per-county ledger + aggregated anchor calendar; NO population forecasts',
 'caveats':['2030八普为制度预期(普查条例每10年),实际以国务院公告为准',
  '监测动作引用诊断引擎当前状态(E5降级)——现场核验后按configs/county_intake覆盖']}
print(json.dumps({k:v for k,v in res.items() if k!='calendar'},ensure_ascii=False,indent=1))
print(json.dumps(calendar,ensure_ascii=False,indent=1))
json.dump(res,open(os.path.join(REPO,'outputs','hidden_shrinkers_calendar.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED',led_path,'+ outputs/hidden_shrinkers_calendar.json')

