# -*- coding: utf-8 -*-
"""红黑 v3: 缺H县 -> 重抓原文 -> 年份窗口提户籍 -> 入库候选"""
import sys, os, json, re, time, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd

REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'

def get(u, timeout=25):
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        return urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8', 'ignore')
    except Exception:
        return None

recs = [json.loads(l) for l in open(os.path.join(REPO, 'outputs/hongheiku_batch.jsonl'), encoding='utf-8')]
# name -> url (全国唯一名,重名跳过靠census侧处理)
name_url = {}
for r in recs:
    nm = (r.get('name') or '').strip()
    if nm:
        name_url.setdefault(nm, r['url'])

H = pd.read_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), encoding='utf-8-sig')
h20 = H[H['年份'] == 2020].dropna(subset=['户籍人口数_万人'])
have = set(h20['地区'])

cen = pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv', encoding='utf-8-sig',
                  usecols=['county', 'county_code', 'city', 'province', 'popu_2020']).drop_duplicates('county_code')
cen['P7'] = (cen.popu_2020 / 10000).round(2)
by_name = {}
for r in cen.itertuples():
    by_name.setdefault(r.county, []).append(r)

def clean(nm):
    return re.sub(r'(人口|数据|概况|简介)$', '', nm).strip()

# 目标: 缺H县
targets = []
for nm, url in name_url.items():
    n2 = clean(nm)
    cands = by_name.get(n2)
    if not cands or len(cands) > 1:
        continue
    c = cands[0]
    if c.county not in have:
        targets.append((c, url))
print('缺H县且红黑有页:', len(targets))

PAT_H = re.compile(r'户籍(?:总?)人口(?:为|是)?([\d.]+)\s*万人')
filled = []
for i, (c, url) in enumerate(targets):
    b = get(url)
    if not b:
        time.sleep(1); b = get(url)
    if not b:
        continue
    vals = {}
    for m in re.finditer(r'(20\d\d)(?:年末|末)((?:20\d\d)(?:年初|初))?', b):
        y1 = int(m.group(1)); y = int(m.group(2)[:4]) - 1 if m.group(2) else y1
        seg = b[m.end(): m.end() + 400]
        hm = PAT_H.search(seg)
        if hm and y not in vals:
            try: vals[y] = float(hm.group(1))
            except ValueError: pass
    v = vals.get(2020) or vals.get(2019)
    yr = 2020 if vals.get(2020) else (2019 if vals.get(2019) else None)
    if v is None:
        continue
    P = float(c.P7)
    filled.append({'county': c.county, 'province': c.province, 'city': c.city, 'code': c.county_code,
                   'year': yr, 'H_wan': v, 'P7': P, 'dev_pct': round(abs(v - P) / P * 100, 2),
                   'url': url})
    if i % 100 == 0:
        print(i, '/', len(targets), '补到', len(filled))

f = pd.DataFrame(filled)
print('候选', len(f), '| 2020:', int((f.year == 2020).sum()), '| 2019:', int((f.year == 2019).sum()))
if len(f):
    print(f.groupby('province').size().sort_values(ascending=False).to_string())
    eqp = f[f.dev_pct < 1]
    print('H≈P疑似(不采用):', len(eqp))
    f.to_csv(os.path.join(REPO, 'outputs/hongheiku_fill_candidates.csv'), index=False, encoding='utf-8-sig')
    json.dump({'batch': 'hongheiku_v3', 'targets': len(targets), 'candidates': len(f),
               'eq_p_suspect': eqp.county.tolist()},
              open(os.path.join(REPO, 'outputs/hongheiku_fill_meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('SAVED')
