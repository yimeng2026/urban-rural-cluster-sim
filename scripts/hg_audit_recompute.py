# -*- coding: utf-8 -*-
"""黄冈审计修正版(2000-2023, PDF原表) → 年度净迁移 G=常住-户籍 重算 + G增量动态。"""
import os,json,csv,numpy as np,pandas as pd,hashlib
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
d=pd.read_csv(os.path.join(REPO,'panel','huanggang_audited_2000_2023.csv'))
d=d.dropna(subset=['resident_population_wan','hukou_population_wan'])
d['G']=(d.resident_population_wan-d.hukou_population_wan).round(2)
d['G_rate']=(d.G/d.resident_population_wan*100).round(2)
d['census_base_jump']=((d.year==2010)|(d.year==2020)).astype(int)
d['dG']=d.G.diff().round(2)
d[['city','year','resident_population_wan','hukou_population_wan','G','G_rate','dG','census_base_jump']].to_csv(os.path.join(REPO,'panel','huanggang_netmigration_series.csv'),index=False)
d.to_csv(r'D:\黄冈净迁移_审计修正版_2000_2023.csv',index=False)
print(d[['year','resident_population_wan','hukou_population_wan','G','G_rate','dG','census_base_jump']].to_string(index=False))
n=d[d.census_base_jump==0]
print('\nG: 2000=%.1f → 2022=%.1f (深化 %.1f万); 中位=%.1f; 最深=%d年 %.1f万'%(
  d[d.year==2000].G.iloc[0], d[d.year==2022].G.iloc[0],
  d[d.year==2022].G.iloc[0]-d[d.year==2000].G.iloc[0], n.G.median(),
  int(d.loc[d.G.idxmin(),'year']), d.G.min()))
out={"city":"黄冈","years":int(len(d)),"span":"2000-2022",
 "audit":{"user_errors":[[2013,625.19,624.19],[2015,629.10,627.60]],
         "added_years":[2000,2001,2002,2003,2004,2005,2006],
         "hukou_crosscheck":"PDF年末总人口=图灵户籍列一致(2007=730.98)"},
 "G_2000":float(d[d.year==2000].G.iloc[0]),"G_2022":float(d[d.year==2022].G.iloc[0]),
 "median_G_nonjump":round(float(n.G.median()),1),"deepest_year":int(d.loc[d.G.idxmin(),'year']),"deepest_G":float(d.G.min()),
 "pattern":"2010六普与2020七普基准调整后,净流出缺口台阶式扩大(2009 -71.0 → 2011 -125.2 → 2021 -146.5)",
 "sha_audited":hashlib.sha256(open(os.path.join(REPO,'panel','huanggang_audited_2000_2023.csv'),'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','huanggang_audited.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/huanggang_audited.json')
