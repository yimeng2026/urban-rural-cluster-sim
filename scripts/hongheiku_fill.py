# -*- coding: utf-8 -*-
"""红黑批量 v2: 年份锚点+400字窗口提户籍人口"""
import sys, os, json, re
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd

REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'
IN = os.path.join(REPO, 'outputs/hongheiku_batch.jsonl')
recs = [json.loads(l) for l in open(IN, encoding='utf-8')]
print('记录', len(recs))

H = pd.read_csv(os.path.join(REPO, 'panel/H_panel_raw_2010_2020.csv'), encoding='utf-8-sig')
h20 = H[H['年份'] == 2020].dropna(subset=['户籍人口数_万人'])
have = set(h20['地区'])

cen = pd.read_csv(r'D:\_urbansim_work\census\census_county_2010-2020_v1.csv', encoding='utf-8-sig',
                  usecols=['county', 'county_code', 'city', 'province', 'popu_2020']).drop_duplicates('county_code')
cen['P7'] = (cen.popu_2020 / 10000).round(2)
by_name = {}
for r in cen.itertuples():
    by_name.setdefault(r.county, []).append(r)

PAT_H = re.compile(r'户籍(?:总?)人口(?:为|是)?([\d.]+)\s*万人')
PAT_Y = list(re.finditer(r'(20\d\d)年末(?:20\d\d)?年初|(20\d\d)末(?:20\d\d)?初', ''))  # placeholder

def extract(name, years_wanted=(2020, 2019)):
    out = {}
    for m in re.finditer(r'(20\d\d)(?:年末|末)((?:20\d\d)(?:年初|初))?', name):
        y1 = int(m.group(1))
        y = int(m.group(2)[:4]) - 1 if m.group(2) else y1
        seg = name[m.end(): m.end() + 400]
        hm = PAT_H.search(seg)
        if hm:
            v = float(hm.group(1))
            if y not in out:
                out[y] = v
    return out

filled, unmatched, noname = [], [], 0
seen = set()
for r in recs:
    nm = (r.get('name') or '').strip()
    body = r.get('_page', '') or ''
    if not nm:
        noname += 1
        continue
    if nm in seen:
        continue
    seen.add(nm)
    # 用 jsonl 中存的原文找年份窗口 —— 但 batch 未存原文! 用 name 字段不够。
    # 名称匹配
    nm2 = re.sub(r'(人口|数据|概况|简介)$', '', nm)
    cands = by_name.get(nm2)
    if not cands:
        continue
    if len(cands) > 1:
        continue
    c = cands[0]
    if c.county in have:
        continue
    vals = extract(body if body else nm)
    v = vals.get(2020) or vals.get(2019)
    yr = 2020 if vals.get(2020) else (2019 if vals.get(2019) else None)
    if v is None:
        continue
    P = float(c.P7)
    filled.append({'county': c.county, 'province': c.province, 'city': c.city, 'code': c.county_code,
                   'year': yr, 'H_wan': v, 'P7': P, 'dev_pct': round(abs(v - P) / P * 100, 2),
                   'url': r['url'], 'src': ';'.join(r.get('src', [])[:3])})

f = pd.DataFrame(filled)
print('有县名记录', len(seen) - noname, '| 无县名', noname)
print('缺H县中可补', len(f), '| 2020:', int((f.year == 2020).sum()), '| 2019替代:', int((f.year == 2019).sum()))
if len(f):
    print(f.groupby('province').size().sort_values(ascending=False).to_string())
    eqp = f[f.dev_pct < 1]
    print('H≈P疑似:', len(eqp))
    f.to_csv(os.path.join(REPO, 'outputs/hongheiku_fill_candidates.csv'), index=False, encoding='utf-8-sig')
    json.dump({'batch': 'hongheiku_v2', 'records': len(recs), 'candidates': len(f),
               'eq_p_suspect': eqp.county.tolist()},
              open(os.path.join(REPO, 'outputs/hongheiku_fill_meta.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
