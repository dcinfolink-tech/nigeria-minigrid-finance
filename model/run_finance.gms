$TITLE Mini-grid MILP v3 -- financing scenarios
* Run:  gams run_finance.gms   Output: finance_results.csv
*
* Each package sets the WACC (debt share x debt rate + equity share x
* equity rate) and a performance-based grant per connection. The grant is
* a lump sum, so it does not change the least-cost design; it lowers the
* net LCOE the developer has to recover through the tariff.
* For each target tariff the file also reports the grant per connection
* that would be needed to bring net LCOE down to that tariff.
*
* Sources are given beside each value below.
$INCLUDE mg_core.gms

Set f "financing package" /COM, PBG, DFI, BLEND/;
Set tt "target tariff" /Grant_T1 "Tariff_T1", Grant_T2 "Tariff_T2"/;

* COM/PBG: Nigerian mini-grids rely mostly on equity (SEforALL 2023 tariff
*   report p.40; IEA 2025 Financing Electricity Access in Africa p.83). NERC
*   sets the cost of equity at the expected debt rate + 6%; local debt costs
*   more than 15% (IEA). WACC caps: <=18% with grant, <=25% without (NERC).
* DFI/BLEND: 70% debt at 10% + 30% equity at 15% = 11.5%, the structure
*   used in ESMAP (2023) Energy Storage for Mini Grids, Table 3.3.
* Grant: NEP/DARES performance-based grant of $600 per connection (RMI /
*   Energy for Growth memo, 2024); the original $350 is reported too.
Table Fin(f,*)
           debt_share   r_debt   r_equity   grant_conn
    COM       0.30       0.16      0.22          0
    PBG       0.30       0.16      0.22        600
    DFI       0.70       0.10      0.15          0
    BLEND     0.70       0.10      0.15        600  ;

* Target tariffs ($/kWh):
* T1 = grid parity: Band A (non-MD) allowed tariff N209.50/kWh, frozen since
*      July 2024 (NERC Supplementary Orders for KAEDC (Kebbi), PHED (Rivers)
*      and IBEDC (Ogun),
*      September 2026, Table 3), converted at N1,369.48/$, the rate adopted in
*      the same orders (CBN average for 1-26 August 2026 plus 1%):
*      209.50 / 1369.48 = 0.153 $/kWh.
* T2 = bottom of the NERC-approved mini-grid tariff range of $0.30-0.80
*      (SEforALL 2023 tariff report, Table 3).
Parameter Tariff(tt) /Grant_T1 0.153, Grant_T2 0.30/;

Parameter R(c,f,kpi), ModelStat(c,f), SolveStat(c,f), CkW(c,f), CkC(c,f), NetLCOE(c,f), GrantUSD(c,f), NetLCOE350(c,f),
          GrantNeeded(c,f,tt) "grant per connection to reach tariff tt ($)";

loop((c,f),
$INCLUDE mg_prep.gms
    disc_rate = Fin(f,'debt_share')*Fin(f,'r_debt')
              + (1 - Fin(f,'debt_share'))*Fin(f,'r_equity');
    sub_rate  = 0;
$INCLUDE mg_crf.gms
    C_PV.up = PV_upper;  C_BAT.up = BAT_upper;
    Solve MiniGrid using MIP minimizing TotalCost;
    ModelStat(c,f) = MiniGrid.modelstat;
    SolveStat(c,f) = MiniGrid.solvestat;
$INCLUDE mg_kpi.gms
$INCLUDE mg_check.gms
    R(c,f,kpi) = Res(kpi);
    CkW(c,f) = ChkVal('worst');  CkC(c,f) = ChkVal('cost_rel');
    GrantUSD(c,f) = min(Fin(f,'grant_conn')*HH, Res('CAPEX0'));
    NetLCOE(c,f)  = (TotalCost.l - CRF*GrantUSD(c,f))/AnnualEnergy;
    NetLCOE350(c,f) = (TotalCost.l - CRF*min(350*HH, Res('CAPEX0'))$(Fin(f,'grant_conn') > 0))/AnnualEnergy;
    GrantNeeded(c,f,tt) = max(0, TotalCost.l - Tariff(tt)*AnnualEnergy)/CRF/HH;
);

Option R:5:2:1, NetLCOE:5, NetLCOE350:5, GrantNeeded:2;
Display R, NetLCOE, NetLCOE350, GrantNeeded, Tariff, SolveStat, ModelStat, CkW, CkC;

File fo /finance_results.csv/; fo.pc = 5; fo.nd = 5;
* Grant_T1 and Grant_T2 columns are the grant ($ per connection) needed; the tariff each one targets is
* given in the Tariff_ columns at the end of the row.
Put fo 'Community','Package','SolveStat','ModelStat'; loop(kpi, put kpi.tl);
put 'Grant_per_conn','Grant_total','Net_LCOE','Net_LCOE_if_350'; loop(tt, put tt.tl); loop(tt, put tt.te(tt)); put 'Check_worst','Check_cost'; put /;
loop((c,f),
    put c.tl, f.tl, SolveStat(c,f), ModelStat(c,f); loop(kpi, put R(c,f,kpi));
    put Fin(f,'grant_conn'), GrantUSD(c,f), NetLCOE(c,f), NetLCOE350(c,f);
    loop(tt, put GrantNeeded(c,f,tt)); loop(tt, put Tariff(tt)); put CkW(c,f):0:8, CkC(c,f):0:8; put /;
);
Putclose fo;
