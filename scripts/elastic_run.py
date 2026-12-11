# -*- coding: utf-8 -*-
"""两期城市面板弹性(真实官方绝对价 + 真实人口):
   ln(1+decade_pop_growth) = α_city + λ_period + β·ln(price_at_period_start) + ε，城市聚类SE。
   period1: 2000→2010, X=ln价2004;  period2: 2010→2020, X=ln价2010。
   Pooled / City-FE / Two-way(city+period) 三式。诚实: T=2 短面板, β 为关联非因果。"""
import csv,os,json,math,numpy as np,pandas as pd,hashlib
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
def price(fn):
    return {r['城市']:float(r['住宅平均销售价格']) for r in csv.DictReader(open(os.path.join(REPO,'panel',fn),encoding='utf-8-sig'))}
p04=price('stats_gov_2004_35city.csv'); p10=price('stats_gov_2010_35city.csv')
# population 2000/2010 from malin84 cityinfo (cpop万人); 2020 from leiii (人)
ci={}
for r in csv.DictReader(open(os.path.join(REPO,'..','traffic','cityinfo.csv'),encoding='utf-8-sig')):
    nm=r['cityname_chn'][:-1] if r['cityname_chn'].endswith('市') else r['cityname_chn']
    ci[nm]=(float(r['cpop2000'])*1e4,float(r['cpop2010'])*1e4)
pop20={}
for r in csv.DictReader(open(os.path.join(REPO,'..','census','census_city_2010-2020_v1.csv'),encoding='utf-8-sig')):
    nm=r['city'][:-1] if r['city'].endswith('市') else r['city']
    try: pop20[nm]=float(r['popu_2020'])
    except: pass

rows=[]
for c in p10:
    if c in ci and ci[c][0]>0 and ci[c][1]>0:
        g1=(ci[c][1]-ci[c][0])/ci[c][0]
        rows.append(dict(city=c,period=2000,Y=math.log(1+g1),lnp=math.log(p04[c]) if p04.get(c) else np.nan))
    if c in ci and c in pop20:
        g2=(pop20[c]-ci[c][1])/ci[c][1]
        rows.append(dict(city=c,period=2010,Y=math.log(1+g2),lnp=math.log(p10[c])))
df=pd.DataFrame(rows).dropna()
print("面板观测:",len(df)," 城市:",df['city'].nunique()," 期:",sorted(df['period'].unique()))

def clustered(X,y,groups):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b; XtXi=np.linalg.pinv(X.T@X)
    meat=np.zeros((X.shape[1],)*2)
    for g in np.unique(groups):
        m=groups==g; s=X[m].T@r[m]; meat+=np.outer(s,s)
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    r2=1-(r@r)/((y-y.mean())@(y-y.mean())); return b,se,r2
y=df['Y'].values; grp=df['city'].values
def report(name,X,beta_idx):
    b,se,r2=clustered(X,y,grp)
    beta=b[beta_idx]; s=se[beta_idx]; t=beta/s if s>1e-9 else np.nan
    d=dict(beta=round(float(beta),3),se_cluster=round(float(s),3),t=round(float(t),2),
           ci95=[round(float(beta-1.96*s),3),round(float(beta+1.96*s),3)],
           R2=round(float(r2),3),sig5=bool(abs(t)>1.96))
    print(f"{name:12s} β_lnPrice={d['beta']:+.3f} se={d['se_cluster']:.3f} t={d['t']:.2f} CI{d['ci95']} R2={d['R2']:.2f} sig={d['sig5']}")
    return d
res={}
res['pooled']=report('Pooled',np.column_stack([np.ones(len(df)),df['lnp'].values]),1)
D=pd.get_dummies(df['city'],drop_first=True).values.astype(float)
res['cityFE']=report('CityFE',np.column_stack([D,df['lnp'].values]),D.shape[1])
P=pd.get_dummies(df['period'],drop_first=True).values.astype(float)
res['twoWayFE']=report('Two-way',np.column_stack([D,P,df['lnp'].values]),D.shape[1]+P.shape[1])
print("注: 两期(T=2)短面板, β 为关联非因果; 需2006-2021多年同口径价+净迁移序列才能做滞后/事件研究定因果。")
out={"Y":"ln(1+常住十年人口增长)","X":"ln(期初住宅均价 元/㎡, 官方年鉴)","obs":int(len(df)),"cities":int(df['city'].nunique()),
     "models":res,"caveat":"真实官方绝对价(2004/2010)+真实人口, T=2短面板/近截面, 城市聚类SE, 非因果。",
     "data_sources":{"price2004":"国家统计局·年鉴2005表6-39","price2010":"年鉴2011表5-43","pop2000-2010":"malin84 cityinfo","pop2020":"leiii/census"},
     "sha2004":hashlib.sha256(open(os.path.join(REPO,'panel','stats_gov_2004_35city.csv'),'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','price_elasticity.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED outputs/price_elasticity.json")
