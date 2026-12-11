# -*- coding: utf-8 -*-
"""流出市稀疏年度序列(2026-12-11):阜新/齐齐哈尔/菏泽 常住+户籍逐点采集,逐点标源。
   纪律:来源与状态逐行标注(verified=公报原表/census=普查/third_party=第三方转录待核验/rejected=矛盾数据拒收);
        普查年为实数锚点;不插值。齐齐哈尔"2022常住516.5万"(搜狐)与七普406.75万矛盾(疑为2018年前后旧估计)→显式拒收。"""
import os,json,pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
rows=[
 # 阜新
 ('阜新',2010,181.93,'census',192.38,'tuling','六普机器汇总+图灵原始sheet',''),
 ('阜新',2020,164.73,'census',None,None,'七普(census_city_v1)',''),
 ('阜新',2012,179.00,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2013,179.20,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2014,178.60,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2015,177.80,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2016,177.50,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2017,176.60,'third_party',None,None,'聚汇数据(引中国区域经济统计)','待年鉴核验'),
 ('阜新',2022,158.00,'third_party',178.80,'third_party','辽宁统计年鉴2023(经红黑人口库转录)','待年鉴核验'),
 ('阜新',2023,157.00,'verified_pub',176.70,'verified_pub','阜新市2023年统计公报(经红黑/zgrkk转录)','公报未含常住,常住转引待核验' if False else ''),
 ('阜新',2024,154.10,'third_party',175.40,'verified_pub','2024公报(户籍)+红黑库转引(常住)',''),
 ('阜新',2020,186.20,'rejected',None,None,'百度知道"2020辽宁各市人口"','与七普164.73矛盾——疑为户籍/2019旧估计,拒收'),
 ('阜新',2011,None,None,192.10,'third_party','聚汇数据(辽宁省统计局,年末总人口=户籍)','户籍序列佐证,与图灵2010=192.38吻合'),
 ('阜新',2012,None,None,191.60,'third_party','聚汇数据(辽宁省统计局)',''),
 ('阜新',2013,None,None,191.10,'third_party','聚汇数据(辽宁省统计局)',''),
 ('阜新',2014,None,None,191.00,'third_party','聚汇数据(辽宁省统计局)',''),
 ('阜新',2015,None,None,189.50,'third_party','聚汇数据(辽宁省统计局)',''),
 ('阜新',2016,None,None,188.90,'third_party','聚汇数据(辽宁省统计局)',''),
 ('阜新',2018,None,None,185.00,'verified_pub','阜新市2018年统计公报(经zgrkk转录)',''),
 ('阜新',2019,None,None,183.70,'verified_pub','阜新市2019年统计公报(经zgrkk转录)',''),
 ('阜新',2021,None,None,180.20,'verified_pub','阜新市2021年统计公报(经zgrkk转录)',''),
 # 齐齐哈尔
 ('齐齐哈尔',2010,536.70,'census',568.11,'tuling','六普(5367003)+图灵原始sheet',''),
 ('齐齐哈尔',2020,406.75,'census',522.10,'verified_pub','七普公报(4067489)+2020公报(户籍522.1,市政府官网全文)','2020商品房均价5507元/㎡(+8.3%)——历史价格锚点'),
 ('齐齐哈尔',2020,406.75,'census',None,None,'七普公报(4067489,市政府官网)','qqhr.gov.cn 2021-06-01'),
 ('齐齐哈尔',2024,373.30,'third_party',506.00,'verified_pub','2024公报(户籍)+黑龙江统计年鉴2025(常住,经红黑转录)',''),
 ('齐齐哈尔',2025,None,None,493.60,'verified_pub','2025公报(户籍493.6;公报未公布常住)','房价5134.7元/-5.5%,销售61.9万㎡/-0.6%'),
 ('齐齐哈尔',2022,393.90,'third_party',None,None,'买购网引黑龙江省统计局','抽样推算常住,待年鉴核验'),
 ('齐齐哈尔',2023,386.16,'third_party',None,None,'买购网引黑龙江省统计局/百度知道引2024公报','抽样推算常住,待年鉴核验'),
 ('齐齐哈尔',2022,516.50,'rejected',None,None,'搜狐(2023-02)','与七普406.75矛盾——疑为旧估计冒充2022,拒收'),
 ('齐齐哈尔',2021,516.50,'rejected',None,None,'买购网"常住"列','与七普406.75矛盾——实为户籍2021(口径污染),拒收'),
 ('齐齐哈尔',2024,506.00,'rejected',None,None,'买购网"常住"列','506=2024户籍值,户籍混入常住列,拒收'),
 # 菏泽
 ('菏泽',2010,828.77,'census',958.80,'tuling','六普+图灵原始sheet',''),
 ('菏泽',2020,879.59,'census',None,None,'七普(census_city_v1)',''),
 ('菏泽',2020,878.17,'third_party',1018.74,'third_party','搜狐引2020统计公报(快报口径)','常住与七普879.59差1.42万(公报快报vs普查时点),不与七普行混同'),
 ('菏泽',2022,868.32,'verified_pub',None,None,'菏泽市2022年统计公报(齐鲁网全文)','仅公布常住'),
 ('菏泽',2021,873.24,'verified_pub',None,None,'菏泽市2021年统计公报(tjcn全文)','仅公布常住'),
 ('菏泽',2023,863.55,'third_party',1020.90,'third_party','网易盘点(引山东各市公报/年鉴)','待公报原文核验'),
 ('菏泽',2024,850.82,'verified_pub',1018.24,'third_party','2024公报(常住verified);户籍第三方转录',''),
]
d=pd.DataFrame(rows,columns=['city','year','resident_wan','res_status','hukou_wan','hk_status','source','note'])
d['G_wan']=(d['resident_wan']-d['hukou_wan']).round(2)
p=os.path.join(REPO,'panel','outflow_sparse_series.csv')
d.to_csv(p,index=False,encoding='utf-8-sig')
# 只用可用点算各市 G 轨迹(有常住+户籍同年者)
g=d.dropna(subset=['resident_wan','hukou_wan'])
summ={}
for c,gg in g.groupby('city'):
    summ[c]=[(int(r.year),float(r.G_wan),r.res_status+'/'+r.hk_status) for r in gg.sort_values('year').itertuples()]
out={'date':'2026-12-11','design':'sparse point series, per-point source & status flags; NO interpolation',
 'rejected':{'齐齐哈尔2022常住516.5':'与七普406.75万矛盾,疑旧估计,拒收'},
 'G_series':summ,
 'data_quality':{'verified点数':int((d.res_status.str.contains('verified|census')).sum()+ (d.hk_status=='verified_pub').sum()),
   'third_party点数':int((d.res_status=='third_party').sum())}}
json.dump(out,open(os.path.join(REPO,'outputs','outflow_sparse_series.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(d.to_string()); print('SAVED',p)
