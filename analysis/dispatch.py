import sys, json
sys.path.insert(0,'.')
import mirror; from v3 import V3
import csv
rows={r['Community']:r for r in csv.DictReader(open('../results/base_results.csv')) if r['Mode']=='hybrid'}
out={}
for c in 'ABC':
    r=rows[c]
    fix=dict(PV=float(r['C_PV']),BAT=float(r['C_BAT']),DG=float(r['C_DG']),INV=float(r['C_INV']))
    res=mirror.solve(c,fix=fix,return_sol=True,tl=600,**V3)
    print(c,'mirror LCOE',round(res['LCOE'],4),'GAMS',r['LCOE'],'DGshare',round(res['DGshare'],2),r['DGshare'],'gap',res['gap'])
    out[c]={'%d|%s|%d'%k:v for k,v in res['sol'].items()}
    out[c+'_days']=res['days']
json.dump(out,open('../outputs/dispatch.json','w'))
