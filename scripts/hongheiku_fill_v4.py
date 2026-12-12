# -*- coding: utf-8 -*-
"""红黑 v4: name='2026年[城市]县名' -> (市,县) 匹配 -> 缺H县重抓提取"""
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

def parse_name(nm):
    m = re.match(r'\d{4}年\[([^\]]+)\]\s*(.+)', nm)
    if not m:
        return None, None
    city = m.group(1).strip()
    cnt = m.group(2).replace('\u200b', '').strip()
    cnt = re.sub(r'(最新|人口|数据|概况|简介)$', '', cnt).strip()
    return city, cnt

H = pd.read_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), encoding='utf-8-sig')
h20 = H[H['年份'] == 2020].dropna(subset=['户籍人口数_万人'])
have = set(h20['地区'])

cen = pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv', encoding='utf-8-sig',
                  usecols=['county', 'county_code', 'city', 'province', 'popu_2020']).drop_duplicates('county_code')
cen['P7'] = (cen.popu_2020 / 10000).round(2)
city_n = cen.city.str.replace('市', '')

targets, amb, unmatched = [], [], []
seen = set()
for r in recs:
    city_h, cnt = parse_name(r.get('name') or '')
    if not cnt or cnt in seen:
        continue
    seen.add(cnt)
    cands = cen[cen.county == cnt]
    if len(cands) == 0:
        unmatched.append((city_h, cnt)); continue
    if len(cands) > 1:
        if city_h:
            cands = cands[city_n == city_h]
    if len(cands) != 1:
        amb.append((city_h, cnt)); continue
    c = cands.iloc[0]
    if c.county in have:
        continue
    targets.append((c, r['url']))

print('缺H县且红黑有页:', len(targets), '| 歧义:', len(amb), '| 未匹配:', len(unmatched))
print('未匹配样例:', unmatched[:10])

PAT_H = re.compile(r'户籍(?:总?)人口(?:为|是)?([\d.]+)\s*万人')
filled = []
for i, (c, url) in enumerate(targets):
    b = get(url)
    if not b:
        time.sleep(1.5); b = get(url)
    if not b:
        continue
    vals = {}
    for m in re.finditer(r'(20\d\d)(?:年末|末)((?:20\d\d)(?:年初|初))?', b):
        y = int(m.group(2)[:4]) - 1 if m.group(2) else int(m.group(1))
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
                   'year': yr, 'H_wan': v, 'P7': P, 'dev_pct': round(abs(v - P) / P * 100, 2), 'url': url})
    if i % 100 == 0:
        print(i, '/', len(targets), '补到', len(filled)); time.sleep(0.3)

f = pd.DataFrame(filled)
print('候选', len(f))
if len(f):
    print(f.groupby('province').size().sort_values(ascending=False).to_string())
    eqp = f[f.dev_pct < 1]
    print('H≈P疑似(不采用):', eqp.county.tolist()[:20])
    f.to_csv(os.path.join(REPO, 'outputs/hongheiku_fill_candidates.csv'), index=False, encoding='utf-8-sig')
    json.dump({'batch': 'hongheiku_v4', 'targets': len(targets), 'candidates': len(f),
               'y2020': int((f.year == 2020).sum()), 'y2019': int((f.year == 2019).sum()),
               'eq_p_suspect': eqp.county.tolist(), 'ambiguous': amb[:20], 'unmatched': unmatched[:20]},
              open(os.path.join(REPO, 'outputs/hongheiku_fill_meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('SAVED')
