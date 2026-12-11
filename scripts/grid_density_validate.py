# -*- coding: utf-8 -*-
"""格网人口县级截面检验(2026-12-11,复刻 Nature HSSC 2026 设计的中国县级版):
   输入:
   - WorldPop chn_ppp_2020_1km_Aggregated_UNadj.tif (49MB,UNadj 约束版)
   - 县界 shp(2866 面,含 1953-2010 六期普查人口/密度,面积)
   - census_county_2010-2020_v1.csv(县级六普/七普普查实数)
   检验:
   (1) 截面精度: wp2020_zonal vs 七普 popu_2020 —— corr、中位比值;
   (2) 方向可靠性: sign(wp2020-shp.pop_2010) vs sign(七普2020-六普2010) 不一致率
       (Nature 论文:格网对"变化方向"39-53% 与普查不符——我们用同设计验证中国县级);
   (3) 县级密度截面: shp 面积 + 两期人口 → 密度分布。
   纪律:任何县名匹配失败显式计数,不强行模糊合并。"""
import glob,json,numpy as np,pandas as pd,shapefile,rasterio
from rasterio.features import rasterize
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=f'{REPO}\\outputs'
GRID=r'D:\_urbansim_work\grid\chn_ppp_2020_1km_UNadj.tif'

with rasterio.open(GRID) as src:
    arr=src.read(1); transform=src.transform; nod=src.nodata
    print('raster',arr.shape,arr.dtype,'nodata',nod,'sum(check Gt)=',round(float(arr[arr!=nod].sum())/1e6,1),'M')

shp_path=glob.glob(r'D:\_urbansim_work\wupu\*.shp')[0]
r=shapefile.Reader(shp_path)
from pyproj import CRS,Transformer
# 中国县级 shp 常用 Krasovsky Albers(经纬标准:25/47 双标准纬线,中央经线105)
tr=Transformer.from_crs(CRS.from_proj4('+proj=lcc +lat_1=30 +lat_2=62 +lat_0=0 +lon_0=105 +x_0=0 +y_0=0 +a=6378137 +b=6356752.314245179 +units=m +no_defs'),
                        CRS.from_epsg(4326),always_xy=True)
def to_lonlat(pts):
    xs,ys=tr.transform([p[0] for p in pts],[p[1] for p in pts])
    return [[round(float(x),5),round(float(y),5)] for x,y in zip(xs,ys)]
# 先转一个环验证 bbox
test=to_lonlat(r.shape(0).points)
xs=[p[0] for p in test]; ys=[p[1] for p in test]
print('check county0 lonlat bbox:',round(min(xs),2),round(min(ys),2),round(max(xs),2),round(max(ys),2))
names=[]; geoms=[]; p2010_shp=[]; area_km=[]
for i,sr in enumerate(r.iterShapeRecords()):
    rec=sr.record
    names.append(rec['Name']); p2010_shp.append(float(rec['pop_2010'])); area_km.append(float(rec['面积']))
    pts=sr.shape.points
    geoms.append({'type':'Polygon','coordinates':[to_lonlat(pts)]})
print('polygons:',len(geoms))
idx_raster=rasterize([(g,i+1) for i,g in enumerate(geoms)],out_shape=arr.shape,transform=transform,fill=0,dtype='int32',all_touched=False)
print('rasterized, labeled px:',int((idx_raster>0).sum()))

flat=idx_raster.ravel(); v=arr.ravel(); ok=v!=nod
sums=np.bincount(flat[ok],weights=v[ok],minlength=len(geoms)+1)[1:]
cnt=np.bincount(flat[ok],minlength=len(geoms)+1)[1:]
wp2020=sums      # 保持单位=人(与普查一致,避免量纲污染)

cen=pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv',encoding='utf-8-sig')
cen['joinkey']=cen['county'].str.replace('区|县|市|旗|自治县|自治旗|林区|特区','',regex=True)
shm=pd.DataFrame({'name':names,'pop2010_shp':p2010_shp,'area_km2':area_km,'wp2020':wp2020,'px':cnt})
shm['joinkey']=shm['name'].str.replace('区|县|市|旗|自治县|自治旗|林区|特区','',regex=True)
print('joinkey sample shp:',shm['joinkey'].head(3).tolist(),' cen:',cen['joinkey'].head(3).tolist())
m=shm.merge(cen[['joinkey','province','popu_2010','popu_2020']],on='joinkey',how='inner')
dups=m.groupby('joinkey').size()
m=m[m['joinkey'].map(lambda x:dups[x]==1)]
n_match=len(m); n_shp=len(shm)
print(f'name-matched(唯一名):{n_match}/{n_shp}')

mm=m[(m['popu_2020']>0)&(m['wp2020']>0)].copy()
corr=float(np.corrcoef(mm['wp2020'],mm['popu_2020'])[0,1])
ratio=(mm['wp2020']/mm['popu_2020'])
# 方向检验:以 shp.pop_2010 为基(注意:shp 面为2010区划,七普为2020区划——区划变动会污染方向检验,显式标注)
dv_grid=mm['wp2020']-mm['pop2010_shp']; dv_cen=mm['popu_2020']-mm['popu_2010']
agree=float(np.mean(np.sign(dv_grid)==np.sign(dv_cen)))
# 剔除区划跳变(普查2010年 shp 与 csv popu_2010 比值偏离1±20% 的县)
mm['jump']=np.abs(mm['popu_2010']/mm['pop2010_shp'].replace(0,np.nan)-1)>0.2
sub=mm[~mm['jump']&(mm['popu_2010']>0)]
agree_clean=float(np.mean(np.sign(sub['wp2020']-sub['pop2010_shp'])==np.sign(sub['popu_2020']-sub['popu_2010'])))
corr_clean=float(np.corrcoef(sub['wp2020'],sub['popu_2020'])[0,1])
res={'raster':'chn_ppp_2020_1km_UNadj.tif','national_sum_M':round(float(arr[arr!=nod].sum()/1e6),1),
 'n_polygons':n_shp,'n_matched_unique':n_match,'n_matched_jump_flagged':int(mm['jump'].sum()),
 'cross_section':{'corr_wp2020_vs_census2020':round(corr,3),'corr_clean':round(corr_clean,3),
   'median_ratio_wp_census':round(float(ratio.median()),3),'iqr_ratio':[round(float(ratio.quantile(.25)),3),round(float(ratio.quantile(.75)),3)]},
 'direction_check':{'agree_all':round(agree,3),'agree_clean_excl_boundary_jump':round(agree_clean,3),'n_clean':int(len(sub)),
   'design':'sign(wp2020-shp_pop2010) vs sign(census2020-census2010),剔除2010人口比值跳变县(区划变动代理)'},
 'caveats':['shp 为2010区划,七普为2020区划——未逐一核对区划变动,跳变剔除仅为代理',
   '同名县已按唯一名合并;名称歧义县(重名)显式丢弃不强行匹配',
   'WorldPop 为1km约束版;此检验为截面精度与方向可靠性,非因果工具']}
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump(res,open(f'{OUT}\\grid_density_validation.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
mm.to_csv(f'{OUT}\\grid_county_matched.csv',index=False,encoding='utf-8-sig')
print('SAVED outputs/grid_density_validation.json + grid_county_matched.csv')
