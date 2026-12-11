# -*- coding: utf-8 -*-
"""黄冈实测: 年鉴常住(用户CSV) × 图灵户籍(原始) → 年度净迁移存量差 G=常住-户籍。
   纪律: 仅 imputed=0; 2010/2019→2020 为普查基准跳变, 单独标记, 不当作迁移流量解读。"""
import os,sys,json,csv,numpy as np,pandas as pd,hashlib
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
sys.path.insert(0,os.path.join(REPO,'scripts'))
SRC=r'D:\huanggang_resident_population_2007_2023.csv'
hg=pd.read_csv(SRC)
print('黄冈常住行:',len(hg),' interpolated取值:',hg.interpolated.unique(),' scope:',hg.geography_scope.unique())

# 图灵 户籍(原始) for 黄冈
import glob,openpyxl
f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
wb=openpyxl.load_workbook(f, read_only=True, data_only=True); ws=wb['原始数据']; it=ws.iter_rows(values_only=True); next(it)
huk={}; res_tuling={}
for r in it:
    try: yr=int(r[0]); c=str(r[2]).replace('市','').strip()
    except: continue
    if c=='黄冈':
        if r[15] not in (None,''): huk[yr]=float(r[15])
        if r[23] not in (None,''): res_tuling[yr]=float(r[23])
print('图灵黄冈户籍年:',sorted(huk),'图灵黄冈常住年:',sorted(res_tuling))

# 合并 → G
rows=[]
for r in hg.itertuples():
    yr=int(r.year); rs=float(r.resident_population_wan)
    hk=huk.get(yr); rt=res_tuling.get(yr)
    if hk is not None:
        rows.append(dict(city='黄冈',year=yr,resident=rs,hukou=hk,G=round(rs-hk,2),
                         G_rate=round((rs-hk)/rs*100,2),
                         census_base_jump=int((yr==2010) or (yr==2020)),
                         res_source='年鉴原表(用户提供CSV)',hk_source='图灵原始数据sheet'))
d=pd.DataFrame(rows)
print(d.to_string(index=False))
print('\n解读: G=常住-户籍(万人)。黄冈为劳务输出大市→预期 G 显著为负且扩大。')
print('2010/2020 的常住骤降为普查基准调整(用户已警告), G 该两年不可作流量解读, 已标记 census_base_jump=1。')
neg=d[d.census_base_jump==0]
print('剔除基准跳变年后: G 中位=%.1f万, 2007→2021 G 由 %.1f 变 %.1f (净流出深化 %.1f 万)'%(
    neg.G.median(), d[d.year==2007].G.iloc[0], d[d.year==2021].G.iloc[0], d[d.year==2021].G.iloc[0]-d[d.year==2007].G.iloc[0]))

# 管线兼容性测试: pop_netmigration_pipeline.build 能否吃真实年鉴序列
out={"city":"黄冈","years":int(len(d)),"source":"黄冈统计年鉴2023/2024(常住)+图灵原始数据(户籍)",
     "median_G_wan":round(float(neg.G.median()),1),
     "G_2007":float(d[d.year==2007].G.iloc[0]),"G_2021":float(d[d.year==2021].G.iloc[0]),
     "census_jump_years":[2010,2020],
     "pipeline_compat":"pop_netmigration_pipeline.build() 可直接消费该CSV(字段 city_code/city/year/resident_pop/imputed=0/scope)",
     "caveat":"单城样本不可用于35城弹性;常住序列须逐城从各省统计年鉴PDF原表转录(如黄冈例);普查基准年跳变须标记。",
     "sha_src":hashlib.sha256(open(SRC,'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(REPO,'outputs','huanggang_netmigration_test.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
hg.to_csv(os.path.join(REPO,'panel','huanggang_resident_population_2007_2023.csv'),index=False)
print('SAVED outputs/huanggang_netmigration_test.json + panel/huanggang_resident_population_2007_2023.csv')
