"""PV cost check at $837/kWp (IRENA 2026 African utility-scale average for 2025).

Solves one case with the Python/HiGHS copy of the model and prints a JSON line.
Run from the model/ folder, for example:
    cd model && python3 ../analysis/pv837_check.py A 0.202 837
Arguments: community (A/B/C), WACC (0.202 commercial, 0.115 concessional), PV cost ($/kWp).
Results for all 12 cases are in results/pv837_check.csv (250 s time limit per solve).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mirror import solve
from v3 import V3

c, r, pv = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
res = solve(c, r=r, c_PV=pv, tl=250, **V3)
E = res['E']
nonc = res['LCOE'] - res['CRF'] * res['capex0'] / E   # cost per kWh excluding initial investment
print(json.dumps(dict(c=c, r=r, pv=pv, LCOE=round(res['LCOE'], 4), nonc=round(nonc, 4),
                      PV=round(res['CPV'], 1), BAT=round(res['CBAT'], 1), DG=round(res['CDG'], 1),
                      DGshare=round(res['DGshare'], 1), gap=res['gap'])))
