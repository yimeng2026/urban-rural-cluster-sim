# -*- coding: utf-8 -*-
"""河南年鉴26-1 入库 v2: 只补缺H县, 省感知匹配, 冲突只登记不覆盖"""
import sys, json, os
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd

REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'
TSV = open(r'D:\_urbansim_work\_reggen\hn_ocr.txt', encoding='utf-8').read()

rows = []
for line in TSV.strip().splitlines():
    p = line.strip().split('\t')
    if len(p) != 3:
        continue
    try:
        rows.append({'raw_name': p[0].strip(), 'H2020_wan': float(p[1]), 'P2020_wan': float(p[2])})
    except ValueError:
        continue
df = pd.DataFrame(rows).drop_duplicates('raw_name')
# 去掉 OCR 尾部字符 (如 '新郑市?' / '石龙区?' 带问号)
df['raw_name'] = df.raw_name.str.replace('?', '', regex=False).str.strip()
# 合并 中牟/中牟县 同值重复
df = df.drop_duplicates(subset=['H2020_wan', 'P2020_wan'])
print('OCR 县数', len(df))

cen = pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv', encoding='utf-8-sig',
                  usecols=['county', 'county_code', 'city', 'province', 'popu_2020']).drop_duplicates('county_code')
cen['P7'] = (cen.popu_2020 / 10000).round(2)
# 河南 county_code 前缀 41
hn = cen[cen.county_code.astype(str).str.startswith('41')]
pc = dict(zip(hn.county, zip(hn.province, hn.city, hn.P7)))
print('河南普查县级单元', len(hn))

# 用 (河南域内县名 → OCR值) 匹配; OCR名可能缺后缀
matched = []
used = set()
for r in df.itertuples():
    nm = r.raw_name
    cands = [c for c in pc if c == nm or c.rstrip('区县市') == nm.rstrip('区县市')]
    if len(cands) == 1:
        c = cands[0]
        prov, city, P7 = pc[c]
        matched.append({'county': c, 'province': prov, 'city': city,
                        'H2020_wan': r.H2020_wan, 'P2020_wan': r.P2020_wan, 'P7': P7})
        used.add(r.raw_name)
m = pd.DataFrame(matched).drop_duplicates('county')
m['dev_P'] = ((m.P2020_wan - m.P7).abs() / m.P7 * 100).round(2)
print('匹配河南普查县', len(m), '| OCR常住vs七普 <3%:', int((m.dev_P < 3).sum()), '/', len(m))
sus = m[m.dev_P >= 3]
if len(sus):
    print('常住偏差大(行错位风险,户籍列仍可采用但登记):')
    print(sus[['county', 'P2020_wan', 'P7', 'dev_P']].to_string(index=False))

# 现有 H 覆盖检查
H = pd.read_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), encoding='utf-8-sig')
h20 = H[H['年份'] == 2020].dropna(subset=['户籍人口数_万人'])
h20['c'] = h20['行政区划代码'].astype(str).str.strip().str.replace('.0', '', regex=False).str.zfill(6)
code_map = dict(zip(hn.county, hn.county_code.astype(str).str.zfill(6)))
m['code'] = m.county.map(code_map)
m['has_sy'] = m.code.isin(set(h20.c))
need = m[~m.has_sy]
print(f'\n河南缺H县(数研未覆盖): 实际可补 {len(need)} 县')
print(need[['county', 'city', 'H2020_wan', 'dev_P']].to_string(index=False))

hp = pd.read_csv(os.path.join(REPO, 'panel/county_H_panel.csv'), encoding='utf-8-sig')
added = 0
for r in need.itertuples():
    exist = hp[(hp.county_name_raw == r.county) & (hp.year == 2020)]
    if len(exist) == 0:
        hp = pd.concat([hp, pd.DataFrame([{
            'province': r.province, 'prefecture': r.city, 'county_name_raw': r.county, 'year': 2020,
            'H_raw': r.H2020_wan * 10000, 'unit_raw': '人', 'H_person': r.H2020_wan * 10000,
            'source_title': '河南统计年鉴2021 表26-1', 'source_table': '各县(市、区)人口及城镇单位就业人员和工资(2020年)',
            'source_page': 'html/2601.jpg', 'source_department': '河南省统计局',
            'admin_change_flag': 0,
            'notes': f'在线版OCR; 常住校验偏差{r.dev_P:.2f}%; oss.henan.gov.cn公开'}])],
            ignore_index=True)
        added += 1
hp.to_csv(os.path.join(REPO, 'panel/county_H_panel.csv'), index=False, encoding='utf-8-sig')
# 同步数研面板补缺
add_rows = []
for r in need.itertuples():
    add_rows.append({'行政区划代码': r.code, '地区': r.county, '年份': 2020,
                     '省份': r.province, '城市': str(r.city) + '市' if not str(r.city).endswith('市') else str(r.city),
                     '户籍人口数_万人': r.H2020_wan, '年末总人口_万人': None,
                     '_source': '河南统计年鉴2021表26-1OCR'})
h20cols = list(H.columns)
extra = pd.DataFrame(add_rows)
for c in h20cols:
    if c not in extra.columns:
        extra[c] = None
extra = extra[h20cols]
H2 = pd.concat([H, extra], ignore_index=True)
H2.to_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), index=False, encoding='utf-8-sig')
json.dump({'batch': 'henan_yb2021_261', 'ocr_counties': len(df), 'matched_henan': len(m),
           'filled': added, 'suspect_P_dev': sus.county.tolist()},
          open(os.path.join(REPO, 'outputs/H_fill_henan2021.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'county_H_panel +{added}; H面板总行 {len(H2)}')
