# -*- coding: utf-8 -*-
"""填充 35city_price_panel 的 outcome_y(真实人口结果)并跑弹性。
   Y 定义: 给定价格年 y, 取该十年(10*(y//10))的常住人口对数增长 ln(pop_end/pop_start)。
   人口: cityinfo(2000/2010, 万人)+ leiii(2020); 按 city_code 前4位/6位匹配。仅真实值,缺失留空不插值。"""
import csv,json,math,os,hashlib,numpy as np,pandas as pd
SRC=r'D:\35city_price_panel.csv'; REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
df=pd.read_csv(SRC)

# 人口字典: city_code(6位前4)→{2000,2010,2020}(人)
pop={}
for r in csv.DictReader(open(os.path.join(REPO,'..','traffic','cityinfo.csv'),encoding='utf-8-sig')):
    key=str(int(r['dzcode']))+ '00'
    pop.setdefault(key,{})[2000]=float(r['cpop2000'])*1e4; pop[key][2010]=float(r['cpop2010'])*1e4
for r in csv.DictReader(open(os.path.join(REPO,'..','census','census_city_2010-2020_v1.csv'),encoding='utf-8-sig')):
    key=str(r['city_code'])
    try: pop.setdefault(key,{})[2020]=float(r['popu_2020']); pop[key].setdefault(2010,float(r['popu_2010']))
    except: pass

def y_for(code,year):
    d=10*(int(year)//10); p0=pop.get(str(code),{}).get(d); p1=pop.get(str(code),{}).get(d+10)
    if p0 and p1 and p0>0: return math.log(p1/p0)
    return np.nan
df['outcome_y']=df.apply(lambda r: y_for(r['city_code'],r['year']),axis=1)

ver=df[df['residential_price_yuan_m2'].notna()]
usable=ver[ver['outcome_y'].notna()]
print("价格已录行:",len(ver)," 其中有Y可回归:",len(usable)," 覆盖年:",sorted(usable.year.unique()))

# 追加本仓 stats_gov_2010_35city(已核验) 作为 verified_official_2010 若原表缺
have2010=set(df[(df.year==2010)&(df.residential_price_yuan_m2.notna())]['city'])
extra=[]
for r in csv.DictReader(open(os.path.join(REPO,'panel','stats_gov_2010_35city.csv'),encoding='utf-8-sig')):
    if r['城市'] in have2010: continue
    code=df[df.city==r['城市']]['city_code'].iloc[0] if (df.city==r['城市']).any() else ''
    extra.append(dict(city=r['城市'],city_code=code,year=2010,residential_price_yuan_m2=float(r['住宅平均销售价格']),
        outcome_y=y_for(code,2010),record_status='verified_official_2010',
        source_url='https://www.stats.gov.cn/sj/ndsj/2011/html/F0543C.HTM',notes='统计局年鉴2011表5-43 住宅均价'))
full=pd.concat([df,pd.DataFrame(extra)],ignore_index=True) if extra else df
usable=full[(full.residential_price_yuan_m2.notna())&(full.outcome_y.notna())]
print("并入2010后可回归:",len(usable)," 城市:",usable.city.nunique())

# 弹性: ln-popgrowth ~ ln price, 城市FE + 十年FE, 城市聚类SE
def clustered(X,y,g):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b; XtXi=np.linalg.pinv(X.T@X)
    meat=np.zeros((X.shape[1],)*2)
    for grp in np.unique(g):
        m=g==grp; s=X[m].T@r[m]; meat+=np.outer(s,s)
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    r2=1-(r@r)/((y-y.mean())@(y-y.mean())); return b,se,r2
u=usable.copy(); u['lnp']=np.log(u['residential_price_yuan_m2']); u['dec']=10*(u.year//10)
y=u['outcome_y'].values; g=u['city'].values
res={}
b,se,r2=clustered(np.column_stack([np.ones(len(u)),u['lnp'].values]),y,g); res['pooled']=dict(beta=round(float(b[1]),4),se=round(float(se[1]),4),t=round(float(b[1]/se[1]),2),ci=[round(float(b[1]-1.96*se[1]),3),round(float(b[1]+1.96*se[1]),3)],R2=round(float(r2),3),n=len(u))
D=pd.get_dummies(u['city'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,u['lnp'].values]),y,g); res['cityFE']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],R2=round(float(r2),3),n=len(u))
P=pd.get_dummies(u['dec'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,P,u['lnp'].values]),y,g); res['twoWay']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],R2=round(float(r2),3),n=len(u))
for k,v in res.items(): print(f"  {k}: β={v['beta']:+.4f} se={v['se']:.4f} t={v['t']:.2f} CI{v['ci']} R2={v['R2']:.2f} n={v['n']}")

full.to_csv(os.path.join(REPO,'panel','35city_price_panel_filled.csv'),index=False)
full.to_csv(r'D:\35city_price_panel_filled.csv',index=False)
out={"source":"用户提供 35city_price_panel.csv + 本仓 2010 表",
 "loaded_status":full.record_status.value_counts().to_dict(),
 "regressable_obs":int(len(usable)),"cities":int(usable.city.nunique()),
 "outcome_y_definition":"ln(常住十年人口增长) 按价格所在十年; 真实人口(cityinfo+leiii),无插值",
 "results":res,
 "caveat":"仅2004&2010两年为全35城verified, 余为not_yet_loaded; T=2短面板→关联非因果。补齐2006-2021同口径价即可跑滞后/事件研究。",
 "sha_filled":hashlib.sha256(open(os.path.join(REPO,'panel','35city_price_panel_filled.csv'),'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','price_panel_filled_results.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED panel/35city_price_panel_filled.csv + outputs/price_panel_filled_results.json")
