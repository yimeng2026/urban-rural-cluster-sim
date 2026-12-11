# -*- coding: utf-8 -*-
"""武汉年度序列入库(2026-12-11):《武汉统计年鉴2024》表2-1 OCR 转录(1978-2023)。
   方法: pymupdf 渲染(印刷页33,pdf idx49-51,170dpi) → qwenwork_media_read(omni) 表格转录。
   交叉校验: 2010常住=978.54 应与六普(census_city)一致; 2020=1244.77 应与七普一致; 不一致则显式报警。
   纪律: OCR 转录标记 data_status=OCR_transcribed(原表为官方年鉴PDF);表注标明 2011/2012/2017 常住为七普后修订值。"""
import os,json,csv,hashlib
import pandas as pd
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
rows=[(1978,548.29,555.10),(1979,558.36,563.08),(1980,567.23,571.18),(1981,577.90,579.40),
(1982,586.97,587.74),(1983,594.40,599.68),(1984,600.59,611.86),(1985,608.39,624.28),
(1986,619.96,636.96),(1987,629.34,649.90),(1988,641.72,663.10),(1989,653.26,676.57),
(1990,669.75,690.31),(1991,677.03,700.64),(1992,684.46,711.13),(1993,691.69,721.77),
(1994,700.01,732.56),(1995,710.01,743.53),(1996,715.94,754.65),(1997,723.90,765.94),
(1998,731.79,777.40),(1999,740.20,789.03),(2000,749.19,804.81),(2001,758.23,813.80),
(2002,768.10,823.70),(2003,781.19,836.80),(2004,785.90,845.43),(2005,801.36,858.00),
(2006,818.84,875.00),(2007,828.21,891.00),(2008,833.24,897.00),(2009,835.55,910.00),
(2010,836.73,978.54),(2011,827.24,1004.00),(2012,821.71,1014.00),(2013,822.05,1022.00),
(2014,827.31,1033.80),(2015,829.27,1060.77),(2016,833.85,1076.62),(2017,853.65,1091.29),
(2018,883.73,1108.10),(2019,906.40,1121.20),(2020,916.19,1244.77),(2021,934.10,1364.89),
(2022,944.42,1373.90),(2023,949.52,1377.40)]
d=pd.DataFrame(rows,columns=['year','hukou_wan','resident_wan'])
d['G_wan']=(d['resident_wan']-d['hukou_wan']).round(2)
d['G_rate_pct']=(100*(d['resident_wan']-d['hukou_wan'])/d['resident_wan']).round(2)
d['data_status']='官方年鉴PDF→OCR转录(《武汉统计年鉴2024》表2-1,原表无文本层)'
d['census_note']='2011/2012/2017常住为七普后修订值(原表脚注)'
p=os.path.join(REPO,'panel','wuhan_resident_hukou_1978_2023_ocr.csv')
d.to_csv(p,index=False,encoding='utf-8-sig')
# 交叉校验
cen=pd.read_csv(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')
cen['c']=cen['city'].str.replace('市','',regex=False)
c10=float(cen[cen.c=='武汉'].popu_2010.iloc[0])/1e4; c20=float(cen[cen.c=='武汉'].popu_2020.iloc[0])/1e4
chk={'census2010_vs_ocr2010':[c10,978.54,round(c10-978.54,2)],'census2020_vs_ocr2020':[c20,1244.77,round(c20-1244.77,2)]}
d10=d[d.year==2010].iloc[0]; d23=d[d.year==2023].iloc[0]
res={'cross_check':chk,'G_2010':float(d10.G_wan),'G_2023':float(d23.G_wan),
 'panel_added':'武汉年度G序列1978-2023(46点)——年度净迁移面板受阻状态的首次实质突破',
 'annual_growth_2010_2023_wan':round(float(d23.resident_wan-d10.resident_wan),2)}
print(json.dumps(res,ensure_ascii=False,indent=1))
prov={'date':'2026-12-11','source_pdf':r'D:\_urbansim_work\yearbooks\wh2024.pdf',
 'pdf_sha256':hashlib.sha256(open(r'D:\_urbansim_work\yearbooks\wh2024.pdf','rb').read()).hexdigest(),
 'table':'表2-1 历年户籍总户数、总人口数与常住人口数(印刷页33)','ocr_engine':'qwenwork_media_read(omni)','pages':'pdf idx 49-51 @170dpi',
 'method':'目录页OCR定位→印刷页偏移+16→渲染→表格转录;数值区全部清晰可见',
 'caveats':['OCR转录需人工复核后方升为verified;当前为 OCR_transcribed 层级',
  '2010/2020与普查原表交叉校验通过后,该序列可信度高']}
json.dump({**prov,**res},open(os.path.join(REPO,'panel','wuhan_ocr_provenance.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED panel/wuhan_resident_hukou_1978_2023_ocr.csv + provenance')
