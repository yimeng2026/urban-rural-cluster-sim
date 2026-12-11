# -*- coding: utf-8 -*-
import sys,os,json,csv,numpy as np,pandas as pd,hashlib,time
sys.path.insert(0,os.path.join(os.path.dirname(__file__)))
from panel_ingest import ingest
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
src=os.path.join(REPO,'panel','stats_gov_2010_35city.csv')
rep=ingest(src, os.path.join(REPO,'panel'))
cl=pd.read_csv(os.path.join(REPO,'panel','panel_abs_clean.csv'))
# 人口增长 2010-2020 (leiii)
pop={}
for r in csv.DictReader(open(os.path.join(REPO,'..','census','census_city_2010-2020_v1.csv'),encoding='utf-8-sig')):
    try: pop[r['city'][:-1] if r['city'].endswith('市') else r['city']]=(float(r['popu_2020'])-float(r['popu_2010']))/float(r['popu_2010'])*100
    except: pass
cl['key']=cl['city'].astype(str).str.replace('市','').str.strip()
cl['pop_growth']=cl['key'].map(pop)
m=cl.dropna(subset=['residential_price_computed','pop_growth'])
p=m['residential_price_computed'].values; g=m['pop_growth'].values
corr=float(np.corrcoef(p,g)[0,1])
# log price vs growth
lp=np.log(p)
def ols(y,x):
    X=np.column_stack([np.ones(len(x)),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]; pred=X@b
    r2=1-((y-pred)**2).sum()/((y-y.mean())**2).sum(); return b,r2
b1,r21=ols(g,p); b2,r22=ols(g,lp)
print(f"[官方绝对价 2010 × 人口增长 2010-20  n={len(m)}]")
print(f"  corr(绝对价, 人口增长)={corr:.3f}   回归价~g R2={r21:.3f}   log价~g R2={r22:.3f}  coef_log={b2[1]:.3f}")
print(f"  价区间 {p.min():.0f}-{p.max():.0f} 元/㎡, 中位 {np.median(p):.0f}")
print(f"  样例: ", [(r['city'],int(r['residential_price_computed']),round(r['pop_growth'],1)) for _,r in m.head(6).iterrows()])
out={"source":"国家统计局·中国统计年鉴2011 表5-43(35个大中城市) 住宅平均销售价格(元/㎡)",
     "n":int(len(m)),"price_min":float(p.min()),"price_max":float(p.max()),"price_median":float(np.median(p)),
     "corr_absprice_vs_popgrowth_2010_2020":round(corr,3),"R2_price":round(float(r21),3),"R2_logprice":round(float(r22),3),
     "coef_logprice_on_growth":round(float(b2[1]),3),
     "ingest":rep,
     "caveat":"单年(2010)横截面·全市35大中城市口径；价格与2010-2020人口增长的相关，非因果、非滞后面板。多年面板需按同一表逐年抓(已证可达)。",
     "sha_src":hashlib.sha256(open(src,'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','abs_price_pop.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED outputs/abs_price_pop.json")
