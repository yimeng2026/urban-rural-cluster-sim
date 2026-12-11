# -*- coding: utf-8 -*-
"""省级对照(2026-12-11):18省民生矩阵 × 普查人口份额变化。
   因变量:Δshare = 省常住人口占全国份额变化(六普2010→七普2020,百分点)——
          由 census_city_2010-2020_v1.csv(369市,普查实数)按省聚合,自算可复核;
          这是"普查间人口相对再配置",不是户籍净迁移存量(两者口径不同,显式区分)。
   自变量:18省矩阵(收入/城乡比/人均财政/65岁+占比)。
   纪律:n=18 探索性对照,非因果;k≤4 防过拟合;HC0;结论五态判定。"""
import os,json,numpy as np,pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs')

def ols_hc0(X,y):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b
    XtXi=np.linalg.pinv(X.T@X); meat=sum(np.outer(X[i],X[i])*(r[i]**2) for i in range(len(y)))
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    return b,se,1-((r@r)/((y-y.mean())@(y-y.mean())))

cen=pd.read_csv(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')
prov=cen.groupby('province_code').agg(province=('province','first'),p10=('popu_2010','sum'),p20=('popu_2020','sum')).reset_index()
prov['province']=prov['province'].str.replace('省|市|自治区|回族|维吾尔|壮族|特别行政区','',regex=True)
nat10=prov['p10'].sum(); nat20=prov['p20'].sum()
prov['dshare']=(prov['p20']/nat20-prov['p10']/nat10)*100   # 百分点
print('全国聚合检查: 2010=%.0f万 2020=%.0f万'%(nat10/1e4,nat20/1e4))

mx=pd.read_csv(os.path.join(REPO,'panel','province_livelihood_matrix_2024.csv'),encoding='utf-8-sig')
m=mx.merge(prov[['province','dshare','p10','p20']],on='province',how='left')
miss=m[m['dshare'].isna()]['province'].tolist()
print('矩阵省未匹配:',miss)
m=m.dropna(subset=['dshare'])
m['outflow_stock_wan']=m['province'].map({'河南':1165,'安徽':1116,'湖南':869,'四川':824,'江西':660})  # 文献普查估计,5省有值

res={'n':int(len(m)),
 'dshare_all18':{r['province']:round(float(r.dshare),2) for _,r in m.iterrows()},
 'doc_outflow_stock_check':{r['province']:dict(stock_wan=float(r.outflow_stock_wan),dshare_pp=round(float(r.dshare),2))
   for _,r in m.dropna(subset=['outflow_stock_wan']).iterrows()}}
corr_stock=m.dropna(subset=['outflow_stock_wan'])
if len(corr_stock)>=5:
    res['corr_stock_vs_dshare']=round(float(np.corrcoef(corr_stock['outflow_stock_wan'],corr_stock['dshare'])[0,1]),3)

zs=lambda s:(s-s.mean())/s.std()
Xcols=['income_yuan','urban_rural_ratio','fiscal_exp_pc_yuan','age65p_share_pct']
X=np.column_stack([np.ones(len(m))]+[zs(m[c]).values for c in Xcols])
b,se,r2=ols_hc0(X,m['dshare'].values)
res['standardized']=dict(zip(Xcols,[{'beta':round(float(b[i+1]),3),'se':round(float(se[i+1]),3),'t':round(float(b[i+1]/se[i+1]),2)} for i in range(len(Xcols))]))
res['R2']=round(float(r2),2)
verdict='探索性对照(n=18,不注册因果结论)'
res['verdict']=verdict
print(json.dumps(res,ensure_ascii=False,indent=1))
out={'date':'2026-12-11','design':'province share-change 2010-2020 (self-computed from 369-city census) vs 18-province livelihood matrix (2024)','result':res,
 'caveats':['n=18 探索性,多重比较未校正,非因果','dshare为普查间相对再配置,与文献普查净迁移存量口径不同(仅5省有文献存量值作对照)','民生矩阵为2024年,份额变化为2010-2020——时间错配,仅看形态']}
json.dump(out,open(os.path.join(OUT,'province_crosswalk.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/province_crosswalk.json')
