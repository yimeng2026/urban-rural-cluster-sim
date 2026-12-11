# -*- coding: utf-8 -*-
"""解析官方35城HTML原表(GB18030)→抽住宅均价;尝试2012 xls;填充面板模板;重跑弹性。"""
import re,os,csv,json,math,numpy as np,pandas as pd,glob
RAW=r'D:\official_35city_raw'; REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
CANON=['北京','天津','石家庄','太原','呼和浩特','沈阳','大连','长春','哈尔滨','上海','南京','杭州','宁波','合肥','福州','厦门','南昌','济南','青岛','郑州','武汉','长沙','广州','深圳','南宁','海口','重庆','成都','贵阳','昆明','西安','兰州','西宁','银川','乌鲁木齐']
def cells_of(tr):
    cs=re.findall(r'<td[^>]*>(.*?)</td>',tr,re.I|re.S)
    return [re.sub(r'&nbsp;','',re.sub(r'<[^>]+>','',c)).replace(' ','').strip() for c in cs]
def parse_html(fp):
    raw=open(fp,'rb').read()
    txt=None
    for enc in ['gb18030','utf-8','gbk']:
        try: txt=raw.decode(enc); break
        except: pass
    rows=re.findall(r'<tr[^>]*>.*?</tr>',txt,re.I|re.S)
    out={}
    for tr in rows:
        cs=cells_of(tr)
        nums=[c for c in cs if re.fullmatch(r'-?\d+(\.\d+)?',c)]
        if len(nums)<4: continue
        # 城市名: 该tr里含中文的cell(去空格)
        name=''.join(re.findall(r'[\u4e00-\u9fa5]', ' '.join(cs)))
        # 找连续两个整数价格在 [800,40000] 且非土地(后面还有小数)
        # 取该行所有整数值∈[800,40000]
        ip=[int(float(n)) for n in nums if re.fullmatch(r'\d+',n) and 800<=float(n)<=40000]
        # 住宅=这对价格里第2个(表头顺序: 商品房均价, 住宅均价); 若只有一个则用它
        price=None
        # 识别"住宅"列: 表头含#住 宅 对应第二个价格。用第2个in-range整数
        if len(ip)>=2: price=ip[1]
        elif len(ip)==1: price=ip[0]
        # 名称匹配
        cn=None
        for k in CANON:
            if k in name: cn=k; break
        if cn and price is not None: out[cn]=price
    return out

prices={}
for year in [2006,2007,2008,2009,2010,2011]:
    fp=glob.glob(os.path.join(RAW,f'{year}_*.HTM'))
    if not fp: print(year,'no htm'); continue
    d=parse_html(fp[0]); prices[year]=d
    print(year,'解析到城市数',len(d),' 北京',d.get('北京'),' 深圳',d.get('深圳'),' 上海',d.get('上海'))

# 2012 xls 尝试
try:
    x=pd.read_excel(os.path.join(RAW,'2012_Z0541C.xls'),header=None,dtype=str)
    print('2012 xls shape',x.shape)
except Exception as e:
    print('2012 xls 读取失败:',str(e)[:60])

# 写宽表
years=sorted(prices)
w=pd.DataFrame(index=CANON,columns=years,dtype=float)
for y in years:
    for c,v in prices[y].items(): w.loc[c,y]=v
w.to_csv(os.path.join(REPO,'panel','stats_gov_35city_html_parsed_wide.csv'))
print('宽表:',w.shape,' 非空单元:',int(w.notna().sum().sum()))
print(w.assign(**{}).to_string()) if len(w)<2 else None
