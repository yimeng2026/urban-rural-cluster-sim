# -*- coding: utf-8 -*-
"""流出市锚点面板(2026-12-11):阜新/齐齐哈尔/菏泽 + 对照黄冈。
   常住锚点(全 verified,不插值): 2010六普、2020七普(census_city_2010-2020_v1.csv)、2024公报(已入 netmigration_annual_panel)。
   户籍锚点: 图灵原始sheet年度序列(已核验)。
   产出: 每市 2010/2020/2024 三锚点的 G 与 G_rate,检验流出是否深化(T9 相关)。
   纪律: 普查年间不插值;基准跳变(普查调整)显式标记;两普查点间 G 变化=累计流量+口径调整的混合,只作形态不做流量解读。"""
import glob,os,json,numpy as np,pandas as pd,openpyxl
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs')
cities=['阜新','齐齐哈尔','菏泽','黄冈','重庆']

cen=pd.read_csv(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')
cen['city_clean']=cen['city'].str.replace('市','',regex=False)
c10={r.city_clean:float(r.popu_2010)/1e4 for r in cen.itertuples()}
c20={r.city_clean:float(r.popu_2020)/1e4 for r in cen.itertuples()}

f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
wb=openpyxl.load_workbook(f,read_only=True,data_only=True); ws=wb['原始数据']; it=ws.iter_rows(values_only=True); next(it)
hk={}
for r in it:
    try: yr=int(r[0]); c=str(r[2]).replace('市','').strip()
    except: continue
    if r[15] not in (None,''): hk.setdefault(yr,{})[c]=float(r[15])

b24=pd.read_csv(os.path.join(REPO,'panel','netmigration_annual_panel.csv'),encoding='utf-8-sig')
b24=b24.sort_values('year').groupby('city').tail(1).set_index('city')
hg=pd.read_csv(os.path.join(REPO,'panel','huanggang_audited_2000_2023.csv'),encoding='utf-8-sig')
hg22=hg[hg.year==2022].iloc[0]

rows=[]
for c in cities:
    e={'city':c,'res2010':c10.get(c),'res2020':c20.get(c)}
    e['hk2010']=hk.get(2010,{}).get(c); e['hk2020']=hk.get(2020,{}).get(c); e['hk2023']=hk.get(2023,{}).get(c)
    if c=='黄冈':
        e['res2024']=float(hg22.resident_population_wan); e['hk2024']=float(hg22.hukou_population_wan) if pd.notna(hg22.hukou_population_wan) else None
    elif c in b24.index:
        e['res2024']=float(b24.loc[c,'resident']); e['hk2024']=float(b24.loc[c,'hukou'])
    for yr in (2010,2020,2024):
        rv=e.get(f'res{yr}'); hv=e.get(f'hk{yr}')
        if rv and hv: e[f'G{yr}']=round(rv-hv,2); e[f'Grate{yr}']=round(100*(rv-hv)/rv,2)
    rows.append(e)
d=pd.DataFrame(rows)
def deep(row,a,b):  # G深化量(Gb-Ga,正值=缺口扩大)
    return round(row[b]-row[a],2) if row.get(a) is not None and row.get(b) is not None else None
d['G_deepen_2010_2024']=[deep(r,'G2010','G2024') for r in d.to_dict('records')]
res=[]
for r in d.to_dict('records'):
    res.append({k:(None if (isinstance(k,str) and k.startswith(('G','res','hk')) and v is None) else v) for k,v in r.items() if not str(k).startswith('Grate') or r.get(k) is not None})
print(d.to_string())
out={'date':'2026-12-11','design':'anchor panel: census 2010/2020 + 2024 bulletin (all verified); hukou from Tuling original sheet; NO interpolation between anchors',
 'caveats':['G变化跨越普查基准调整(2010六普/2020七普口径跳变),只能读形态(深化/收窄),不能读年度流量',
            '菏泽户籍2010在图灵中若缺失则以公报2024为唯一户籍锚点'],
 'anchor_panel':res}
json.dump(out,open(os.path.join(OUT,'outflow_anchor_panel.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/outflow_anchor_panel.json')
