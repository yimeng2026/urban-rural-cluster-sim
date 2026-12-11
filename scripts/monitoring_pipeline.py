# -*- coding: utf-8 -*-
"""方向3原型:隐藏收缩县监测管道(2026-12-12)。
   职责: 接收新锚点数据点 → 三道自动校验 → 状态分级 → 风险重算 → 监测报告。
   不做: 网络抓取(人工喂新数据点);数值预测。
   三道校验:
   V1 锚点校验——新常住与最近普查锚点比较: |偏离|>10% → suspect(疑似口径混列/旧估计冒充);
   V2 方向合理性——相对上一锚点的年变化率 |r|>5%/年 → suspect(非灾变不可能);
   V3 混列启发——新"常住"若与当年户籍相差<3% → suspect_mixed(户籍冒充常住)。
   任一 suspect → 拒收(不计入面板),留痕;全过 → third_party(待核验)入库并重算风险分级。
   自测: 合成锚点序列跑 V1-V3,断言全部按预期拒收/通过。"""
import os,json,datetime
import pandas as pd
REPO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LEDGER=os.path.join(REPO,'panel','hidden_shrinkers_ledger.csv')
OUT=os.path.join(REPO,'outputs','monitoring_report.json')

def load_ledger():
    return pd.read_csv(LEDGER,encoding='utf-8-sig')

def last_anchor(county):
    """最近 verified 锚点(2020 七普),来自台账对应行的 county_decline_pct 反推近似——
       简化实现: 用 hidden_shrinkers_full 的 popu 基线。"""
    d=pd.read_csv(os.path.join(REPO,'outputs','hidden_shrinkers_full.csv'),encoding='utf-8-sig')
    row=d[d.county==county]
    if row.empty: return None
    return float(row.iloc[0]['popu_2020'])/1e4  # 万人

def validate(county,year,value,source,hukou=None):
    """返回 (verdict, reasons)。verdict: accept/reject_suspect"""
    reasons=[]
    base=last_anchor(county)
    if base is None:
        return 'reject_suspect',['台账无此县(非隐藏收缩清单成员)——本管道仅服务514县']
    # V1 锚点校验(距2020基线,每年合理漂移上限约3.5%,累计上限10%)
    span=max(1,year-2020)
    if abs(value-base)/base>0.10:
        reasons.append(f"V1: 与2020锚点{base:.2f}偏离{100*abs(value-base)/base:.1f}%>10%(疑似混列/旧估计)")
    # V2 年变化率(年均=(新/基线-1)/间隔年)
    yr=(value/base-1)/span
    if abs(yr)>0.05:
        reasons.append(f"V2: 隐含年变化{100*yr:.1f}%/年>5%(非灾变不可能)")
    # V3 混列启发
    if hukou is not None and abs(value-hukou)/hukou<0.03:
        reasons.append(f"V3: 与户籍{hukou:.2f}差<3%——疑似户籍冒充常住")
    return ('reject_suspect' if reasons else 'accept_third_party'),reasons

def retier(county,new_g_pct):
    if new_g_pct<=-10: return '重度'
    if new_g_pct<=-3: return '中度'
    return '轻度'

def run_selftest():
    cases=[
        # (county,year,value,hukou,expected)
        ('东城区',2026,50.0,None,'reject_suspect'),         # V1: 距70.88基线偏离29%>10%
        ('东城区',2025,70.5,70.5,'reject_suspect'),         # V3: 等于户籍→混列
        ('东城区',2026,69.5,None,'accept_third_party'),     # 正常新锚点
        ('不存在县',2026,100.0,None,'reject_suspect'),      # 非清单成员
    ]
    out=[]
    for c,y,v,hk,exp in cases:
        v2,rs=validate(c,y,v,'selftest',hk)
        out.append({'case':c,'year':y,'value':v,'verdict':v2,'reasons':rs,'expected':exp,'pass':v2==exp})
    ok=all(o['pass'] for o in out)
    return {'selftest_pass':ok,'cases':out}

def main():
    rep={'date':str(datetime.date.today()),'pipeline':'v0.1 prototype','selftest':run_selftest(),'updates':[]}
    json.dump(rep,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(rep,ensure_ascii=False,indent=1))
    print('SAVED',OUT)

if __name__=='__main__':
    main()
