# -*- coding: utf-8 -*-
"""
① 中国地级市七普/六普面板：逐参数反演 + 留出验证（PFE / forecast-null / baserate / leakcheck）
数据：leiii/census (MIT), census_city_2010-2020_v1.csv  369 地级市
可观测：pop变化、城市化阶段、老龄化、户规模；并派生"到最近更强城市距离+势差"实测虹吸。
"""
import numpy as np, pandas as pd, re, math, hashlib, json
from scipy.optimize import minimize

CSV = "D:/_urbansim_work/census/census_city_2010-2020_v1.csv"
df = pd.read_csv(CSV, dtype=str)
def num(x):
    try: return float(x)
    except: return np.nan
for c in ['popu_2020','popu_2010','popu_urban_2020','popu_urban_2010','popu_rural_2020','popu_rural_2010',
          'household_2020','household_2010','male_female_2020','age_60_2020','age_65_2020','age_60_2010']:
    df[c] = df[c].map(num)

def centroid(wkt):
    if not isinstance(wkt,str): return (np.nan,np.nan)
    nums = re.findall(r'[-+]?\d*\.\d+|\d+', wkt)
    pts = list(zip(map(float,nums[0::2]), map(float,nums[1::2])))
    if not pts: return (np.nan,np.nan)
    lon = np.mean([p[0] for p in pts]); lat = np.mean([p[1] for p in pts])
    return (lon,lat)
cen = df['coord'].map(centroid); df['lon']=[c[0] for c in cen]; df['lat']=[c[1] for c in cen]
def hav(a,b):
    R=6371.0; 
    try:
        lo1,la1,lo2,la2=map(math.radians,[a[0],a[1],b[0],b[1]])
    except: return np.nan
    return 2*R*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))

d = df.dropna(subset=['popu_2020','popu_2010','lon','lat']).copy()
d['growth_pct'] = (d['popu_2020']-d['popu_2010'])/d['popu_2010']*100
d['urban_pct_2010'] = d['popu_urban_2010']/d['popu_2010']*100
d['urban_pct_2020'] = d['popu_urban_2020']/d['popu_2020']*100
d['aging_delta'] = d['age_60_2020']-d['age_60_2010']
d['shrink'] = (d['popu_2020'] < d['popu_2010']).astype(int)

# 到"最近更强城市"距离 + 势差（实测虹吸）
rows = d[['popu_2010','lon','lat']].values
dist_to_bigger=[]; gap_at_nearest=[]
for i in range(len(rows)):
    pop_i, lon_i, lat_i = rows[i]
    best=(np.nan,np.nan)
    for j in range(len(rows)):
        if j==i: continue
        pop_j=rows[j][0]
        if pop_j <= pop_i*1.5: continue         # 只找"显著更强"中心(≥1.5x)
        dd=hav((lon_i,lat_i),(rows[j][1],rows[j][2]))
        if not math.isnan(dd) and (math.isnan(best[0]) or dd<best[0]):
            best=(dd, pop_j/pop_i)
    dist_to_bigger.append(best[0]); gap_at_nearest.append(best[1])
d['dist_to_bigger_km']=dist_to_bigger; d['gap_at_nearest']=gap_at_nearest

N=len(d)
base_rate=d['shrink'].mean()*100
print(f"[China panel] N={N} 地级市；收缩基率(2010-2020人口下降)= {base_rate:.1f}%")
print(f"  growth_pct: mean={d['growth_pct'].mean():.1f}% median={d['growth_pct'].median():.1f}% min={d['growth_pct'].min():.1f}% max={d['growth_pct'].max():.1f}%")
print(f"  urban%2010 mean={d['urban_pct_2010'].mean():.1f}  urban%2020 mean={d['urban_pct_2020'].mean():.1f}")

# (a) 虹吸实测：人口增长 ~ -f(贴得更近 且 势差更大)
sub=d.dropna(subset=['dist_to_bigger_km','gap_at_nearest','growth_pct'])
def ols(y,X):
    X=np.column_stack([np.ones(len(X)),X]); b=np.linalg.lstsq(X,y,rcond=None)[0]
    pred=X@b; r2=1-((y-pred)**2).sum()/((y-y.mean())**2).sum(); return b,r2
invd = 1.0/sub['dist_to_bigger_km']
b,r2 = ols(sub['growth_pct'].values, np.column_stack([invd.values, (invd*sub['gap_at_nearest']).values]))
print(f"[虹吸回归] growth% ~ 1/dist 与 (1/dist*势差): coef={np.round(b,4).tolist()}  R2={r2:.3f}  N={len(sub)}")
print(f"   解读：系数<0 即 '越贴更强中心且差距越大 → 人口越流失'，直接检验模型虹吸假设")

# (b) 阶段依赖（中国内部）：urban%2010 越高，urban 增长越慢
sd=d.dropna(subset=['urban_pct_2010','urban_pct_2020'])
sd=sd[sd['urban_pct_2010']>30]
b2,r22 = ols((sd['urban_pct_2020']-sd['urban_pct_2010']).values, sd['urban_pct_2010'].values.reshape(-1,1))
print(f"[阶段依赖CN] Δurban% ~ urban%2010: slope={b2[1]:.4f} R2={r22:.3f}")

# ---- 训练+留出：收缩分类 + growth 回归，对抗基率零模型 ----
Xi=np.column_stack([d['urban_pct_2010'].fillna(d['urban_pct_2010'].median()),d['age_60_2020'].fillna(d['age_60_2020'].median()),
    d['household_2010'].fillna(d['household_2010'].median()),d['male_female_2020'].fillna(d['male_female_2020'].median()),
    d['aging_delta'].fillna(d['aging_delta'].median())])
Xi=(Xi-Xi.mean(0))/ (Xi.std(0)+1e-9)
y=d['shrink'].values
# 5折
rng=np.random.default_rng(42); idx=rng.permutation(N); folds=np.array_split(idx,5)
def logreg(Xtr,ytr,Xte):
    Xtr=np.column_stack([np.ones(len(Xtr)),Xtr])
    def loss(w):
        z=Xtr@w; return np.mean(np.logaddexp(0,z)-ytr*z)+1e-3*np.sum(w[1:]**2)
    w=minimize(loss,np.zeros(Xtr.shape[1]),method='L-BFGS-B').x
    p=1/(1+np.exp(-np.column_stack([np.ones(len(Xte)),Xte])@w)); return p
aucs=[]; accs=[]; base_accs=[]
for f in folds:
    te=f; tr=np.concatenate([g for g in folds if g is not te and len(g)])
    p=logreg(Xi[tr],y[tr],Xi[te])
    # AUC
    order=np.argsort(p); ranks=np.empty(len(p)); ranks[order]=np.arange(len(p))
    npos=y[te].sum(); nneg=len(y[te])-npos
    if npos>0 and nneg>0:
        auc=(ranks[y[te]==1].sum()-npos*(npos-1)/2)/(npos*nneg)
    else: auc=float('nan')
    aucs.append(auc); accs.append(((p>=0.5).astype(int)==y[te]).mean()); base_accs.append(max(y[te].mean(),1-y[te].mean()))
print(f"[收缩分类 5折留出] AUC={np.nanmean(aucs):.3f}  acc={np.mean(accs):.3f}  基率零模型acc={np.mean(base_accs):.3f}  beats_null={np.mean(accs)>np.mean(base_accs)}")

# growth 回归留出 vs "预测0变化"/"预测均值"
Xg=Xi.copy(); yg=d['growth_pct'].values
gm=growth=None
errs_model=[]; err_zero=[]; err_mean=[]
for f in folds:
    te=f; tr=np.concatenate([g for g in folds if g is not te and len(g)])
    Xt=np.column_stack([np.ones(len(tr)),Xg[tr]]); beta,_,_,_=np.linalg.lstsq(Xt,yg[tr],rcond=None)
    pred=np.column_stack([np.ones(len(te)),Xg[te]])@beta
    errs_model.append(np.mean(np.abs(pred-yg[te])))
    err_zero.append(np.mean(np.abs(0-yg[te]))); err_mean.append(np.mean(np.abs(yg[tr].mean()-yg[te])))
print(f"[growth回归 留出MAE] 模型={np.mean(errs_model):.2f}pct  vs 零(预测0)={np.mean(err_zero):.2f}  vs 基率(预测均值)={np.mean(err_mean):.2f}")

out={
 "data_sha256":hashlib.sha256(open(CSV,'rb').read()).hexdigest(),
 "N_cities":int(N),"shrink_base_rate_pct":round(float(base_rate),1),
 "growth_pct":{"mean":round(float(d['growth_pct'].mean()),1),"median":round(float(d['growth_pct'].median()),1),"min":round(float(d['growth_pct'].min()),1),"max":round(float(d['growth_pct'].max()),1)},
 "siphon_regression":{"coef_invdist":round(float(b[1]),4),"coef_invdist_x_gap":round(float(b[2]),4),"R2":round(float(r2),3),"N":int(len(sub)),
    "direction": "越贴更强中心且势差越大→人口增长越低（若系数为负）"},
 "stage_dependence_CN":{"slope":round(float(b2[1]),4),"R2":round(float(r22),3)},
 "shrink_classifier_holdout":{"auc":round(float(np.nanmean(aucs)),3),"acc":round(float(np.mean(accs)),3),"base_rate_acc":round(float(np.mean(base_accs)),3),"beats_null":bool(np.mean(accs)>np.mean(base_accs))},
 "growth_regression_holdout":{"mae_model":round(float(np.mean(errs_model)),2),"mae_null_zero":round(float(np.mean(err_zero)),2),"mae_null_mean":round(float(np.mean(err_mean)),2)},
 "license":"leiii/census MIT; derived analysis under same attribution",
}
json.dump(out,open("D:/_urbansim_work/urban_rural_cluster_sim/outputs/china_prefecture_inversion.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("SAVED outputs/china_prefecture_inversion.json")
