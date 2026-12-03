# Financing terms, grants and least-cost design of solar–battery–diesel mini-grids in Nigeria

Code, inputs and results for the study by Olaoluwa Paul Aasa (manuscript submitted to *Energy for Sustainable Development*).

The model is a mixed-integer linear program (MILP) written in GAMS. It sizes and dispatches PV, lithium-ion battery, inverter and diesel generator together for three Nigerian community archetypes: Kebbi (A), Rivers (B) and Ogun (C). It is run under four financing packages, against a fixed-rule sizing benchmark, and through a one-at-a-time sensitivity analysis.

## Folder layout

| Folder | Contents |
|---|---|
| `model/` | GAMS source. `mg_core.gms` holds the sets, inputs and equations; `run_*.gms` are the four jobs (base, finance, rule-based benchmark, sensitivity). `repday_ghi_*.gms` and `repday_load_*.gms` are the hourly solar and demand profiles for each month. |
| `model/neos/` | The same jobs as single files, as submitted to the NEOS Server (GAMS 54.7, CPLEX 22.2, 900 s limit per solve). |
| `results/` | Output files returned by NEOS, unchanged. `CHECKSUMS.txt` holds their SHA-256 sums. |
| `inputs/` | NASA POWER daily irradiance, 2001–2020, for the three points, and the cloudy-day factors derived from them. |
| `register/` | `Results_Register_v1.xlsx`: every number used in the paper, with the source of each input and live formulas for each derived value. |
| `analysis/` | Python and Node scripts that build the register, tables and figures from `results/`, plus `mirror.py`, a Python/HiGHS copy of the model used to check the GAMS formulation. |
| `figures/`, `outputs/` | Figures and tables as used in the paper. The figure files map to the paper as follows: `Fig1_map.png` is Fig. 1, `Fig1_dispatch.png` Fig. 2, `Fig2_finance.png` Fig. 3, `Fig3_grant.png` Fig. 4 and `Fig4_tornado.png` Fig. 5. |

## Reproducing the results

1. **Model runs.** Submit each file in `model/neos/` to NEOS (https://neos-server.org, category MILP, solver CPLEX, GAMS input), or run `model/run_*.gms` with a full GAMS licence. Each job writes CSV result files and a listing file with solver status and optimality gap.
2. **Check the outputs.** Inside `results/`, run `sha256sum -c CHECKSUMS.txt`.
3. **Cloudy-day factors.** From `analysis/`, run `python3 cloud_factors.py`. This rewrites `inputs/cloud_factors.json` from the NASA files.
4. **Register.** From `analysis/`, run `python3 build_register.py`, then recalculate the workbook in Excel or LibreOffice.
5. **Figures and tables.** From `analysis/`, run:
   - `python3 dispatch.py`, which runs the hourly dispatch again at the GAMS designs with HiGHS and reports the LCOE match;
   - `python3 make_figs.py`;
   - `python3 table_data.py`;
   - `node build_tables.js`;
   - `python3 verify_stage4.py`, which checks every table cell against `results/`.

Python 3.10 or later is needed, with pandas, openpyxl, matplotlib, highspy and python-docx. Node 18 or later is needed, with the `docx` package.

## Note on code versions

The NEOS jobs ran on 27 and 28 November 2026. On 29 November three changes were made to how results are reported:

- the optimality gap was added as an output column;
- the target-tariff labels were renamed (`Grant_T1`, `Grant_T2`);
- missing Display statements were added.

No equation or input changed. The files in `results/` therefore have no Gap column (the gaps are read from the listing files), and their grant columns are headed `GrantNeeded_T1` and `GrantNeeded_T2`. Two independent checks confirm the formulation:

- `analysis/dispatch.py` runs the hourly dispatch again at the GAMS designs with the current formulation and reproduces the GAMS LCOE to within 0.0001 $/kWh.
- `analysis/mirror.py` reproduces the full optimisation to within 0.1%.
- `model/neos/run_pv837_NEOS.gms` is the PV cost check in Section 4.6: the commercial and concessional packages solved with PV at \$837/kWp (IRENA 2026 African utility-scale average for 2025), everything else as in the finance run. Output: `results/pv837_results.csv` (NEOS job 25408901, 1 December 2026; listing in `results/pv837_solve.lst`).
- `analysis/pv837_check.py` and `results/pv837_check.csv` are an earlier cross-check of the same cases with the HiGHS copy (250 s per solve); the paper uses the GAMS results.

The header comment in `mg_core.gms` still says the sensitivity job has 39 runs. The job actually has 57: 9 parameters, each at a low and a high value, for 3 communities, plus 3 baselines.

## Data sources

- **Solar:**
  - NASA POWER, ALLSKY_SFC_SW_DWN, daily, 2001–2020, at 12.45°N 4.20°E, 4.85°N 6.90°E and 7.00°N 3.45°E (https://power.larc.nasa.gov).
  - The hourly profile shapes in `repday_ghi_*.gms` come from the NASA POWER hourly climatology used in the first version of the study.
- **Demand:** archetype load profiles in `repday_load_*.gms`. They give 0.80, 1.36 and 1.89 kWh per household per day.
- **Costs and finance:** the sources for each input are listed in the `Inputs` sheet of the register.

## Licence

- Code (`model/`, `analysis/`): MIT licence; see `LICENSE`.
- Data, results and figures: Creative Commons Attribution 4.0 (CC BY 4.0).
- NASA POWER data: NASA Langley Research Center POWER Project; reused under NASA's open data policy.

## How to cite

See `CITATION.cff`. Please cite the Zenodo DOI of the version you use.
