# -*- coding: utf-8 -*-
"""Bartik 式工具变量第一步(2026-12-11):
   结构 = IMF 西班牙 WP (Bartik IV) 的中国语境最小落地。
   IV 逻辑:2010 普查净迁入份额 s_c = G2010/pop2010 是**前定**的历史迁入网络/需求存量;
   全国住房需求冲击(2010→2024 全国价格普涨) × 前定份额 = Bartik 暴露 z_c = s_c × ΔlnP_national。
   因 ΔlnP_national 对所有城市同值,z_c ∝ s_c —— 恰为"历史份额工具"。
   第一阶段:lnP_c ~ s_c (识别 s 是否预测后期价格);
   第二阶段:G_rate_latest ~ lnP,以 s 为工具,手工 2SLS。
   纪律:不插值;缺失留空;两阶段均城市级 HC0 稳健 SE;结论五态判定。"""
import glob,os,json,csv,numpy as np,pandas as pd,openpyxl
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs')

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
    try: le[nm]=(float(r['popu_2010'])/1e4,float(r['popu_2020'])/1e4)
    except: pass
pr=pd.read_csv(os.path.join(REPO,'panel','stats_gov_35city_html_parsed_wide.csv')).rename(columns={'Unnamed: 0':'city'})
pr.columns=[str(c) for c in pr.columns]
price10={row['city']:row['2010'] for _,row in pr.iterrows() if pd.notna(row.get('2010'))}

def ols_hc0(X,y):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b
    XtXi=np.linalg.pinv(X.T@X); meat=sum(np.outer(X[i],X[i])*(r[i]**2) for i in range(len(y)))
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    return b,se,r,1-((r@r)/((y-y.mean())@(y-y.mean())))

rows=[(c,price10[c],le[c][0],le[c][0]-hk[2010][c]) for c in price10 if c in hk.get(2010,{}) and c in le]
d=pd.DataFrame(rows,columns=['city','price10','pop10','G2010'])
d['s']=d['G2010']/d['pop10']            # 2010 前定净迁入份额
d['lnP']=np.log(d['price10'])
# 最新时点 G_rate(每城取最新年一行)
panel=pd.read_csv(os.path.join(REPO,'panel','netmigration_annual_panel.csv'),encoding='utf-8-sig')
lat=panel.sort_values('year').groupby('city').tail(1)[['city','year','G_rate']]
m=d.merge(lat,on='city',how='inner')

res={'n_census':int(len(d)),'n_iv_sample':int(len(m)),
     'iv_cities':sorted(m['city'].tolist())}
if len(m)>=15:
    X1=np.column_stack([np.ones(len(m)),m['s'].values])          # 第一阶段
    b1,se1,r1,r21=ols_hc0(X1,m['lnP'].values)
    res['first_stage']=dict(beta_s=round(float(b1[1]),3),se=round(float(se1[1]),3),
        t=round(float(b1[1]/se1[1]),2),F=round((b1[1]/se1[1])**2,1),R2=round(float(r21),2))
    X2=np.column_stack([np.ones(len(m)),b1[0]+b1[1]*m['s'].values])  # 拟合值
    b2,se2,r2,r22=ols_hc0(X2,m['G_rate'].values)
    res['second_stage_IV']=dict(beta_lnP=round(float(b2[1]),2),se=round(float(se2[1]),2),
        t=round(float(b2[1]/se2[1]),2),R2=round(float(r22),2))
    # 对照 OLS(同样本)
    Xo=np.column_stack([np.ones(len(m)),m['lnP'].values])
    bo,seo,_,ro=ols_hc0(Xo,m['G_rate'].values)
    res['OLS_same_sample']=dict(beta=round(float(bo[1]),2),se=round(float(seo[1]),2),t=round(float(bo[1]/seo[1]),2),R2=round(float(ro),2))
    verdict='通过' if (res['first_stage']['F']>=10 and abs(res['second_stage_IV']['t'])>=1.96) else ('未通过' if res['first_stage']['F']>=10 else '受阻/弱工具')
    res['verdict']=verdict
    print(json.dumps(res,ensure_ascii=False,indent=1))
out={'date':'2026-12-11','design':'Bartik/historical-share IV: instrument lnP_c with pre-determined 2010 net-inflow share s_c=G2010/pop2010 (share × common national housing demand shock)',
 'caveats':['单工具恰识别,排除性约束未检验(份额可能直接影响迁入偏好,违反排他)','这是 IV 路线的最小可行第一步,非最终因果估计'],
 'result':res}
json.dump(out,open(os.path.join(OUT,'bartik_iv_v1.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/bartik_iv_v1.json')
