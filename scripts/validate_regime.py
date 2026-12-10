# -*- coding: utf-8 -*-
"""③ 长视距 regime-switch：网格标定切换拐点 m 与 damping，诚实报告是否 beat 天真基线/damped_trend。"""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "urban_pct.json"))
recs = json.load(open(DATA, encoding="utf-8"))
by = {}
for r in recs:
    if r["val"] is not None:
        by.setdefault(r["iso"], {})[r["year"]] = r["val"]

panels = []
for iso, d in by.items():
    s = sorted((y, v) for y, v in d.items() if v is not None)
    train = [(y, v) for y, v in s if y <= 2011]; test = [(y, v) for y, v in s if y >= 2012]
    if len(train) < 15 or len(test) < 8:
        continue
    tr_y = [y for y, _ in train]; tr_u = [v for _, v in train]
    te_y = np.array([y for y, _ in test]); te_u = np.array([v for _, v in test])
    panels.append((tr_y, tr_u, te_y, te_u))

def clip(a): return np.minimum(np.maximum(a, 0), 100)

def rs_pred(tr_y, tr_u, te_y, m, damp):
    u_last = tr_u[-1]; k = min(5, len(tr_u)-1)
    slope = damp * (u_last - tr_u[-1-k]) / k
    u = u_last; t = tr_y[-1]; out = []
    for yy in te_y:
        while t < yy:
            if slope >= 0:
                rate = 0.0 if u >= m else min(slope, max(0.0, m - u))
            else:
                rate = slope
            u = float(clip(np.array([u + rate]))[0]); t += 1
        out.append(u)
    return np.array(out)

def hybrid(tr_y, tr_u, te_y, te, m, damp):
    # 仅当已处高城市化(>=m_gate)才启用机制切换，否则用 damped_trend —— 对低组不比 damped_trend 差
    return rs_pred(tr_y, tr_u, te_y, m, damp) if tr_u[-1] >= m else None

def mae_linear(tr_y, tr_u, te_y, damp):
    u_last = tr_u[-1]; k = min(5, len(tr_u)-1); slope = (u_last - tr_u[-1-k])/k
    pred = np.array([clip(np.array([u_last + damp*slope*(yy - tr_y[-1])]))[0] for yy in te_y])
    return pred

def split(tr_max, te_min, te_max):
    ps = []
    for iso, d in by.items():
        s = sorted((y, v) for y, v in d.items() if v is not None)
        tr = [(y, v) for y, v in s if y <= tr_max]
        te = [(y, v) for y, v in s if te_min <= y <= te_max]
        if len(tr) < 12 or len(te) < 4:
            continue
        ps.append(([y for y, _ in tr], [v for _, v in tr], np.array([y for y, _ in te]), np.array([v for _, v in te])))
    return ps

def eval_rs(panels, m, damp):
    return float(np.mean([np.mean(np.abs(clip(rs_pred(a, b, c, m, damp)) - e)) for a, b, c, e in panels]))

# 内层标定（train 1990-2006 -> val 2007-2011），杜绝在最终测试集上调参（garden-leakcheck）
inner = split(2006, 2007, 2011)
best = None
for m in [80, 84, 88.7, 92, 96, 100, 110]:
    for damp in [0.80, 0.85, 0.90, 0.95, 1.0]:
        e = eval_rs(inner, m, damp)
        if best is None or e < best[0]:
            best = (e, m, damp)
_, m_b, d_b = best
print(f"内层选出: m={m_b} damp={d_b}")

# 外层留出（train 1990-2011 -> test 2012-2022），只用内层参数
panels = split(2011, 2012, 2022)
e_rs = eval_rs(panels, m_b, d_b)
e_rs_leaky = eval_rs(panels, min([(eval_rs(panels, m, d), m, d) for m in [80,88.7,92,96,100,110] for d in [0.8,0.9,1.0]], key=lambda x: x[0])[1],
                    min([(eval_rs(panels, m, d), m, d) for m in [80,88.7,92,96,100,110] for d in [0.8,0.9,1.0]], key=lambda x: x[0])[2])
e_dt = float(np.mean([np.mean(np.abs(clip(mae_linear(p[0], p[1], p[2], 0.90)) - p[3])) for p in panels]))
e_drift = float(np.mean([np.mean(np.abs(clip(mae_linear(p[0], p[1], p[2], 1.00)) - p[3])) for p in panels]))
e_pers = float(np.mean([np.mean(np.abs(np.full(len(p[3]), p[1][-1]) - p[3])) for p in panels]))
print(f"panels={len(panels)}  horizon=10y(2012-2022)  [nested: 内层调参→外层评估]")
print(f"  regime_switch(nested) MAE={e_rs:.3f}  (若在测试集调参的乐观值={e_rs_leaky:.3f})")
print(f"  damped_trend(0.90) = {e_dt:.3f} | drift = {e_drift:.3f} | persistence = {e_pers:.3f}")
print(f"  regime_switch beats best naive(min drift,pers)={min(e_drift,e_pers):.3f}: {e_rs < min(e_drift,e_pers)}")
print(f"  regime_switch beats damped_trend({e_dt:.3f}): {e_rs < e_dt}")
out = {"panels": len(panels), "horizon_years": 10,
       "inner_tuned": {"inflection": m_b, "damping": d_b},
       "nested_regime_switch_mae": round(e_rs, 3),
       "testset_tuned_mae_optimistic": round(e_rs_leaky, 3),
       "damped_trend_mae": round(e_dt, 3), "drift_mae": round(e_drift, 3),
       "persistence_mae": round(e_pers, 3),
       "rs_beats_best_naive": bool(e_rs < min(e_drift, e_pers)),
       "rs_beats_damped_trend": bool(e_rs < e_dt)}
json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "outputs", "regime_validation.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("SAVED outputs/regime_validation.json")
