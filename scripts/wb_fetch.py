import json, urllib.request, time, os

def wb(indicator, date="1990:2022", mrdt=2023):
    url = (f"https://api.worldbank.org/v2/country/all/indicator/{indicator}"
           f"?format=json&date={date}&per_page=20000&mrdt={mrdt}")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"q"})
            d = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8","ignore"))
            if len(d) > 1 and d[1]:
                return d[1]
        except Exception as e:
            print(indicator, "retry", attempt, e)
        time.sleep(2)
    return []

ind = {
 "SP.URB.TOTL.IN.ZS":"urban_pct",
 "NY.GDP.PCAP.KD":"gdp_pc",
 "SP.POP.TOTL":"pop",
 "SP.POP.GROW":"pop_growth",
 "SP.URB.GROW":"urban_growth",
}
os.makedirs("D:/_urbansim_work/data", exist_ok=True)
total=0
for code,name in ind.items():
    rows = wb(code)
    recs=[]
    for r in rows:
        c=r.get("country",{}).get("id")
        if r.get("value") is None: continue
        recs.append({"iso":c,"country":r["country"]["value"],"year":int(r["date"]),"val":r["value"]})
    with open(f"D:/_urbansim_work/data/{name}.json","w",encoding="utf-8") as f:
        json.dump(recs,f,ensure_ascii=False)
    total+=len(recs)
    print(name, code, "-> records:", len(recs), "countries:", len(set(x['iso'] for x in recs)))
print("TOTAL observations:", total)
