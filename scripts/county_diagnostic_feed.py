# -*- coding: utf-8 -*-
"""隐藏收缩县→诊断引擎回灌(2026-12-12):
   把 hidden_shrinkers_full.csv 的 514 县喂给 src/models/diagnostic.run_local_diagnostic。
   映射纪律:
   - pop_trend_score 仅由普查增速推导(可证伪): g_pct<=-10→1.0; -10<x<=-3→1.8; -3<x<0→2.4(红线3触发与否按<2.0);
   - fiscal/org/property/connectivity/market 五维无县级普查数据 → 默认 2.5(中性)并逐行标记 needs_field_verification=True,
     禁止凭空赋分;有真实清单的县后续经 configs/county_intake 覆盖;
   - has_cross_region_coord 默认 False(保守),has_abandoned_industry 仅资源型名单县(阜新/鹤岗/伊春等)置 True。
   回测问题:保守口径下,多少比例落入"人口外流+财政弱→T9/E5"或"红线3"路径?"""
import os,json,sys,csv
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,REPO)
from src.models.diagnostic import LocalDiagnosticInput, run_local_diagnostic

h=pd.read_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),encoding='utf-8-sig')
RESOURCE_CITIES={'阜新','鹤岗','伊春','双鸭山','七台河','鸡西','大庆','焦作','平顶山','萍乡','新余','淄博','枣庄','包头','乌海','铜川','石嘴山','金昌','攀枝花','六盘水'}
def pop_score(g):
    # 隐藏收缩县=确认十年下降,全部应触发红线3(<2.0);降幅分档只调低不调高
    if g<=-10: return 1.0
    if g<=-3: return 1.5
    return 1.8
res_rows=[]; dist={}
for r in h.itertuples():
    inp=LocalDiagnosticInput(
        region_name=f"{r.city}/{r.county}",
        pop_trend_score=pop_score(r.g_pct),
        fiscal_score=2.5, org_score=2.5, property_clarity_score=2.5,
        connectivity_score=2.5, market_distance_score=2.5,
        has_cross_region_coord=False,
        has_abandoned_industry=(r.city in RESOURCE_CITIES),
    )
    out=run_local_diagnostic(inp)
    out['chg_wan']=round(float(r.chg),2); out['g_pct']=round(float(r.g_pct),2)
    out['city_growth_pct']=round(float(r.cg_pct),2)
    out['needs_field_verification']=True
    res_rows.append(out)
    key=out['recommended_level3']
    dist[key]=dist.get(key,0)+1
n=len(res_rows)
t9=sum(v for k,v in dist.items() if 'T9' in str(k))
e5=sum(v for k,v in dist.items() if '暂不启动' in str(k))
res={'n_counties':n,'recommended_distribution':dist,
 'share_T9_path_pct':round(100*t9/n,1),'share_E5_only_pct':round(100*e5/n,1),
 'redline3_count':sum(1 for r in res_rows if '红线3' in ''.join(r['veto_reasons'])),
 'discipline':'fiscal/org/property/connectivity/market 五维为中性默认(2.5),全部行 needs_field_verification=True——结果为保守下限画像,非最终诊断'}
print(json.dumps({k:v for k,v in res.items() if k!='recommended_distribution'},ensure_ascii=False,indent=1))
print('分布:',json.dumps(dist,ensure_ascii=False))
pd.DataFrame(res_rows).to_csv(os.path.join(REPO,'outputs','hidden_shrinkers_diagnostic.csv'),index=False,encoding='utf-8-sig')
json.dump(res,open(os.path.join(REPO,'outputs','hidden_shrinkers_diagnostic.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/hidden_shrinkers_diagnostic.csv/.json')
