import csv, re, glob
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

R = '../results/'
FONT = 'Arial'
BLUE = Font(name=FONT, color='0000FF', size=10)
BLACK = Font(name=FONT, color='000000', size=10)
GREEN = Font(name=FONT, color='008000', size=10)
BOLD = Font(name=FONT, bold=True, size=10)
HEAD = Font(name=FONT, bold=True, color='FFFFFF', size=10)
HFILL = PatternFill('solid', fgColor='1F4E78')
TITLE = Font(name=FONT, bold=True, size=13)
thin = Side(style='thin', color='BFBFBF')

def rd(f): return list(csv.DictReader(open(R + f)))

def gaps_from(lst):
    t = open(R + lst).read()
    g = [float(x) for x in re.findall(r"Relative gap:\s+([\d.eE+-]+)", t)]
    s = [int(x) for x in re.findall(r"SOLVER STATUS\s+(\d)", t)]
    return g, s

def header(ws, row, cols, widths=None):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(row=row, column=j, value=c)
        cell.font = HEAD; cell.fill = HFILL
        cell.alignment = Alignment(wrap_text=True, vertical='center')
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w

wb = Workbook()

# ---------------- README ----------------
ws = wb.active; ws.title = 'README'
lines = [
 ('Results Register - Nigeria mini-grid MILP (version 3, final runs)', TITLE),
 ('Purpose: the single source for every number used in the manuscript, tables, figures, abstract and cover letter.', BLACK),
 ('', BLACK),
 ('Rules', BOLD),
 ('1. No number goes into the paper unless it is in this workbook (sheet Derived, or a data sheet).', BLACK),
 ('2. Every derived figure (percentages, ratios, swings) is a live formula in sheet Derived; nothing is computed by hand.', BLACK),
 ('3. Rounding in the text follows the "Text rounding" column in Derived. Tables use the decimals given there.', BLACK),
 ('4. Data sheets hold the frozen solver output (blue text = copied from the result files, not edited).', BLACK),
 ('5. Source files are in results_frozen/ with SHA-256 checksums in CHECKSUMS.txt.', BLACK),
 ('', BLACK),
 ('Colour code', BOLD),
 ('Blue text: values copied from the frozen result files or source documents. Black text: formulas. Green text: links to another sheet.', BLACK),
 ('', BLACK),
 ('Solver', BOLD),
 ('GAMS 54.7 with CPLEX 22.2 on the NEOS Server. Base and finance runs: target gap 0.1%, 900 s limit per solve. Sensitivity runs: same settings.', BLACK),
 ('Runs that hit the time limit report the achieved relative gap; all runs are within 1% of the proven optimum (see sheet Gaps).', BLACK),
 ('', BLACK),
 ('Units', BOLD),
 ('LCOE and tariffs in US$/kWh; capacities in kWp (PV), kWh (battery), kW (inverter, diesel); NPC and CAPEX in US$; CO2 in tonnes/yr;', BLACK),
 ('shares in % of annual demand (PV share is gross, before battery losses and curtailment); grants in US$ per connection.', BLACK),
 ('Communities: A = Kebbi (350 households), B = Rivers (500), C = Ogun (750).', BLACK),
]
for i, (txt, f) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=txt); c.font = f
ws.column_dimensions['A'].width = 140

# ---------------- Inputs ----------------
ws = wb.create_sheet('Inputs')
ws['A1'] = 'Model inputs and sources (as used in the final runs)'; ws['A1'].font = TITLE
cols = ['ID', 'Parameter', 'Value', 'Unit', 'Sensitivity range', 'Source']
header(ws, 3, cols, [7, 38, 12, 14, 18, 95])
inputs = [
 ('I01','PV capital cost',1150,'$/kWp','958-1533','IRENA (2026) Renewable Power Generation Costs in 2025: Africa utility-scale average 837 $/kW (2025); mini-grid premium for small sites'),
 ('I02','PV O&M',15,'$/kWp/yr','','IRENA (2026): utility-scale 11.23 (non-OECD) to 21.26 (OECD) $/kW/yr; within the opex sensitivity (I21)'),
 ('I03','PV derating factor',0.80,'-','','Esan et al. (2019)'),
 ('I04','Battery (Li-ion) installed cost',300,'$/kWh','250-400','ESMAP (2023) Energy Storage for Mini Grids, Table 3.1 (250-350 $/kWh) and Table 3.3'),
 ('I05','Battery life',13,'years','','ESMAP (2023), Table 3.3 (LFP)'),
 ('I06','Battery replacement cost',0.70,'x initial','','Authors\' assumption (expected price decline)'),
 ('I07','Battery O&M',5,'$/kWh/yr','','Authors\' assumption'),
 ('I08','Battery charge / discharge efficiency',0.95,'each','','Round trip 90%; ESMAP (2023) Table 3.1: 85-95%'),
 ('I09','Battery minimum SOC',0.20,'fraction','','80% max depth of discharge (conservative vs 90% in ESMAP 2023)'),
 ('I10','Battery C-rate',0.5,'1/h','','ESMAP (2023) Table 3.1: C/4-2C'),
 ('I11','Inverter cost',200,'$/kW','','ESMAP (2023), Table 3.3'),
 ('I12','Inverter life',10,'years','','Authors\' assumption'),
 ('I13','Diesel generator capital cost',500,'$/kW','','HOMER Pro user manual, generator worked example (40 kW: $20,000, i.e. 500 $/kW)'),
 ('I14','Diesel generator fixed O&M',20,'$/kW/yr','','Authors\' assumption; equals 0.014-0.024 $/kW per run-hour in the hybrids vs 0.02 in the HOMER Pro worked example'),
 ('I15','Diesel generator lifetime',15000,'operating h','','Authors\' assumption, common value in hybrid mini-grid studies'),
 ('I16','Diesel minimum load',0.40,'fraction','','Authors\' assumption, standard practice'),
 ('I17','Fuel curve slope',0.25,'L/kWh','','HOMER linear fuel curve form; full-load use 0.31 L/kWh vs 0.306 in the HOMER Pro worked example'),
 ('I18','Fuel curve intercept',0.06,'L/h per kW','','HOMER linear fuel curve form; at 40% load 0.40 L/kWh, against 0.36 in the HOMER Pro worked example'),
 ('I19','Diesel price',1.20,'$/L','0.85-1.50','Daggash (2024): rural diesel N1,500/L ($1.26/L) in early 2024; GlobalPetrolPrices (2026): Abuja N1,690/L on 16 Nov 2026; NBS (2026): national average peaked at N3,277/L in May 2026'),
 ('I20','Distribution cost',160,'$/connection','130-280','SEforALL (2024) CAPEX/OPEX benchmark, Nigeria; ESMAP (2019) Table ES.3'),
 ('I21','Operating overhead',35,'$/connection/yr','20-50','SEforALL (2023) mini-grid tariff report, Table 8 and p. 41: Nigerian O&M 27-54 $/customer/yr, average 41; lower value used because equipment O&M is costed separately'),
 ('I22','Base discount rate (WACC)',0.12,'-','0.05-0.20','ESMAP (2023) Table 3.3 uses 11.5%; IEA (2025): local debt above 15%, near 5% in advanced economies'),
 ('I23','Planning horizon',20,'years','','Common planning horizon for solar hybrid mini-grids'),
 ('I24','Capital subsidy (sensitivity only)',0,'share of CAPEX','0-0.35','Authors\' scenario'),
 ('I25','Demand multiplier (sensitivity only)',1,'-','0.5-1.25','Daggash (2024), Energy for Growth Hub memo: average connection used about 0.24 kWh/day'),
 ('I26','Cloudy days',0.10,'share of days','','NASA POWER daily 2001-2020, dullest decile per month'),
 ('I27','Cloudy-day factor','by site and month','-','','NASA POWER daily, points: Kebbi 12.45N 4.20E; Rivers 4.85N 6.90E; Ogun 7.00N 3.45E'),
 ('I28','Grid-parity tariff (T1)',0.153,'$/kWh','','NERC Supplementary Orders Sep 2026 (KAEDC, PHED, IBEDC), Table 3: Band A N209.50/kWh at N1,369.48/$'),
 ('I29','Mini-grid tariff floor (T2)',0.30,'$/kWh','','SEforALL (2023) mini-grid tariff report, Table 3: NERC-reported range 0.30-0.90 (April 2022)'),
 ('I30','Grant per connection (PBG)',600,'$/connection','350-600','DARES Project Implementation Manual (2025), Table 1.7'),
 ('I31','COM package WACC',0.202,'-','','30% debt at 16% + 70% equity at 22%; NERC equity rule (debt + 6%); IEA (2025) local debt >15%'),
 ('I32','DFI package WACC',0.115,'-','','70% debt at 10% + 30% equity at 15%; ESMAP (2023) Table 3.3'),
 ('I33','Households A / B / C','350 / 500 / 750','-','','Archetypes (Table 1)'),
 ('I34','Emission factor diesel',2.68,'kg CO2/L','','IPCC (2006) Guidelines Vol. 2, Ch. 1: 74.1 t CO2/TJ (Table 1.4), 43.0 TJ/Gg (Table 1.2); density 0.84 kg/L assumed'),
]
for i, row in enumerate(inputs, 4):
    for j, v in enumerate(row, 1):
        c = ws.cell(row=i, column=j, value=v); c.font = BLUE if j == 3 else BLACK
        if j == 3 and isinstance(v, float) and v < 1: c.number_format = '0.000'

# ---------------- data sheets ----------------
def data_sheet(name, title, rows, extra=None, note=None):
    ws = wb.create_sheet(name)
    ws['A1'] = title; ws['A1'].font = TITLE
    if note: ws['A2'] = note; ws['A2'].font = BLACK
    cols = list(rows[0].keys()) + (list(extra[0].keys()) if extra else [])
    header(ws, 3, cols)
    for i, r in enumerate(rows):
        vals = list(r.values()) + (list(extra[i].values()) if extra else [])
        for j, v in enumerate(vals, 1):
            try: v = float(v)
            except (TypeError, ValueError): pass
            c = ws.cell(row=4 + i, column=j, value=v); c.font = BLUE
            if isinstance(v, float): c.number_format = '0.0000' if abs(v) < 10 else '#,##0.00'
    for j in range(1, len(cols) + 1):
        ws.column_dimensions[get_column_letter(j)].width = 12
    ws.freeze_panes = 'C4'
    return ws, cols

base = rd('base_results.csv')
g, s = gaps_from('base_solve.lst')
data_sheet('Base', 'Base runs: hybrid and diesel-only, WACC 12% (base_results.csv)', base,
           [{'Gap': x} for x in g], 'Gap = relative optimality gap from base_solve.lst')
fin = rd('finance_results.csv')
g, s = gaps_from('finance_solve.lst')
data_sheet('Finance', 'Financing packages (finance_results.csv)', fin, [{'Gap': x} for x in g],
           'GrantNeeded_T1 = grant per connection to reach $0.153/kWh; _T2 = to reach $0.30/kWh. Gap from finance_solve.lst')
rb = rd('rulebased_best.csv')
data_sheet('Benchmark', 'Rule-based benchmark, best design per community (rulebased_best.csv)', rb, None,
           'Fixed-rule load-following dispatch with grid-search sizing (5% steps); same costs as the MILP; WACC 12%')
sens = []; sg = []
for c in 'ABC':
    rows = rd(f'sensitivity_results_{c}.csv'); g, s = gaps_from(f'sens{c}_solve.lst')
    assert len(rows) == len(g) == 19
    sens += rows; sg += [{'Gap': x} for x in g]
data_sheet('Sensitivity', 'One-at-a-time sensitivity, 57 runs (sensitivity_results_A/B/C.csv)', sens, sg,
           'Each parameter moved to its low and high value with all others at baseline (WACC 12%). Gap from sens*_solve.lst')

pvc = rd('pv837_results.csv')
data_sheet('PVcheck', 'PV cost check at $837/kWp (IRENA 2026 African utility-scale average for 2025), GAMS/CPLEX on NEOS (pv837_results.csv)', pvc, None,
           'Commercial (20.2%) and concessional (11.5%) packages solved with PV at $837/kWp; all other inputs as in the finance runs. The $1,150/kWp results are on the Finance sheet.')

# helper to build cell references into data sheets
def col_of(sheet, name):
    ws = wb[sheet]
    for j in range(1, ws.max_column + 1):
        if ws.cell(row=3, column=j).value == name: return get_column_letter(j)
    raise KeyError(sheet + ':' + name)
def row_of(sheet, **keys):
    ws = wb[sheet]
    cols = {k: col_of(sheet, k) for k in keys}
    for i in range(4, ws.max_row + 1):
        if all(str(ws[f'{cols[k]}{i}'].value) == v for k, v in keys.items()): return i
    raise KeyError(str(keys))
def ref(sheet, field, **keys):
    return f"{sheet}!${col_of(sheet, field)}${row_of(sheet, **keys)}"

# ---------------- Derived ----------------
ws = wb.create_sheet('Derived', 1)
ws['A1'] = 'Derived figures used in the text (live formulas)'; ws['A1'].font = TITLE
ws['A2'] = 'Every number quoted in the manuscript comes from this sheet or the data sheets. Value column is a formula.'; ws['A2'].font = BLACK
header(ws, 3, ['ID', 'Group', 'Description', 'Value', 'Unit', 'Text rounding', 'Formula basis'], [8, 16, 62, 13, 14, 14, 60])
D = []
def add(id_, grp, desc, formula, unit, rnd, basis, fmt='0.000'):
    D.append((id_, grp, desc, formula, unit, rnd, basis, fmt))

names = {'A': 'Kebbi', 'B': 'Rivers', 'C': 'Ogun'}
n = 1
def nid():
    global n; s = f'D{n:03d}'; n += 1; return s
for c in 'ABC':
    h = lambda f: ref('Base', f, Community=c, Mode='hybrid')
    d = lambda f: ref('Base', f, Community=c, Mode='dgonly')
    add(nid(), 'Base', f'{names[c]}: hybrid LCOE at 12% WACC', f'={h("LCOE")}', '$/kWh', '2 dp text, 3 dp tables', 'Base LCOE')
    add(nid(), 'Base', f'{names[c]}: diesel-only LCOE', f'={d("LCOE")}', '$/kWh', '2 dp text, 3 dp tables', 'Base LCOE')
    add(nid(), 'Base', f'{names[c]}: LCOE reduction, hybrid vs diesel-only', f'=1-{h("LCOE")}/{d("LCOE")}', '%', '0 dp', '1 - hybrid/diesel', '0.0%')
    add(nid(), 'Base', f'{names[c]}: CO2 reduction, hybrid vs diesel-only', f'=1-{h("CO2")}/{d("CO2")}', '%', '0 dp', '1 - hybrid/diesel', '0.0%')
    add(nid(), 'Base', f'{names[c]}: hybrid diesel share of demand', f'={h("DGshare")}/100', '%', '1 dp', 'DGshare', '0.0%')
    add(nid(), 'Base', f'{names[c]}: hybrid PV curtailment', f'={h("Curtail")}/100', '%', '1 dp', 'Curtail', '0.0%')
    add(nid(), 'Base', f'{names[c]}: up-front cost per connection (incl. distribution)', f'={h("CAPEX0")}/{c=="A" and 350 or c=="B" and 500 or 750}', '$/conn', '0 dp', 'CAPEX0 / households', '#,##0')
    add(nid(), 'Base', f'{names[c]}: operating overhead per kWh', f'=35*{c=="A" and 350 or c=="B" and 500 or 750}*{h("LCOE")}/({h("NPC")}*{h("CRF")})', '$/kWh', '2 dp', 'opex x HH / annual energy; energy = NPC x CRF / LCOE', '0.000')
    add(nid(), 'Base', f'{names[c]}: overhead share of hybrid LCOE', f'=D{3+len(D)}/{h("LCOE")}', '%', '0 dp', 'overhead per kWh / LCOE', '0.0%')
for c in 'ABC':
    h = lambda f: ref('Base', f, Community=c, Mode='hybrid'); b = lambda f: ref('Benchmark', f, Community=c)
    add(nid(), 'Benchmark', f'{names[c]}: rule-based LCOE', f'={b("LCOE")}', '$/kWh', '2 dp text, 3 dp tables', 'Benchmark LCOE')
    add(nid(), 'Benchmark', f'{names[c]}: saving from co-optimisation (vs rule-based)', f'=1-{h("LCOE")}/{b("LCOE")}', '%', '1 dp', '1 - MILP/rule', '0.0%')
    add(nid(), 'Benchmark', f'{names[c]}: diesel size, rule-based / MILP', f'={b("C_DG")}/{h("C_DG")}', 'x', '1 dp', 'ratio', '0.0')
    add(nid(), 'Benchmark', f'{names[c]}: curtailment, rule-based', f'={b("Curtail")}/100', '%', '1 dp', 'Curtail', '0.0%')
    add(nid(), 'Benchmark', f'{names[c]}: CO2 MILP minus rule-based', f'={h("CO2")}-{b("CO2")}', 't/yr', '0 dp', 'difference', '0.0')
for c in 'ABC':
    f_ = lambda pk, fld: ref('Finance', fld, Community=c, Package=pk)
    add(nid(), 'Finance', f'{names[c]}: LCOE, commercial (WACC 20.2%)', f'={f_("COM","LCOE")}', '$/kWh', '2 dp text', '', '0.000')
    add(nid(), 'Finance', f'{names[c]}: LCOE, concessional (WACC 11.5%)', f'={f_("DFI","LCOE")}', '$/kWh', '2 dp text', '', '0.000')
    add(nid(), 'Finance', f'{names[c]}: LCOE cut, commercial to concessional', f'=1-{f_("DFI","LCOE")}/{f_("COM","LCOE")}', '%', '0 dp', '1 - DFI/COM', '0.0%')
    add(nid(), 'Finance', f'{names[c]}: diesel share, commercial', f'={f_("COM","DGshare")}/100', '%', '0 dp', '', '0.0%')
    add(nid(), 'Finance', f'{names[c]}: diesel share, concessional', f'={f_("DFI","DGshare")}/100', '%', '0 dp', '', '0.0%')
    add(nid(), 'Finance', f'{names[c]}: CO2 ratio, commercial / concessional', f'={f_("COM","CO2")}/{f_("DFI","CO2")}', 'x', '1 dp', '', '0.0')
    add(nid(), 'Finance', f'{names[c]}: net LCOE, commercial + $600 grant', f'={f_("PBG","Net_LCOE")}', '$/kWh', '2 dp text', '', '0.000')
    add(nid(), 'Finance', f'{names[c]}: net LCOE, concessional + $600 grant', f'={f_("BLEND","Net_LCOE")}', '$/kWh', '2 dp text', '', '0.000')
    add(nid(), 'Finance', f'{names[c]}: net LCOE, concessional + $350 grant', f'={f_("BLEND","Net_LCOE_if_350")}', '$/kWh', '2 dp text', '', '0.000')
    add(nid(), 'Finance', f'{names[c]}: grant needed for $0.153 (grid parity), concessional', f'={f_("DFI","GrantNeeded_T1")}', '$/conn', '0 dp', '', '#,##0')
    add(nid(), 'Finance', f'{names[c]}: grant needed for $0.153, commercial', f'={f_("COM","GrantNeeded_T1")}', '$/conn', '0 dp', '', '#,##0')
    add(nid(), 'Finance', f'{names[c]}: grant needed for $0.30, concessional', f'={f_("DFI","GrantNeeded_T2")}', '$/conn', '0 dp', '', '#,##0')
    add(nid(), 'Finance', f'{names[c]}: grant needed for $0.30, commercial', f'={f_("COM","GrantNeeded_T2")}', '$/conn', '0 dp', '', '#,##0')
    add(nid(), 'Finance', f'{names[c]}: $600 grant as share of up-front cost, commercial design', f'=MIN(1,600*{c=="A" and 350 or c=="B" and 500 or 750}/{f_("COM","CAPEX0")})', '%', '0 dp', 'grant / CAPEX0 (capped at 100%)', '0.0%')
P = ['fuel', 'battery', 'pv', 'irrad', 'discount', 'subsidy', 'demand', 'opex', 'dist']
for c in 'ABC':
    for p in P:
        lo = ref('Sensitivity', 'LCOE', Community=c, Parameter=p, Level='low')
        hi = ref('Sensitivity', 'LCOE', Community=c, Parameter=p, Level='high')
        add(nid(), 'Sensitivity', f'{names[c]}: LCOE swing, {p} (|high - low|)', f'=ABS({hi}-{lo})', '$/kWh', '3 dp', f'low {lo}, high {hi}', '0.000')
    for lvl in ('low', 'high'):
        add(nid(), 'Sensitivity', f'{names[c]}: diesel share at WACC {"5%" if lvl=="low" else "20%"}', f'={ref("Sensitivity","DGshare",Community=c,Parameter="discount",Level=lvl)}/100', '%', '0 dp', '', '0.0%')
    add(nid(), 'Sensitivity', f'{names[c]}: CO2 ratio, WACC 20% / 5%', f'={ref("Sensitivity","CO2",Community=c,Parameter="discount",Level="high")}/{ref("Sensitivity","CO2",Community=c,Parameter="discount",Level="low")}', 'x', '0 dp', '', '0.0')
    add(nid(), 'Sensitivity', f'{names[c]}: LCOE at half demand', f'={ref("Sensitivity","LCOE",Community=c,Parameter="demand",Level="low")}', '$/kWh', '2 dp', '', '0.000')
add(nid(), 'Quality', 'Largest optimality gap, base runs', '=MAX(Base!$' + col_of('Base','Gap') + ':$' + col_of('Base','Gap') + ')', '%', '2 dp', 'sheet Base, Gap', '0.00%')
add(nid(), 'Quality', 'Largest optimality gap, finance runs', '=MAX(Finance!$' + col_of('Finance','Gap') + ':$' + col_of('Finance','Gap') + ')', '%', '2 dp', 'sheet Finance, Gap', '0.00%')
add(nid(), 'Quality', 'Largest optimality gap, sensitivity runs', '=MAX(Sensitivity!$' + col_of('Sensitivity','Gap') + ':$' + col_of('Sensitivity','Gap') + ')', '%', '2 dp', 'sheet Sensitivity, Gap', '0.00%')
add(nid(), 'Quality', 'Largest solution-check violation, sensitivity runs', '=MAX(Sensitivity!$' + col_of('Sensitivity','Check_worst') + ':$' + col_of('Sensitivity','Check_worst') + ')', '-', 'sci', 'Check_worst', '0.0E+00')

# --- Grant feasibility (added 29 Nov 2026): is the grant needed larger than the whole up-front cost?
HHn = {'A': 350, 'B': 500, 'C': 750}
for c in 'ABC':
    f_ = lambda pk, fld: ref('Finance', fld, Community=c, Package=pk)
    for pk, lab in [('COM', 'commercial'), ('DFI', 'concessional')]:
        add(nid(), 'Grant check', f'{names[c]}: up-front cost per connection, {lab} design', f'={f_(pk,"CAPEX0")}/{HHn[c]}', '$/conn', '0 dp', 'CAPEX0 / households (incl. distribution)', '#,##0')
        for T, key in [('0.153', 'GrantNeeded_T1'), ('0.30', 'GrantNeeded_T2')]:
            add(nid(), 'Grant check', f'{names[c]}: grant for ${T} exceeds up-front cost, {lab}? (1 = yes)', f'=IF({f_(pk,key)}>{f_(pk,"CAPEX0")}/{HHn[c]},1,0)', 'flag', '-', '1 means a capital grant alone cannot reach this tariff', '0')

# --- Results-section additions (29 Nov 2026)
for c in 'ABC':
    h = lambda f: ref('Base', f, Community=c, Mode='hybrid'); b = lambda f: ref('Benchmark', f, Community=c)
    f_ = lambda pk, fld: ref('Finance', fld, Community=c, Package=pk)
    E = f'({h("NPC")}*{h("CRF")}/{h("LCOE")})'
    add(nid(), 'Results', f'{names[c]}: distribution cost per kWh (base)', f'={h("CRF")}*160*{HHn[c]}/{E}', '$/kWh', '3 dp', 'CRF x 160 x HH / annual energy', '0.000')
    add(nid(), 'Results', f'{names[c]}: overhead + distribution share of hybrid LCOE', f'=(35*{HHn[c]}/{E}+{h("CRF")}*160*{HHn[c]}/{E})/{h("LCOE")}', '%', '0 dp', '(overhead + annualised distribution) / LCOE', '0.0%')
    add(nid(), 'Results', f'{names[c]}: battery size in days of average demand (base hybrid)', f'={h("C_BAT")}/({E}/365)', 'days', '2 dp', 'C_BAT / daily demand', '0.00')
    add(nid(), 'Results', f'{names[c]}: diesel share, rule-based benchmark', f'={b("DGshare")}/100', '%', '1 dp', 'DGshare', '0.0%')
    add(nid(), 'Results', f'{names[c]}: grant left unused, PBG ($ per connection)', f'=MAX(0,600-{f_("COM","CAPEX0")}/{HHn[c]})', '$/conn', '0 dp', '600 - commercial up-front cost per connection', '#,##0')
    add(nid(), 'Results', f'{names[c]}: grant needed for $0.153 as share of up-front cost, concessional', f'={f_("DFI","GrantNeeded_T1")}/({f_("DFI","CAPEX0")}/{HHn[c]})', '%', '0 dp', 'grant needed / up-front cost per connection', '0.0%')

for c in 'ABC':
    h = lambda f: ref('Base', f, Community=c, Mode='hybrid'); b = lambda f: ref('Benchmark', f, Community=c)
    E = f'({h("NPC")}*{h("CRF")}/{h("LCOE")})'
    add(nid(), 'Results', f'{names[c]}: fuel per kWh of diesel output, MILP', f'={h("CO2")}*1000/2.68/({h("DGshare")}/100*{E})', 'L/kWh', '2 dp', 'CO2 / 2.68 kg/L / diesel energy to load', '0.00')
    add(nid(), 'Results', f'{names[c]}: fuel per kWh of diesel output, rule-based', f'={b("CO2")}*1000/2.68/({b("DGshare")}/100*{E})', 'L/kWh', '2 dp', 'CO2 / 2.68 kg/L / diesel energy to load', '0.00')
add(nid(), 'Results', 'Kebbi vs Ogun: mean daily irradiation ratio', '=5.81/4.63', 'x', '2 dp', 'NASA POWER 2001-2020 means (Table 1)', '0.00')

for c in 'ABC':
    f_ = lambda pk, fld: ref('Finance', fld, Community=c, Package=pk)
    for pk, lab in [('COM','commercial'),('DFI','concessional')]:
        E = f'({f_(pk,"NPC")}*{f_(pk,"CRF")}/{f_(pk,"LCOE")})'
        add(nid(), 'Results', f'{names[c]}: cost per kWh excluding initial investment, {lab} design', f'={f_(pk,"LCOE")}-{f_(pk,"CRF")}*{f_(pk,"CAPEX0")}/{E}', '$/kWh', '3 dp', 'LCOE - CRF x CAPEX0 / annual energy (= net LCOE with a 100% capital grant)', '0.000')

for c in 'ABC':
    h = lambda f: ref('Base', f, Community=c, Mode='hybrid')
    E = f'({h("NPC")}*{h("CRF")}/{h("LCOE")})'
    add(nid(), 'Discussion', f'{names[c]}: LCOE rise if distribution were $503/conn (RMI median)', f'={h("CRF")}*(503-160)*{HHn[c]}/{E}', '$/kWh', '2 dp', 'CRF x (503-160) x HH / annual energy; design held fixed', '0.000')
    add(nid(), 'Discussion', f'{names[c]}: load factor (average / peak demand)', f'={E}/8760/{ {"A":29.04,"B":56.61,"C":118.18}[c] }', '%', '0 dp', 'annual energy / 8760 / peak (Table 1)', '0.0%')

for c in 'ABC':
    f_ = lambda pk, fld: ref('Finance', fld, Community=c, Package=pk)
    d = lambda f: ref('Base', f, Community=c, Mode='dgonly')
    E = f'({d("NPC")}*{d("CRF")}/{d("LCOE")})'
    add(nid(), 'Discussion', f'{names[c]}: LCOE rise, concessional to commercial', f'={f_("COM","LCOE")}/{f_("DFI","LCOE")}-1', '%', '0 dp', 'COM / DFI - 1', '0.0%')
    add(nid(), 'Discussion', f'{names[c]}: diesel-only LCOE rise at 0.02 $/kW per running hour O&M', f'=({d("C_DG")}*{d("DGhours")}*0.02-{d("C_DG")}*20)/{E}', '$/kWh', '3 dp', '(C_DG x hours x 0.02 - C_DG x 20) / annual energy', '0.000')

add(nid(), 'Discussion', 'Diesel price at May 2026 NBS peak ($/L)', '=3277.47/1369.48', '$/L', '2 dp', 'NBS Diesel Price Watch May 2026 (N3,277.47/L) at N1,369.48/$', '0.00')
pk = f'D{len(D)+3}'
for c in 'ABC':
    f_ = lambda pkg, fld: ref('Finance', fld, Community=c, Package=pkg)
    for pkg, lab in [('COM','commercial'),('DFI','concessional')]:
        E = f'({f_(pkg,"NPC")}*{f_(pkg,"CRF")}/{f_(pkg,"LCOE")})'
        add(nid(), 'Discussion', f'{names[c]}: LCOE rise at May 2026 diesel price, {lab} design held fixed', f'={f_(pkg,"CO2")}*1000/2.68*(3277.47/1369.48-1.2)/{E}', '$/kWh', '3 dp', 'litres (CO2/2.68) x price rise / annual energy', '0.000')

nonc = lambda sh, c, pkg: (lambda g: f"={g('LCOE')}-{g('CRF')}*{g('CAPEX0')}/({g('NPC')}*{g('CRF')}/{g('LCOE')})")(lambda fld: ref(sh, fld, Community=c, Package=pkg))
for c in 'ABC':
    for pkg, lab in [('COM','commercial'),('DFI','concessional')]:
        hi = ref('Finance','LCOE',Community=c,Package=pkg); lo = ref('PVcheck','LCOE',Community=c,Package=pkg)
        add(nid(), 'Discussion', f'{names[c]}: LCOE fall at PV $837/kWp, {lab}', f'=1-{lo}/{hi}', '%', '0 dp', 'PVcheck LCOE vs Finance LCOE (both GAMS)', '0.0%')
for c, pkg, lab in [('A','COM','commercial'),('A','DFI','concessional'),('B','COM','commercial'),('C','COM','commercial')]:
    add(nid(), 'Discussion', f'{names[c]}: cost per kWh excluding initial investment at PV $837/kWp, {lab}', nonc('PVcheck', c, pkg), '$/kWh', '3 dp', 'LCOE - CRF*CAPEX0/E, E = NPC*CRF/LCOE; compare with Band A tariff 0.153')
add(nid(), 'Discussion', 'Kebbi: diesel share of supply, commercial, PV $1,150/kWp', '='+ref('Finance','DGshare',Community='A',Package='COM'), '%', '0 dp', 'Finance DGshare', '0.0')
add(nid(), 'Discussion', 'Kebbi: diesel share of supply, commercial, PV $837/kWp', '='+ref('PVcheck','DGshare',Community='A',Package='COM'), '%', '0 dp', 'PVcheck DGshare', '0.0')
add(nid(), 'Methods', 'Largest optimality gap in the PV cost check runs', f"=MAX({ref('PVcheck','Gap',Community='A',Package='COM')}:{ref('PVcheck','Gap',Community='C',Package='DFI')})", 'fraction', '2 dp %', 'Gap column', '0.00%')
add(nid(), 'Methods', 'PV cost check runs stopped at the time limit (SolveStat 3)', f"=COUNTIF({ref('PVcheck','SolveStat',Community='A',Package='COM')}:{ref('PVcheck','SolveStat',Community='C',Package='DFI')},3)", 'runs', '0 dp', 'SolveStat column', '0')
add(nid(), 'Methods', 'Largest check violation in the PV cost check runs', f"=MAX({ref('PVcheck','Check_worst',Community='A',Package='COM')}:{ref('PVcheck','Check_worst',Community='C',Package='DFI')})", '-', 'sci', 'Check_worst column', '0.00E+00')

for i, (id_, grp, desc, formula, unit, rnd, basis, fmt) in enumerate(D, 4):
    vals = [id_, grp, desc, formula, unit, rnd, basis]
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v)
        c.font = BLACK if j != 4 else GREEN
        if j == 4: c.number_format = fmt
ws.freeze_panes = 'D4'

# ---------------- Gaps summary ----------------
ws2 = wb.create_sheet('Gaps')
ws2['A1'] = 'Solver quality per job'; ws2['A1'].font = TITLE
header(ws2, 3, ['Job', 'Solves', 'Hit 900 s limit', 'Largest gap', 'Source listing'], [26, 10, 16, 14, 30])
rowsG = []
for job, lst in [('Base', 'base_solve.lst'), ('Finance', 'finance_solve.lst'), ('Sensitivity A', 'sensA_solve.lst'),
                 ('Sensitivity B', 'sensB_solve.lst'), ('Sensitivity C', 'sensC_solve.lst')]:
    g, s = gaps_from(lst); rowsG.append((job, len(g), sum(1 for x in s if x == 3), max(g), lst))
for i, r in enumerate(rowsG, 4):
    for j, v in enumerate(r, 1):
        c = ws2.cell(row=i, column=j, value=v); c.font = BLUE
        if j == 4: c.number_format = '0.00%'

wb.save('../register/Results_Register_v1.xlsx')
print('derived rows', len(D))
