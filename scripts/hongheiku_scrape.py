# -*- coding: utf-8 -*-
"""红黑人口库批量采集: 缺H县逐年户籍人口(源头=中国人口和就业统计年鉴)"""
import sys, os, json, time, urllib.request, urllib.parse, re
sys.stdout.reconfigure(encoding='utf-8')

BASE = 'https://www.hongheiku.com/'

def get(url, retries=2):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            return urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'ignore')
        except Exception as e:
            if i == retries - 1:
                return None
            time.sleep(2)

def search(county, year):
    """搜索 [县]人口[year]年总人口数户籍人口 → 取户籍人口数(万人)"""
    q = urllib.parse.quote(f'{county}人口{year}年总人口数户籍人口')
    b = get(f'{BASE}?s={q}')
    if not b:
        return None
    # 找目标年页面链接
    m = re.findall(r'href="(https://www\.hongheiku\.com/lishishuju/(\d+)\.html)"[^>]*>([^<]*%s[^<]*%d[^<]*)' % (re.escape(county), year), b)
    if not m:
        return None
    url = m[0][0]
    p = get(url)
    if not p:
        return None
    mm = re.search(r'户籍人口总数为([\d.]+)万人', p)
    if mm:
        return {'county': county, 'year': year, 'H_wan': float(mm.group(1)),
                'url': url, 'src': '中国人口和就业统计年鉴(经红黑人口库转录)'}
    return None

if __name__ == '__main__':
    REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'
    import pandas as pd
    cen = pd.read_csv(os.path.join(REPO, r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv'.replace(REPO+os.sep,'')), encoding='utf-8-sig',
                      usecols=['county', 'county_code', 'province']).drop_duplicates('county_code')
    H = pd.read_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), encoding='utf-8-sig')
    h20 = H[H['年份'] == 2020].dropna(subset=['户籍人口数_万人']).copy()
    h20['c'] = h20['行政区划代码'].astype(str).str.strip().str.replace('.0', '', regex=False).str.zfill(6)
    cen['c'] = cen.county_code.astype(str).str.zfill(6)
    miss = cen[~cen.c.isin(set(h20.c))]
    names = miss[['county', 'province']].drop_duplicates().values.tolist()
    print('目标县', len(names))
    # 先试 5 个县验证管线
    test = names[:5] + [n for n in names if n[0] in ('峰峰矿区', '古冶区', '河口区', '浈江区')][:4]
    results = []
    for cnt, prov in test:
        r = search(cnt, 2020)
        print(cnt, prov, '->', r)
        if r:
            r['province'] = prov
            results.append(r)
        time.sleep(1.5)
    json.dump(results, open(os.path.join(REPO, 'outputs', 'hongheiku_test.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
