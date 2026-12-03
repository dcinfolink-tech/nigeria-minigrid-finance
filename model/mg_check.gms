* mg_check.gms -- hour-by-hour check of a solved design and dispatch.
* $INCLUDE after a solve (and after mg_kpi.gms). Fills ChkVal(chk) with the
* largest violation of each physical rule, recomputed from the solution
* values independently of the solver. Every entry should be ~0 (below 1e-4)
* except where noted.
ChkVal(chk) = 0;
ChkVal('balance')  = smax((m,dt,h), abs(P_PV.l(m,dt,h) + P_dis.l(m,dt,h) + P_DG.l(m,dt,h)
                  + UnmetLoad.l(m,dt,h) - P_ch.l(m,dt,h) - D(m,dt,h)));
ChkVal('pv_avail') = smax((m,dt,h), abs(P_PV.l(m,dt,h) + P_curt.l(m,dt,h)
                  - eta_PV*irrad_mult*GHI(m,dt,h)*C_PV.l));
ChkVal('soc_step') = smax((m,dt,h), abs(SOC.l(m,dt,h)
                  - (SOC.l(m,dt,h-1)$(not hfirst(h)) + sum(hlast, SOC.l(m,dt,hlast))$hfirst(h))
                  - eta_ch*P_ch.l(m,dt,h) + P_dis.l(m,dt,h)/eta_dis));
ChkVal('soc_low')  = smax((m,dt,h), max(0, SOC_min_frac*C_BAT.l - SOC.l(m,dt,h)));
ChkVal('soc_high') = smax((m,dt,h), max(0, SOC.l(m,dt,h) - C_BAT.l));
ChkVal('crate')    = smax((m,dt,h), max(0, max(P_ch.l(m,dt,h), P_dis.l(m,dt,h)) - c_rate*C_BAT.l));
ChkVal('ch_and_dis') = smax((m,dt,h), min(P_ch.l(m,dt,h), P_dis.l(m,dt,h)));
* generator: rated output online must be 0 or the full C_DG
ChkVal('dg_zlink') = smax((m,dt,h), abs(Z_DG.l(m,dt,h) - round(u_DG.l(m,dt,h))*C_DG.l));
ChkVal('dg_max')   = smax((m,dt,h), max(0, P_DG.l(m,dt,h) + P_DG_waste.l(m,dt,h)
                  - round(u_DG.l(m,dt,h))*C_DG.l));
ChkVal('dg_minload') = max(0, smax((m,dt,h)$(round(u_DG.l(m,dt,h)) = 1),
                  max(0, DG_min_load*C_DG.l - P_DG.l(m,dt,h) - P_DG_waste.l(m,dt,h))));
ChkVal('dg_off_out') = max(0, smax((m,dt,h)$(round(u_DG.l(m,dt,h)) = 0), P_DG.l(m,dt,h) + P_DG_waste.l(m,dt,h)));
ChkVal('fuel')     = smax((m,dt,h), abs(F_DG.l(m,dt,h) - alpha_fuel*(P_DG.l(m,dt,h) + P_DG_waste.l(m,dt,h))
                  - beta_fuel*round(u_DG.l(m,dt,h))*C_DG.l));
ChkVal('inverter') = smax((m,dt,h), max(0, P_PV.l(m,dt,h) + P_dis.l(m,dt,h) - P_ch.l(m,dt,h) - C_INV.l,
                                     P_ch.l(m,dt,h) - P_PV.l(m,dt,h) - C_INV.l));
* annual cost rebuilt from the solution, relative difference to the objective
ChkVal('cost_rel') = abs(
      CRF*( (1 - sub_rate)*(c_PV_cap*C_PV.l + c_BAT_cap*C_BAT.l + c_INV_cap*C_INV.l
                           + c_DG_cap*C_DG.l + c_DIST_conn*HH)
          + c_BAT_cap*RepPV_BAT*C_BAT.l + c_INV_cap*RepPV_INV*C_INV.l )
    + c_PV_OM*C_PV.l + c_BAT_OM*C_BAT.l + c_DG_OM*C_DG.l + c_OPEX_conn*HH
    + max(0, (c_DG_cap/DG_LifeHrs)*C_DG.l*sum((m,dt,h), W(m,dt)*round(u_DG.l(m,dt,h)))
             - c_DG_cap*C_DG.l/horizon)
    + c_fuel*sum((m,dt,h), W(m,dt)*(alpha_fuel*(P_DG.l(m,dt,h) + P_DG_waste.l(m,dt,h))
                                    + beta_fuel*round(u_DG.l(m,dt,h))*C_DG.l))
    + VoLL*sum((m,dt,h), W(m,dt)*UnmetLoad.l(m,dt,h))
    - TotalCost.l ) / TotalCost.l;
* information only (not errors): days represented and unmet load
ChkVal('days_365') = abs(sum((m,dt), W(m,dt)) - 365);
ChkVal('unmet_kWh') = sum((m,dt,h), W(m,dt)*UnmetLoad.l(m,dt,h));
ChkVal('worst') = smax(chk$(not sameas(chk,'worst') and not sameas(chk,'unmet_kWh')
                       and not sameas(chk,'cost_rel')), ChkVal(chk));
