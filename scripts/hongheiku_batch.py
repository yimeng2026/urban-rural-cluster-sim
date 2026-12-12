# -*- coding: utf-8 -*-
"""红黑批量: 2706县页 -> 县名+2020/2019户籍人口"""
import sys, os, json, time, re, urllib.request
sys.stdout.reconfigure(encoding='utf-8')

REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'
OUT = os.path.join(REPO, 'outputs', 'hongheiku_batch.jsonl')
LOG = r'D:\_urbansim_work\_reggen\hh_crawl.log'

def get(u, timeout=25):
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        return urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8', 'ignore')
    except Exception:
        return None

urls = [u.strip() for u in open(r'D:\_urbansim_work\_reggen\hh_urls.txt', encoding='utf-8')
        if '/xianjirank/' in u]
print('目标', len(urls))

done = set()
if os.path.exists(OUT):
    with open(OUT, encoding='utf-8') as f:
        for line in f:
            try: done.add(json.loads(line)['url'])
            except: pass
todo = [u for u in urls if u not in done]
print('已完成', len(done), '| 待爬', len(todo))

out = open(OUT, 'a', encoding='utf-8')
log = open(LOG, 'a', encoding='utf-8')
ok = fail = 0
for i, u in enumerate(todo):
    b = get(u)
    if not b:
        fail += 1
        continue
    try:
        name_m = re.search(r'<h1[^>]*>([^<]{2,30})</h1>', b) or re.search(r'<title>([^<_-]+?)人口[^<]*</title>', b)
        name = name_m.group(1).strip() if name_m else ''
        rec = {'url': u, 'name': name, 'h2020': None, 'h2019': None, 'h2021': None}
        # 户籍人口条目: "XXXX年末XXXX年初,...户籍人口X万人" or "2019末2020初:...户籍人口23.08万"
        for m in re.finditer(r'(20\d\d)(?:年末|末)(20\d\d)?(?:年末|年初)?[,:]?\s*([^。；]{0,220})', b):
            y1 = m.group(1)
            seg = m.group(3)
            hm = re.search(r'户籍(?:总?)人口为?([\d.]+)\s*万人', seg)
            if not hm:
                continue
            y = int(m.group(2)) - 1 if m.group(2) else int(y1)  # "2019末2020初"->2019年末
            v = float(hm.group(1))
            if y == 2020 and rec['h2020'] is None: rec['h2020'] = v
            if y == 2019 and rec['h2019'] is None: rec['h2019'] = v
            if y == 2021 and rec['h2021'] is None: rec['h2021'] = v
        src = re.findall(r'(中国人口[和与]就业统计年鉴20\d\d|[\u4e00-\u9fa5]{1,8}统计年鉴20\d\d)', b)
        rec['src'] = src[:6]
        out.write(json.dumps(rec, ensure_ascii=False) + '\n')
        ok += 1
    except Exception as e:
        fail += 1
        log.write(f'{u} ERR {e}\n'); log.flush()
    if i % 100 == 0:
        out.flush(); log.write(f'{i}/{len(todo)} ok={ok} fail={fail}\n'); log.flush()
        print(i, '/', len(todo), 'ok', ok, 'fail', fail)
        time.sleep(0.5)
out.flush(); out.close()
print('DONE ok', ok, 'fail', fail)
