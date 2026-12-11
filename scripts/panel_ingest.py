# -*- coding: utf-8 -*-
"""绝对值面板入库审计器：落实用户 5 条数据质量规则。
   用法：python panel_ingest.py <原始导出.csv> [输出目录]   ； 自检：--selftest
   规则：①缺失留空(不插值)②销售额/面积保留原始③均价 P=销售额/面积 由本器重算④
        挂牌/成交/参考分别标识⑤统一区划代码 adcode + 保留区划调整标记;插值行单独隔离。
   不臆造任何数值；无真实原文件时只跑自检。"""
import sys, os, json, hashlib
import pandas as pd, numpy as np

COLMAP = {
 'city': ['city','城市','市','地级市','CityName','City','名称'],
 'year': ['year','年份','Year'],
 'month': ['month','月份','月','时间'],
 'adcode': ['adcode','city_code','区划代码','行政区划代码','CityCode','code'],
 'sales_value': ['商品住宅销售额','住宅销售额','商品房销售额-住宅','ResidentialSalesValue','住宅销售金额','sales_value'],
 'sales_area':  ['商品住宅销售面积','住宅销售面积','商品房销售面积-住宅','ResidentialSalesArea','sales_area'],
 'stock_area':  ['商品房待售面积-住宅','待售面积','库存','stock_area'],
 'rent_mean':   ['平均租金','平米租金','rent_mean'],
 'rent_median': ['租金中位数','rent_median'],
 'rent_sample_n':['样本量','rent_sample_n'],
 'ref_sale_price': ['参考售价','rent_ref_price'],
 'rent_to_sale': ['租售比','rent_to_sale'],
 'price':        ['住宅平均销售价格','商品房住宅平均销售价格','住宅销售价格','商品住宅销售价格','residential_price','平均销售价格'],
 'income':      ['城镇居民人均可支配收入','UrbanIncome','人均可支配收入'],
 'rent_type':   ['租金类型','挂牌成交','rent_type'],
 'data_source': ['数据来源','source','data_source','贡献方'],
}

# 按数据商的显式单位（元换算系数）；来源键=用户 §1/§2 命名。price= value_yuan / area_m2 → 元/㎡
UNIT_PRESETS = {
 'zhongli':    {'sales_value': 1e6,  'sales_area': 1e3},   # 众鲤: 百万元, 千平方米
 'shuyanlab':  {'sales_value': 1e4,  'sales_area': 1e4},   # 数研Lab/知行: 万元, 万平方米
 'zxdata':     {'sales_value': 1e4,  'sales_area': 1e4},   # 知行经管: 万元, 万平方米
 'geodata28':  {'rent_mean': 1.0,    'ref_sale_price': 1.0},  # 28城: 元/㎡·月, 参考售价 元/㎡(已是元)
}
SOURCE_HINTS = {'众鲤':'zhongli','zldata':'zhongli','数研':'shuyanlab','sydatalab':'shuyanlab',
                '知行':'zxdata','zxdata':'zxdata','地球系统':'geodata28','geodata':'geodata28','租赁':'geodata28'}

def pick(df, key):
    for cand in COLMAP[key]:
        for c in df.columns:
            if str(c).strip()==cand or cand.lower()==str(c).strip().lower():
                return c
    return None

def guess_source(df, path):
    blob=(os.path.basename(path)+ ' ' + ' '.join(str(c) for c in df.columns)).lower()
    text=blob
    for k,v in SOURCE_HINTS.items():
        if k.lower() in text: return v
    return None

def to_yuan_per_sqm(sales_value, sales_area, unit=None):
    """unit: {'sales_value':元,'sales_area':㎡} 系数; None→按量级自动判(兜底)。"""
    sv=pd.to_numeric(sales_value,errors='coerce'); sa=pd.to_numeric(sales_area,errors='coerce')
    if unit is not None:
        f_v, f_a = unit['sales_value'], unit['sales_area']
    else:
        mv,ma=np.nanmedian(sv),np.nanmedian(sa)
        f_v = 1e4 if (not np.isnan(mv) and mv>1e3) else 1e6
        f_a = 1e4 if (not np.isnan(ma) and ma<1e5) else 1e3
    return sv*f_v/(sa*f_a), dict(value_scale=f_v, area_scale=f_a)

def detect_interp(series):
    x=pd.to_numeric(series,errors='coerce')
    if x.notna().sum()<4: return False
    d=x.dropna().diff().dropna()
    if len(d)<3: return False
    return bool(d.std()/(abs(d.mean())+1e-9) < 1e-6)          # 近乎等差=疑似线性插值

def adcode_join(df, census_csv):
    try:
        cen=pd.read_csv(census_csv,usecols=['city','city_code'])
    except Exception:
        return df
    cen['key']=cen['city'].astype(str).str.replace('市','').str.strip()
    df['key']=df['city'].astype(str).str.replace('市','').str.strip()
    m=dict(zip(cen['key'],cen['city_code']))
    df['adcode_unified']=[str(m.get(k,'')) for k in df['key']]
    df['adcode_missing']=df['adcode_unified']==''
    return df

def ingest(path, outdir):
    df=pd.read_csv(path)
    src=guess_source(df,path)
    rep={'input':os.path.basename(path),'sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),
         'rows':len(df),'detected_source':src,'unit_basis':('preset:'+src) if (src and src in UNIT_PRESETS and ('sales_value' in UNIT_PRESETS.get(src,{}) or src=='geodata28')) else 'auto_infer','cols_detected':{}}
    c={k:pick(df,k) for k in COLMAP}
    rep['cols_detected']={k:v for k,v in c.items() if v}
    out=pd.DataFrame()
    for col,key in [('city','city'),('year','year'),('month','month')]:
        if c.get(key) is not None: out[col]=df[c[key]]
    if c.get('sales_value'): out['residential_sales_raw']=df[c['sales_value']]
    if c.get('sales_area'):  out['residential_area_raw']=df[c['sales_area']]
    if c.get('stock_area'):  out['stock_area_raw']=df[c['stock_area']]
    if c.get('income'):      out['urban_income_raw']=df[c['income']]
    if c.get('rent_mean'):   out['rent_mean']=pd.to_numeric(df[c['rent_mean']],errors='coerce')
    if c.get('rent_median'): out['rent_median']=pd.to_numeric(df[c['rent_median']],errors='coerce')
    if c.get('rent_sample_n'): out['rent_sample_n']=pd.to_numeric(df[c['rent_sample_n']],errors='coerce')
    if c.get('ref_sale_price'): out['ref_sale_price']=pd.to_numeric(df[c['ref_sale_price']],errors='coerce')
    if c.get('rent_to_sale'): out['rent_to_sale']=pd.to_numeric(df[c['rent_to_sale']],errors='coerce')
    if c.get('rent_type'):   out['rent_type']=df[c['rent_type']]
    else: out['rent_type']='unknown'   # 挂牌/成交/参考 需人工按来源标注，缺失记 unknown(不臆断)
    unit=UNIT_PRESETS.get(src) if src else None
    if c.get('price') is not None:
        out['residential_price_computed']=pd.to_numeric(df[c['price']],errors='coerce')  # 官方年鉴直接给的绝对价(元/㎡)
        rep['price_basis']='official_absolute'
    elif c.get('sales_value') and c.get('sales_area'):
        P,scales=to_yuan_per_sqm(df[c['sales_value']],df[c['sales_area']], unit=unit if (unit and 'sales_value' in unit) else None)
        out['residential_price_computed']=P; rep['unit_inference']=scales; rep['price_basis']='recomputed_from_value_area'
    if 'data_source' in c and c['data_source'] is not None:
        out['data_source']=df[c['data_source']]
    rep['missing_pct']={col:round(float(out[col].isna().mean()*100),1) for col in out.columns if out[col].dtype!=object}
    # 插值嫌疑：按城市分组检测等差填充(更贴合真实插值方式)
    flag=pd.Series(False,index=out.index)
    numcols=[c for c in out.columns if out[c].dtype!=object and c in ('residential_sales_raw','residential_area_raw','residential_price_computed','urban_income_raw')]
    if 'city' in out.columns:
        for _,grp in out.groupby('city'):
            for col in numcols:
                if detect_interp(grp[col]):
                    idx=out.index.intersection(grp.index)
                    out.loc[idx,'interp_suspect_'+col]=True
                    flag.loc[idx]=True
    else:
        for col in numcols:
            if detect_interp(out[col]): flag=True
    out['interp_suspect_any']=flag
    rep['interp_suspect_rows']=int(flag.sum())
    census=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','census','census_city_2010-2020_v1.csv'))
    if os.path.exists(census):
        out=adcode_join(out,census); rep['adcode_missing_rows']=int(out['adcode_missing'].sum())
    os.makedirs(outdir,exist_ok=True)
    clean=out[~out['interp_suspect_any']]; interp=out[out['interp_suspect_any']]
    clean.to_csv(os.path.join(outdir,'panel_abs_clean.csv'),index=False)
    if len(interp): interp.to_csv(os.path.join(outdir,'panel_abs_isolated_interp.csv'),index=False)
    rep['clean_rows']=len(clean); rep['isolated_interp_rows']=len(interp)
    json.dump(rep,open(os.path.join(outdir,'ingest_report.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(rep,ensure_ascii=False,indent=2))
    return rep

def selftest():
    # 1) 数研Lab/知行式: 万元 / 万平方米 → 元/㎡ = value/area
    fx=pd.DataFrame({'城市':['A市','A市','A市','A市','B市','B市','B市','B市'],
                     '年份':list(range(2010,2014))*2,
                     '商品住宅销售额':[100,110,120,130, 500,800,650,910],   # A=等差(疑插值)
                     '商品住宅销售面积':[1.0,2.0,3.0,4.0, np.nan,4,5,6]})   # B首年缺面积
    p=os.path.join(os.path.dirname(__file__),'_fx.csv'); fx.to_csv(p,index=False)
    rep=ingest(p, os.path.join(os.path.dirname(__file__),'_fxout'))
    assert rep['interp_suspect_rows']>=4, "应抓到A市等差销售额为插值嫌疑"
    assert rep['isolated_interp_rows']>=4 and rep['clean_rows']<=4, "插值应被隔离"
    os.remove(p)

    # 2) 众鲤式: 百万元 / 千平方米 → 元/㎡ = value*1e6/(area*1e3)=value/area*1000
    fx2=pd.DataFrame({'城市':['甲市','甲市','乙市','乙市','丙市','丙市'],
                      '年份':[2022,2023]*3,
                      '商品房销售额-住宅':[130,150, 400,460, 80,95],
                      '商品房销售面积-住宅':[4,5, 20,23, 1.2,1.4]})
    p2=os.path.join(os.path.dirname(__file__),'众鲤_住宅销售.csv'); fx2.to_csv(p2,index=False)
    rep2=ingest(p2, os.path.join(os.path.dirname(__file__),'_fxout2'))
    # 校验价格量级(元/㎡): 甲2022=130e6/4e3=32500 元/㎡ → 合理; 断言在[1000,80000]
    import pandas as _pd
    cl=_pd.read_csv(os.path.join(os.path.dirname(__file__),'_fxout2','panel_abs_clean.csv'))
    assert rep2['detected_source']=='zhongli', "应识别为众鲤来源用其单位"
    assert (cl['residential_price_computed'].dropna().between(1000,80000)).all(), "众鲤单位换算后价格量级应合理(元/㎡)"
    os.remove(p2)

    print("SELFTEST OK (两个合成夹具: 万元/万㎡ 与 百万元/千㎡ 单位换算 + 等差插值隔离; 非真实数据)")

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--selftest':
        selftest(); sys.exit(0)
    if len(sys.argv)<2:
        print("用法: python panel_ingest.py <原始导出.csv> [输出目录] ；或 --selftest"); sys.exit(0)
    ingest(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else os.path.join(os.path.dirname(__file__),'..','panel'))
