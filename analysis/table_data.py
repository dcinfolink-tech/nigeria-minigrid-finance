import csv, json, openpyxl
R='../results/'
rd=lambda f: list(csv.DictReader(open(R+f)))
NAME={'A':'Kebbi (A)','B':'Rivers (B)','C':'Ogun (C)'}
HH={'A':350,'B':500,'C':750}
CL=json.load(open('../inputs/cloud_factors.json'))
from decimal import Decimal, ROUND_HALF_UP
def f(x,d):
    q=Decimal(str(x).strip()).quantize(Decimal(1).scaleb(-d),rounding=ROUND_HALF_UP)
    return f"{q:,.{d}f}"
T={}
# Table 1
site={'A':('Kebbi','12.45°N, 4.20°E','Sudan savanna, hot semi-arid (north-west)',2120,5.81,102143,29.0),
      'B':('Rivers','4.85°N, 6.90°E','Tropical rainforest, Niger Delta (south-south)',1531,4.19,248613,56.6),
      'C':('Ogun','7.00°N, 3.45°E','Derived savanna, forest–savanna transition (south-west)',1689,4.63,518356,118.2)}
T['t1']=[['Community','Location (NASA POWER point)','Climate zone','Households','Annual demand (MWh)','Peak demand (kW)','Annual GHI (kWh/m²)','Mean daily GHI (kWh/m²)','Cloudy-day factor, range','Energy per household (kWh/day)','Peak per household (W)','MTF tier, daily energy']]
for c in 'ABC':
    s=site[c]; cf=[r[1] for r in CL[c]]
    T['t1'].append([NAME[c],s[1],s[2],str(HH[c]),f(s[5]/1000,1),f(s[6],0),f(s[3],0),f(s[4],2),f"{min(cf):.2f}–{max(cf):.2f}",f(s[5]/365/HH[c],2),f(s[6]*1000/HH[c],0),('Tier 2' if s[5]/365/HH[c]<1.0 else 'Tier 3' if s[5]/365/HH[c]<3.4 else 'Tier 4')])
# Table 2 inputs
ws=openpyxl.load_workbook('../register/Results_Register_v1.xlsx',data_only=True)['Inputs']
T['t2']=[['Parameter','Value','Unit','Sensitivity range','Source']]
for r in ws.iter_rows(min_row=3,values_only=True):
    if r[0] and str(r[0]).startswith('I') and r[0]!='ID':
        v=r[2]; v=(f"{v:g}" if isinstance(v,(int,float)) else str(v))
        T['t2'].append([r[1],v,r[3],r[4] or '–',r[5] or ''])
# Table 3 base
B={(r['Community'],r['Mode']):r for r in rd('base_results.csv')}
T['t3']=[['Item']+[f"{NAME[c]} {m}" for c in 'ABC' for m in ('hybrid','diesel-only')]]
rows=[('PV (kWp)','C_PV',1),('Battery (kWh)','C_BAT',0),('Inverter (kW)','C_INV',1),('Diesel generator (kW)','C_DG',1),
      ('Up-front cost incl. distribution ($ per connection)','CAPEX0',0),('LCOE ($/kWh)','LCOE',3),('PV output used, incl. via battery (% of demand)','PVshare',1),
      ('Diesel share of supply (%)','DGshare',1),('Generator running hours (h/yr)','DGhours',0),('CO₂ (t/yr)','CO2',1),('PV curtailed (%)','Curtail',1)]
for lab,k,d in rows:
    line=[lab]
    for c in 'ABC':
        for m in ('hybrid','dgonly'):
            v=float(B[(c,m)][k]); 
            if k=='CAPEX0': v=v/HH[c]
            if k=='PVshare' and v>100: v=v  # PV share >100 = PV through battery counted; keep
            line.append(f(v,d) if not (m=='dgonly' and k in('C_PV','C_BAT','C_INV','PVshare','Curtail')) else '–')
    T['t3'].append(line)
# Table 4 finance
F={(r['Community'],r['Package']):r for r in rd('finance_results.csv')}
T['t4']=[['Community','Package','WACC (%)','PV (kWp)','Battery (kWh)','Generator (kW)','Up-front cost ($/conn)','LCOE ($/kWh)','LCOE net of grant ($/kWh)','Diesel share (%)','CO₂ (t/yr)']]
for c in 'ABC':
    for p in ('COM','PBG','DFI','BLEND'):
        r=F[(c,p)]
        T['t4'].append([NAME[c],p,f(float(r['WACC'])*100,1),f(r['C_PV'],1),f(r['C_BAT'],0),f(r['C_DG'],1),f(float(r['CAPEX0'])/HH[c],0),f(r['LCOE'],3),f(r['Net_LCOE'],3),f(r['DGshare'],1),f(r['CO2'],1)])
# Table 5 grants
T['t5']=[['Community','Package','Up-front cost ($/conn)','Grant needed for $0.153/kWh ($/conn)','Grant needed for $0.30/kWh ($/conn)','Net LCOE with $350 grant ($/kWh)','Net LCOE with $600 grant ($/kWh)']]
for c in 'ABC':
    for p,pg in (('COM','PBG'),('DFI','BLEND')):
        r=F[(c,p)]; up=float(r['CAPEX0'])/HH[c]
        g1=float(r['GrantNeeded_T1']); g2=float(r['GrantNeeded_T2'])
        star=lambda g: f(g,0)+('ᵃ' if g>up else '')
        T['t5'].append([NAME[c],p,f(up,0),star(g1),star(g2),f(F[(c,pg)]['Net_LCOE_if_350'],3),f(F[(c,pg)]['Net_LCOE'],3)])
# Table 6 benchmark
RB={r['Community']:r for r in rd('rulebased_best.csv')}
T['t6']=[['Item']+[f"{NAME[c]} {m}" for c in 'ABC' for m in ('MILP','rule-based')]]
for lab,k,d in [('PV (kWp)','C_PV',1),('Battery (kWh)','C_BAT',0),('Inverter (kW)','C_INV',1),('Diesel generator (kW)','C_DG',1),('LCOE ($/kWh)','LCOE',3),('Diesel share (%)','DGshare',1),('Generator running hours (h/yr)','DGhours',0),('CO₂ (t/yr)','CO2',1),('PV curtailed (%)','Curtail',1)]:
    line=[lab]
    for c in 'ABC':
        line+= [f(B[(c,'hybrid')][k],d), f(RB[c][k],d)]
    T['t6'].append(line)
line=['Cost saving of co-optimisation (%)']
for c in 'ABC':
    line+=[f((1-float(B[(c,'hybrid')]['LCOE'])/float(RB[c]['LCOE']))*100,1),'']
T['t6'].append(line)
# Table 7 sensitivity
LAB={'fuel':'Diesel price','battery':'Battery cost','pv':'PV cost','irrad':'Irradiance','discount':'Discount rate','subsidy':'Capital subsidy','demand':'Demand','opex':'Operating overhead','dist':'Distribution cost'}
RNG={'fuel':'0.85–1.50 $/L','battery':'250–400 $/kWh','pv':'958–1,533 $/kWp','irrad':'0.85–1.10 ×','discount':'5–20%','subsidy':'0–35% of CAPEX','demand':'0.5–1.25 ×','opex':'20–50 $/conn/yr','dist':'130–280 $/conn'}
T['t7']=[['Parameter','Range tested']+[f"{NAME[c]} LCOE low / high ($/kWh)" for c in 'ABC']+[f"Rank {c}" for c in 'ABC']]
S={c:rd(f'sensitivity_results_{c}.csv') for c in 'ABC'}
get=lambda c,p,l: float([r for r in S[c] if r['Parameter']==p and r['Level']==l][0]['LCOE'])
getS=lambda c,p,l: [r for r in S[c] if r['Parameter']==p and r['Level']==l][0]['LCOE']
rank={}
for c in 'ABC':
    sw=sorted(LAB,key=lambda p:-abs(get(c,p,'high')-get(c,p,'low')))
    rank[c]={p:i+1 for i,p in enumerate(sw)}
    print(c,[(p,round(abs(get(c,p,'high')-get(c,p,'low')),4)) for p in sw])
for p in sorted(LAB,key=lambda p:rank['A'][p]):
    T['t7'].append([LAB[p],RNG[p]]+[f"{f(getS(c,p,'low'),3)} / {f(getS(c,p,'high'),3)}" for c in 'ABC']+[str(rank[c][p]) for c in 'ABC'])
json.dump(T,open('../outputs/tables.json','w'),ensure_ascii=False,indent=0)
for k,v in T.items(): print(k,len(v),v[1])
