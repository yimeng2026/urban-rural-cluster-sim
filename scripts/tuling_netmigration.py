# -*- coding: utf-8 -*-
"""图灵数据 原始sheet → 净迁移(常住2010普查 - 户籍2010原始) vs 2010官方绝对价 的横截面弹性。
   仅用原始/普查真值;常住年度序列原始缺失(仅2020快照)→无法做年度净迁移面板,已如实登记。"""
import glob,os,json,csv,numpy as np,pandas as pd,openpyxl,hashlib
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'; OUT=os.path.join(REPO,'outputs')
f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
wb=openpyxl.load_workbook(f, read_only=True, data_only=True); ws=wb['原始数据']; it=ws.iter_rows(values_only=True); next(it)
hk={}
for r in it:
    try: yr=int(r[0]); c=str(r[2]).replace('市','').strip()
    except: continue
    if r[15] not in (None,''): hk.setdefault(yr,{})[c]=float(r[15])
le={}
for r in csv.DictReader(open(r'D:\_urbansim_work\census\census_city_2010-2020_v1.csv',encoding='utf-8-sig')):
    nm=r['city'][:-1] if r['city'].endswith('市') else r['city']
    try: le[nm]=(float(r['popu_2010'])/1e4, float(r['popu_2020'])/1e4)
    except: pass
pr=pd.read_csv(os.path.join(REPO,'panel','stats_gov_35city_html_parsed_wide.csv')).rename(columns={'Unnamed: 0':'city'})
pr.columns=[str(c) for c in pr.columns]
price10={row['city']:row['2010'] for _,row in pr.iterrows() if pd.notna(row.get('2010'))}
rows=[(c,price10[c], le[c][0]-hk[2010][c]) for c in price10 if c in hk.get(2010,{}) and c in le]
d=pd.DataFrame(rows,columns=['city','price10','G2010'])
print('可算净迁移(G2010)城市数:',len(d))
def ols(x,y):
    X=np.column_stack([np.ones(len(x)),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]; r=y-X@b
    XtXi=np.linalg.pinv(X.T@X); meat=sum(np.outer(X[i],X[i])*(r[i]**2) for i in range(len(x)))
    V=XtXi@meat@XtXi; se=np.sqrt(np.abs(np.diag(V))); return b,se,1-((r@r)/((y-y.mean())@(y-y.mean())))
res={}
if len(d)>=15:
    lnP=np.log(d['price10'].values); yv=d['G2010'].values
    b,se,r2=ols(lnP,yv)
    res['G2010_on_lnPrice2010']=dict(beta=round(float(b[1]),2),se=round(float(se[1]),2),t=round(float(b[1]/se[1]),2),ci=[round(float(b[1]-1.96*se[1]),2),round(float(b[1]+1.96*se[1]),2)],R2=round(float(r2),2),n=int(len(d)))
    print('G2010(常住-户籍,万人) ~ lnP2010: β=%+.1f se=%.1f t=%.2f CI%s R2=%.2f n=%d'%(b[1],se[1],b[1]/se[1],res['G2010_on_lnPrice2010']['ci'],r2,len(d)))
    print('corr(lnP,G2010)=%.3f  G2010 中位=%.0f 万'%(np.corrcoef(lnP,yv)[0,1],np.median(yv)))

out={"source":"图灵《中国城市数据库2000-2024》原始数据sheet + 六普常住2010 + 官方2010绝对价",
 "structural_finding":"原始sheet常住仅2020快照、2020户籍缺失;2006-2019年度常住在原始中不存在→无法据原始观测构建年度'常住-户籍'净迁移面板。连续常住序列只在线性插值/ARIMA填补两表=插补,按纪律不采用。",
 "estimable":"仅2010一个普查点净差 G2010=常住(普查)-户籍(图灵原始),对2010官方绝对价做横截面。",
 "result":res,
 "implication":"要做年度净迁移因果弹性,需'分市年度常住人口'原始序列(城市统计年鉴极少按年公布常住,多为户籍;或需流动人口/居住证数据)。当前数据条件下 净迁移年度因果=受阻(缺料),非分析缺陷。",
 "sha_tuling":hashlib.sha256(open(f,'rb').read()).hexdigest()}
json.dump(out,open(os.path.join(OUT,'netmigration_findings.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('SAVED outputs/netmigration_findings.json')
