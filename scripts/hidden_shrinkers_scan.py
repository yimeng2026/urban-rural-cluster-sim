# -*- coding: utf-8 -*-
"""隐藏收缩县扫描(2026-12-12):市域常住人口增长、但县域人口下降的县(六普→七普普查实数)。
   定义: city_growth_pct>0 且 county_growth_pct<0 → hidden_shrinker。
   另列: rising_with_city(市县同增)、double_decline(市县双降)。
   纪律: 普查实数,不含插补;区划变动县(2010/2020口径跳变>50%)显式排除。"""
import json,numpy as np,pandas as pd,os
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
d=pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv',encoding='utf-8-sig')
d=d.dropna(subset=['popu_2010','popu_2020'])
d=d[(d.popu_2010>0)]
d['chg']=(d['popu_2020']-d['popu_2010'])/1e4
d['g_pct']=100*(d['popu_2020']/d['popu_2010']-1)
# 市域聚合
city=d.groupby(['city_code','city']).agg(p10=('popu_2010','sum'),p20=('popu_2020','sum')).reset_index()
city['cg_pct']=100*(city.p20/city.p10-1)
m=d.merge(city[['city_code','cg_pct']],on='city_code')
# 区划跳变代理排除: 县增速超±60%(县级十年变动极少超过此值,多为区划调整)
mm=m[(m.g_pct>-60)&(m.g_pct<60)]
hidden=mm[(mm.cg_pct>0)&(mm.g_pct<0)]
double=mm[(mm.cg_pct<0)&(mm.g_pct<0)]
rising=mm[(mm.cg_pct>0)&(mm.g_pct>0)]
res={'n_counties_evaluated':int(len(mm)),
 'n_hidden_shrinkers':int(len(hidden)),'hidden_share_pct':round(100*len(hidden)/len(mm),1),
 'n_double_decline':int(len(double)),'n_rising_with_city':int(len(rising)),
 'hidden_by_city_top':hidden.groupby('city').agg(n=('county','count'),sum_chg_wan=('chg','sum')).sort_values('sum_chg_wan').head(12).round(2).reset_index().to_dict('records'),
 'hidden_worst20':hidden.nsmallest(20,'chg')[['city','county','chg','g_pct','cg_pct']].round(2).to_dict('records'),
 'median_hidden_decline_pct':round(float(hidden.g_pct.median()),2),
 'caveat':'区划跳变代理排除±60%;县级边界变动未逐一核对'}
print(json.dumps({k:v for k,v in res.items() if k!='hidden_worst20'},ensure_ascii=False,indent=1))
print('\n最严重20县:')
for r in res['hidden_worst20']: print(' %(city)s %(county)s %(chg).1f万 (%(g_pct).1f%%) 市域%(cg_pct).1f%%'%r)
json.dump(res,open(os.path.join(REPO,'outputs','hidden_shrinkers_scan.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
hidden.to_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),index=False,encoding='utf-8-sig')
print('SAVED outputs/hidden_shrinkers_scan.json + hidden_shrinkers_full.csv')
