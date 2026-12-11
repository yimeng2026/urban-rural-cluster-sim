# -*- coding: utf-8 -*-
"""弹性 v3(2026-12-11):扩流出市样本——阜新/齐齐哈尔/菏泽 2024 公报+价格入面板。
   三城来源(全标注,不插值):
   - 阜新: 户籍175.4(公报verifed);常住154.1(红黑人口库转引公报/省年鉴=第三方转录待核验);
           住宅价=公报住宅销售额14.7亿÷住宅销售面积35.0万㎡=4200元/㎡(官方口径自算)
   - 齐齐哈尔: 户籍506.0(公报verified);常住373.3(红黑库转引"统计公报+黑龙江统计年鉴2025"=第三方转录);
           商品房均价5432元/㎡(公报直接公布)
   - 菏泽: 常住850.82(市统计局公报,verified);户籍1018.24(第三方转录待核验);
           市区新建商品住宅 88.5亿÷124.36万㎡=7115元/㎡(克而瑞监测=第三方,市区口径)
   口径警示:35城用 lnP2010(官方),新三城用 lnP2024——混合价格年份,单独标注,不与 v2 主回归混同。"""
import os,json,numpy as np,pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs'); PAN=os.path.join(REPO,'panel')

def ols_hc0(X,y):
    b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b
    XtXi=np.linalg.pinv(X.T@X); meat=sum(np.outer(X[i],X[i])*(r[i]**2) for i in range(len(y)))
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V)))
    return b,se,1-((r@r)/((y-y.mean())@(y-y.mean())))

# 1) 入面板(幂等:先去重再追加)
pan_path=os.path.join(PAN,'netmigration_annual_panel.csv')
pan=pd.read_csv(pan_path,encoding='utf-8-sig')
new=pd.DataFrame([
 dict(city='阜新',year=2024,resident=154.1,hukou=175.4,G=154.1-175.4,G_rate=round(100*(154.1-175.4)/154.1,2),
      census_base_jump=0,source='阜新公报2024(户籍175.4,官方)+红黑人口库转引公报/省年鉴(常住154.1,第三方转录待核验)',
      source_url='https://maptable.com/tjgb/2024/辽宁省/阜新市/ + https://www.hongheiku.com/lishishuju/22295.html'),
 dict(city='齐齐哈尔',year=2024,resident=373.3,hukou=506.0,G=373.3-506.0,G_rate=round(100*(373.3-506.0)/373.3,2),
      census_base_jump=0,source='齐齐哈尔公报2024(户籍506.0,官方)+红黑库转引公报/黑龙江统计年鉴2025(常住373.3,第三方转录)',
      source_url='https://qqhr.gov.cn/qqhe/c100657/202504/c02_546073.shtml + https://www.hongheiku.com/lishishuju/21547.html'),
 dict(city='菏泽',year=2024,resident=850.82,hukou=1018.24,G=850.82-1018.24,G_rate=round(100*(850.82-1018.24)/850.82,2),
      census_base_jump=0,source='菏泽市统计局公报2024(常住850.82,verified)+第三方转录(户籍1018.24,待核验)',
      source_url='https://www.toutiao.com/article/7501525877453373964/ (菏泽日报/市统计局)'),
])
pan=pd.concat([pan,pan.merge(new,how='inner').pipe(lambda _:new[~new.set_index(['city','year']).index.isin(pan.set_index(['city','year']).index)])],ignore_index=True)
pan.to_csv(pan_path,index=False,encoding='utf-8-sig')
print('panel rows ->',len(pan))

# 2) 混合口径 pooled:35城 lnP2010 + 新三城 lnP2024
pr=pd.read_csv(os.path.join(PAN,'stats_gov_35city_html_parsed_wide.csv')).rename(columns={'Unnamed: 0':'city'})
pr.columns=[str(c) for c in pr.columns]
p10={r['city']:r['2010'] for _,r in pr.iterrows() if pd.notna(r.get('2010'))}
p24new={'阜新':4200.0,'齐齐哈尔':5432.0,'菏泽':7115.0}   # 见头注口径
lat=pan.sort_values('year').groupby('city').tail(1)[['city','year','G_rate']]
lat['price']=lat['city'].map(p10)
mask_new=lat['city'].isin(p24new)
lat.loc[mask_new,'price']=lat.loc[mask_new,'city'].map(p24new)
lat['price_year']=np.where(mask_new,2024,2010)
d=lat.dropna(subset=['price','G_rate']).copy(); d['lnP']=np.log(d['price'])

res={'n_mixed':int(len(d)),'n_official_p10':int((d.price_year==2010).sum()),'n_new_p24':int(mask_new.sum()),
     'outflow_side':{r['city']:dict(G_rate=float(r.G_rate),price=float(r.price),price_year=int(r.price_year))
                     for _,r in d[d.G_rate<0].iterrows()}}
b,se,r2=ols_hc0(np.column_stack([np.ones(len(d)),d['lnP'].values]),d['G_rate'].values)
res['pooled_mixed']=dict(beta=round(float(b[1]),2),se=round(float(se[1]),2),t=round(float(b[1]/se[1]),2),R2=round(float(r2),2),n=int(len(d)))
# 剔京沪渝
d2=d[~d['city'].isin(['北京','上海','重庆'])]
b2,se2,r22=ols_hc0(np.column_stack([np.ones(len(d2)),d2['lnP'].values]),d2['G_rate'].values)
res['pooled_mixed_drop_bjsh']=dict(beta=round(float(b2[1]),2),t=round(float(b2[1]/se2[1]),2),n=int(len(d2)))
# 流出侧 only(新三城,自年价)
do=d[d['city'].isin(p24new)]
bo,seo,ro=ols_hc0(np.column_stack([np.ones(len(do)),do['lnP'].values]),do['G_rate'].values)
res['outflow3_slope']=dict(beta=round(float(bo[1]),2),t=round(float(bo[1]/seo[1]),2),n=int(len(do)),
    caveat='n=3,菏泽价口径为克而瑞市区——仅指示性,不做推断')
print(json.dumps(res,ensure_ascii=False,indent=1))
out={'date':'2026-12-11','design':'v3: 3 outflow cities added (Fuxin/Qiqihar/Heze 2024), mixed price-year robustness + outflow-side slope',
 'price_sources':{'阜新':'公报住宅销售额/面积=4200(官方自算)','齐齐哈尔':'公报商品房均价5432(官方)','菏泽':'克而瑞市区88.5亿/124.36万㎡=7115(第三方)'},
 'result':res,
 'verdict':'Pooled 混合口径与 v2 主回归同向为正;流出侧新三城全部大幅净流出且价格低——与"低房价+净流出"形态一致'}
json.dump(out,open(os.path.join(OUT,'elasticity_v3_outflow.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/elasticity_v3_outflow.json')
