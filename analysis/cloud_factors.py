import csv, re, statistics as st, sys
files = {'A':'../inputs/nasa_power/POWER_Point_Daily_20010101_20201231_012d45N_004d20E_LST.csv',
         'B':'../inputs/nasa_power/POWER_Point_Daily_20010101_20201231_004d85N_006d90E_LST.csv',
         'C':'../inputs/nasa_power/POWER_Point_Daily_20010101_20201231_007d00N_003d45E_LST.csv'}
DAYS=[31,28,31,30,31,30,31,31,30,31,30,31]
def hourly_daily(c):
    t=open(f'../model/repday_ghi_{c}.gms').read()
    d={}
    for m,h,v in re.findall(r'm(\d+)\.h(\d+)\s+([\d.]+)',t): d.setdefault(int(m),0); d[int(m)]+=float(v)
    return d
out={}
for c,f in files.items():
    lines=open(f).read().splitlines()
    hdr=[l for l in lines[:10] if 'Location' in l][0]
    start=lines.index('YEAR,MO,DY,ALLSKY_SFC_SW_DWN')+1
    vals={m:[] for m in range(1,13)}; missing=0; n=0
    for l in lines[start:]:
        y,mo,dy,v=l.split(','); v=float(v); n+=1
        if v<0: missing+=1; continue
        vals[int(mo)].append(v)
    hd=hourly_daily(c)
    print(f'\nCommunity {c}: {hdr.strip()} | {n} days, {missing} missing')
    print(' month  n_days  mean   hourly-file  p10    low-decile-mean  CloudFactor  CloudDays')
    rows=[]
    for m in range(1,13):
        x=sorted(vals[m]); mean=st.mean(x); k=max(1,round(0.1*len(x)))
        low=x[:k]; p10=x[k-1]; cf=st.mean(low)/mean; cd=0.1*DAYS[m-1]
        rows.append((m,cf,cd))
        print(f'  {m:>3}  {len(x):>6}  {mean:5.2f}  {hd[m]:8.2f}    {p10:5.2f}   {st.mean(low):5.2f}           {cf:5.3f}       {cd:4.1f}')
    allv=[v for m in vals for v in vals[m]]
    print(f'  annual mean daily GHI {st.mean(allv):.2f}  (hourly file weighted: {sum(hd[m]*DAYS[m-1] for m in hd)/365:.2f})')
    out[c]=rows
import json; json.dump(out,open('../inputs/cloud_factors.json','w'))
