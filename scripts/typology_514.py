# -*- coding: utf-8 -*-
"""分型机制模型 v0.3:两段式第一段——X×Y 两轴铺满 514 隐藏收缩县(2026-12-12)
   X 收缩深度 = 县十年降幅%; Y 虹吸强度 = 市域十年增速%(六普→七普普查实数)
   类型规则与 v0.1 完全一致(阈值固定):
   T-A 内城置换 X<=-15 且 Y>=8 | T-B 结构衰定 X<=-15 且 Y<8
   T-C 慢速流失 -15<X<0 且 Y>=8 | T-D 温和收缩 -15<X<0 且 Y<8
   大样本假设:
   H1' 最大类占比>=40%(收缩深度主导) —— n=14 时 57.1% 通过,本文 514 县重测
   H4(新) T-A/T-B 比例在省会外圈省(冀鲁豫川苏)显著低于全国(虹吸省以衰定为主):
      用两比例检验,阈值 |z|>=1.96
   H5(新) 类型与流失规模相关:T-B 县均流失 >= T-D 县均流失(结构衰定更痛)
   输出: outputs/typology_514.json + panel/typology_514_assign.csv"""
import os,json,sys
import numpy as np,pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
d=pd.read_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),encoding='utf-8-sig')
d=d[(d.g_pct>-60)&(d.g_pct<60)]  # 同 v0.1 区划代理剔除
def typ(r):
    if r.g_pct<=-15: return 'T-A 内城置换型' if r.cg_pct>=8 else 'T-B 结构衰定型'
    return 'T-C 慢速流失型' if r.cg_pct>=8 else 'T-D 温和收缩型'
d['type']=d.apply(typ,axis=1)
dist=d.type.value_counts()
share=(dist/len(d)*100).round(1)
print('n=',len(d)); print(pd.DataFrame({'县数':dist,'占比%':share}).to_string())

# H4: 省会外圈省 T-A/T-B 比例 vs 全国
ring={'河北省','山东省','河南省','四川省','江苏省'}
inr=d[d.province.isin(ring)]; outr=d[~d.province.isin(ring)]
def ta_tb(x):
    a=(x.type=='T-A 内城置换型').sum(); b=(x.type=='T-B 结构衰定型').sum()
    return a,b,(a/(a+b) if a+b else None)
a1,b1,r1=ta_tb(inr); a2,b2,r2=ta_tb(outr)
# two-proportion z-test on T-A share among T-A+T-B
n1,n2=a1+b1,a2+b2; p=(a1+a2)/(n1+n2)
z=(r1-r2)/np.sqrt(p*(1-p)*(1/n1+1/n2)) if n1 and n2 and 0<p<1 else float('nan')
print(f'\nH4 外圈省 T-A/(T-A+T-B)={r1:.2f}({a1}/{n1}) vs 其余={r2:.2f}({a2}/{n2}) z={z:.2f}')

# H5: 类型间流失规模
mean_chg=d.groupby('type').chg.mean().round(2)
tb=float(mean_chg['T-B 结构衰定型']); td=float(mean_chg['T-D 温和收缩型'])
print('\n县均流失(万):\n',mean_chg.to_string())
print(f'H5: T-B {tb} <= T-D {td} → {tb<=td}')

# 与14县RIA子样本对照
led=pd.read_csv(os.path.join(REPO,'panel','ria_pilot10_ledger.csv',encoding='utf-8-sig')) if False else pd.read_csv(os.path.join(REPO,'panel','ria_pilot10_ledger.csv'),encoding='utf-8-sig')
match=[]
for r in led.itertuples():
    key=str(r.county)[:2]
    m=d[d.county.str.contains(key,na=False)]
    if len(m): match.append((str(r.county),m.iloc[0]['type']))
print('\n14县RIA台账在514分型中的归属:')
for c,t in match: print(' ',c,'→',t)

prov=d.groupby(['province','type']).size().unstack(fill_value=0)
prov['total']=prov.sum(axis=1)
top=prov.sort_values('total',ascending=False).head(10)
print('\n十省分型构成:'); print(top.to_string())

res={'date':'2026-12-12','model':'typology v0.3 stage-1 (X×Y full 514)','n':int(len(d)),
 'distribution':{k:int(v) for k,v in dist.items()},'share_pct':{k:float(v) for k,v in share.items()},
 'H1_retest':{'max_class':str(dist.idxmax()),'share_pct':float(share.max()),'pass':bool(share.max()>=40),
   'note':'n=14 时 57.1%(T-B);514 县重测见 share'},
 'H4':{'ring_TA_share':round(float(r1),3) if r1 else None,'rest_TA_share':round(float(r2),3) if r2 else None,
   'z':round(float(z),2),'pass':bool(abs(z)>=1.96 and r1 is not None and r2 is not None and r1<r2)},
 'H5':{'TB_mean_chg_wan':tb,'TD_mean_chg_wan':td,'pass':bool(tb<=td)},
 'top10_provinces':top.reset_index().to_dict('records'),
 'ria14_mapping':[{'county':c,'type':t} for c,t in match],
 'honest_limits':['阈值(-15/8)为固定约定,未扫敏感性;X/Y均为普查口径,不含2020后变化',
  'T-A 判定依赖市域增速>=8%——对超大城市外圈县可能低估(市域基数效应)',
  '类型是描述性分型,无因果;Z′(机构背离)仅在5县双值子样本作案例层(v0.2)']}
json.dump(res,open(os.path.join(REPO,'outputs','typology_514.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
d[['province','city','county','g_pct','cg_pct','chg','type']].to_csv(os.path.join(REPO,'panel','typology_514_assign.csv'),index=False,encoding='utf-8-sig')
print('\nSAVED outputs/typology_514.json + panel/typology_514_assign.csv')
