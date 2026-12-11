# -*- coding: utf-8 -*-
"""garden-null-registry 记录 + 台账行 + garden-meta-audit 式自查（对齐 K4 规则）"""
import json, urllib.request, base64, hashlib, os, glob
import jsonschema

TOK = os.environ.get("GITHUB_TOKEN", "")   # 不写死令牌；本机校验用 schemas/ 本地缓存即可，无需联网
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CENSUS_CSV = os.environ.get("CENSUS_CSV", os.path.join(REPO, "..", "census", "census_city_2010-2020_v1.csv"))
HPI_CSV = os.environ.get("HPI_CSV", os.path.join(REPO, "..", "kdata", "hpi", "china_70_city_home_prices.csv"))
SCHEMA_DIR = os.environ.get("SCHEMA_DIR", os.path.join(REPO, "..", "schemas"))

def fetch_schema(repo, path):
    local = {"schema/null-record-v1.schema.json": os.path.join(SCHEMA_DIR, "null-record-v1.json"),
             "schema/falsifiable-claim-v1.schema.json": os.path.join(SCHEMA_DIR, "falsifiable-claim-v1.json")}
    if path in local and os.path.exists(local[path]):
        return json.load(open(local[path], encoding="utf-8"))
    req = urllib.request.Request(f"https://api.github.com/repos/yimeng2026/{repo}/contents/{path}",
        headers={"Authorization": "Bearer " + TOK, "User-Agent": "q"})
    return json.loads(base64.b64decode(json.load(urllib.request.urlopen(req))["content"]))

nr_schema = fetch_schema("garden-null-registry", "schema/null-record-v1.schema.json")
fcf_schema = fetch_schema("garden-fcf", "schema/falsifiable-claim-v1.schema.json")

census_sha = hashlib.sha256(open(CENSUS_CSV, "rb").read()).hexdigest()
hpi_sha = hashlib.sha256(open(HPI_CSV, "rb").read()).hexdigest()

records = [
 {
  "record_id": "NR-2026-urbancal-distance-siphon",
  "domain": "城乡发展模型 · 中国地级市虹吸标定",
  "hypothesis": "地级市人口增长可由『到最近≥1.5×更强城市的距离×势差』在城市聚合口径线性解释（模型④半径闸的强形式）。",
  "zero_model": {"definition": "零模型=无距离信号（仅截距项）的常数预测，不含到更强城市的距离", "statistic": "OLS 拟合 R^2 决定系数", "threshold": "当 R^2<0.05 即判距离代理在该口径下不成立"},
  "judgment": {"verdict": "未通过", "prereg_commit": "urban-rural-cluster-sim claims.fcf.json:URCAL.china-siphon-by-distance.NULL",
               "rule": "实测 R^2=0.003(N=355)：裸距离×势差不能预测城市层面人口增长；真实信号在人口结构/老龄化(分类器AUC0.872)。禁止把它当已验证虹吸指标。"},
  "data_files": [{"name": "census_city_2010-2020_v1.csv (leiii/census, MIT)", "sha256": census_sha, "note": "358 地级市；coord 质心算距离"}],
  "registered_at": "2026-12-11",
 },
 {
  "record_id": "NR-2026-urbancal-logpop-price-null",
  "domain": "城乡发展模型 · 房价-基本面弹性(70城)",
  "hypothesis": "城市人口规模(logpop)可预测近期新盘房价YoY（即人口越多房价越涨）。",
  "zero_model": {"definition": "贝叶斯后验 CrI 是否覆盖 0（标准化系数）", "statistic": "emcee 95% CrI", "threshold": "CrI 跨 0 即判无稳定效应"},
  "judgment": {"verdict": "未通过", "prereg_commit": "urban-rural-cluster-sim outputs/bayes_posteriors.json:M1",
               "rule": "z_logpop=-0.09 [-0.62,0.45] 跨0；人口规模不预测近12月房价涨跌。显著的是 z_tier 与 z_popgrowth(负)。窗2021-26 vs 普查2010-20为水平相关非因果。"},
  "data_files": [{"name": "china_70_city_home_prices.csv (国家统计局70城, Kaggle mirror)", "sha256": hpi_sha, "note": "70城 2021-11~2026-09 新盘YoY"}],
  "registered_at": "2026-12-11",
 },
 {
  "record_id": "NR-2026-urbancal-prior-growth-null",
  "domain": "城乡发展模型 · 县级增长延续性",
  "hypothesis": "县的前一十年人口增长能延续预测后一十年收缩（历史增长是收缩的有效前兆）。",
  "zero_model": {"definition": "零模型=仅用老龄化预测收缩；把2000-2010增长加入后看留出AUC增益", "statistic": "5折留出 AUC 增益 + 跨十年增长相关", "threshold": "AUC增益<0.02 或 延续相关<0.2 即判历史增长无预测力"},
  "judgment": {"verdict": "未通过", "prereg_commit": "urban-rural-cluster-sim claims.fcf.json:URCAL.prior-growth-no-persistence.NULL",
               "rule": "AUC 0.836→0.838(+0.002)、跨十年增长corr=0.141(n=2388县)：过去增长几乎不预示未来收缩，主驱动是人口结构。"},
  "data_files": [{"name": "county_panel.json", "sha256": "0c1af1a4e5fc73ad4406688cf3370c1d9079491d7ac7edd5bafe4a0bc8b6d0a7", "note": "六期普查区县级xlsx + leiii 2020 合并"}],
  "registered_at": "2026-12-11",
 },
 {
  "record_id": "NR-2026-urbancal-absprice-no-crowdout",
  "domain": "城乡发展模型 · 官方绝对房价 vs 人口(35城)",
  "hypothesis": "2010年住宅绝对售价(元/㎡)越高，2010-2020人口增长越低（城市级'高价挤出人口'）。",
  "zero_model": {"definition": "零模型=绝对房价与后续人口增长无关(corr=0)", "statistic": "Pearson corr + OLS R2 (n=35)", "threshold": "挤出成立需 corr 显著为负；实测为正"},
  "judgment": {"verdict": "未通过", "prereg_commit": "urban-rural-cluster-sim claims.fcf.json:URCAL.official-absprice-no-crowdout",
               "rule": "国家统计局年鉴2011表5-43真实绝对价(元/㎡) 对2010-20人口增长: corr=+0.204、R2≈0.04→不支持城市级挤出；高价多为强流入一/二线。单年横截面非因果,多年面板待续抓。"},
  "data_files": [{"name": "abs_price_pop.json", "sha256": "bb98412190278529f738bc1c7d421a6fad918a051dd2a7129f614175d20a8e36", "note": "国家统计局·中国统计年鉴2011 表5-43(35大中城市)住宅均价+面积"}],
  "registered_at": "2026-12-11",
 },
]

os.makedirs(f"{REPO}/nullrecords", exist_ok=True)
for rec in records:
    jsonschema.validate(rec, nr_schema)
    json.dump(rec, open(f"{REPO}/nullrecords/{rec['record_id']}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("null-records validated & written:", len(records))

ledger_path = f"{REPO}/ledger/ledger.csv"
os.makedirs(f"{REPO}/ledger", exist_ok=True)
hdr = "record_id,date,project,batch,source_partner,research_phase,operator,prereg_commit,raw_file,raw_sha256,verdict,notes"
lines = [hdr]
for rec in records:
    df = rec["data_files"][0]
    lines.append(",".join([rec["record_id"], rec["registered_at"], "urban-rural-cluster-sim", "2026-12",
                           "leiii/census+stats.gov.cn70城", "Exploratory", "qwenwork", rec["judgment"]["prereg_commit"],
                           df["name"], df["sha256"], rec["judgment"]["verdict"], rec["judgment"]["rule"][:80].replace(",", ";")]))
open(ledger_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("ledger rows:", len(lines) - 1)

fcf = json.load(open(f"{REPO}/claims.fcf.json", encoding="utf-8"))
for c in fcf: jsonschema.validate(c, fcf_schema)
verdicts = [c["verdict"] for c in fcf]
pycache = glob.glob(f"{REPO}/**/__pycache__/**", recursive=True) + glob.glob(f"{REPO}/**/*.pyc", recursive=True)
audit = {
  "date": "2026-12-11", "target": "yimeng2026/urban-rural-cluster-sim",
  "checks": {
    "fcf_schema_valid": True,
    "fcf_claim_count": len(fcf),
    "fcf_verdict_dist": {v: verdicts.count(v) for v in ["通过", "未通过", "跳过", "受阻", "未运行"] if verdicts.count(v)},
    "fcf_all_evidence_sha256_64hex": all(len(e.get("sha256",""))==64 for c in fcf for e in c.get("evidence", [])),
    "null_record_schema_valid": True,
    "null_records": len(records),
    "ledger_verdicts_in_five_state": all(r.split(",")[-2] in ["通过","未通过","跳过","受阻","未运行"] for r in lines[1:]) if len(lines)>1 else True,
    "garbage_files_pycache": len(pycache),
    "note": "结构核查针对 garden-* 布局；本仓为模型仓，README/CI 存在，缺 garden 专有 docs/模板属预期。",
  },
}
json.dump(audit, open(f"{REPO}/outputs/meta_audit_2026-12-11.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
md = ["# 元审计（对齐 garden-meta-audit K4 规则）", "",
      f"- FCF 声明：{len(fcf)} 条，全部通过 schema 校验；证据 sha256 均为 64hex：{audit['checks']['fcf_all_evidence_sha256_64hex']}",
      f"- verdict 分布：{audit['checks']['fcf_verdict_dist']}",
      f"- null-record 登记：{len(records)} 条（均通过 NR v1 schema）",
      f"- 台账 verdict 五态合规：{audit['checks']['ledger_verdicts_in_five_state']}",
      f"- 垃圾文件(__pycache__/.pyc)：{len(pycache)}", "",
      "> 说明：官方 K4 调度器面向 garden-* 仓布局；本仓按同一规则做只读自查，公开报告不改仓。"]
open(f"{REPO}/outputs/meta_audit_2026-12-11.md", "w", encoding="utf-8").write("\n".join(md))
print("META-AUDIT:", json.dumps(audit["checks"], ensure_ascii=False)[:320])
print("done")
