import json
CL=json.load(open('../inputs/cloud_factors.json'))
CL={c:[(r[0],r[1],r[2]) for r in v] for c,v in CL.items()}
V3 = dict(c_BAT=300, c_BAT_OM=5, life_BAT=13, rep_BAT=0.7, c_INV=200, life_INV=10, rep_INV=1.0,
          DG_life_hrs=15000, cloudtab=CL, cloudshare=0.10, wrap=True, dist=160, opex=35)
