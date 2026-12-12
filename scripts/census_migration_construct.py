# -*- coding: utf-8 -*-
"""普查县级迁移构造器 v2(2026-12-12)——按用户核定口径重构
   三表:
   ① inflow_raw_2010  六普各县原始迁入分类
   ② inflow_raw_2020  七普各县原始迁入分类
   ③ inflow_panel_2010_2020  行政区划统一+跨县迁入+推算流出+净迁移
   字段(15,用户核定): county_code,county_name,prefecture,province,census_year,
     local_inflow,intra_province_inflow,inter_province_inflow,total_inflow,
     resident_population,registered_population,net_migration,estimated_outflow,data_status,source
   核心关系: estimated_outflow = (intra+inter) − (resident − registered)
     跨县迁入=省内其他县+省外,不含本县内部乡镇间迁入
   三条保留规则:
   R1 2010年市辖区内部流动校正: 设区城市内跨区流动须扣"其中市辖区内人户分离人口",
      不直接全计跨县流入→新增 correction_2010_intra_urban 字段(原始/校正两列都保留)
   R2 常住与户籍不同来源口径标记: population_caliber/registered_caliber 列
   R3 行政区划撤并不当流入/流出: 行政区划调整引起的P/H变化标 method_break='boundary_change',
      不计入迁移读数
   状态分级沿用工具包: raw_observed/computed/missing,不伪装缺失为完成。"""
import os,json,sys
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
PANEL_DIR=os.path.join(REPO,'panel')

RAW_COLS=['county_code','county_name','prefecture','province','census_year',
 'local_inflow','intra_province_inflow','inter_province_inflow',
 'correction_2010_intra_urban','resident_population','resident_caliber',
 'registered_population','registered_caliber','boundary_change_flag','source']
PANEL_COLS=['county_code','county_name','prefecture','province','census_year',
 'local_inflow','cross_county_inflow','total_inflow','resident_population',
 'registered_population','net_migration','estimated_outflow','data_status','source']

def make_templates():
    for yr in (2010,2020):
        p=os.path.join(PANEL_DIR,f'inflow_raw_{yr}_TEMPLATE.csv')
        if not os.path.exists(p):
            pd.DataFrame(columns=RAW_COLS).to_csv(p,index=False,encoding='utf-8-sig')
    p=os.path.join(PANEL_DIR,'inflow_panel_2010_2020_TEMPLATE.csv')
    if not os.path.exists(p):
        pd.DataFrame(columns=PANEL_COLS).to_csv(p,index=False,encoding='utf-8-sig')
    return [os.path.join(PANEL_DIR,f'inflow_raw_{y}_TEMPLATE.csv') for y in (2010,2020)]+[p]

def build_panel(df_raw):
    """raw(两期拼接,含15字段+correction列) → 三表之③ 主表
       规则: 跨县迁入=intra+inter−correction_2010_intra_urban(仅2010年生效,2020恒0)
             estimated_outflow=cross_county_inflow−(resident−registered)
             data_status: raw_observed(原始分类)/computed(推算)/missing(关键缺失)"""
    d=df_raw.copy()
    d['correction_2010_intra_urban']=d.get('correction_2010_intra_urban',0).fillna(0)
    d['cross_county_inflow']=(d.intra_province_inflow.fillna(0)+d.inter_province_inflow.fillna(0)
                              -d.correction_2010_intra_urban)
    d['total_inflow']=d.local_inflow.fillna(0)+d.cross_county_inflow
    d['net_migration']=d.resident_population-d.registered_population
    d['estimated_outflow']=d.cross_county_inflow-d.net_migration
    def status(r):
        if pd.isna(r.cross_county_inflow) or pd.isna(r.net_migration): return 'missing'
        if str(r.boundary_change_flag).strip() not in ('','0','nan','None'): return 'boundary_change(不计迁移读数)'
        return 'computed'
    d['data_status']=d.apply(status,axis=1)
    return d[PANEL_COLS]

def selftest():
    raw=pd.DataFrame([
      # 常规: 常住100,户籍90→NP=10; 跨县=20 → 流出10
      dict(county_code='110101',county_name='A区',prefecture='北京',province='北京',census_year=2020,
           local_inflow=5,intra_province_inflow=12,inter_province_inflow=8,correction_2010_intra_urban=0,
           resident_population=100,registered_population=90,resident_caliber='census',
           registered_caliber='hukou',boundary_change_flag=0,source='test'),
      # 2010市辖区校正: 跨县40,校正10 → 有效30; 常住100户籍80→NP=20 → 流出10
      dict(county_code='320102',county_name='B区',prefecture='南京',province='江苏',census_year=2010,
           local_inflow=0,intra_province_inflow=25,inter_province_inflow=15,correction_2010_intra_urban=10,
           resident_population=100,registered_population=80,resident_caliber='census',
           registered_caliber='hukou',boundary_change_flag=0,source='test'),
      # 负值不截断: 跨县5,常住100户籍90→NP=10 → 流出=-5(口径异常,标computed留痕)
      dict(county_code='410201',county_name='C区',prefecture='开封',province='河南',census_year=2020,
           local_inflow=2,intra_province_inflow=3,inter_province_inflow=2,correction_2010_intra_urban=0,
           resident_population=100,registered_population=90,resident_caliber='census',
           registered_caliber='hukou',boundary_change_flag=0,source='test'),
      # 撤并不计迁移: boundary_change_flag=1
      dict(county_code='330102',county_name='D区',prefecture='杭州',province='浙江',census_year=2020,
           local_inflow=0,intra_province_inflow=50,inter_province_inflow=0,correction_2010_intra_urban=0,
           resident_population=200,registered_population=150,resident_caliber='census',
           registered_caliber='hukou',boundary_change_flag=1,source='test'),
    ])
    panel=build_panel(raw)
    r1=panel[panel.county_name=='A区'].iloc[0]
    r2=panel[panel.county_name=='B区'].iloc[0]
    r3=panel[panel.county_name=='C区'].iloc[0]
    r4=panel[panel.county_name=='D区'].iloc[0]
    checks={k: bool(v) for k, v in {
        'A流出10': abs(r1.estimated_outflow - 10) < 1e-9,
        'B2010校正后流出10': abs(r2.estimated_outflow - 10) < 1e-9 and abs(r2.cross_county_inflow - 30) < 1e-9,
        'C负流出不截断': abs(r3.estimated_outflow - (-5)) < 1e-9,
        'D撤并标记': str(r4.data_status).startswith('boundary_change'),
        'total_inflow含local': abs(r1.total_inflow - 25) < 1e-9,
    }.items()}
    return {'selftest_pass':all(checks.values()),'checks':checks}

if __name__=='__main__':
    files=make_templates()
    st=selftest()
    doc={'version':'v2.0','date':'2026-12-12',
     '口径核定':'国家统计局2024-04-11答复:2010/2020县内迁入定义一致,省内迁入口径有可比基础',
     '2010_special':'设区市内部跨区流动须扣"其中市辖区内人户分离人口"(地理学报2017核算研究),原始/校正两列都保留',
     'three_tables':{'inflow_raw_2010':'六普各县原始迁入分类','inflow_raw_2020':'七普各县原始迁入分类',
       'inflow_panel_2010_2020':'区划统一+跨县迁入+推算流出+净迁移'},
     'core_relation':'estimated_outflow=(intra+inter−correction)−(resident−registered)',
     'three_preserved_rules':['R1 2010市辖区人户分离校正(两列保留)','R2 常住/户籍不同来源口径标记',
       'R3 行政区划撤并不当迁移(method_break/boundary_change)'],
     'sources_located':{'2010':'中国2010年人口普查分县资料 表3(下载页已定位,积分制)',
       '2020':'中国人口普查分县资料—2020 表3(下载页已定位,积分制)',
       'geodata':'地球系统数据中心分县数据集(需订单审核)'},
     'current_status':'口径已核验;原表已定位;完整数字表尚未提取——不伪装完成',
     'templates':files,'selftest':st}
    json.dump(doc,open(os.path.join(REPO,'configs','census_migration_method.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print(json.dumps(st,ensure_ascii=False,indent=1))
    print('templates:',files)
    print('SAVED configs/census_migration_method.json (v2.0)')
