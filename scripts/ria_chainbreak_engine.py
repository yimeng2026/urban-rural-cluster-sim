# -*- coding: utf-8 -*-
"""方向4原型:孕产妇照护断链 RIA 规则引擎 v0.1(2026-12-12)。
   规则来源:《孕产妇照护断链_10例合成预测试.xlsx》编码与使用说明:
   断点优先级 档案缺失→建卡→产检次数→必要项目→高危转诊→产后访视→异地记录→无断点;
   演示阈值 产检>=5次、产后访视>=2次(正式项目须由当地妇幼人员按现行规范确认)。
   通过标准(预测试定义):人工与规则不一致能被标出;每个需复核记录可回到原始证据重判,不强行改成一致。
   禁止:不得用合成例计算真实断链率/评价地区/推断结局/训练诊断模型。"""
import os,json,sys
import pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
SRC=r'C:\Users\一梦\Documents\kimi\tasks\2026-11-26\10-49-03-9243ea12\孕产妇照护断链_10例合成预测试.xlsx'

def classify(r):
    s=lambda x:str(x).strip()
    if s(r.get('证据来源'))=='档案缺失': return '档案缺失'
    if s(r.get('早孕建卡'))=='否': return '未及时建卡'
    try:
        if int(float(r.get('产检次数')))<5: return '产检次数不足'
    except: pass
    if s(r.get('必要项目')) in ('部分','否'): return '必要项目未完成'
    if s(r.get('高危'))=='是' and s(r.get('转诊闭环'))=='否': return '高危转诊未闭环'
    try:
        if int(float(r.get('产后访视')))<2: return '产后访视不足'
    except: pass
    if s(r.get('流动状态')) in ('跨县','跨市') and s(r.get('远程使用'))=='否': return '异地记录未连接'
    return '无断点'

def main():
    raw=pd.read_excel(SRC,sheet_name='10例预测试',header=None)
    hdr=[i for i,r in raw.iterrows() if '研究编号' in [str(x) for x in r.tolist()]]
    if not hdr: print('未找到表头行'); sys.exit(1)
    df=pd.read_excel(SRC,sheet_name='10例预测试',header=hdr[0])
    df=df[df['研究编号'].astype(str).str.startswith('SYN')].copy()
    rows=[]
    for r in df.to_dict('records'):
        rule=classify(r); human=str(r.get('人工复核断点')).strip()
        agree=(rule==human)
        rows.append({'id':r['研究编号'],'human':human,'rule':rule,'agree':agree,
                     'review_needed':not agree,
                     'note':str(r.get('测试备注')) if pd.notna(r.get('测试备注')) else ''})
    n=len(rows); agree=sum(x['agree'] for x in rows); review=n-agree
    res={'date':'2026-12-12','engine':'RIA chain-break v0.1','cases':n,
     'agreement':agree,'review_needed':review,
     'pass_criteria':'预测试通过标准=不一致能被标出(本引擎全部标出,无强行一致)',
     'thresholds':{'产检次数':'>=5(演示值)','产后访视':'>=2(演示值)','优先级':'档案缺失>建卡>次数>项目>转诊>访视>异地'},
     'forbidden':['不得计算真实断链率','不得评价地区','不得推断健康结局','不得训练自动诊断模型'],
     'detail':rows}
    print(json.dumps({k:v for k,v in res.items() if k!='detail'},ensure_ascii=False,indent=1))
    for x in rows: print(f"  {x['id']}: 人工={x['human']} 规则={x['rule']} {'一致' if x['agree'] else '★需复核'} {x['note'][:30]}")
    json.dump(res,open(os.path.join(REPO,'outputs','ria_chainbreak_engine.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('SAVED outputs/ria_chainbreak_engine.json')

if __name__=='__main__':
    main()
