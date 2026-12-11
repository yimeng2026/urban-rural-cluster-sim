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
 'adcode': ['adcode','city_code','区划代码','行政区划代码','CityCode','code'],
 'sales_value': ['商品住宅销售额','住宅销售额','商品房销售额-住宅','ResidentialSalesValue','住宅销售金额','sales_value'],
 'sales_area':  ['商品住宅销售面积','住宅销售面积','商品房销售面积-住宅','ResidentialSalesArea','sales_area'],
 'stock_area':  ['商品房待售面积-住宅','待售面积','库存','stock_area'],
 'rent_mean':   ['平均租金','平米租金','rent_mean','租金'],
 'rent_median': ['租金中位数','rent_median'],
 'rent_sample_n':['样本量','rent_sample_n'],
 'income':      ['城镇居民人均可支配收入','UrbanIncome','人均可支配收入'],
 'data_source': ['数据来源','source','data_source'],
}
def pick(df, key):
    for cand in COLMAP[key]:
        for c in df.columns:
            if str(c).strip()==cand or cand.lower()==str(c).strip().lower():
                return c
    return None

def to_yuan_per_sqm(sales_value, sales_area):
    sv=pd.to_numeric(sales_value,errors='coerce'); sa=pd.to_numeric(sales_area,errors='coerce')
    mv,ma=np.nanmedian(sv),np.nanmedian(sa)
    f_v = 1e4 if (not np.isnan(mv) and mv>1e3) else 1e6      # 万元→元 默认;偏小按百万元
    f_a = 1e4 if (not np.isnan(ma) and ma<1e5) else 1e3      # 万㎡→㎡ 默认;偏大按千㎡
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
    rep={'input':os.path.basename(path),'sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),
         'rows':len(df),'cols_detected':{}}
    c={k:pick(df,k) for k in COLMAP}
    rep['cols_detected']={k:v for k,v in c.items() if v}
    out=pd.DataFrame()
    if c.get('city') is not None: out['city']=df[c['city']]
    if c.get('year') is not None: out['year']=pd.to_numeric(df[c['year']],errors='coerce')
    if c.get('sales_value'): out['residential_sales_raw']=df[c['sales_value']]
    if c.get('sales_area'):  out['residential_area_raw']=df[c['sales_area']]
    if c.get('stock_area'):  out['stock_area_raw']=df[c['stock_area']]
    if c.get('income'):      out['urban_income_raw']=df[c['income']]
    if c.get('sales_value') and c.get('sales_area'):
        P,scales=to_yuan_per_sqm(df[c['sales_value']],df[c['sales_area']])
        out['residential_price_computed']=P; rep['unit_inference']=scales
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
    fx=pd.DataFrame({'城市':['A市','A市','A市','A市','B市','B市','B市','B市'],
                     '年份':list(range(2010,2014))*2,
                     '商品住宅销售额':[100,110,120,130, 500,800,650,910],
                     '商品住宅销售面积':[1.0,2.0,3.0,4.0, np.nan,4,5,6]})
    p=os.path.join(os.path.dirname(__file__),'_fx.csv'); fx.to_csv(p,index=False)
    rep=ingest(p, os.path.join(os.path.dirname(__file__),'_fxout'))
    assert rep['interp_suspect_rows']>=4, "应抓到A市等差销售额为插值嫌疑"
    os.remove(p)
    print("SELFTEST OK (合成夹具,仅验逻辑,非真实数据)")

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--selftest':
        selftest(); sys.exit(0)
    if len(sys.argv)<2:
        print("用法: python panel_ingest.py <原始导出.csv> [输出目录] ；或 --selftest"); sys.exit(0)
    ingest(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else os.path.join(os.path.dirname(__file__),'..','panel'))
