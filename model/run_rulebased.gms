$TITLE Mini-grid v3 -- rule-based (HOMER-style) benchmark
* Run:  gams run_rulebased.gms
* Output: rulebased_best.csv (cheapest design per community)
*         rulebased_grid.csv (every PV x battery combination tested)
*
* This file contains no optimisation solve, so it runs on any GAMS licence.
*
* What it does: for each community it tries a grid of PV and battery sizes.
* For each pair it simulates every representative day hour by hour with a
* FIXED dispatch rule (no foresight), the way simulation tools such as
* HOMER do:
*   - PV serves the load first;
*   - surplus PV charges the battery (within C-rate and SOC limits), the
*     rest is curtailed;
*   - a deficit is met by the battery first, down to the minimum SOC;
*   - any remaining deficit is met by the diesel generator, which runs at
*     least at its minimum load (excess above the deficit is wasted);
*   - the generator is sized to the largest remaining deficit, so there is
*     no unmet load.
* Each representative day is simulated three times in a row, starting
* full, and only the third (near-steady) cycle is costed.
* Costs use exactly the same formula and parameters as the MILP, so the
* gap between the cheapest rule-based design and the MILP optimum is the
* value of co-optimising sizing and dispatch.
$INCLUDE mg_core.gms

Sets kp "PV size steps"      /p0*p50/
     kb "battery size steps" /b0*b40/
     cyc "simulation cycles" /cy1*cy3/ ;

Scalars PVstep, BATstep, Cpv, Cb, Cdg, Cinv, s_now, avail, net, ch, dis,
        fuel, hrs, curt, pvuse, cost, bestcost, Eann, Gavg, Davg;
Parameter need(m,dt,h) "deficit left for diesel in each hour";

Parameter Grid(c,kp,kb,*), Best(c,*);

disc_rate = 0.12;  sub_rate = 0;  irrad_mult = 1;
$INCLUDE mg_crf.gms

loop(c,
$INCLUDE mg_prep.gms
    Eann = sum((m,dt,h), W(m,dt)*D(m,dt,h));
    Davg = Eann/365;
    Gavg = sum((m,dt,h), W(m,dt)*GHI(m,dt,h))/365;
*   PV step = 5% of the PV size whose average output equals average demand
    PVstep  = 0.05*Davg/(Gavg*eta_PV);
*   battery step = 5% of average daily demand
    BATstep = 0.05*Davg;
    bestcost = INF;

    loop((kp,kb),
        Cpv = (ord(kp)-1)*PVstep;
        Cb  = (ord(kb)-1)*BATstep;
        need(m,dt,h) = 0;  Cinv = 0;  curt = 0;  pvuse = 0;

        loop((m,dt),
            s_now = Cb;
            loop(cyc,
                loop(h,
                    avail = eta_PV*GHI(m,dt,h)*Cpv;
                    net   = D(m,dt,h) - avail;
                    ch = 0;  dis = 0;
                    if(net <= 0,
                        ch  = min(-net, c_rate*Cb, (Cb - s_now)/eta_ch);
                        s_now = s_now + eta_ch*ch;
                    else
                        dis = min(net, c_rate*Cb, max(0, s_now - SOC_min_frac*Cb)*eta_dis);
                        s_now = s_now - dis/eta_dis;
                    );
                    if(ord(cyc) = card(cyc),
                        need(m,dt,h) = max(0, net - dis);
                        Cinv  = max(Cinv, min(avail, D(m,dt,h)) + dis);
                        curt  = curt  + W(m,dt)*(max(0, -net) - ch);
                        pvuse = pvuse + W(m,dt)*(avail - (max(0, -net) - ch));
                    );
                );
            );
        );

        Cdg  = smax((m,dt,h), need(m,dt,h));
        hrs  = sum((m,dt,h)$(need(m,dt,h) > 0), W(m,dt));
        fuel = sum((m,dt,h)$(need(m,dt,h) > 0),
                   W(m,dt)*(alpha_fuel*max(need(m,dt,h), DG_min_load*Cdg) + beta_fuel*Cdg));

        cost = CRF*( c_PV_cap*Cpv + c_BAT_cap*Cb + c_INV_cap*Cinv + c_DG_cap*Cdg + c_DIST_conn*HH
                   + c_BAT_cap*RepPV_BAT*Cb + c_INV_cap*RepPV_INV*Cinv )
             + c_PV_OM*Cpv + c_BAT_OM*Cb + c_DG_OM*Cdg + c_OPEX_conn*HH
             + max(0, (c_DG_cap/DG_LifeHrs)*Cdg*hrs - c_DG_cap*Cdg/horizon)
             + c_fuel*fuel ;

        Grid(c,kp,kb,'C_PV')  = Cpv;   Grid(c,kp,kb,'C_BAT') = Cb;
        Grid(c,kp,kb,'C_INV') = Cinv;  Grid(c,kp,kb,'C_DG')  = Cdg;
        Grid(c,kp,kb,'LCOE')  = cost/Eann;
        Grid(c,kp,kb,'DGshare') = 100*sum((m,dt,h), W(m,dt)*need(m,dt,h))/Eann;
        Grid(c,kp,kb,'DGhours') = hrs;
        Grid(c,kp,kb,'CO2')     = fuel*EF_diesel/1000;
        Grid(c,kp,kb,'Curtail') = 100*curt/(curt + pvuse + 1e-9);

        if(cost < bestcost,
            bestcost = cost;
            Best(c,'C_PV')  = Cpv;   Best(c,'C_BAT') = Cb;
            Best(c,'C_INV') = Cinv;  Best(c,'C_DG')  = Cdg;
            Best(c,'LCOE')  = cost/Eann;
            Best(c,'NPC')   = cost/CRF;
            Best(c,'DGshare') = Grid(c,kp,kb,'DGshare');
            Best(c,'DGhours') = hrs;
            Best(c,'CO2')     = Grid(c,kp,kb,'CO2');
            Best(c,'Curtail') = Grid(c,kp,kb,'Curtail');
        );
    );
);

Option Best:5, Grid:4:3:1;
Display Best, Grid;

File fb /rulebased_best.csv/; fb.pc = 5; fb.nd = 5;
Put fb 'Community','C_PV','C_BAT','C_INV','C_DG','LCOE','NPC','DGshare','DGhours','CO2','Curtail' /;
loop(c, put c.tl, Best(c,'C_PV'), Best(c,'C_BAT'), Best(c,'C_INV'), Best(c,'C_DG'),
            Best(c,'LCOE'), Best(c,'NPC'), Best(c,'DGshare'), Best(c,'DGhours'),
            Best(c,'CO2'), Best(c,'Curtail') /);
Putclose fb;

File fg /rulebased_grid.csv/; fg.pc = 5; fg.nd = 4;
Put fg 'Community','C_PV','C_BAT','C_INV','C_DG','LCOE','DGshare','DGhours','CO2','Curtail' /;
loop((c,kp,kb), put c.tl, Grid(c,kp,kb,'C_PV'), Grid(c,kp,kb,'C_BAT'), Grid(c,kp,kb,'C_INV'),
                    Grid(c,kp,kb,'C_DG'), Grid(c,kp,kb,'LCOE'), Grid(c,kp,kb,'DGshare'),
                    Grid(c,kp,kb,'DGhours'), Grid(c,kp,kb,'CO2'), Grid(c,kp,kb,'Curtail') /);
Putclose fg;
