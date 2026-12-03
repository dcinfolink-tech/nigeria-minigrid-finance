$TITLE Mini-grid MILP v3 -- one-at-a-time sensitivity (57 runs)
* Run:  gams run_sensitivity.gms     Output: sensitivity_results.csv
* Replaces Tables 5-6 and Figure 3. Each parameter is moved to its low and
* high value with all others at baseline (WACC 12%).
$INCLUDE mg_core.gms

* Sensitivity runs compare scenarios, so a 0.5% optimality gap is enough and
* keeps the 57 runs to a practical time. Base and finance runs use 0.1%.
Option OptCR = 0.005, ResLim = 900;

Set p   "parameter" /fuel, battery, pv, irrad, discount, subsidy, demand, opex, dist/
    lvl "level"     /low, high/ ;

* Battery: ESMAP (2023) Li-ion 250-350 $/kWh, high end raised to 400 for
* Nigerian delivery and installation. Discount: IEA (2025) uses 5% and 15%;
* 20% approaches the NERC cap without grants. Demand: observed Nigerian use
* is far below the archetypes (RMI 2024 memo), hence a 0.5x case.
* Opex and distribution: SEforALL (2023, 2024) ranges.
Table Bound(p,lvl)
              low      high
    fuel      0.85     1.50
    battery   250      400
    pv        958      1533
    irrad     0.85     1.10
    discount  0.05     0.20
    subsidy   0.00     0.35
    demand    0.50     1.25
    opex      20       50
    dist      130      280 ;

Scalars c_PV_base, c_BAT_base, c_fuel_base, c_OPEX_base, c_DIST_base;
c_PV_base = c_PV_cap;  c_BAT_base = c_BAT_cap;  c_fuel_base = c_fuel;
c_OPEX_base = c_OPEX_conn;  c_DIST_base = c_DIST_conn;

Parameter Base(c,kpi), Sens(c,p,lvl,kpi), CkW(c,p,lvl), CkC(c,p,lvl), CkWB(c), CkCB(c), StatB(c), StatS(c,p,lvl), SolB(c), SolS(c,p,lvl);

* --- baselines
loop(c,
    c_PV_cap = c_PV_base;  c_BAT_cap = c_BAT_base;  c_fuel = c_fuel_base;
    c_OPEX_conn = c_OPEX_base;  c_DIST_conn = c_DIST_base;
    disc_rate = 0.12;  irrad_mult = 1;  sub_rate = 0;  dem_mult = 1;
$INCLUDE mg_prep.gms
$INCLUDE mg_crf.gms
    Solve MiniGrid using MIP minimizing TotalCost;
    StatB(c) = MiniGrid.modelstat;  SolB(c) = MiniGrid.solvestat;
$INCLUDE mg_kpi.gms
$INCLUDE mg_check.gms
    Base(c,kpi) = Res(kpi);
    CkWB(c) = ChkVal('worst');  CkCB(c) = ChkVal('cost_rel');
);

* --- one-at-a-time runs
loop((c,p,lvl),
    c_PV_cap = c_PV_base;  c_BAT_cap = c_BAT_base;  c_fuel = c_fuel_base;
    c_OPEX_conn = c_OPEX_base;  c_DIST_conn = c_DIST_base;
    disc_rate = 0.12;  irrad_mult = 1;  sub_rate = 0;  dem_mult = 1;
    if(sameas(p,'fuel'),     c_fuel     = Bound(p,lvl));
    if(sameas(p,'battery'),  c_BAT_cap  = Bound(p,lvl));
    if(sameas(p,'pv'),       c_PV_cap   = Bound(p,lvl));
    if(sameas(p,'irrad'),    irrad_mult = Bound(p,lvl));
    if(sameas(p,'discount'), disc_rate  = Bound(p,lvl));
    if(sameas(p,'subsidy'),  sub_rate   = Bound(p,lvl));
    if(sameas(p,'demand'),   dem_mult   = Bound(p,lvl));
    if(sameas(p,'opex'),     c_OPEX_conn = Bound(p,lvl));
    if(sameas(p,'dist'),     c_DIST_conn = Bound(p,lvl));
$INCLUDE mg_prep.gms
$INCLUDE mg_crf.gms
    Solve MiniGrid using MIP minimizing TotalCost;
    StatS(c,p,lvl) = MiniGrid.modelstat;  SolS(c,p,lvl) = MiniGrid.solvestat;
$INCLUDE mg_kpi.gms
$INCLUDE mg_check.gms
    Sens(c,p,lvl,kpi) = Res(kpi);
    CkW(c,p,lvl) = ChkVal('worst');  CkC(c,p,lvl) = ChkVal('cost_rel');
);

Option Base:5:1:1, Sens:5:3:1;
Display Base, Sens, SolB, StatB, CkWB, CkCB, SolS, StatS, CkW, CkC;

File fo /sensitivity_results.csv/; fo.pc = 5; fo.nd = 5;
Put fo 'Community','Parameter','Level','Value','SolveStat','ModelStat'; loop(kpi, put kpi.tl); put 'Check_worst','Check_cost'; put /;
loop(c, put c.tl, 'baseline', 'baseline', 0, SolB(c), StatB(c); loop(kpi, put Base(c,kpi)); put CkWB(c):0:8, CkCB(c):0:8; put /);
loop((c,p,lvl),
    put c.tl, p.tl, lvl.tl, Bound(p,lvl), SolS(c,p,lvl), StatS(c,p,lvl);
    loop(kpi, put Sens(c,p,lvl,kpi)); put CkW(c,p,lvl):0:8, CkC(c,p,lvl):0:8; put /;
);
Putclose fo;
