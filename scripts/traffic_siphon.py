# -*- coding: utf-8 -*-
"""③ 用真实通行时间(malin84, JIE 2024)替换直线距离，重测"被大城市吸血"。
 exposure 取 2010 年铁路/公路最小耗时(基线年, 方向正确)；Y=2010-2020 人口增长%(leiii/census)。
"""
import csv, json, numpy as np, re, hashlib, os
D='D:/_urbansim_work/traffic'
# cityinfo
ci={}
for r in csv.DictReader(open(f'{D}/cityinfo.csv',encoding='utf-8-sig')):
    ci[int(r['dzcode'])]=dict(name=r['cityname_chn'], cpop2010=float(r['cpop2010']))
ids=list(ci)
# 载入 rail & road 到 year_2010 矩阵
def load_matrix(fn):
    M={}; rows=0
    with open(f'{D}/{fn}',encoding='utf-8-sig') as f:
        rd=csv.DictReader(f); hdr=rd.fieldnames
        for x in rd:
            o=int(x['origin']); d=int(x['destination'])
            try: v=float(x['year_2010'])
            except: v=np.nan
            M[(o,d)]=v; rows+=1
    return M,rows
rail,nr=load_matrix('time_cost_prefecture_pair_rail_pass.csv')
road,_=load_matrix('time_cost_prefecture_pair_road.csv')
print('pair rows:',nr)

# leiii census growth by city name
cen={}
for r in csv.DictReader(open('D:/_urbansim_work/census/census_city_2010-2020_v1.csv',encoding='utf-8-sig')):
    try:
        p10=float(r['popu_2010']); p20=float(r['popu_2020'])
        cen[r['city']]=(p20-p10)/p10*100
    except: pass

def nearest_bigger(M, cap=200.0):
    rec={}
    for o in ids:
        po=ci[o]['cpop2010']; best=(np.nan,np.nan)
        for d in ids:
            if d==o: continue
            if ci[d]['cpop2010'] < 1.5*po: continue
            t=M.get((o,d),np.nan)
            if np.isnan(t) or t<=0 or t>cap: continue
            if np.isnan(best[0]) or t<best[0]:
                best=(t, ci[d]['cpop2010']/po)
        rec[o]=best
    return rec
rn=nearest_bigger(rail); rmod=nearest_bigger(road)

def ols(y,X):
    X=np.column_stack([np.ones(len(X)),X]); b=np.linalg.lstsq(X,y,rcond=None)[0]
    pred=X@b; r2=1-((y-pred)**2).sum()/((y-y.mean())**2).sum() if len(y)>2 else float('nan')
    return b,r2
def build(rec):
    Y=[];T=[];G=[]
    for o in ids:
        g=cen.get(ci[o]['name'])
        t,gp=rec[o]
        if g is None or np.isnan(t): continue
        Y.append(g);T.append(t);G.append(gp)
    return np.array(Y),np.array(T),np.array(G)

for label,rec in [('RAIL',rn),('ROAD',rmod)]:
    Y,T,G=build(rec)
    inv=1.0/T
    _,r2_time=ols(Y,T.reshape(-1,1))
    _,r2_inv=ols(Y,inv.reshape(-1,1))
    b,r2_int=ols(Y,np.column_stack([inv, inv*G]))
    print(f"\n[{label}] 可比城市 n={len(Y)}  中位耗时={np.median(T):.1f}h  中位势差={np.median(G):.2f}x")
    print(f"  growth~时间 R2={r2_time:.3f} | growth~1/时间 R2={r2_inv:.3f} | +交互(1/时间×势差) R2={r2_int:.3f}  coef={np.round(b,3).tolist()}")
    # 相关方向：越近(小时间/大1/时间)→增长越高(溢出)还是越低(虹吸)?
    print(f"  corr(growth, 1/时间)={np.corrcoef(Y,inv)[0,1]:.3f}")

out={}
for label,rec in [('rail',rn),('road',rmod)]:
    Y,T,G=build(rec); inv=1/T
    _,r2t=ols(Y,T.reshape(-1,1)); _,r2i=ols(Y,inv.reshape(-1,1)); b,r2int=ols(Y,np.column_stack([inv,inv*G]))
    out[label]={"n":int(len(Y)),"median_time_h":round(float(np.median(T)),2),
        "R2_time":round(float(r2t),3),"R2_invt":round(float(r2i),3),"R2_int":round(float(r2int),3),
        "coef_invt":round(float(b[1]),3),"coef_invt_gap":round(float(b[2]),3),
        "corr_growth_invt":round(float(np.corrcoef(Y,inv)[0,1]),3)}
out["baseline_straight_line_R2"]=0.003
out["source_sha256_rail"]=hashlib.sha256(open(f'{D}/time_cost_prefecture_pair_rail_pass.csv','rb').read()).hexdigest()
json.dump(out,open('D:/_urbansim_work/urban_rural_cluster_sim/outputs/traffic_siphon.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print("\nSAVED outputs/traffic_siphon.json  vs 直线距离 R2=0.003")
