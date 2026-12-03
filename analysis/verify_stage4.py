# Independent check: read the Word tables back and recompute each cell from the frozen CSVs with pandas.
import pandas as pd, docx, re, json
R='../results/'
d=docx.Document('../outputs/Tables_Figures.docx')
tabs=[[[c.text for c in r.cells] for r in t.rows] for t in d.tables]
num=lambda s: float(re.sub(r'[^\d.\-]','',s.replace('–','-'))) if re.search(r'\d',s) else None
HH={'A':350,'B':500,'C':750}; N={'A':'Kebbi (A)','B':'Rivers (B)','C':'Ogun (C)'}
fails=[]; n=0
def chk(where,got,exp,tol):
    global n; n+=1
    if got is None or abs(got-exp)>tol+1e-9: fails.append((where,got,exp))
base=pd.read_csv(R+'base_results.csv'); fin=pd.read_csv(R+'finance_results.csv'); rb=pd.read_csv(R+'rulebased_best.csv')
# Table 3
t=tabs[2]; keys={'PV (kWp)':('C_PV',0.05),'Battery (kWh)':('C_BAT',0.5),'Inverter (kW)':('C_INV',0.05),'Diesel generator (kW)':('C_DG',0.05),
 'LCOE ($/kWh)':('LCOE',0.0005),'Diesel share of supply (%)':('DGshare',0.05),'Generator running hours (h/yr)':('DGhours',0.5),'CO₂ (t/yr)':('CO2',0.05),'PV curtailed (%)':('Curtail',0.05)}
for row in t[1:]:
    lab=row[0]
    for j,(c,m) in enumerate([(c,m) for c in 'ABC' for m in ('hybrid','dgonly')],1):
        b=base[(base.Community==c)&(base.Mode==m)].iloc[0]
        if row[j]=='–': continue
        if lab in keys: k,tol=keys[lab]; chk(f'T3 {lab} {c}{m}',num(row[j]),b[k],tol)
        elif lab.startswith('Up-front'): chk(f'T3 upfront {c}{m}',num(row[j]),b.CAPEX0/HH[c],0.5)
        elif lab.startswith('PV output'): chk(f'T3 PVshare {c}{m}',num(row[j]),b.PVshare,0.05)
# Table 4
for row in tabs[3][1:]:
    c=[k for k,v in N.items() if v==row[0]][0]; f=fin[(fin.Community==c)&(fin.Package==row[1])].iloc[0]
    for j,(k,tol,sc) in enumerate([('WACC',0.05,100),('C_PV',0.05,1),('C_BAT',0.5,1),('C_DG',0.05,1),('CAPEX0',0.5,1/HH[c]),('LCOE',0.0005,1),('Net_LCOE',0.0005,1),('DGshare',0.05,1),('CO2',0.05,1)],2):
        chk(f'T4 {c}{row[1]} {k}',num(row[j]),f[k]*sc,tol)
# Table 5
for row in tabs[4][1:]:
    c=[k for k,v in N.items() if v==row[0]][0]; p=row[1]; g={'COM':'PBG','DFI':'BLEND'}[p]
    f=fin[(fin.Community==c)&(fin.Package==p)].iloc[0]; fg=fin[(fin.Community==c)&(fin.Package==g)].iloc[0]
    up=f.CAPEX0/HH[c]
    chk(f'T5 {c}{p} up',num(row[2]),up,0.5)
    chk(f'T5 {c}{p} T1',num(row[3].rstrip('ᵃ')),f.GrantNeeded_T1,0.5); chk(f'T5 {c}{p} T2',num(row[4].rstrip('ᵃ')),f.GrantNeeded_T2,0.5)
    for col,key in [(3,'GrantNeeded_T1'),(4,'GrantNeeded_T2')]:
        n_=1; 
        if ('ᵃ' in row[col]) != (f[key]>up): fails.append((f'T5 flag {c}{p} {key}',row[col],up))
    chk(f'T5 {c}{p} 350',num(row[5]),fg.Net_LCOE_if_350,0.0005); chk(f'T5 {c}{p} 600',num(row[6]),fg.Net_LCOE,0.0005)
# Table 6
for row in tabs[5][1:]:
    lab=row[0]
    for i,c in enumerate('ABC'):
        b=base[(base.Community==c)&(base.Mode=='hybrid')].iloc[0]; r=rb[rb.Community==c].iloc[0]
        if lab.startswith('Cost saving'): chk(f'T6 saving {c}',num(row[1+2*i]),100*(1-b.LCOE/r.LCOE),0.05); continue
        k,tol=keys[{'Diesel share (%)':'Diesel share of supply (%)'}.get(lab,lab)]
        chk(f'T6 {lab} {c} MILP',num(row[1+2*i]),b[k],tol); chk(f'T6 {lab} {c} RB',num(row[2+2*i]),r[k],tol)
# Table 7
P={'Diesel price':'fuel','Battery cost':'battery','PV cost':'pv','Irradiance':'irrad','Discount rate':'discount','Capital subsidy':'subsidy','Demand':'demand','Operating overhead':'opex','Distribution cost':'dist'}
rank={}
for c in 'ABC':
    s=pd.read_csv(R+f'sensitivity_results_{c}.csv')
    sw={p:abs(s[(s.Parameter==p)&(s.Level=='high')].LCOE.iloc[0]-s[(s.Parameter==p)&(s.Level=='low')].LCOE.iloc[0]) for p in P.values()}
    order=sorted(sw,key=sw.get,reverse=True); rank[c]={p:i+1 for i,p in enumerate(order)}
    for row in tabs[6][1:]:
        p=P[row[0]]; i='ABC'.index(c)
        lo,hi=[float(x) for x in row[2+i].split('/')]
        chk(f'T7 {row[0]} {c} lo',lo,s[(s.Parameter==p)&(s.Level=='low')].LCOE.iloc[0],0.0005)
        chk(f'T7 {row[0]} {c} hi',hi,s[(s.Parameter==p)&(s.Level=='high')].LCOE.iloc[0],0.0005)
        chk(f'T7 {row[0]} rank {c}',num(row[5+i]),rank[c][p],0)
    # sensitivity range check: Value column vs Table 7 'Range tested'
    print(c,'values tested',sorted(set((r.Parameter,r.Level,r.Value) for r in s.itertuples() if r.Parameter!='baseline')))
print('cells checked',n,'failures',len(fails)); [print(f) for f in fails]
