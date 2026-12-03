"""Python/HiGHS mirror of the GAMS mini-grid MILP, used only to test the GAMS
formulation (the GAMS demo licence is too small to solve it here)."""
import re, sys, math, json
import highspy
from highspy import Highs

DAYS = [31,28,31,30,31,30,31,31,30,31,30,31]
HH = {'A':350,'B':500,'C':750}

def load(fn):
    t = open(fn).read()
    d = {}
    for m,h,v in re.findall(r'm(\d+)\.h(\d+)\s+([\d.]+)', t):
        d[(int(m),int(h))] = float(v)
    return d

GHI = {c: load(f'../model/repday_ghi_{c}.gms') for c in 'ABC'}
DEM = {c: load(f'../model/repday_load_{c}.gms') for c in 'ABC'}

BASE = dict(c_PV=1150, c_PV_OM=15, eta_PV=0.8, c_BAT=215, c_BAT_OM=0, eta_ch=0.95, eta_dis=0.95,
            socmin=0.2, crate=0.5, c_DG=500, c_DG_OM=20, minload=0.4, alpha=0.25, beta=0.06,
            fuel=1.20, r=0.12, N=20, VoLL=50, sub=0.0, irr=1.0,
            c_INV=0, life_BAT=99, rep_BAT=1.0, life_INV=99, rep_INV=1.0, DG_life_hrs=0,
            cloud_days=0, cloud_factor=0.4, wrap=False, dgonly=False, months=range(1,13), dist=0, tl=300.0)

def repfac(life, frac, r, N):
    k, f = 1, 0.0
    while k*life < N:
        f += frac/(1+r)**(k*life); k += 1
    return f

def solve(c, **kw):
    p = dict(BASE); p.update(kw)
    r, N = p['r'], p['N']
    CRF = r*(1+r)**N/((1+r)**N-1)
    days = []
    for m in p.get('months', range(1,13)):
        if p.get('cloudtab'):
            cf = p['cloudtab'][c][m-1][1]; sh = p['cloudshare']
            days.append((m,'norm',(1-sh)*DAYS[m-1],(1-sh*cf)/(1-sh)))
            days.append((m,'cloud',sh*DAYS[m-1],cf))
        elif p['cloud_days'] > 0:
            days.append((m,'norm',DAYS[m-1]-p['cloud_days'],1.0))
            days.append((m,'cloud',p['cloud_days'],p['cloud_factor']))
        else:
            days.append((m,'norm',DAYS[m-1],1.0))
    h = Highs(); h.silent()
    inf = highspy.kHighsInf
    PVu = 0 if p['dgonly'] else 2000
    BATu = 0 if p['dgonly'] else 10000
    fx=p.get('fix',{})
    CPV = h.addVariable(fx.get('PV',0), fx.get('PV',PVu)); CBAT = h.addVariable(fx.get('BAT',0), fx.get('BAT',BATu)); CDG = h.addVariable(fx.get('DG',0), fx.get('DG',2000))
    CINV = h.addVariable(0, fx.get('INV',inf))
    bigM = p['crate']*10000; DGM = 2000
    E = sum(w*p.get('dem',1.0)*DEM[c][(m,hh)] for (m,d,w,f) in days for hh in range(1,25))
    fuel_terms = []; unmet_terms = []; z_terms = []
    V = {}
    for (m,d,w,f) in days:
        soc = {}
        for hh in range(1,25):
            Dd = p.get('dem',1.0)*DEM[c][(m,hh)]; G = GHI[c][(m,hh)]*f*p['irr']
            pv = h.addVariable(0,inf); ch=h.addVariable(0,inf); dis=h.addVariable(0,inf)
            dg = h.addVariable(0,inf); dgw=h.addVariable(0,inf); s=h.addVariable(0,inf)
            cu = h.addVariable(0,inf); F=h.addVariable(0,inf); un=h.addVariable(0,inf)
            z = h.addVariable(0,DGM)
            uD = h.addBinary(); uB = h.addBinary()
            h.addConstr(pv+dis+dg+un-ch == Dd)
            h.addConstr(pv+cu - p['eta_PV']*G*CPV == 0)
            h.addConstr(s - p['socmin']*CBAT >= 0)
            h.addConstr(s - CBAT <= 0)
            h.addConstr(ch - p['crate']*CBAT <= 0)
            h.addConstr(dis - p['crate']*CBAT <= 0)
            h.addConstr(ch - bigM*uB <= 0)
            h.addConstr(dis + bigM*uB <= bigM)
            h.addConstr(z - DGM*uD <= 0)
            h.addConstr(z - CDG <= 0)
            h.addConstr(z - CDG - DGM*uD >= -DGM)
            h.addConstr(dg + dgw - z <= 0)
            h.addConstr(dg + dgw - p['minload']*z >= 0)
            h.addConstr(F - p['alpha']*(dg+dgw) - p['beta']*z == 0)
            if p['c_INV'] > 0:
                h.addConstr(pv + dis - ch - CINV <= 0)
                h.addConstr(ch - pv - CINV <= 0)
            soc[hh] = (s,ch,dis)
            fuel_terms.append(w*F); unmet_terms.append(w*un); z_terms.append(w*z)
            V[(m,d,hh)] = dict(pv=pv,ch=ch,dis=dis,dg=dg,dgw=dgw,cu=cu,F=F,un=un,uD=uD,z=z)
        for hh in range(2,25):
            s,ch,dis = soc[hh]; sp = soc[hh-1][0]
            h.addConstr(s - sp - p['eta_ch']*ch + (1/p['eta_dis'])*dis == 0)
        s1,ch1,dis1 = soc[1]; s24 = soc[24][0]
        if p['wrap']:
            h.addConstr(s1 - s24 - p['eta_ch']*ch1 + (1/p['eta_dis'])*dis1 == 0)
        else:
            h.addConstr(s24 - s1 == 0)
    rB = repfac(p['life_BAT'], p['rep_BAT'], r, N); rI = repfac(p['life_INV'], p['rep_INV'], r, N)
    capex = (p['c_PV']*CPV + p['c_BAT']*CBAT + p['c_INV']*CINV + p['c_DG']*CDG)
    repl = p['c_BAT']*rB*CBAT + p['c_INV']*rI*CINV
    sumF = sum(fuel_terms[1:], fuel_terms[0]); sumU = sum(unmet_terms[1:], unmet_terms[0]); sumZ = sum(z_terms[1:], z_terms[0])
    obj = CRF*((1-p['sub'])*capex + repl) + p['c_PV_OM']*CPV + p['c_BAT_OM']*CBAT + p['c_DG_OM']*CDG \
          + p['fuel']*sumF + p['VoLL']*sumU
    distc = CRF*(1-p['sub'])*p['dist']*HH[c]
    distc = distc + p.get('opex',0)*HH[c]
    if p['DG_life_hrs'] > 0:
        dgrep = h.addVariable(0, inf)
        h.addConstr(dgrep - (p['c_DG']/p['DG_life_hrs'])*sumZ + (p['c_DG']/N)*CDG >= 0)
        obj = obj + dgrep
    h.setOptionValue('mip_rel_gap', 0.001); h.setOptionValue('time_limit', float(p['tl']))
    h.minimize(obj)
    sol = h.getSolution().col_value
    val = lambda v: sol[v.index]
    TC = h.getInfo().objective_function_value + distc
    def S(k): return sum(w*val(V[(m,d,hh)][k]) for (m,d,w,f) in days for hh in range(1,25))
    pvgen = S('pv'); dgu = S('dg'); dgw = S('dgw')
    res = dict(c=c, CPV=val(CPV), CBAT=val(CBAT), CDG=val(CDG), CINV=val(CINV), LCOE=TC/E, NPC=TC/CRF,
               E=E, PVshare=100*pvgen/E, DGshare=100*dgu/E, BATshare=100*S('dis')/E,
               CO2=S('F')*2.68/1000, DGhrs=S('uD'), Unmet=100*S('un')/E,
               Curt=100*S('cu')/(S('cu')+pvgen+1e-9), CRF=CRF, TC=TC,
               capex0=p['dist']*HH[c]+p['c_PV']*val(CPV)+p['c_BAT']*val(CBAT)+p['c_INV']*val(CINV)+p['c_DG']*val(CDG),
               gap=h.getInfo().mip_gap)
    if p.get('return_sol'):
        res['sol']={k:{n:val(v) for n,v in d.items()} for k,d in V.items()}
        res['days']=days; res['SOC']=None
    return res

if __name__ == '__main__':
    for c in sys.argv[1:] or 'ABC':
        for dg in (False, True):
            r = solve(c, dgonly=dg)
            print(json.dumps({k:(round(v,4) if isinstance(v,float) else v) for k,v in r.items()}))
