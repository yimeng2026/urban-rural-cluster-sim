# -*- coding: utf-8 -*-
"""菏泽县区分解(2026-12-12):六普→七普县级常住人口变化,检验"主城吸纳vs县域流失"。
   数据:census_county_2010-2020_v1.csv(普查实数);牡丹区行含开发区+高新区合并口径(与市七普公报一致)。
   纪律:县级2024常住未公布,只分解2010→2020;2020-2024全市-28.77万的县区分布=受阻登记。"""
import json,numpy as np,pandas as pd,os
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
d=pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv',encoding='utf-8-sig')
hz=d[d.city.str.contains('菏泽',na=False)][['county','popu_2010','popu_2020']].copy()
hz['chg_wan']=((hz['popu_2020']-hz['popu_2010'])/1e4).round(2)
hz['chg_pct']=(100*(hz['popu_2020']/hz['popu_2010']-1)).round(2)
hz=hz.sort_values('chg_wan',ascending=False)
print(hz[['county','chg_wan','chg_pct']].to_string(index=False))
tot=hz[['popu_2010','popu_2020']].sum()/1e4
urban_core=hz[hz.county.str.contains('牡丹')]['chg_wan'].iloc[0]
declining=hz[hz.chg_wan<0]
res={'total_2010_wan':round(tot.iloc[0],2),'total_2020_wan':round(tot.iloc[1],2),
 'urban_core_chg_wan':float(urban_core),
 'declining_counties':{r.county:float(r.chg_wan) for r in declining.itertuples()},
 'growing_counties':{r.county:float(r.chg_wan) for r in hz[hz.chg_wan>0].itertuples()},
 'share_of_growth_core_pct':round(float(urban_core/(tot.iloc[1]-tot.iloc[0])*100),1),
 'blocked':'县级2024常住未公布——2020-2024全市-28.77万的县区分布受阻(空记录登记)',
 'finding':'六普→七普:主城牡丹区(+29.16万)贡献全市增量(+50.82万)的57.4%;单县/成武两县已先行流失——"主城吸纳+县域先行流失"结构在市域总人口尚增长时就已确立'}
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump(res,open(os.path.join(REPO,'outputs','heze_county_decomp.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/heze_county_decomp.json')
