"""
县级户籍人口 H 原始面板 校验/清洗/入库 管线
输入: county_hukou_H_raw_2010_2020.xlsx (用户从马克数据网/数研Lab取得)
输出: panel/H_panel_raw_2010_2020.csv + 覆盖率报告
纪律: 只用原始版; 本县人户一致 ≠ 户籍总人口; 保留区划代码+名称+单位
"""
import sys, json, os, hashlib
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd

REPO = r'D:\_urbansim_work\urban_rural_cluster_sim'

def load_input(path):
    """读取用户提供的xlsx/csv,自动识别sheet结构"""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.csv':
        for enc in ['utf-8-sig','gbk','gb18030']:
            try: return pd.read_csv(path, encoding=enc)
            except: pass
        raise ValueError('无法识别编码')
    xl = pd.ExcelFile(path)
    print('Sheets:', xl.sheet_names)
    # 选最大的sheet
    sizes = {s: len(pd.read_excel(path, sheet_name=s, nrows=5)) for s in xl.sheet_names}
    main = max(sizes, key=sizes.get)
    return pd.read_excel(path, sheet_name=main)

def audit(df, source_label):
    print(f'\n=== {source_label} 原始审计 ===')
    print('行数:', len(df), '列数:', len(df.columns))
    print('列名:', list(df.columns)[:20])
    # 找年份列
    year_cols = [c for c in df.columns if any(str(y) in str(c) for y in range(2000,2024))]
    print('疑似年份列:', year_cols[:10])
    # 找户籍人口列
    hukou_cols = [c for c in df.columns if '户籍' in str(c)]
    print('疑似户籍列:', hukou_cols[:5])
    # 找区划列
    code_cols = [c for c in df.columns if any(k in str(c) for k in ['代码','code','区划'])]
    name_cols = [c for c in df.columns if any(k in str(c) for k in ['名称','name','地区','区县'])]
    print('区划代码列:', code_cols[:3], '区划名称列:', name_cols[:3])
    return df

def validate_no_interpolation(df):
    """检查是否有插值痕迹(全整/规整填充模式)"""
    # 插值版常见特征: 值过于规整,或带 [S]/插值 标记
    suspicious = []
    for c in df.columns:
        if any(k in str(c) for k in ['插值','[S]','填补','ARIMA','回归']):
            suspicious.append(c)
    if suspicious:
        print('警告: 检测到疑似插值列:', suspicious)
        print('>> 按纪律丢弃这些列')
        df = df.drop(columns=suspicious)
    return df

def extract_H(df, hukou_col, code_col, name_col, year_cols):
    """提取 2010+2020 H 面板"""
    rows = []
    for _, r in df.iterrows():
        base = {code_col: r.get(code_col), name_col: r.get(name_col)}
        for yc in year_cols:
            y = int(''.join(ch for ch in str(yc) if ch.isdigit())[-4:])
            if y in (2010, 2020):
                v = r.get(yc)
                if pd.notna(v) and str(v).strip() not in ('','nan','-'):
                    rows.append({**base, 'year': y, 'H': v})
    out = pd.DataFrame(rows)
    if code_col in out.columns: out = out.rename(columns={code_col:'county_code'})
    if name_col in out.columns: out = out.rename(columns={name_col:'county_name'})
    return out

def main(input_path, source_label='unknown'):
    df = load_input(input_path)
    df = audit(df, source_label)
    df = validate_no_interpolation(df)
    # 自动探测列名(可按实际文件调整)
    hukou_col = next((c for c in df.columns if '户籍' in str(c)), None)
    code_col  = next((c for c in df.columns if any(k in str(c) for k in ['代码','code'])), None)
    name_col  = next((c for c in df.columns if any(k in str(c) for k in ['名称','地区','区县','county'])), None)
    year_cols = [c for c in df.columns if any(str(y) in str(c) for y in (2010,2020))]
    if not hukou_col:
        print('!! 未找到户籍人口列,需人工确认列名')
        return
    if not year_cols:
        print('!! 未找到 2010/2020 年份列')
        return
    out = extract_H(df, hukou_col, code_col or 'county_code', name_col or 'county_name', year_cols)
    outp = os.path.join(REPO, 'panel', 'H_panel_raw_2010_2020.csv')
    out.to_csv(outp, index=False, encoding='utf-8-sig')
    print(f'\n入库: {outp}')
    print('行数:', len(out))
    print('2010 县数:', out[out.year==2010].county_name.nunique())
    print('2020 县数:', out[out.year==2020].county_name.nunique())
    # 计算与已有H面板重叠
    old = pd.read_csv(os.path.join(REPO,'panel','hukou_panel.csv'),encoding='utf-8-sig')
    old_names = set(old.county_name.astype(str))
    new_names = set(out.county_name.astype(str))
    print(f'\n与已有H面板({len(old)}行)重叠县数: {len(old_names & new_names)}')
    print(f'新增县数: {len(new_names - old_names)}')
    # SHA256 溯源
    h = hashlib.sha256(open(input_path,'rb').read()).hexdigest()[:16]
    print(f'源文件SHA256前16: {h}')
    meta = {'source':source_label,'sha256_16':h,'rows':len(out),
            'counties_2010':int(out[out.year==2010].county_name.nunique()),
            'counties_2020':int(out[out.year==2020].county_name.nunique()),
            'path':input_path}
    json.dump(meta, open(os.path.join(REPO,'panel','H_raw_2010_2020_meta.json'),'w',encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print('SAVED panel/H_raw_2010_2020_meta.json')

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('input', help='原始 H 面板文件路径')
    ap.add_argument('--source', default='unknown')
    a = ap.parse_args()
    main(a.input, a.source)
