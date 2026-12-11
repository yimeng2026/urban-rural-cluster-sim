# -*- coding: utf-8 -*-
"""真贝叶斯标定（emcee MCMC）：
 M1 房价对基本面的弹性：price_yoy ~ z(logpop,urban%,pop_growth,tier)
 M2 中国增长阶段回归系数（后验+95% CrI）
诚实：价格窗 2021-2026 vs 普查 2010-2020 为"水平相关"非因果，仅作弹性/方向标定。
"""
import csv, re, json, math, hashlib, numpy as np
import emcee

# ---- 载入普查地级市 ----
cr = list(csv.DictReader(open('D:/_urbansim_work/census/census_city_2010-2020_v1.csv', encoding='utf-8-sig')))
def f(x):
    try: return float(x)
    except: return np.nan
cen = {}
for row in cr:
    nm = row['city'][:-1] if row['city'].endswith('市') else row['city']
    p10, p20 = f(row['popu_2010']), f(row['popu_2020'])
    u20, up10 = f(row['popu_urban_2020']), f(row['popu_urban_2010'])
    if np.isnan(p10) or np.isnan(p20) or p10 <= 0 or p20 <= 0: continue
    cen[nm] = dict(pop20=p20, growth=(p20-p10)/p10*100,
                   urban20=u20/p20*100 if not np.isnan(u20) else np.nan,
                   a60=f(row['age_60_2020']), a60_10=f(row['age_60_2010']))

# ---- 载入房价：每城近12月新盘 yoy 均值 ----
hr = list(csv.DictReader(open('D:/_urbansim_work/kdata/hpi/china_70_city_home_prices.csv', encoding='utf-8-sig')))
tmp = {}
for row in hr:
    if row['housingType'] != 'newHome': continue
    try: v = float(row['yoyChangePct'])
    except: continue
    tmp.setdefault(row['city'], []).append((row['month'], v))
price = {}
for c, vals in tmp.items():
    vals.sort()
    price[c] = float(np.mean([v for _, v in vals[-12:]]))
tiers = {}
for row in hr:
    if row['city'] not in tiers: tiers[row['city']] = f(row['cityTier'])

# ---- 合并 ----
rows = []
for c, py in price.items():
    d = cen.get(c)
    if not d or np.isnan(py) or np.isnan(d['urban20']): continue
    rows.append([py, d['pop20'], d['urban20'], d['growth'], tiers.get(c, np.nan)])
A = np.array(rows, dtype=float)
A = A[~np.isnan(A).any(1)]
y, logpop, urban, growth, tier = A[:,0], np.log(A[:,1]), A[:,2], A[:,3], A[:,4]
n = len(y); print(f"[M1 房价弹性] n={n} 城")
X = np.column_stack([np.ones(n), (logpop-logpop.mean())/logpop.std(),
                     (urban-urban.mean())/urban.std(), (growth-growth.mean())/growth.std(),
                     (tier-tier.mean())/tier.std()])

def make_loglike(y, X, tau_prior=5.0):
    def loglike(th):
        beta = th[:X.shape[1]]; logsigma = th[-1]; sigma = np.exp(logsigma)
        r = y - X @ beta
        lp = -0.5*np.sum(r**2/sigma**2) - len(y)*logsigma
        lp += -0.5*np.sum((beta[1:]/tau_prior)**2)          # 弱先验
        return lp
    return loglike

def run_mcmc(y, X, labels, nwalk=32, nsteps=2000):
    ndim = X.shape[1] + 1
    ll = make_loglike(y, X)
    p0 = np.zeros(ndim); p0[-1] = np.log(np.std(y))
    pos = p0 + 1e-3*np.random.randn(nwalk, ndim)
    sampler = emcee.EnsembleSampler(nwalk, ndim, ll)
    sampler.run_mcmc(pos, nsteps, progress=False)
    chain = sampler.get_chain(discard=nsteps//3, thin=5).reshape(-1, ndim)
    out = {}
    for i, lab in enumerate(labels):
        s = chain[:, i]
        out[lab] = dict(mean=round(float(s.mean()),3), sd=round(float(s.std()),3),
                        ci95=[round(float(np.percentile(s,2.5)),3), round(float(np.percentile(s,97.5)),3)])
    return out, len(y), chain.shape[0]

m1, n1, nsamp1 = run_mcmc(y, X, ['const','z_logpop','z_urban','z_growth','z_tier'])
print("M1 后验(弹性, 95%CrI):")
for k, v in m1.items(): print(f"   {k}: {v['mean']:+.3f}  [{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}]")

# ---- M2 中国增长阶段回归（贝叶斯，含 CrI）----
keys = list(cen.keys())
rows2 = [(cen[k]['growth'], cen[k]['urban20'], cen[k]['a60']-cen[k]['a60_10'])
         for k in keys]
rows2 = [r for r in rows2 if not any(np.isnan(x) for x in r)]
y2 = np.array([r[0] for r in rows2]); X2raw = np.array([[r[1], r[2]] for r in rows2])
mu = X2raw.mean(0); sd = X2raw.std(0)
X2 = np.column_stack([np.ones(len(X2raw)), (X2raw-mu)/sd])
m2, n2, nsamp2 = run_mcmc(y2, X2, ['const','z_urban2010','z_agingdelta'])
print(f"[M2 增长回归 n={n2}] 后验(标准化系数, 95%CrI):")
for k in ['z_urban2010','z_agingdelta']:
    print(f"   {k}: {m2[k]['mean']:+.3f}  [{m2[k]['ci95'][0]:.3f}, {m2[k]['ci95'][1]:.3f}]")

result = {
  "data_sha256": {"census_city": hashlib.sha256(open('D:/_urbansim_work/census/census_city_2010-2020_v1.csv','rb').read()).hexdigest(),
                  "hpi": hashlib.sha256(open('D:/_urbansim_work/kdata/hpi/china_70_city_home_prices.csv','rb').read()).hexdigest()},
  "M1_price_elasticity": {"n": n1, "posterior_samples": nsamp1, "coef": m1,
      "note": "标准化系数：单位=1SD。因变量=新盘近12月YoY房价涨跌%。窗2021-2026 vs 普查2010-2020=水平相关，非因果。"},
  "M2_growth_regression": {"n": n2, "posterior_samples": nsamp2, "coef": m2},
}
json.dump(result, open('D:/_urbansim_work/urban_rural_cluster_sim/outputs/bayes_posteriors.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)
print("SAVED outputs/bayes_posteriors.json")
