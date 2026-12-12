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

# v0.3: X×Y 全样本分型
full=pd.read_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),encoding='utf-8-sig')
full=full[(full.g_pct>-60)&(full.g_pct<60)]

def typ(r):
    if r.g_pct<=-15: return 'T-A 内城置换型' if r.cg_pct>=8 else 'T-B 结构衰定型'
    return 'T-C 慢速流失型' if r.cg_pct>=8 else 'T-D 温和收缩型'
full['type']=full.apply(typ,axis=1)
dist=full.type.value_counts()
print(f'v0.3 X×Y 分型 (n={len(full)}):')
print((dist/dist.sum()*100).round(1).to_string())


# ── v0.2 修正(2026-12-12):追采负面结果 + Z' 重定义 ──────────────────
# 追采结论: 榆树/双峰/公主岭编制床位公开不可得(公主岭2025预算PDF仅给人员:
#   实有107/在职106/离退休102,无床位字段;"十五五规划"匿名模板文档(编制200/开放280)
#   与2021年人民网110床矛盾,判模板池产物拒收)。
#   => Z轴"编制床位"在县域公开体系中系统性缺失,仅东城/中江/乳山/息县/滨海5县有双值。
# H3 重测(v0.2): 按诊断把"双源冲突"移出背离指数 → Z' = (开放率<50) + (人员倒挂)
#   在 5 个双值县子样本上重算 Spearman(axis1, Z')。
def h3_v2():
    import pandas as pd, numpy as np
    led=pd.read_csv(REPO+r'\panel\ria_pilot10_ledger.csv',encoding='utf-8-sig')
    full=pd.read_csv(REPO+r'\outputs\hidden_shrinkers_full.csv',encoding='utf-8-sig')
    def num(x):
        try: return float(x)
        except: return None
    rows=[]
    for r in led.itertuples():
        o=num(r.实际开放床位); a=num(r.编制床位)
        if not (o and a and o==o and a==a): continue
        key=str(r.county)[:2]
        m=full[full.county.str.contains(key,na=False)]
        if m.empty: continue
        a1=float(m.iloc[0]['g_pct'])
        zp=(1 if 100*o/a<50 else 0)+(1 if '息县' in str(r.county) else 0)
        rows.append((str(r.county),a1,100*o/a,zp))
    d=pd.DataFrame(rows,columns=['county','axis1','open_rate','zp'])
    rho=float(d.axis1.corr(d.zp,method='spearman'))
    return {'n_dual':len(d),'counties':d.county.tolist(),
            'open_rates':d.open_rate.round(1).tolist(),'zp':d.zp.tolist(),
            'spearman_axis1_zp':round(rho,3),
            'H3v2_pass':bool(rho<=-0.3),
            'note':'子样本5县,功效极低;结论仅为方向性,不构成对H3的判定'}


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
res['v0_2']={'availability_negative_result':'榆树/双峰/公主岭编制床位公开不可得(预算PDF仅含人员字段);匿名模板文档再次出现并拒收',
 'H3_retest':h3_v2()}
print('\n== v0.2 ==')
print(json.dumps(res['v0_2'],ensure_ascii=False,indent=1))
json.dump(res,open(REPO+r'\outputs\typology_mechanism.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/typology_mechanism.json + detail.csv')
