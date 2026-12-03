* ==============================================================================
* mg_core.gms  --  Nigeria Mini-Grid MILP, version 2 (shared core)
*
* This file holds the data, parameters, variables, equations and model.
* It does NOT solve anything. It is $INCLUDEd by the three run files:
*   run_base.gms         6 runs  (3 communities x hybrid / diesel-only)
*   run_finance.gms     12 runs  (3 communities x 4 financing packages)
*   run_sensitivity.gms 39 runs  (3 baselines + 36 one-at-a-time runs)
* and the benchmark file run_rulebased.gms uses the same data.
*
* Changes from version 1 (minigrid_milp.gms):
*   1. Battery state of charge now wraps from hour 24 to hour 1 (SOC_wrap),
*      so charging or discharging in hour 1 is no longer "free".
*   2. Each month has two representative days: a cloudy day (the dullest
*      10% of days, GHI scaled by CloudFactor) and a normal day scaled up so
*      that the month's average sunshine is unchanged. This forces the
*      system to cope with poor-sun days without losing any annual sun.
*   3. Inverter capacity C_INV is now sized and costed.
*   4. Battery and inverter replacements within the 20-year horizon are
*      costed (present value, then annualised).
*   5. Battery O&M is included.
*   6. Diesel generator replacement is costed from running hours: extra
*      units are bought once the hours over the horizon exceed
*      DG_LifeHrs (the first unit is already in CAPEX). This matters
*      most for the diesel-only baseline.
*   7. The discount rate is now a WACC built from the financing structure
*      (debt share, debt rate, equity rate), set by the run file.
*   8. bigM for battery mode switching is tied to the battery size bound.
*   9. A fixed distribution-network cost per connection is added, so the
*      LCOE is a full delivered cost, not generation only.
*  10. A fixed operating overhead per connection (staff, admin, insurance).
*  11. Cloudy-day factors by site and month from NASA POWER daily data.
*  12. A demand multiplier for sensitivity runs.
*
* All inputs now carry their source in the comments.
* ==============================================================================

Sets
    m       month            /m1*m12/
    dt      day type         /norm, cloud/
    h       hour of day      /h1*h24/
    c       community        /A, B, C/
    hfirst(h)  first hour of the day
    hlast(h)   last hour of the day
    k       replacement count /k1*k10/ ;

hfirst(h) = yes$(ord(h) = 1);
hlast(h)  = yes$(ord(h) = card(h));

Parameter DaysInMonth(m) /m1 31, m2 28, m3 31, m4 30, m5 31, m6 30,
                          m7 31, m8 31, m9 30, m10 31, m11 30, m12 31/;

* --- Cloudy-day representation ---------------------------------------------
* Derived from NASA POWER daily ALLSKY_SFC_SW_DWN, 2001-2020, at the same
* points as the hourly data (Kebbi 12.45N 4.20E; Rivers 4.85N 6.90E;
* Ogun 7.00N 3.45E). The daily monthly means match the hourly files exactly
* at all three points. For each site and month the dullest 10% of days were
* taken: CloudFactor = their mean GHI / the monthly mean GHI, and they
* represent 10% of the days in the month.
Scalar CloudShare "share of days in each month that are cloudy" /0.10/;

Table CloudFactor(c,m) "mean GHI of the dullest 10% of days / monthly mean GHI"
           m1     m2     m3     m4     m5     m6     m7     m8     m9    m10    m11    m12
    A   0.733  0.755  0.714  0.719  0.665  0.634  0.527  0.444  0.586  0.742  0.817  0.761
    B   0.629  0.532  0.435  0.383  0.365  0.392  0.428  0.474  0.457  0.415  0.466  0.602
    C   0.794  0.765  0.703  0.612  0.551  0.617  0.611  0.630  0.637  0.672  0.769  0.797
;

Parameter W(m,dt) "annual weight (days) of each representative day";
W(m,'norm')  = (1 - CloudShare)*DaysInMonth(m);
W(m,'cloud') = CloudShare*DaysInMonth(m);

* Normal days are scaled up so the weighted monthly mean equals the data:
*   (1-CloudShare)*NormFactor + CloudShare*CloudFactor = 1
Parameter NormFactor(c,m) "normal-day GHI as fraction of monthly mean";
NormFactor(c,m) = (1 - CloudShare*CloudFactor(c,m))/(1 - CloudShare);

* ==============================================================================
* COMMUNITY DATA
* ==============================================================================
$INCLUDE repday_ghi_A.gms
$INCLUDE repday_load_A.gms
$INCLUDE repday_ghi_B.gms
$INCLUDE repday_load_B.gms
$INCLUDE repday_ghi_C.gms
$INCLUDE repday_load_C.gms

Parameter GHI_all(c,m,h), D_all(c,m,h);
GHI_all('A',m,h) = GHI_A(m,h);  D_all('A',m,h) = D_A(m,h);
GHI_all('B',m,h) = GHI_B(m,h);  D_all('B',m,h) = D_B(m,h);
GHI_all('C',m,h) = GHI_C(m,h);  D_all('C',m,h) = D_C(m,h);

Parameter HH_c(c) "households" /A 350, B 500, C 750/;

* Working copies for the community being solved (set by the run file)
Parameter GHI(m,dt,h), D(m,dt,h);
Scalar HH "households in current community";

* ==============================================================================
* TECHNO-ECONOMIC PARAMETERS
* ==============================================================================
Scalars
* --- PV
    c_PV_cap     "PV capital cost ($/kWp)"                     /1150/
    c_PV_OM      "PV O&M ($/kWp/yr)"                           /15/
    eta_PV       "PV derating factor"                          /0.80/
* --- Battery  ESMAP (2023) Energy Storage for Mini Grids: Li-ion CAPEX
*     250-350 $/kWh (Table 3.1); LFP battery 250 $/kWh, life 13 yr (Table 3.3).
*     Midpoint used to allow for delivery and installation at remote sites.
    c_BAT_cap    "battery installed cost ($/kWh)"              /300/
    c_BAT_OM     "battery O&M ($/kWh/yr)"                      /5/
    life_BAT     "battery life (years)"                        /13/
    rep_BAT      "replacement cost as fraction of initial"     /0.70/
    eta_ch       "charging efficiency"                         /0.95/
    eta_dis      "discharging efficiency"                      /0.95/
    SOC_min_frac "minimum SOC (fraction) -> 80% max DoD"        /0.20/
    c_rate       "max charge/discharge rate (C-rate)"          /0.5/
* --- Inverter  ESMAP (2023) Energy Storage for Mini Grids, Table 3.3: 200 $/kW
    c_INV_cap    "inverter cost ($/kW)"                        /200/
    life_INV     "inverter life (years)"                       /10/
    rep_INV      "replacement cost as fraction of initial"     /1.00/
* --- Diesel generator
    c_DG_cap     "DG capital cost ($/kW)"                      /500/
    c_DG_OM      "DG fixed O&M ($/kW/yr)"                      /20/
    DG_LifeHrs   "DG lifetime (operating hours)"               /15000/
    DG_min_load  "minimum loading when on"                     /0.40/
    alpha_fuel   "fuel curve slope (L/kWh)"                    /0.25/
    beta_fuel    "fuel curve intercept (L/h per kW rated)"     /0.06/
    c_fuel       "diesel price ($/L)"                          /1.20/
* --- Distribution network: poles, wires, meters and service drops per
*     connection. Fixed cost: it does not change the design but is needed for
*     a full LCOE and for comparing against per-connection grants.
*     SEforALL (2024) CAPEX/OPEX benchmark, Nigeria: distribution + customer
*     connections ~133-155 $/conn (2021-22); ESMAP (2019) Table ES.3: Ghana
*     164, Kenya 160 $/client.
    c_DIST_conn  "distribution cost per connection ($)"        /160/
* --- Operating overheads not tied to equipment: staff, administration,
*     insurance, billing. SEforALL (2023) tariff report, Table 8: Nigerian
*     mini-grid O&M 27-54 $/customer/yr (average 41); SEforALL (2024): 30-86.
*     35 = the 41 average less the equipment O&M already in the model.
    c_OPEX_conn  "operating overhead per connection ($/yr)"    /35/
* --- Finance (overwritten by run files)
    disc_rate    "discount rate / WACC"                        /0.12/
    horizon      "planning horizon (years)"                    /20/
    sub_rate     "capital subsidy, share of initial CAPEX"     /0/
    irrad_mult   "irradiance multiplier (sensitivity)"         /1/
    dem_mult     "demand multiplier (sensitivity)"             /1/
* --- Model controls
    VoLL         "value of lost load ($/kWh)"                  /50/
    PV_upper /2000/, BAT_upper /10000/, DG_upper /2000/ ;

Scalars CRF, RepPV_BAT, RepPV_INV, bigM, DG_bigM;
bigM    = c_rate*BAT_upper;
DG_bigM = DG_upper;

* ==============================================================================
* VARIABLES
* ==============================================================================
Variables TotalCost;
Positive Variable DG_rep "annual cost of extra generator units beyond the first ($/yr)";

Positive Variables
    C_PV, C_BAT, C_DG, C_INV,
    P_PV(m,dt,h), P_ch(m,dt,h), P_dis(m,dt,h), P_DG(m,dt,h), P_DG_waste(m,dt,h),
    SOC(m,dt,h), P_curt(m,dt,h), F_DG(m,dt,h), UnmetLoad(m,dt,h), Z_DG(m,dt,h) ;

Binary Variables u_DG(m,dt,h), u_BAT(m,dt,h);

C_PV.up = PV_upper;  C_BAT.up = BAT_upper;  C_DG.up = DG_upper;
Z_DG.up(m,dt,h) = DG_upper;

* ==============================================================================
* EQUATIONS
* ==============================================================================
Equations
    Obj_TotalCost
    EnergyBalance(m,dt,h), PV_gen(m,dt,h)
    SOC_dyn(m,dt,h), SOC_wrap(m,dt,h), SOC_lo(m,dt,h), SOC_hi(m,dt,h)
    Ch_lim(m,dt,h), Dis_lim(m,dt,h), Ch_mode(m,dt,h), Dis_mode(m,dt,h)
    Inv_out(m,dt,h), Inv_in(m,dt,h)
    ZDG_lim1(m,dt,h), ZDG_lim2(m,dt,h), ZDG_lim3(m,dt,h)
    DG_cap_lim(m,dt,h), DG_min_lim(m,dt,h), Fuel_curve(m,dt,h), DG_wear ;

* Annualised cost. Initial CAPEX (less any capital subsidy) and the present
* value of replacements are annualised with the CRF at the WACC.
Obj_TotalCost..
    TotalCost =e=
        CRF*( (1 - sub_rate)*(c_PV_cap*C_PV + c_BAT_cap*C_BAT
                             + c_INV_cap*C_INV + c_DG_cap*C_DG + c_DIST_conn*HH)
            + c_BAT_cap*RepPV_BAT*C_BAT + c_INV_cap*RepPV_INV*C_INV )
      + c_PV_OM*C_PV + c_BAT_OM*C_BAT + c_DG_OM*C_DG + c_OPEX_conn*HH
      + DG_rep
      + c_fuel*sum((m,dt,h), W(m,dt)*F_DG(m,dt,h))
      + VoLL*sum((m,dt,h), W(m,dt)*UnmetLoad(m,dt,h)) ;

EnergyBalance(m,dt,h)..
    P_PV(m,dt,h) + P_dis(m,dt,h) + P_DG(m,dt,h) + UnmetLoad(m,dt,h) - P_ch(m,dt,h)
    =e= D(m,dt,h) ;

PV_gen(m,dt,h)..
    P_PV(m,dt,h) + P_curt(m,dt,h) =e= eta_PV*irrad_mult*GHI(m,dt,h)*C_PV ;

SOC_dyn(m,dt,h)$(not hfirst(h))..
    SOC(m,dt,h) =e= SOC(m,dt,h-1) + eta_ch*P_ch(m,dt,h) - P_dis(m,dt,h)/eta_dis ;

* Hour 1 follows hour 24 of the same representative day (cyclic day)
SOC_wrap(m,dt,h)$hfirst(h)..
    SOC(m,dt,h) =e= sum(hlast, SOC(m,dt,hlast))
                   + eta_ch*P_ch(m,dt,h) - P_dis(m,dt,h)/eta_dis ;

SOC_lo(m,dt,h)..   SOC(m,dt,h)   =g= SOC_min_frac*C_BAT ;
SOC_hi(m,dt,h)..   SOC(m,dt,h)   =l= C_BAT ;
Ch_lim(m,dt,h)..   P_ch(m,dt,h)  =l= c_rate*C_BAT ;
Dis_lim(m,dt,h)..  P_dis(m,dt,h) =l= c_rate*C_BAT ;
Ch_mode(m,dt,h)..  P_ch(m,dt,h)  =l= bigM*u_BAT(m,dt,h) ;
Dis_mode(m,dt,h).. P_dis(m,dt,h) =l= bigM*(1 - u_BAT(m,dt,h)) ;

* Inverter: DC power (PV + battery) delivered to the AC bus, and AC power
* sent back to charge the battery (e.g. from the diesel generator)
Inv_out(m,dt,h)..  P_PV(m,dt,h) + P_dis(m,dt,h) - P_ch(m,dt,h) =l= C_INV ;
Inv_in(m,dt,h)..   P_ch(m,dt,h) - P_PV(m,dt,h)                =l= C_INV ;

* Linearisation of u_DG*C_DG (Z_DG = rated capacity online in that hour)
ZDG_lim1(m,dt,h).. Z_DG(m,dt,h) =l= DG_bigM*u_DG(m,dt,h) ;
ZDG_lim2(m,dt,h).. Z_DG(m,dt,h) =l= C_DG ;
ZDG_lim3(m,dt,h).. Z_DG(m,dt,h) =g= C_DG - DG_bigM*(1 - u_DG(m,dt,h)) ;

DG_cap_lim(m,dt,h).. P_DG(m,dt,h) + P_DG_waste(m,dt,h) =l= Z_DG(m,dt,h) ;
DG_min_lim(m,dt,h).. P_DG(m,dt,h) + P_DG_waste(m,dt,h) =g= DG_min_load*Z_DG(m,dt,h) ;
Fuel_curve(m,dt,h).. F_DG(m,dt,h) =e= alpha_fuel*(P_DG(m,dt,h) + P_DG_waste(m,dt,h))
                                   + beta_fuel*Z_DG(m,dt,h) ;

* Generator replacement. The first unit is in the initial CAPEX. Extra units
* are needed when running hours over the horizon exceed DG_LifeHrs:
*   annual cost = c_DG_cap*C_DG*max(0, annual hours/DG_LifeHrs - 1/horizon)
* (spread evenly over the years, not discounted -- a simplification).
* DG_rep >= that expression and DG_rep >= 0; minimisation makes it equal.
DG_wear..
    DG_rep =g= (c_DG_cap/DG_LifeHrs)*sum((m,dt,h), W(m,dt)*Z_DG(m,dt,h))
             - c_DG_cap*C_DG/horizon ;

Model MiniGrid / all /;

Option OptCR = 0.001, ResLim = 900, MIP = CPLEX, SolPrint = Off, Limrow = 0, Limcol = 0;
* If CPLEX is not on your licence, change CPLEX to HIGHS, CBC or SCIP.

* ==============================================================================
* REPORTING SCALARS (filled by mg_kpi.gms after each solve)
* ==============================================================================
Scalar AnnualEnergy;
Scalar EF_diesel "kg CO2 per litre diesel" /2.68/;

Set kpi "reported indicators" /
    WACC, CRF, C_PV, C_BAT, C_INV, C_DG, LCOE, NPC, CAPEX0,
    PVshare, BATshare, DGshare, CO2, DGhours, Unmet, Curtail, DGwaste, Gap /;
Parameter Res(kpi) "indicators of the most recent solve";

Set chk "solution checks (see mg_check.gms)" /
    balance, pv_avail, soc_step, soc_low, soc_high, crate, ch_and_dis,
    dg_zlink, dg_max, dg_minload, dg_off_out, fuel, inverter, cost_rel,
    days_365, unmet_kWh, worst /;
Parameter ChkVal(chk) "largest violation of each rule in the most recent solve";
