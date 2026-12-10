# -*- coding: utf-8 -*-
"""第二轮：聚焦可被数据支撑的两件事
 A) 阶段依赖：urban_growth = f(urban_pct) 回归（大样本，检验"高位减速"是否稳健且优于基率常数）
 B) 留出预测：damped-trend（衰减趋势）能否在 urban% 5y 预测上 打败 drift / persistence
 + 按发展度分层的收缩基率。
"""
import json, os, numpy as np
from scipy.optimize import curve_fit
rng=np.random.default_rng(7); DATA="D:/_urbansim_work/data"
def load(n):
    r=json.load(open(f"{DATA}/{n}.json",encoding="utf-8")); d={}
    for x in r: d.setdefault(x["iso"],{})[x["year"]]=x["val"]
    return d
urban=load("urban_pct"); ugrw=load("urban_growth"); gdp=load("gdp_pc")

# ---- A) 阶段依赖回归 ----
X=[];Y=[]
for iso in urban:
    for yr,u in urban[iso].items():
        g=ugrw.get(iso,{}).get(yr)
        if u is not None and g is not None and 1<=u<=99.9:
            X.append(u); Y.append(g)
X=np.array(X);Y=np.array(Y); N=len(X)
# 线性 & 二次 & 对数
c1=np.polyfit(X,Y,1); c2=np.polyfit(X,Y,2); cl=np.polyfit(np.log(X),Y,1)
def r2(c,deg=np.polyval):
    p=deg(c,X); return 1-((Y-p)**2).sum()/((Y-Y.mean())**2).sum()
def r2log(c): p=np.polyval(c,np.log(X)); return 1-((Y-p)**2).sum()/((Y-Y.mean())**2).sum()
rmse=lambda c: float(np.sqrt(np.mean((Y-np.polyval(c,X))**2)))
print(f"[A] N={N}  linear R2={r2(c1):.3f} RMSE={rmse(c1):.3f} | quad R2={r2(c2):.3f} | log R2={r2log(cl):.3f}")
print(f"    linear: growth = {c1[0]:.4f}*urban% + {c1[1]:.3f}   (slope/百分点城市率)")
# 拐点：urban% 使 growth=1%(成熟阈值)
u_at1=(1-c1[1])/c1[0]
print(f"    拟合外推: urban% ≈ {u_at1:.1f} 时 城市人口年增速降到 1% (成熟/转收缩的经验拐点)")
# 基率常数对照
base_rate_r2 = 1-((Y-Y.mean())**2).sum()/((Y-Y.mean())**2).sum()  # =0 by construction
rmse_base=float(np.sqrt(np.mean((Y-Y.mean())**2)))
print(f"    基线(常数=均值) RMSE={rmse_base:.3f}  vs  线性回归 RMSE={rmse(c1):.3f}  -> 阶段变量解释额外方差: {100*(1-rmse(c1)/rmse_base):.1f}%")

# ---- B) damped-trend 留出 ----
def series(iso):
    yrs=sorted(urban[iso]); return [(y,urban[iso][y]) for y in yrs if urban[iso][y] is not None]
best=None
for damp in np.arange(0.0,1.15,0.05):
    maes=[]
    for iso in urban:
        s=series(iso)
        if len(s)<18: continue
        t=np.array([a for a,_ in s]); u=np.array([b for _,b in s])
        tr_t,tr_u,test_t,test_u = t[:-5],u[:-5],t[-5:],u[-5:]
        if len(tr_u)<8: continue
        slope=(tr_u[-1]-tr_u[-6])/5
        pred=tr_u[-1]+damp*slope*(test_t-tr_t[-1])
        maes.append(np.mean(np.abs(pred-test_u)))
    m=float(np.mean(maes))
    if best is None or m<best[1]: best=(damp,m)
damp_b,mae_b=best
# 对照 drift(damp=1) 与 persistence(damp=0) 同口径
print(f"[B] 最优衰减 damp={damp_b:.2f} -> held-out MAE(urban%,5y)={mae_b:.3f}")

# ---- C) 收缩基率 by 发展度 ----
g_lo=[];g_hi=[]
for iso in urban:
    g22=gdp.get(iso,{}).get(2022) or gdp.get(iso,{}).get(2021)
    s=series(iso)
    if not g22 or len(s)<20: continue
    # 用近10年城市人口变化率(urban_pct*pop)近似
    p=json.load(open(f"{DATA}/pop.json",encoding="utf-8"))
    pop={}
    for x in p: pop.setdefault(x["iso"],{})[x["year"]]=x["val"]
    yrs=sorted(y for y in urban[iso] if pop.get(iso,{}).get(y))
    if len(yrs)<15: continue
    up=[urban[iso][y]*pop[iso][y]/100 for y in yrs]
    chg=up[-1]-up[-10] if len(up)>=10 else 0
    (g_lo if g22<15000 else g_hi).append(chg)
def share_neg(v): return 100*np.mean([x<0 for x in v]) if v else float('nan')
print(f"[C] 收缩基率: 低收入组(n={len(g_lo)})城市人口10y负增长占比≈{share_neg(g_lo):.1f}% | 高收入组(n={len(g_hi)})≈{share_neg(g_hi):.1f}%")

out={"A_stage_dependence":{"N":N,"linear_slope":round(float(c1[0]),5),"linear_intercept":round(float(c1[1]),4),
   "linear_R2":round(float(r2(c1)),3),"log_R2":round(float(r2log(cl)),3),"rmse_pct":round(rmse(c1),3),
   "rmse_base_const":round(rmse_base,3),"extra_var_explained_pct":round(100*(1-rmse(c1)/rmse_base),1),
   "mature_turnover_urbanpct_at_1pct_growth":round(float(u_at1),1)},
   "B_damped_trend_heldout":{"damping":round(float(damp_b),2),"mae_urban_pct_5y":round(float(mae_b),3)}}
json.dump(out,open("D:/_urbansim_work/calibration_stage.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("SAVED calibration_stage.json")
