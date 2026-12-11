# -*- coding: utf-8 -*-
"""Rent & Housing-Price Absolute Panel：校验器 + 回归脚手架 + n=6 中原租金试跑。
   原则：只用可追溯的真实绝对值；质量/覆盖分级；样本不足只报方向、不过度声称。"""
import pandas as pd, numpy as np, csv, json, hashlib, os
PANEL=os.path.join(os.path.dirname(__file__),'..','panel')
REQ=['city_code','city','year','month','rent_mean','rent_median','rent_sample_n','rent_type','residential_price','residential_sales','residential_area','data_source','data_quality','coverage']
ALLOW_Q={'original','estimated','interpolated'}
ALLOW_C={'all_city','core_area','district_sample','unknown'}

def validate(path):
    df=pd.read_csv(path)
    miss=[c for c in REQ if c not in df.columns]
    bad_q=set(df['data_quality'].dropna())-ALLOW_Q
    bad_c=set(df['coverage'].dropna())-ALLOW_C
    print(f"[validate] {os.path.basename(path)} cols_ok={not miss} n={len(df)} bad_quality={bad_q or 'none'} bad_coverage={bad_c or 'none'}")
    return df, (not miss and not bad_q and not bad_c)

def fe_reg(df, ycol, xcol, min_cities=30, min_years=6):
    """双向固定效应面板回归 y~x，城市FE+年份FE，HC0稳健SE。样本不足则拒绝下结论。"""
    g=df.dropna(subset=[ycol,xcol])
    if g['city'].nunique()<min_cities or g['year'].nunique()<min_years:
        return dict(ran=False, reason=f"样本不足(城市{g['city'].nunique()}/{min_cities}, 年{g['year'].nunique()}/{min_years})，仅脚手架待数据")
    y=g[ycol].values.astype(float)
    D=pd.concat([pd.get_dummies(g['city'],prefix='c',drop_first=True),pd.get_dummies(g['year'],prefix='y',drop_first=True)],axis=1).astype(float)
    X=np.column_stack([np.ones(len(g)),g[xcol].values.astype(float),D.values])
    b,_,_,_=np.linalg.lstsq(X,y,rcond=None); e=y-X@b; XtXinv=np.linalg.pinv(X.T@X)
    V=XtXinv@(X.T@np.diag(e**2))@X@XtXinv; se=np.sqrt(np.diag(V))
    t=b[1]/se[1]
    return dict(ran=True, coef=round(float(b[1]),4), se=round(float(se[1]),4), t=round(float(t),2),
                n=len(g), cities=int(g['city'].nunique()), years=int(g['year'].nunique()))

# ---- n=6 中原真实绝对租金(核心区,元/㎡·月) ----
rent,ok=validate(os.path.join(PANEL,'rent_only_pilot.csv'))
rent=rent[rent['rent_mean'].notna()].copy()
rent['rent_mean']=rent['rent_mean'].astype(float)
# 每城 rent 2010->2013 涨幅
rg=rent.sort_values('year').groupby('city').agg(r10=('rent_mean','first'),r13=('rent_mean','last'))
rg['rent_growth_pct']=(rg['r13']-rg['r10'])/rg['r10']*100
# leiii 城市 2010->2020 人口
pop={}
for r in csv.DictReader(open(os.path.join(PANEL,'..','..','census','census_city_2010-2020_v1.csv'),encoding='utf-8-sig')):
    try: pop[r['city']]=(float(r['popu_2020'])-float(r['popu_2010']))/float(r['popu_2010'])*100
    except: pass
rg['pop_growth_pct_10_20']=[pop.get(c+('市' if not c.endswith('市') else '')) for c in rg.index]
rg=rg.dropna()
print("\n[中原6城核心区租金 vs 人口] rent2010=%.1f→2013, 涨幅% 与 2010-2020人口增长%:")
print(rg[['rent_growth_pct','pop_growth_pct_10_20']].round(1).to_string())
corr=float(np.corrcoef(rg['rent_growth_pct'],rg['pop_growth_pct_10_20'])[0,1])
print(f"  n={len(rg)}  corr(租金涨幅, 人口增长)={corr:.3f}")
print("  解读：这6个是强流入一线/新一线，租金涨与人口增同向为正→在此样本是'需求拉动'而非'挤出'；核心区≠全域，n=6，仅示意，不作因果。")

# 脚手架就绪度
fut=fe_reg(pd.DataFrame({'city':[],'year':[],'rent_mean':[],'pop_outflow':[]}), 'pop_outflow','rent_mean')
print("\n[scaffold] 待真实面板就绪后自动跑双向FE:",fut["reason"] if not fut["ran"] else "ready")

out={"panel_valid":bool(ok),"pilot_n":int(len(rg)),"rent_growth_vs_pop_corr":round(corr,3),
     "pilot_cities":{r:{"rent_growth_pct":round(float(rg.loc[r,'rent_growth_pct']),1),"pop_growth_pct_10_20":round(float(rg.loc[r,'pop_growth_pct_10_20']),1)} for r in rg.index},
     "note":"中原6城核心区2010-2013绝对租金(元/㎡·月)；n=6、核心區口径、与全域不同；仅方向示意。regression脚手架就绪，待28城/294城绝对值面板。",
     "sha_pilot":hashlib.sha256(open(os.path.join(PANEL,'rent_only_pilot.csv'),'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(PANEL,'..','outputs','rent_panel_pilot.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED outputs/rent_panel_pilot.json")
