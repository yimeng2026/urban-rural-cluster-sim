# -*- coding: utf-8 -*-
"""② 用《六期人口普查区县级数据》补齐早期点：构建县级 1990/2000/2010/2020 面板，
   - 用 xlsx 的 2010 与 leiii 的 2010 做一致性校验(join 正确性)
   - 逐十年增速、收缩基率随年代变化
   - 反演：加入'前一十年增长'特征，看收缩分类器留出 AUC 是否提升(PFE/forecast-null)
"""
import openpyxl, csv, json, hashlib, numpy as np
from scipy.optimize import minimize

XL=r'D:\_urbansim_work\wupu\六期人口普查区县级数据0623.xlsx'
CEN=r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv'
def f(x):
    try: return float(x)
    except: return None

wb=openpyxl.load_workbook(XL, read_only=True, data_only=True); ws=wb['Sheet2']
it=ws.iter_rows(values_only=True); hdr=next(it)
xlsx={}
for row in it:
    nm=row[1]
    if not nm: continue
    xlsx[str(nm).strip()]=dict(p1990=f(row[4]),p2000=f(row[3]),p2010=f(row[2]))

le={}
for r in csv.DictReader(open(CEN,encoding='utf-8-sig')):
    nm=str(r['county']).strip()
    a,b=f(r['popu_2010']),f(r['popu_2020'])
    if nm in le and le[nm]['p2010'] is not None and a is not None:  # 同名累加
        le[nm]['p2010']+=a
        if b: le[nm]['p2020']=(le[nm]['p2020'] or 0)+b
    else:
        le[nm]=dict(p2010=a,p2020=b,a60=f(r['age_60_2020']),a60_10=f(r['age_60_2010']))

# join + 校验 2010
common=[k for k in xlsx if k in le and le[k]['p2010'] and xlsx[k]['p2010']]
x0=np.array([xlsx[k]['p2010'] for k in common]); x1=np.array([le[k]['p2010'] for k in common])
corr01=float(np.corrcoef(x0,x1)[0,1])
ratio=x1/x0; med_ratio=float(np.median(ratio))
print(f"[join] 共同县名 n={len(common)}  2010一致性 corr={corr01:.3f}  中位比 leiii/xlsx={med_ratio:.3f}")

panel=[]
for k in common:
    p90=xlsx[k]['p1990']; p00=xlsx[k]['p2000']; p10=le[k]['p2010']; p20=le[k]['p2020']
    if not (p00 and p10 and p20): continue
    g00_10=(p10-p00)/p00*100; g10_20=(p20-p10)/p10*100
    g90_00=(p00-p90)/p90*100 if p90 else None
    ag=(le[k]['a60']-le[k]['a60_10']) if (le[k]['a60'] and le[k]['a60_10']) else None
    panel.append(dict(name=k,g00_10=g00_10,g10_20=g10_20,g90_00=g90_00,ag=ag,shrink=int(p20<p10)))
print(f"[panel]  usable n={len(panel)} (有2000/2010/2020)")
P=panel
sh00_10=sum(1 for d in P if d['g00_10']<0)/len(P)*100
sh10_20=sum(1 for d in P if d['g10_20']<0)/len(P)*100
print(f"[收缩基率/县] 2000-2010: {sh00_10:.1f}%   2010-2020: {sh10_20:.1f}%   （看是否加速）")
g0010=np.array([d['g00_10'] for d in P]); g1020=np.array([d['g10_20'] for d in P])
print(f"[减速] 中位增速 2000-10={np.median(g0010):.2f}%  2010-20={np.median(g1020):.2f}%  差={np.median(g1020)-np.median(g0010):+.2f}pct")
# 前一十年增长是否预示后一十年收缩
sub=[d for d in P if d['g90_00'] is not None]
print(f"[趋势传递] 90-00 vs 00-10 corr={np.corrcoef([d['g90_00'] for d in sub],[d['g00_10'] for d in sub])[0,1]:.3f}  00-10 vs 10-20 corr={np.corrcoef(g0010,g1020)[0,1]:.3f}")

# 反演：收缩分类器 加'前一十年增长(2000-2010)'特征，留出AUC
D=[d for d in P if d['ag'] is not None]
ag=np.array([d['ag'] for d in D]); pr=np.array([d['g00_10'] for d in D]); y=np.array([d['shrink'] for d in D])
def z(v): return (v-v.mean())/(v.std()+1e-9)
def logreg(Xtr,ytr,Xte):
    Xtr=np.column_stack([np.ones(len(Xtr)),Xtr])
    def loss(w):
        z_=Xtr@w; return np.mean(np.logaddexp(0,z_)-ytr*z_)+1e-3*np.sum(w[1:]**2)
    w=minimize(loss,np.zeros(Xtr.shape[1]),method='L-BFGS-B').x
    return 1/(1+np.exp(-np.column_stack([np.ones(len(Xte)),Xte])@w))
def cv(X,y,seed=0):
    rng=np.random.default_rng(seed); n=len(y); idx=rng.permutation(n); folds=np.array_split(idx,5); aucs=[]
    for te in folds:
        tr=np.concatenate([f for f in folds if f is not te])
        p=logreg(X[tr],y[tr],X[te])
        o=np.argsort(p); r=np.empty(len(p)); r[o]=np.arange(len(p)); npos=y[te].sum(); nneg=len(y[te])-npos
        aucs.append((r[y[te]==1].sum()-npos*(npos-1)/2)/(npos*nneg))
    return float(np.mean(aucs))
X_age=z(ag).reshape(-1,1); X_both=np.column_stack([z(ag),z(pr)])
auc_age=cv(X_age,y); auc_both=cv(X_both,y)
print(f"[分类器] 仅老龄化 AUC={auc_age:.3f}  老龄化+前期增长 AUC={auc_both:.3f}  提升={auc_both-auc_age:+.3f}")

out={"join_corr_2010":round(corr01,3),"join_median_ratio":round(med_ratio,3),"n_common":len(common),
 "n_panel":len(P),"shrink_base_rate":{"2000_2010_pct":round(sh00_10,1),"2010_2020_pct":round(sh10_20,1)},
 "median_growth":{"2000_2010":round(float(np.median(g0010)),2),"2010_2020":round(float(np.median(g1020)),2)},
 "trend_persistence":{"corr_0010_1020":round(float(np.corrcoef(g0010,g1020)[0,1]),3)},
 "classifier_holdout_auc":{"aging_only":round(auc_age,3),"aging_plus_prior_growth":round(auc_both,3),"delta":round(auc_both-auc_age,3)},
 "source_sha256_xlsx":hashlib.sha256(open(XL,'rb').read()).hexdigest(),
 "caveat":"xlsx 的 1990/2000 为插值/调整值(带小数)，2010/2020 为普查实数；同名县已累加，区划变动未逐一核对。"}
json.dump(out,open(r'D:\_urbansim_work\urban_rural_cluster_sim\outputs\county_panel.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("SAVED outputs/county_panel.json")
