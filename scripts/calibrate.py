# -*- coding: utf-8 -*-
"""
大规模真实数据标定 / 训练（遵循 PFE + garden-sim2real + garden-forecast-null + garden-baserate）
数据：世界银行 SP.URB.TOTL.IN.ZS / NY.GDP.PCAP.KD / SP.URB.GROW / SP.POP.TOTL (265国, 1990-2022, 43k+ 观测)
做法：
1) Northam 对数物流：urban% = L/(1+exp(-b(lnGDPpc - c))) —— 全局拟合，给"饱和/阶段"实证锚点。
2) 时间维度留出集：logistic-in-time 预测 vs persistence / drift 零基线（forecast-null 准入线）。
3) 基率披露（baserate）：收缩国占比、城市化增速按收入分层衰减。
4) 产出校准参数 + 证据 sha256 + 适用域 + 反例，供模型阈值修正。
"""
import json, os, hashlib, numpy as np
from scipy.optimize import curve_fit
rng = np.random.default_rng(42)
DATA = "D:/_urbansim_work/data"

def sha(path):
    return hashlib.sha256(open(path,"rb").read()).hexdigest()

def load(name):
    recs = json.load(open(f"{DATA}/{name}.json",encoding="utf-8"))
    d={}
    for r in recs: d.setdefault(r["iso"],{})[r["year"]]=r["val"]
    return d

urban=load("urban_pct"); gdp=load("gdp_pc"); ugrw=load("urban_growth"); pop=load("pop")
isos=sorted(set(urban)&set(gdp))

# ---- 1) 全局 Northam 拟合 ----
xs=[]; ys=[]
for iso in isos:
    for yr,u in urban[iso].items():
        g=gdp.get(iso,{}).get(yr)
        if g and g>0 and 1<=u<=100:
            xs.append(np.log(g)); ys.append(u)
xs=np.array(xs); ys=np.array(ys)
def northam(lg,L,b,c): return L/(1+np.exp(-b*(lg-c)))
p0=[90.0,1.5,np.log(8000)]
popt,pcov=curve_fit(northam,xs,ys,p0=p0,maxfev=20000)
pred=northam(xs,*popt)
rmse=float(np.sqrt(np.mean((pred-ys)**2))); r2=1-((ys-pred)**2).sum()/((ys-ys.mean())**2).sum()
print(f"[Northam] L(saturation)={popt[0]:.1f}%  b(slope)={popt[1]:.3f}  c(lnGDPpc at 50%)={popt[2]:.2f} -> GDPpc@50%={np.exp(popt[2]):.0f}$   RMSE={rmse:.2f}pct  R2={r2:.3f}  N={len(xs)}")

# ---- 2) 留出集：logistic-in-time vs persistence vs drift ----
def logistic_time(t,L,k,t0): return L/(1+np.exp(-k*(t-t0)))
maes={"logistic":[], "persistence":[], "drift":[], "mean":[]}
held=0
panel=[]
for iso in isos:
    yrs=sorted(urban[iso]); 
    series=[(y,urban[iso][y]) for y in yrs if urban[iso][y] is not None]
    if len(series)<20: continue
    train=series[:-5]; test=series[-5:]           # 留最后5年
    t=np.array([s[0] for s in train]); u=np.array([s[1] for s in train])
    try:
        pl,_=curve_fit(logistic_time,t,u,p0=[max(u.max()+3,90),0.1,2005],maxfev=8000)
    except Exception:
        continue
    pt=np.array([s[0] for s in test]); pu=np.array([s[1] for s in test])
    if not np.isfinite(pl).all(): continue
    try: predl=logistic_time(pt,*pl)
    except Exception: continue
    pers=np.repeat(u[-1],len(pt)); 
    slope=(u[-1]-u[-6])/5 if len(u)>=6 else 0.0
    drif=u[-1]+slope*(pt-t[-1])
    maes["logistic"].append(np.mean(np.abs(predl-pu)))
    maes["persistence"].append(np.mean(np.abs(pers-pu)))
    maes["drift"].append(np.mean(np.abs(drif-pu)))
    maes["mean"].append(np.mean(np.abs(np.full(len(pt),u.mean())-pu)))
    held+=1

mae={k:float(np.mean(v)) for k,v in maes.items()}
print(f"[Held-out] countries={held} | MAE(urban%,5y horizon): logistic={mae['logistic']:.2f}  drift={mae['drift']:.2f}  persistence={mae['persistence']:.2f}  mean={mae['mean']:.2f}")
beat_drift = mae['logistic']<mae['drift']; beat_pers = mae['logistic']<mae['persistence']
print(f"[forecast-null] logistic beats drift: {beat_drift} ; beats persistence: {beat_pers}")

# ---- 3) 基率 / 阶段依赖 ----
# 按 2022 城市化分层看 2015-2022 平均 urban_growth，检验"高位减速"
def recent_mean_growth(iso):
    g=[ugrw[iso][y] for y in range(2015,2023) if iso in ugrw and y in ugrw[iso] and ugrw[iso][y] is not None]
    return np.mean(g) if g else None
buckets={"<40":[] , "40-60":[], "60-75":[], ">75":[]}
shrink_pop=0; tot_pop=0
for iso in isos:
    u22=urban.get(iso,{}).get(2022)
    if u22 is None: continue
    rg=recent_mean_growth(iso)
    if rg is None: continue
    key="<40" if u22<40 else "40-60" if u22<60 else "60-75" if u22<75 else ">75"
    buckets[key].append(rg)
    # 人口收缩基率：urban绝对人口(≈pop*urban%) 近年是否负增长
    pg=[pop.get(iso,{}).get(y) for y in range(2018,2023) if pop.get(iso,{}).get(y)]
    if len(pg)>=3 and pg[-1]<pg[0]: shrink_pop+=1
    tot_pop+=1
print("[base-rate] 平均城市人口年增速 by 城市化层:", {k:round(float(np.mean(v)),2) for k,v in buckets.items() if v})
print(f"[base-rate] 总人口负增长国家占比: {shrink_pop}/{tot_pop} = {shrink_pop/max(1,tot_pop)*100:.1f}%")

# ---- 4) 反例 / 适用域 ----
res_by_ctry=[]
for i,iso in enumerate(isos):
    yrs=sorted(urban[iso]); s=[urban[iso][y] for y in yrs if urban[iso][y] is not None]
    if len(s)<15: continue
    lg=np.log([gdp[iso][y] for y in yrs if urban[iso][y] is not None and gdp.get(iso,{}).get(y)])
    if len(lg)==0: continue
    try: err=np.mean(np.abs(northam(lg,*popt)-s[:len(lg)]))
    except Exception: continue
    res_by_ctry.append((iso,round(float(err),1)))
res_by_ctry.sort(key=lambda x:-x[1])
print("[counterexamples] Northam 最差5国(iso,MAE%):", res_by_ctry[:5])

out={
 "data_files_sha256":{"urban_pct":sha(f"{DATA}/urban_pct.json"),"gdp_pc":sha(f"{DATA}/gdp_pc.json"),
     "urban_growth":sha(f"{DATA}/urban_growth.json"),"pop":sha(f"{DATA}/pop.json")},
 "northam":{"saturation_L":round(float(popt[0]),2),"slope_b":round(float(popt[1]),4),
     "gdp_pc_at_50pct":round(float(np.exp(popt[2])),0),"rmse_pct":round(rmse,2),"r2":round(r2,3),"N":len(xs)},
 "heldout":{"countries":held,"mae":{k:round(v,2) for k,v in mae.items()},
     "beats_drift":beat_drift,"beats_persistence":beat_pers},
 "base_rate":{"urban_growth_by_bucket":{k:round(float(np.mean(v)),2) for k,v in buckets.items() if v},
     "pop_shrink_share_pct":round(shrink_pop/max(1,tot_pop)*100,1)},
 "counterexamples_worst":[c for c in res_by_ctry[:8]],
}
json.dump(out,open("D:/_urbansim_work/calibration_params.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("SAVED calibration_params.json  sha256(urban_pct)=",out["data_files_sha256"]["urban_pct"][:16],"...")
