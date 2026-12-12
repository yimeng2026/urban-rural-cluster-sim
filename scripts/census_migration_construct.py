# -*- coding: utf-8 -*-
"""六普/七普县级迁移构造器(2026-12-12,方向1/2解锁通道)
   方法(国家统计局答复确认口径可比,《地理科学进展》2026县域研究已实际使用):
     I_i = 县迁入人口(普查分县资料:本省其他县+省外分类加总)
     P_i = 常住;H_i = 户籍;NP_i = P_i − H_i
     流出 G_i = I_i − NP_i = I_i − (P_i − H_i)
   可实现:县级总流入/总流出/净迁移(2010与2020两期,十年变化)
   不可实现:完整县-县OD矩阵(分县资料只有来源类别,非具体来源县)——显式声明
   输入:panel/census_migration_input.csv(待用户从《中国人口普查分县资料》提取)
        列:year,city_code,county_code,county,in_province_other,in_outside_province,(可选)in_local_other_township
   本脚本:①生成输入模板 ②提供构造函数与合成自测 ③真实输入到位后一键出表"""
import os,json,sys
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
REPO=r'D:\_urbansim_work\urban_rural_cluster_sim'
TPL=os.path.join(REPO,'panel','census_migration_input_TEMPLATE.csv')

TEMPLATE_COLS=['year','city_code','county_code','county','in_province_other','in_outside_province','source_book_page']

def make_template():
    if not os.path.exists(TPL):
        pd.DataFrame(columns=TEMPLATE_COLS).to_csv(TPL,index=False,encoding='utf-8-sig')
    return TPL

def construct(df_input, df_ph):
    """df_ph: panel/hidden_shrinkers_full.csv 同构(P/H已有) 或含 popu_2010/2020 与 hukou 的表"""
    m=df_input.merge(df_ph,on=['year','county'],how='left',suffixes=('','_ph'))
    m['I']=m.in_province_other+m.in_outside_province
    m['NP']=m['P']-m['H']
    m['G_out']=m['I']-m['NP']
    bad=m[(m.G_out<0)|(m.I.isna())]
    return m,{'n':len(m),'negative_G_out_rows':len(bad),
              'note':'G_out<0 表示口径不一致(如迁入分类含本地乡镇/户籍口径错位),须逐行核查不强行截断'}

def selftest():
    # 合成:P=100,H=120,NP=-20,I=15 → G=35;负值检出:P=100,H=90,NP=10,I=5 → G=-5
    di=pd.DataFrame([dict(year=2020,county='A',in_province_other=10,in_outside_province=5),
                     dict(year=2020,county='B',in_province_other=3,in_outside_province=2)])
    dp=pd.DataFrame([dict(year=2020,county='A',P=100,H=120),dict(year=2020,county='B',P=100,H=90)])
    m,st=construct(di,dp)
    assert m.iloc[0].G_out==35, m.iloc[0].G_out
    assert st['negative_G_out_rows']==1
    return {'selftest_pass':True,'cases':['正常:G_out=I−(P−H)=35','异常检出:负G_out标记不截断']}

if __name__=='__main__':
    t=make_template()
    print('输入模板:',t)
    print('自测:',json.dumps(selftest(),ensure_ascii=False))
    doc={'date':'2026-12-12',
     'method':'G_i = I_i − (P_i − H_i);I来自普查分县资料"本省其他县+省外"迁入分类(国家统计局确认2010/2020口径可比)',
     'feasible':['县级总流入I','县级总流出G_out','净迁移NP','2010/2020两期十年变化'],
     'not_feasible':['完整县-县OD矩阵(分县资料仅来源类别,非具体来源县)——不做无依据近似'],
     'discipline':['G_out<0 不截断,逐行核查','本地其他乡镇列若存在须单列,不与省外混加','与户籍口径错位时标method_break'],
     'waiting_for':'《中国人口普查分县资料》2010/2020分县迁入表(用户提取后填入模板)'}
    json.dump(doc,open(os.path.join(REPO,'configs','census_migration_method.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
    print('SAVED configs/census_migration_method.json')
