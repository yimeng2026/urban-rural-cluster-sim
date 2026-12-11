# -*- coding: utf-8 -*-
"""多城年度净迁移合并器：
   用法: python merge_city_intake.py <含若干城市常住CSV的目录或单个CSV> [输出目录]
   约定(黄冈格式): city_code,city,year,resident_population_wan,unit,indicator,
                  geography_scope,data_status,interpolated,source_table,source_url
   行为: ①合并所有城市(仅interpolated=0) ②联图灵原始户籍(按城市名) ③算G=常住-户籍
        ④标记普查基准跳变年(2010/2020) ⑤输出年度净迁移面板+覆盖报告(还缺哪些城)。
   之后每新增一座城的CSV, 重跑一次即自动扩面板。"""
import sys,os,glob,json,csv,hashlib
import pandas as pd, numpy as np, openpyxl
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
CANON35=['北京','天津','石家庄','太原','呼和浩特','沈阳','大连','长春','哈尔滨','上海','南京','杭州','宁波','合肥','福州','厦门','南昌','济南','青岛','郑州','武汉','长沙','广州','深圳','南宁','海口','重庆','成都','贵阳','昆明','西安','兰州','西宁','银川','乌鲁木齐']

def load_hukou():
    f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
    wb=openpyxl.load_workbook(f, read_only=True, data_only=True); ws=wb['原始数据']; it=ws.iter_rows(values_only=True); next(it)
    huk={}
    for r in it:
        try: yr=int(r[0]); c=str(r[2]).replace('市','').strip()
        except: continue
        if r[15] not in (None,''): huk.setdefault(c,{})[yr]=float(r[15])
    return huk

def gather(src):
    files=[]
    if os.path.isdir(src):
        files=glob.glob(os.path.join(src,'*.csv'))+glob.glob(os.path.join(src,'*.xlsx'))
        files=[f for f in files if 'intake_template' not in os.path.basename(f)]
    else: files=[src]
    frames=[]
    for fp in files:
        try:
            df=pd.read_csv(fp,dtype=str) if fp.endswith('.csv') else pd.read_excel(fp,dtype=str)
        except Exception as e:
            print('skip',os.path.basename(fp),str(e)[:40]); continue
        if 'resident_population_wan' not in df.columns: continue
        df['interpolated']=pd.to_numeric(df['interpolated'],errors='coerce').fillna(0)
        df=df[df['interpolated']==0]                      # 只收原始转录
        df['resident_population_wan']=pd.to_numeric(df['resident_population_wan'],errors='coerce')
        df['year']=pd.to_numeric(df['year'],errors='coerce')
        df['city']=df['city'].astype(str).str.replace('市','',regex=False).str.strip()
        cols=['city_code','city','year','resident_population_wan','source_table','source_url']
        if 'hukou_population_wan' in df.columns: cols.append('hukou_population_wan')
        frames.append(df[cols].dropna(subset=['resident_population_wan','year']))
        print('并入:',os.path.basename(fp),'→',df['city'].nunique(),'城',len(df),'行')
    if not frames: return pd.DataFrame(columns=['city','year','resident'])
    return pd.concat(frames,ignore_index=True).drop_duplicates(subset=['city','year'])

def main(src, outdir):
    res=gather(src)
    huk=load_hukou()
    rows=[]; jumps=0
    for r in res.itertuples():
        yr=int(r.year); rs=float(r.resident_population_wan)
        hk=getattr(r,'hukou_population_wan',None)   # 年鉴自带户籍(口径与常住一致)优先
        hk = float(hk) if (hk not in (None,'','nan') and hk==hk) else huk.get(r.city,{}).get(yr)
        if hk is None: continue
        jump=1 if (yr==2010 or yr==2020) else 0; jumps+=jump
        rows.append(dict(city=r.city,year=yr,resident=round(rs,2),
                         hukou=round(hk,2),G=round(rs-hk,2),
                         G_rate=round((rs-hk)/rs*100,2),
                         census_base_jump=jump,
                         source=str(r.source_table)[:40],source_url=str(r.source_url)[:80]))
    panel=pd.DataFrame(rows).sort_values(['city','year'])
    have=sorted(panel.city.unique()) if len(panel) else []
    missing=[c for c in CANON35 if c not in have]
    os.makedirs(outdir,exist_ok=True)
    panel.to_csv(os.path.join(outdir,'netmigration_annual_panel.csv'),index=False)
    summ={"cities_with_annual_netmigration":have,"n_cities":len(have),"obs":int(len(panel)),
          "census_jump_rows":int(jumps),"missing_of_35":missing,"missing_count":len(missing)}
    json.dump(summ,open(os.path.join(outdir,'netmigration_panel_status.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(f"[年度净迁移面板] 城市={len(have)}/35 观测={len(panel)} 普查跳变行={jumps}")
    print("  已并:",have)
    print("  还缺:",missing)
    print("SAVED netmigration_annual_panel.csv + netmigration_panel_status.json")

if __name__=='__main__':
    src=sys.argv[1] if len(sys.argv)>1 else 'D:/'
    outd=sys.argv[2] if len(sys.argv)>2 else os.path.join(REPO,'panel')
    main(src,outd)
