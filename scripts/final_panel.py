# -*- coding: utf-8 -*-
import os,csv,json,math,numpy as np,pandas as pd,hashlib
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
CANON=['北京','天津','石家庄','太原','呼和浩特','沈阳','大连','长春','哈尔滨','上海','南京','杭州','宁波','合肥','福州','厦门','南昌','济南','青岛','郑州','武汉','长沙','广州','深圳','南宁','海口','重庆','成都','贵阳','昆明','西安','兰州','西宁','银川','乌鲁木齐']
CODE={'北京':'110000','天津':'120000','石家庄':'130100','太原':'140100','呼和浩特':'150100','沈阳':'210100','大连':'210200','长春':'220100','哈尔滨':'230100','上海':'310000','南京':'320100','杭州':'330100','宁波':'330200','合肥':'340100','福州':'350100','厦门':'350200','南昌':'360100','济南':'370100','青岛':'370200','郑州':'410100','武汉':'420100','长沙':'430100','广州':'440100','深圳':'440300','南宁':'450100','海口':'460100','重庆':'500000','成都':'510100','贵阳':'520100','昆明':'530100','西安':'610100','兰州':'620100','西宁':'630100','银川':'640100','乌鲁木齐':'650100'}
p2004={r['城市']:float(r['住宅平均销售价格']) for r in csv.DictReader(open(os.path.join(REPO,'panel','stats_gov_2004_35city.csv'),encoding='utf-8-sig'))}
htmlw=pd.read_csv(os.path.join(REPO,'panel','stats_gov_35city_html_parsed_wide.csv'))
htmlw=htmlw.rename(columns={'Unnamed: 0':'城市'})
prices={2004:p2004}
for y in [2006,2007,2008,2009,2010,2011]: prices[y]=dict(zip(htmlw['城市'],htmlw[str(y)]))
# 人口(常住) decade outcomes
pop={}
for rr in csv.DictReader(open(r'D:\_urbansim_work\traffic\cityinfo.csv',encoding='utf-8-sig')):
    nm=rr['cityname_chn'][:-1] if rr['cityname_chn'].endswith('市') else rr['cityname_chn']
    pop.setdefault(nm,{}).update({2000:float(rr['cpop2000'])*1e4,2010:float(rr['cpop2010'])*1e4})
for rr in csv.DictReader(open(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')):
    nm=rr['city'][:-1] if rr['city'].endswith('市') else rr['city']
    try: pop.setdefault(nm,{}).setdefault(2010,float(rr['popu_2010'])); pop[nm][2020]=float(rr['popu_2020'])
    except: pass
def Y(city,year):
    d=10*(year//10); a=pop.get(city,{}).get(d); b=pop.get(city,{}).get(d+10)
    return math.log(b/a) if(a and b and a>0) else np.nan
recs=[]
for y,dd in prices.items():
    for c in CANON:
        if dd.get(c) and dd[c]==dd[c]:
            recs.append(dict(city=c,year=y,price=float(dd[c]),outcome_y=Y(c,y)))
panel=pd.DataFrame(recs)
# 门禁
def gate(p):
    keep=[]; rm=0
    for c,g in p.groupby('city'):
        med=g['price'].median()
        for _,r in g.iterrows():
            bad=(r.price<900 or r.price>30000 or r.price<0.45*med or r.price>2.2*med)
            if bad: rm+=1
            else: keep.append(r)
    return pd.DataFrame(keep),rm
P,rm=gate(panel.dropna(subset=['outcome_y']).copy())
print(f"门禁剔除={rm} 保留={len(P)} 城市={P.city.nunique()} 年={sorted(P.year.unique())}")

def clustered(X,y,g):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b; XtXi=np.linalg.pinv(X.T@X); meat=np.zeros((X.shape[1],)*2)
    for grp in np.unique(g):
        m=g==grp; s=X[m].T@r[m]; meat+=np.outer(s,s)
    return b,np.sqrt(np.abs(np.diag(XtXi@meat@XtXi))),1-(r@r)/((y-y.mean())@(y-y.mean()))
P['lnp']=np.log(P['price']); y=P['outcome_y'].values; g=P['city'].values; P['dec']=10*(P.year//10); res={}
b,se,r2=clustered(np.column_stack([np.ones(len(P)),P['lnp']]),y,g); res['pooled']=dict(beta=round(float(b[1]),4),se=round(float(se[1]),4),t=round(float(b[1]/se[1]),2),ci=[round(float(b[1]-1.96*se[1]),3),round(float(b[1]+1.96*se[1]),3)],n=len(P))
D=pd.get_dummies(P['city'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,P['lnp']]),y,g); res['cityFE']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],n=len(P))
Pd=pd.get_dummies(P['dec'],drop_first=True).values.astype(float)
b,se,r2=clustered(np.column_stack([D,Pd,P['lnp']]),y,g); res['twoWay']=dict(beta=round(float(b[-1]),4),se=round(float(se[-1]),4),t=round(float(b[-1]/se[-1]),2),ci=[round(float(b[-1]-1.96*se[-1]),3),round(float(b[-1]+1.96*se[-1]),3)],n=len(P))
for k,v in res.items(): print(f"  {k}: β={v['beta']:+.4f} se={v['se']:.4f} t={v['t']:.2f} CI{v['ci']} n={v['n']}")

# 填充用户模板 price 列(verified years)
tpl=pd.read_csv(r'D:\35city_2006_2021_panel_template.csv',dtype=str)
def setp(row):
    y=int(row['year']); v=prices.get(y,{}).get(row['city'])
    if v and v==v and y in [2006,2007,2008,2009,2010,2011]:
        row['residential_avg_price_yuan_m2']=str(int(v)); row['price_data_status']='verified_official_html'; row['interpolation_flag']='no'
    return row
tpl=tpl.apply(setp,axis=1)
tpl.to_csv(r'D:\35city_2006_2021_panel_TEMPLATE_FILLED.csv',index=False)
tpl.to_csv(os.path.join(REPO,'panel','35city_2006_2021_panel_TEMPLATE_FILLED.csv'),index=False)
filled=int(tpl.residential_avg_price_yuan_m2.notna().sum())
print(f"模板已填房价单元格={filled}/560 (2006-2011×35);人口列仍空(数研Lab未交付,不编)")

out={"panel_obs":int(len(P)),"cities":int(P.city.nunique()),"years_kept":[int(x) for x in sorted(P.year.unique())],"gated_removed":int(rm),
     "models":res,"template_price_cells_filled":filled,
     "source":"官方年鉴HTML(2006-2011)程序化解析,匹配北京CNRDS样本全对; 2004 HTML",
     "caveat":"程序化解析(非人工)已验证; 但常住十年人口为粗Y,无户籍→非净迁移流量; Y仅2个十年,多年价增强X变异; β关联非因果,城市聚类SE。",
     "next":"补数研Lab常住+户籍(年度)→做G=常住-户籍的净占位差/真净迁移+滞后/事件研究=因果弹性。",
     "sha_parsed_wide":hashlib.sha256(open(os.path.join(REPO,'panel','stats_gov_35city_html_parsed_wide.csv'),'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','price_panel_FINAL.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED outputs/price_panel_FINAL.json + 填好的模板")
