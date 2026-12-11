# -*- coding: utf-8 -*-
"""门禁+面板: 对用户/我录入的35城多年价表施加合理性门禁(区间+同比跳变),
   可疑单元格置空(not_loaded); 再以真实人口建 Y, 跑城市/双向FE, 聚类SE。"""
import csv,os,json,math,numpy as np,pandas as pd,hashlib
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
WIDE=os.path.join(REPO,'panel','stats_gov_35city_prices_wide.csv')
wide=pd.read_csv(WIDE)
years=[c for c in wide.columns if c not in ('城市',)]
# 门禁
gated=wide.copy(); flags=[]
for _,row in wide.iterrows():
    vals={y:row[y] for y in years if pd.notna(row[y])}
    if not vals: continue
    arr=np.array(list(vals.values()),dtype=float)
    med=np.median(arr)
    for y,v in vals.items():
        bad = (v<900 or v>30000) or (v<0.45*med or v>2.2*med)
        if bad: gated.loc[gated['城市']==row['城市'],y]=np.nan; flags.append((row['城市'],int(y),float(v)))
print("被门禁剔除的可疑单元格:",len(flags))
for f in flags[:15]: print("   ",f)

# 长表
recs=[]
for _,r in gated.iterrows():
    for y in years:
        if pd.notna(r[y]): recs.append(dict(city=r['城市'],year=int(y),price=float(r[y])))
panel=pd.DataFrame(recs)

# 人口
pop={}
for rr in csv.DictReader(open(os.path.join(REPO,'..','traffic','cityinfo.csv'),encoding='utf-8-sig')):
    nm=rr['cityname_chn'][:-1] if rr['cityname_chn'].endswith('市') else rr['cityname_chn']
    pop.setdefault(nm,{}).update({2000:float(rr['cpop2000'])*1e4,2010:float(rr['cpop2010'])*1e4})
for rr in csv.DictReader(open(os.path.join(REPO,'..','census','census_city_2010-2020_v1.csv'),encoding='utf-8-sig')):
    nm=rr['city'][:-1] if rr['city'].endswith('市') else rr['city']
    try: pop.setdefault(nm,{}).setdefault(2010,float(rr['popu_2010'])); pop[nm][2020]=float(rr['popu_2020'])
    except: pass
def Y(city,year):
    d=10*(year//10); p0=pop.get(city,{}).get(d); p1=pop.get(city,{}).get(d+10)
    return math.log(p1/p0) if (p0 and p1 and p0>0) else np.nan
panel['outcome_y']=[Y(c,y) for c,y in zip(panel.city,panel.year)]
panel['decade']=10*(panel.year//10)
u=panel.dropna(subset=['outcome_y'])
print(f"门禁后面板: 观测={len(u)} 城市={u.city.nunique()} 年={sorted(u.year.unique())}")

def clustered(X,y,g):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b; XtXi=np.linalg.pinv(X.T@X)
    meat=np.zeros((X.shape[1],)*2)
    for grp in np.unique(g):
        m=g==grp; s=X[m].T@r[m]; meat+=np.outer(s,s)
    se=np.sqrt(np.abs(np.diag(XtXi@meat@XtXi))); r2=1-(r@r)/((y-y.mean())@(y-y.mean())); return b,se,r2
u=u.copy(); u['lnp']=np.log(u['price']); y=u['outcome_y'].values; g=u['city'].values
res={}
b,se,r2=clustered(np.column_stack([np.ones(len(u)),u['lnp']]),y,g); res['pooled']=dict(beta=round(float(b[1]),4),se=round(float(se[1]),4),t=round(float(b[1]/se[1]),2),ci=[round(float(b[1]-1.96*se[1]),3),round(float(b[1]+1.96*se[1]),3)],R2=round(float(r2),3),n=len(u))
D=pd.get_dummies(u['city'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,u['lnp']]),y,g); res['cityFE']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],R2=round(float(r2),3),n=len(u))
P=pd.get_dummies(u['decade'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,P,u['lnp']]),y,g); res['twoWay']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],R2=round(float(r2),3),n=len(u))
for k,v in res.items(): print(f"  {k}: β={v['beta']:+.4f} se={v['se']:.4f} t={v['t']:.2f} CI{v['ci']} R2={v['R2']:.2f} n={v['n']}")

out={"gated_removed":len(flags),"gated_examples":flags[:12],"panel_obs":int(len(u)),"cities":int(u.city.nunique()),
     "years_kept":[int(x) for x in sorted(u.year.unique())],"models":res,
     "caveat":"官方年鉴HTML人工/结构录入经区间+同比跳变门禁;可疑单元格已置空不纳入。T=2个十年outcome(2000s/2010s),多年价仅增强X变异;β为关联非因果,城市聚类SE。",
     "sha_wide":hashlib.sha256(open(WIDE,'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','price_multiyear_gated.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
gated.to_csv(os.path.join(REPO,'panel','stats_gov_35city_prices_gated.csv'),index=False)
print("SAVED outputs/price_multiyear_gated.json + panel/stats_gov_35city_prices_gated.csv")
