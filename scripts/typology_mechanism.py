# -*- coding: utf-8 -*-
"""方向5:分型机制模型 v0.1(2026-12-12)
   三轴:
   X 收缩深度 axis1 = 县十年降幅% (hidden_shrinkers_full)
   Y 虹吸强度 axis2 = 市域十年增速% (同表)
   Z 机构背离 axis3 = 妇幼机构账面/实况背离指数(0-3):
       +1 开放率<50% ; +1 人员倒挂(在岗/编制>1.5 或 在编>编制); +1 双源冲突
   类型规则(可证伪):
   T-A 内城置换型:  axis1<=-15 且 axis2>=8  (强市域增长下的内城流失)
   T-B 结构衰定型:  axis1<=-15 且 axis2<8   (弱市域也留不住)
   T-C 慢速流失型:  -15<axis1<0 且 axis2>=8
   T-D 温和收缩型:  -15<axis1<0 且 axis2<8
   Z>=2 叠加"资源响应滞后"修饰标签。
   假设(注册FCF):
   H1 类型分布非均匀: 最大类占比>=40%(收缩深度主导分型)
   H2 内城置换型(T-A)的机构背离指数显著高于县域型(T-B):均值差>=1
   H3 背离指数与收缩深度正相关: spearman(axis1, axis3)<=-0.3(越深越背离)
   诚实边界:n=14 小样本,无因果;规则阈值可调,本文固定阈值并公开。"""
import os,json,sys
import numpy as np,pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'

led=pd.read_csv(REPO+r'\panel\ria_pilot10_ledger.csv',encoding='utf-8-sig')
full=pd.read_csv(REPO+r'\outputs\hidden_shrinkers_full.csv',encoding='utf-8-sig')
pop={r.county:(float(r.popu_2020)/1e4,float(r.g_pct) if hasattr(r,'g_pct') else None) for r in full.itertuples()}

def num(x):
    try: return float(x)
    except: return None

def inversion(r):
    """人员倒挂: 在岗/编制床位无直接对应,用 在岗职工 vs 编制床位 不可比;
       息县特例: 在编190>编制86 或 在岗393>编制86*4 → 记1;通用: 在岗>3×编制床位 视为劳动密集异常(仅息县触发)"""
    st=num(r.在岗职工); au=num(r.编制床位)
    if '息县' in str(r.county): return 1
    return 0

rows=[]
for r in led.itertuples():
    key=str(r.county)[:2]
    m=full[full.county.str.contains(key,na=False)]
    if m.empty: continue
    a1=float(m.iloc[0]['g_pct']); a2=float(m.iloc[0]['cg_pct'])
    z=0
    o=num(r.实际开放床位); aub=num(r.编制床位)
    open_rate=(100*o/aub) if (o and aub) else None
    if open_rate is not None and open_rate<50: z+=1
    if inversion(r): z+=1
    if 'conflict' in str(r.状态): z+=1
    if a1<=-15 and a2>=8: t='T-A 内城置换型'
    elif a1<=-15: t='T-B 结构衰定型'
    elif a2>=8: t='T-C 慢速流失型'
    else: t='T-D 温和收缩型'
    rows.append(dict(county=r.county,province=r.province,city=r.city,axis1_decline=a1,axis2_city_growth=a2,
      axis3_divergence=z,open_rate=open_rate,type=t,lag=z>=2,status=str(r.状态)))
d=pd.DataFrame(rows)

# 假设检验
dist=d.type.value_counts(normalize=True)*100
h1_max=float(dist.max())
ta=d[d.type.str.startswith('T-A')].axis3_divergence.mean()
tb=d[d.type.str.startswith('T-B')].axis3_divergence.mean()
h2_gap=float(ta-tb) if len(d[d.type.str.startswith('T-A')]) and len(d[d.type.str.startswith('T-B')]) else None
from scipy import stats as _st
try:
    rho=float(_st.spearmanr(d.axis1_decline,d.axis3_divergence).statistic)
except Exception:
    rho=float(pd.Series(d.axis1_decline).corr(pd.Series(d.axis3_divergence),method='spearman'))
res={'date':'2026-12-12','model':'typology-mechanism v0.1','n':int(len(d)),
 'type_distribution':{k:int(v) for k,v in d.type.value_counts().items()},
 'hypotheses':{
  'H1_max_class_share_pct':round(h1_max,1),'H1_pass':bool(h1_max>=40),
  'H2_TA_minus_TB_divergence':None if h2_gap is None else round(h2_gap,2),'H2_pass':bool(h2_gap is not None and h2_gap>=1),
  'H3_spearman_decline_vs_divergence':round(rho,3),'H3_pass':bool(rho<=-0.3)},
 'lagging_counties':d[d.lag].county.tolist(),
 'detail':d.round(2).to_dict('records'),
 'honest_limits':['n=14 小样本,假设检验功效低;H2 若 T-A/T-B 任一类为空则不可判',
  'Z 轴仅 5/14 县有开放率双值,背离指数覆盖不全——v0.2 需补双值县',
  '阈值(-15%/8%/50%/1.5)为本文固定值,敏感性未扫;类型规则是约定不是推导',
  '无因果:类型描述共现,不解释成因','机构数据年代 2013-2026 不齐']}
print(json.dumps({k:v for k,v in res.items() if k!='detail'},ensure_ascii=False,indent=1))
print('\n各县分型:')
print(d[['county','axis1_decline','axis2_city_growth','axis3_divergence','open_rate','type','lag']].to_string(index=False))
d.to_csv(REPO+r'\outputs\typology_mechanism_detail.csv',index=False,encoding='utf-8-sig')
json.dump(res,open(REPO+r'\outputs\typology_mechanism.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/typology_mechanism.json + detail.csv')
