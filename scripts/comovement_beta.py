# -*- coding: utf-8 -*-
"""房价联动性/β收敛(EMR 2025 通道的中国截面版,2026-12-11):
   数据:官方《中国统计年鉴》HTML 表 35城 2006-2011 住宅均价(verified,不插值)。
   三件事:
   (1) β收敛:g_c=lnP_2011-lnP_2006 ~ lnP_2006,HC0——高价城市是否向全国趋势回落(联动强度);
   (2) σ收敛:ln(P_c/P̄) 截面标准差 2006 vs 2011;
   (3) Bartik 第一阶段动态佐证:前定 2010 净迁入份额 s_c 是否预测 2006-2011 价格涨幅 g_c
       (s_c 为 2010 值,严格说与 g 的 2006-2011 窗口重叠——显式标注为"佐证性",非前定检验)。"""
import glob,os,json,csv,numpy as np,pandas as pd,openpyxl
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs')

def ols_hc0(X,y):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b
    XtXi=np.linalg.pinv(X.T@X); meat=sum(np.outer(X[i],X[i])*(r[i]**2) for i in range(len(y)))
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    return b,se,1-((r@r)/((y-y.mean())@(y-y.mean())))

pr=pd.read_csv(os.path.join(REPO,'panel','35city_2006_2021_panel_TEMPLATE_FILLED.csv'),encoding='utf-8-sig')
pr=pr[pr['price_data_status']=='verified_official_html'].dropna(subset=['residential_avg_price_yuan_m2'])
w=pr.pivot(index='city',columns='year',values='residential_avg_price_yuan_m2')
w=w[[c for c in [2006,2007,2008,2009,2010,2011] if c in w.columns]]
res={'n_cities':int(w.shape[0]),'years':[int(c) for c in w.columns]}
print('balanced?',w.notna().all(axis=1).sum(),'of',len(w),'cities complete')
w=w.dropna()

lnp=np.log(w.values); yrs=np.array(w.columns,float)
Pbar=lnp.mean(axis=0)                                   # 全国均值(35城)
g=lnp[:,-1]-lnp[:,0]; lnp0=lnp[:,0]                     # 2006→2011涨幅
b,se,r2=ols_hc0(np.column_stack([np.ones(len(g)),lnp0]),g)
res['beta_convergence']=dict(beta=round(float(b[1]),4),se=round(float(se[1]),4),
    t=round(float(b[1]/se[1]),2),R2=round(float(r2),2),n=int(len(g)),
    half_life_yrs=round(float(-np.log(2)/b[1]),1) if b[1]<0 else None)
dev=lnp-Pbar
res['sigma']=dict(s2006=round(float(dev[:,0].std(ddof=1)),4),s2011=round(float(dev[:,-1].std(ddof=1)),4),
    ratio=round(float(dev[:,-1].std(ddof=1)/dev[:,0].std(ddof=1)),3))
# 年度对全国的联动残差:每城对 ln(P_c/P̄) 的一阶自回归(6点,仅指示性)
ar=[]
for i in range(len(w)):
    x=dev[i,:-1]; y=dev[i,1:]
    if len(x)>=4 and x.std()>0:
        rho=float(np.polyfit(x,y,1)[0]); ar.append(rho)
res['ar1_rho_deviation']=dict(median=round(float(np.median(ar)),3),iqr=[round(float(np.percentile(ar,25)),3),round(float(np.percentile(ar,75)),3)],n=len(ar))
# Bartik 动态佐证
f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
wb=openpyxl.load_workbook(f,read_only=True,data_only=True); ws=wb['原始数据']; it=ws.iter_rows(values_only=True); next(it)
hk={}
for r in it:
    try: yr=int(r[0]); c=str(r[2]).replace('市','').strip()
    except: continue
    if r[15] not in (None,''): hk.setdefault(yr,{})[c]=float(r[15])
le={}
for r in csv.DictReader(open(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')):
    nm=r['city'][:-1] if r['city'].endswith('市') else r['city']
    try: le[nm]=float(r['popu_2010'])/1e4
    except: pass
m=[]
for c in w.index:
    if c in hk.get(2010,{}) and c in le: m.append((c,g[list(w.index).index(c)],hk[2010][c]/le[c]))
dm=pd.DataFrame(m,columns=['city','g','s'])
b2,se2,r22=ols_hc0(np.column_stack([np.ones(len(dm)),dm['s'].values]),dm['g'].values)
res['bartik_dynamic']={'g_on_s':dict(beta=round(float(b2[1]),3),se=round(float(se2[1]),3),t=round(float(b2[1]/se2[1]),2),R2=round(float(r22),2),n=int(len(dm))),
 'caveat':'s 为2010值与 g 的2006-2011窗口重叠,此为第一阶段动态佐证而非前定检验'}
print(json.dumps(res,ensure_ascii=False,indent=1))
out={'date':'2026-12-11','source':'官方《中国统计年鉴》HTML 35城 2006-2011 住宅均价(verified_official_html,不插值)',
 'design':'beta/sigma price convergence + AR(1) of deviation from national mean + Bartik dynamic corroboration','result':res}
json.dump(out,open(os.path.join(OUT,'comovement_beta.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/comovement_beta.json')
