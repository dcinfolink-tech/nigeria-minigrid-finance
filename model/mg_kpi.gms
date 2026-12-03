* mg_kpi.gms -- compute indicators after a solve, store them in Res(kpi).
AnnualEnergy = sum((m,dt,h), W(m,dt)*D(m,dt,h));
Res(kpi) = 0;
Res('WACC')     = disc_rate;
Res('CRF')      = CRF;
Res('C_PV')     = C_PV.l;
Res('C_BAT')    = C_BAT.l;
Res('C_INV')    = C_INV.l;
Res('C_DG')     = C_DG.l;
Res('LCOE')     = TotalCost.l/AnnualEnergy;
Res('NPC')      = TotalCost.l/CRF;
Res('CAPEX0')   = c_PV_cap*C_PV.l + c_BAT_cap*C_BAT.l + c_INV_cap*C_INV.l + c_DG_cap*C_DG.l
                  + c_DIST_conn*HH;
Res('PVshare')  = 100*sum((m,dt,h), W(m,dt)*P_PV.l(m,dt,h))/AnnualEnergy;
Res('BATshare') = 100*sum((m,dt,h), W(m,dt)*P_dis.l(m,dt,h))/AnnualEnergy;
Res('DGshare')  = 100*sum((m,dt,h), W(m,dt)*P_DG.l(m,dt,h))/AnnualEnergy;
Res('CO2')      = sum((m,dt,h), W(m,dt)*F_DG.l(m,dt,h))*EF_diesel/1000;
Res('DGhours')  = sum((m,dt,h), W(m,dt)*u_DG.l(m,dt,h));
Res('Unmet')    = 100*sum((m,dt,h), W(m,dt)*UnmetLoad.l(m,dt,h))/AnnualEnergy;
Res('Curtail')  = 100*sum((m,dt,h), W(m,dt)*P_curt.l(m,dt,h))
                  /(sum((m,dt,h), W(m,dt)*(P_curt.l(m,dt,h) + P_PV.l(m,dt,h))) + 1e-9);
Res('DGwaste')  = 100*sum((m,dt,h), W(m,dt)*P_DG_waste.l(m,dt,h))
                  /(sum((m,dt,h), W(m,dt)*(P_DG_waste.l(m,dt,h) + P_DG.l(m,dt,h))) + 1e-9);
* relative optimality gap reported by the solver (0.001 = 0.1%)
Res('Gap')      = abs(MiniGrid.objest - MiniGrid.objval)/max(abs(MiniGrid.objval), 1e-9);
