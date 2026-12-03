$TITLE Mini-grid MILP v3 -- base runs (3 communities x hybrid / diesel-only)
* Run:  gams run_base.gms      Output: base_results.csv
* Replaces Table 4. WACC fixed at 12% here for comparability with v1;
* run_finance.gms varies the financing structure.
$INCLUDE mg_core.gms

Set mode /hybrid, dgonly/;
Parameter R(c,mode,kpi), ModelStat(c,mode), SolveStat(c,mode), CK(c,mode,chk);

loop((c,mode),
$INCLUDE mg_prep.gms
    disc_rate = 0.12;
    sub_rate  = 0;
$INCLUDE mg_crf.gms
    C_PV.up  = PV_upper$sameas(mode,'hybrid');
    C_BAT.up = BAT_upper$sameas(mode,'hybrid');
    Solve MiniGrid using MIP minimizing TotalCost;
    ModelStat(c,mode) = MiniGrid.modelstat;
    SolveStat(c,mode) = MiniGrid.solvestat;
$INCLUDE mg_kpi.gms
$INCLUDE mg_check.gms
    R(c,mode,kpi) = Res(kpi);
    CK(c,mode,chk) = ChkVal(chk);
);

Option R:5:2:1;
Display R, SolveStat, ModelStat, CK;

File fo /base_results.csv/; fo.pc = 5; fo.nd = 5;
Put fo 'Community','Mode','SolveStat','ModelStat'; loop(kpi, put kpi.tl); put /;
loop((c,mode), put c.tl, mode.tl, SolveStat(c,mode), ModelStat(c,mode); loop(kpi, put R(c,mode,kpi)); put /);
Putclose fo;

* Solution checks: every column except unmet_kWh should be close to zero.
File fc /base_checks.csv/; fc.pc = 5; fc.nd = 8; fc.nr = 2;
Put fc 'Community','Mode'; loop(chk, put chk.tl); put /;
loop((c,mode), put c.tl, mode.tl; loop(chk, put CK(c,mode,chk)); put /);
Putclose fc;
