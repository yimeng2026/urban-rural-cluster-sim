# -*- coding: utf-8 -*-
import glob, openpyxl, sys
f=glob.glob(r'D:\_urbansim_work\tuling\*中国城市数据库*.xlsx')[0]
wb=openpyxl.load_workbook(f, read_only=True)
print('SHEETS:', wb.sheetnames)
ws=wb[wb.sheetnames[0]]
it=ws.iter_rows(values_only=True)
hdr=list(next(it))
print('HEADER n=',len(hdr))
key=[]
for i,c in enumerate(hdr):
    if c is None: continue
    s=str(c)
    if any(k in s for k in ['人口','年份','城市','代码','插值','版本','市辖区','区域','scope','hukou','resident','常住','户籍']):
        key.append((i,s))
print('CANDIDATE COLS:', key)
for _ in range(3):
    r=next(it); print('ROW:', r[:14])
# 也看其余sheet表头
for sn in wb.sheetnames[1:6]:
    w2=wb[sn]; it2=w2.iter_rows(values_only=True)
    try: print('--- sheet',sn,'hdr:', [c for c in next(it2)][:8])
    except: pass
