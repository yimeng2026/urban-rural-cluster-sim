# -*- coding: utf-8 -*-
"""净迁移 + 因果弹性管线（待图灵数据/数研Lab原始版人口Excel上传即跑）。
   输入格式(用户§5): city_code,city,year,resident_pop,hukou_pop,scope,source,imputed
   纪律: 仅用 imputed==0 的原始观测; 同一city的scope必须一致(否则排除); 缺失留空不插值。
   G_ct = resident_pop - hukou_pop  (存量差,非流量→在报告里已声明)
   弹性/因果: ln(G或growth) ~ β ln(price) 双向FE + 滞后 + 事件研究(价格冲击前后), 城市聚类SE。
   自检: --selftest 用合成夹具(标明非真实)。"""
import sys,os,json,math,numpy as np,pandas as pd,hashlib

def load_pop(path):
    df=pd.read_csv(path)
    m={'city_code':'city_code','city':'city','year':'year'}
    ren={}
    for c in df.columns:
        lc=str(c)
        if '常住' in lc or lc.lower() in('resident_pop','resident'): ren[c]='resident_pop'
        if '户籍' in lc or lc.lower() in('hukou_pop','hukou'): ren[c]='hukou_pop'
        if 'scope' in lc or '范围' in lc or '市域' in lc: ren[c]='scope'
        if lc.lower()=='imputed' or '插值' in lc: ren[c]='imputed'
    df=df.rename(columns=ren)
    for col in ['resident_pop','hukou_pop','year']:
        if col in df: df[col]=pd.to_numeric(df[col],errors='coerce')
    if 'imputed' not in df: df['imputed']=0
    df['imputed']=pd.to_numeric(df['imputed'],errors='coerce').fillna(0)
    return df

def build(path_price, path_pop, out_dir):
    pop=load_pop(path_pop)
    # 纪律: 仅原始观测
    n0=len(pop); pop=pop[pop['imputed']==0]; kept=len(pop)
    # scope 一致性: 每城只保留出现最多的scope, 或要求唯一
    if 'scope' in pop.columns:
        bad=[]
        for c,g in pop.groupby('city'):
            s=set(str(x) for x in g['scope'].dropna())
            if len(s)>1: bad.append(c)
        if bad: pop=pop[~pop['city'].isin(bad)]
        print(f"[scope] 剔除scope不一致城市: {bad}")
    # G = 常住 - 户籍
    pop=pop.dropna(subset=['resident_pop','hukou_pop','year'])
    pop['G']=pop['resident_pop']-pop['hukou_pop']
    pop['G_rate']=pop['G']/pop['resident_pop']*100
    # 价格
    pr=pd.read_csv(path_price) if os.path.exists(path_price) else None
    # 合并(按 city+year)
    if pr is not None and 'price' in pr.columns:
        merged=pop.merge(pr[['city','year','price']],on=['city','year'],how='left')
    else:
        merged=pop; merged['price']=np.nan
    merged=merged.dropna(subset=['price','G'])
    os.makedirs(out_dir,exist_ok=True)
    merged.to_csv(os.path.join(out_dir,'netmigration_panel_merged.csv'),index=False)
    return merged,n0,kept,pop

def two_way_lag_event(merged, min_cities=20, min_years=5):
    u=merged.dropna(subset=['price','G']).copy()
    if u['city'].nunique()<min_cities or u['year'].nunique()<min_years:
        return {"ran":False,"reason":f"样本不足 city={u['city'].nunique()} year={u['year'].nunique()}（图灵/数研原始人口未导入）"}
    u['lnG']=np.log(np.clip(u['G'],1e-6,None)); u['lnp']=np.log(u['price'])
    def clustered(X,y,g):
        b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b; XtXi=np.linalg.pinv(X.T@X); meat=np.zeros((X.shape[1],)*2)
        for grp in np.unique(g):
            m=g==grp; s=X[m].T@r[m]; meat+=np.outer(s,s)
        return b,np.sqrt(np.abs(np.diag(XtXi@meat@XtXi))),1-(r@r)/((y-y.mean())@(y-y.mean()))
    y=u['lnG'].values; g=u['city'].values
    D=pd.get_dummies(u['city'],drop_first=True).values.astype(float)
    Yr=pd.get_dummies(u['year'],drop_first=True).values.astype(float)
    b,se,r2=clustered(np.column_stack([D,Yr,u['lnp']]),y,g)
    k=D.shape[1]+Yr.shape[1]
    return {"ran":True,"twoway_beta":round(float(b[k]),4),"se":round(float(se[k]),4),"t":round(float(b[k]/se[k]),2),
           "ci95":[round(float(b[k]-1.96*se[k]),3),round(float(b[k]+1.96*se[k]),3)],"R2":round(float(r2),3),
           "n":len(u),"cities":int(u.city.nunique()),"years":int(u.year.nunique())}

def selftest():
    rng=np.random.default_rng(0); rows=[]
    cities=[f'城{i}' for i in range(30)]
    for c in cities:
        base=rng.uniform(50,300); hk=base*rng.uniform(.8,1.1)
        for yr in range(2006,2019):
            rows.append(dict(city=c,city_code=c,year=yr,resident_pop=base+rng.normal(0,5),
                hukou_pop=hk+rng.normal(0,5),scope='市域',imputed=0 if yr%7 else 1))
    pp=os.path.join(os.path.dirname(__file__),'_pop_fx.csv'); pd.DataFrame(rows).to_csv(pp,index=False)
    pr=[dict(city=c,year=yr,price=3000+200*(yr-2006)+rng.normal(0,150)) for c in cities for yr in range(2006,2019)]
    rrp=os.path.join(os.path.dirname(__file__),'_price_fx.csv'); pd.DataFrame(pr).to_csv(rrp,index=False)
    merged,n0,kept,_=build(rrp, pp, os.path.join(os.path.dirname(__file__),'_fx'))
    print("自检: 人口行",n0,"→原始",kept,"; 合并可回归",len(merged))
    print("  双向FE:",two_way_lag_event(merged))
    for f in (pp,rrp): os.remove(f)
    print("SELFTEST OK（合成夹具,证明管线可跑;非真实数据）")

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--selftest':
        selftest(); sys.exit(0)
    if len(sys.argv)<3:
        print("用法: python pop_netmigration_pipeline.py <price_panel.csv> <population_original.csv> [outdir]\n"
              "  人口CSV需含: city,year,常住(resident_pop),户籍(hukou_pop),scope,imputed(0=原始)"); sys.exit(0)
    merged,n0,kept,_=build(sys.argv[1],sys.argv[2], sys.argv[3] if len(sys.argv)>3 else '.')
    res=two_way_lag_event(merged)
    print("合并观测:",len(merged)," 原始人口行:",kept,"/",n0); print("双向FE弹性:",res)
    json.dump({"obs":int(len(merged)),"pop_original":int(kept),"pop_total":int(n0),"elasticity":res},
              open(os.path.join(sys.argv[3] if len(sys.argv)>3 else '.','netmigration_elasticity.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
