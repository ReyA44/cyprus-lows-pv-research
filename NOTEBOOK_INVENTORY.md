# Complete Research Notebook Inventory (Read-Only Reference Snapshot)

> **Snapshot date:** 2026-12-12  
> **Scope:** All **19 Jupyter notebooks** (8 canonical + 11 archived) and **1 standalone diagnostic script** originally located under `/Users/admin/Public/research/Codes/Notebooks/`.  
> **Baseline lock:** Untouched pre-edit copies of the 8 canonical notebooks are frozen read-only (`-r--r--r--`) in `notebooks_legacy/`; cleaned/refactored copies live in `notebooks/` so results can always be cross-checked against `notebooks_legacy/`.

***

## Inventory Summary

| Category | Count | Location | Tracked in Git? |
|---|---:|---|---|
| **Canonical thesis pipeline notebooks** | 8 | `notebooks/` (frozen baseline in `notebooks_legacy/`) | Yes (`notebooks/` only) |
| **Archived — superseded / exploratory (executed)** | 7 | `archive/` | No (`.gitignore`) |
| **Archived — never executed (`0` cells run)** | 2 | `archive/Lows/` | No (`.gitignore`) |
| **Archived — utility / visual spot-check** | 2 | `archive/` | No (`.gitignore`) |
| **Archived — standalone diagnostic script (`.py`)** | 1 | `archive/Lows/` | No (`.gitignore`) |
| **Total** | **20** | — | — |

***

## Part A — Canonical Pipeline Notebooks (`notebooks/` & `notebooks_legacy/`)

All 8 notebooks below were verified via execution history, file timestamps, saved disk outputs, and cross-notebook parameter lineage.

### 01. `notebooks/01_slice_era5.ipynb`
- **Original path:** `0_SlicingAtmoFields.ipynb`
- **Title:** *01. Slicing ERA5 Data to Study Region*
- **Purpose:** Slices global 6-hourly ERA5 NetCDF files to the study domain ($0^\circ\text{–}50^\circ\text{E}, 25^\circ\text{–}60^\circ\text{N}$) and extracts PV at 320 K and geopotential height ($Z$) at 925 hPa.
- **Dependencies & Inputs:**
  - *Packages:* `xarray`, `matplotlib`, `cartopy`, `tqdm`
  - *Reads:* Global raw ERA5 NetCDF files under `DATA_DIR/raw/{pv,z}/`
- **Outputs Written:**
  - Sliced monthly files `CUTpv_6hrPTlev_reanalysis_ERA5_*.nc` and `CUTz_6hrPlev_reanalysis_ERA5_*.nc` under `DATA_DIR/raw/{pv,z}/`
- **Execution Snapshot (legacy):** Created `2026-05-05 10:12` · Last modified `2026-05-05 15:20` · 281 KB · 5/9 code cells executed (`max_ec=12`, 1 plot, 0 errors)
- **Role in Final Thesis:** **Data Preprocessing (Ch. 3 — Data & Methods).** Produces the sliced ERA5 grid consumed by Notebooks `02`, `04`, `05`, and `07`.
- **Safety-Check Anchor:** Verify domain bounds (`0–50°E`, `25–60°N`), levels (`320 K`, `925 hPa`), and file counts remain unchanged.

***

### 02. `notebooks/02_detect_cyprus_lows.ipynb`
- **Original path:** `Lows/1_DetectCyprusLows.ipynb`
- **Title:** *02. Detect and Filter Cyprus Lows*
- **Purpose:** Filters raw 6-hourly cyclone center records to DJF 1980–2024 Cyprus Lows inside the Cyprus geographic box ($32^\circ\text{–}41.25^\circ\text{N}, 28.75^\circ\text{–}40^\circ\text{E}$), computes geostrophic vorticity and 3×3 spatial-average vorticity (`vor3x3`) from 925 hPa $Z$, filters by `vor3x3 >= 1.75`, computes distance to reference point $(35^\circ\text{N}, 36^\circ\text{E})$, and validates multiple-lows-per-timestep and threshold sensitivity.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `01_slice_era5.ipynb`
  - *Packages:* `pandas`, `numpy`, `xarray`, `metpy`, `scipy.ndimage`, `matplotlib`, `cartopy`, `tqdm`, `src`
  - *Reads:* `DATA_DIR/raw/Centers_6hr19790101T00-20241231T18.pkl` and sliced ERA5 925 hPa `CUTz_*.nc`
- **Outputs Written:**
  - `DATA_DIR/processed/lows_pipeline/1/Centers_Cyprus_DJF_1980-2024_vor.pkl` *(pre-threshold vorticity cache)*
  - `DATA_DIR/processed/lows_pipeline/1/Lows_Cyprus_DJF_1980-2024.pkl` *(filtered, time-grouped Cyprus Lows)*
- **Execution Snapshot (legacy):** Created `2026-06-17 16:20` · Last modified `2026-08-05 17:58` · 702 KB · 12/12 code cells executed (`max_ec=20`, 4 plots, 0 errors)
- **Role in Final Thesis:** **Core Lows Pipeline Step 1 (Ch. 3 & Ch. 4).** Defines the meaningful Cyprus Low sample used in both filtering validation (`03`) and PV linking (`04`).
- **Safety-Check Anchor:** Output table row counts, `vor3x3 >= 1.75` selection, and closest-low ordering must match `notebooks_legacy/02_detect_cyprus_lows.ipynb`.

***

### 03. `notebooks/03_low_filtering_validation.ipynb`
- **Original path:** `Lows/2_LowFilteringValidation_Results.ipynb`
- **Title:** *03. Low Filtering Validation — Daily & Seasonal Results*
- **Purpose:** Validates the `vor3x3 >= 1.75` filter on daily and seasonal timescales: quantifies low-day reduction, tests low-day trends (Sen slope, Mann–Kendall, OLS), and performs hydrological validation showing how much Mountain ($M$) and Coastal ($C$) precipitation is excluded by the cut.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `02_detect_cyprus_lows.ipynb`
  - *Packages:* `pandas`, `numpy`, `scipy`, `pymannkendall`, `matplotlib`, `src`
  - *Reads:* `Centers_Cyprus_DJF_1980-2024_vor.pkl` (pre-cut centers) and `DATA_DIR/Rain/rain.pkl`
- **Outputs Written:**
  - `DATA_DIR/processed/lows_pipeline/2/low_day_trend_report.csv`
  - `DATA_DIR/processed/lows_pipeline/2/rain_validation_report.csv`
  - Optional figures (`lows_days_before_after.png`, `rain_removed_pct_before_after_filter.png`)
- **Execution Snapshot (legacy):** Created `2026-06-28 13:34` · Last modified `2026-07-13 15:31` · 266 KB · 10/11 code cells executed (`max_ec=13`, 2 plots, 0 errors)
- **Role in Final Thesis:** **Results Chapter — Vorticity Filter & Hydrological Validation.** Proves filtering removes 21.4% of low days ($3{,}595 \to 2{,}824$; MK $p = 0.516$) while removing only 1.8% of $M$ and 1.9% of $C$ rainfall.
- **Safety-Check Anchor:** Exact totals (`3,595 -> 2,824`), mean days (`79.89 -> 62.76`), MK $p = 0.516$, removed rain (`1.8% M`, `1.9% C`, peak 1998).

***

### 04. `notebooks/04_link_pv_maxima.ipynb`
- **Original path:** `Lows/2_LinkPVMaxima.ipynb`
- **Title:** *04. Link PV Maxima to Selected Cyprus Lows*
- **Purpose:** Smooths 320 K PV & Laplacian fields (Gaussian $\sigma=1$), identifies local PV maxima via 5×5 maximum filter within a degree-radius search around each selected Cyprus Low center, ranks candidates by PV strength / Laplacian sharpness / distance, and attaches the consensus PV maximum to each low timestep.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `01_slice_era5.ipynb`, `02_detect_cyprus_lows.ipynb`
  - *Packages:* `pandas`, `numpy`, `xarray`, `metpy`, `scipy.ndimage`, `matplotlib`, `cartopy`, `tqdm`, `src`
  - *Reads:* `DATA_DIR/processed/lows_pipeline/1/Lows_Cyprus_DJF_1980-2024.pkl` and sliced ERA5 `CUTpv_*.nc`
- **Outputs Written:**
  - `DATA_DIR/processed/lows_pipeline/2/sLows+PV>=0To2024.pkl`
  - `s_choose_pv_idx_stats.csv`, `s_choose_pv_choice_stats.csv`, `s_missing_pv_links.csv`
- **Execution Snapshot (legacy):** Created `2026-06-18 14:42` · Last modified `2026-07-26 23:08` · 1,100 KB · 14/14 code cells executed (`max_ec=17`, 8 plots, 0 errors)
- **Role in Final Thesis:** **Core Lows Pipeline Step 2 (Ch. 3 & Ch. 4).** Produces the PV-linked low catalog (`6,553 / 7,320` linked; `767` missing links) and selection-criterion diagnostics.
- **Safety-Check Anchor:** Linked count (`6,553 / 7,320`), missing count (`767`), and choice-reason breakdown.

***

### 05. `notebooks/05_build_low_event_series.ipynb`
- **Original path:** `Lows/3_BuildLowEventSeries.ipynb`
- **Title:** *05. Build the Low-Event Time Series*
- **Purpose:** Constructs a complete, gap-free 6-hourly DJF timeline (1980–2024) directly from the ERA5 PV timestamps, merges the PV-linked lows into it with `linked_pv_exists`, and attaches both calendar-day (`date`, 00 UTC) and rain-day (`06date`, shifting 00 UTC back one day) keys.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `01_slice_era5.ipynb`, `04_link_pv_maxima.ipynb`
  - *Packages:* `pandas`, `xarray`, `src`
  - *Reads:* `DATA_DIR/processed/lows_pipeline/2/sLows+PV>=0To2024.pkl` and ERA5 PV timestamps (`CUTpv_*.nc`)
- **Outputs Written:**
  - `DATA_DIR/processed/lows_pipeline/3/s0F1979-2024.pkl`
  - `DATA_DIR/processed/lows_pipeline/3/s0F1979-2024.csv`
- **Execution Snapshot (legacy):** Created `2026-06-17 16:20` · Last modified `2026-07-18 18:35` · 15 KB · 5/5 code cells executed (`max_ec=5`, 0 plots, 0 errors)
- **Role in Final Thesis:** **Core Lows Pipeline Step 3 (Time-Series Assembly).** Sole data table feeding `06_pvi_formula_development.ipynb`.
- **Safety-Check Anchor:** Exact row count of complete 6-hourly DJF grid, count of `linked_pv_exists == 1` (`6,553`), and `06date` alignment.

***

### 06. `notebooks/06_pvi_formula_development.ipynb`
- **Original path:** `Lows/4c_PVI_LowEventTrends_FormulaDevelopment_Normalized.ipynb`
- **Title:** *06. PVI Low-Event Trends — Normalized Formula Development*
- **Purpose:** Develops and systematically benchmarks normalized Potential Vorticity Index (PVI) candidate formulas (`PVI-1`, `PVI-2`, `PVI-7`, `PVI-DLAT`, `PVI-NORTH`, `PVI-TANH`) against seasonal rainfall ratio $R = M/C$ across 00 UTC (`T00`) and 06 UTC (`T06`) alignments, generating parameter-landscape heatmaps, component-range diagnostics, and PVI-vs-$R$ time-series/scatter plots.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `05_build_low_event_series.ipynb`
  - *Packages:* `pandas`, `numpy`, `scipy.stats`, `pymannkendall`, `matplotlib`, `src`
  - *Reads:* `DATA_DIR/processed/lows_pipeline/3/s0F1979-2024.pkl` and `DATA_DIR/Rain/rain.pkl`
- **Outputs Written:**
  - Inline tables & 50 embedded figures (optional CSV/PNG export via `SAVE_FIGS` / `export_pvi_history()`)
- **Execution Snapshot (legacy):** Created `2026-07-31 15:25` · Last modified `2026-08-06 01:30` · 5,205 KB · 13/18 code cells executed (`max_ec=104`, 50 plots, 0 errors; `PVI-NORTH` `ec=99`, `PVI-TANH` `ec=104`)
- **Role in Final Thesis:** **Core Results — PVI Model Selection.** Establishes **`PVI-NORTH`** ($\text{PVI} = I^{x_1} N^{x_2}$) with `T06` ($x_1=1.00, x_2=5.50$: $\rho = 0.343, p = 0.021$) and `T00` ($x_1=1.25, x_2=7.25$: $\rho = 0.336, p = 0.024$). Directly supplies the fixed exponents transferred into Notebook `07`.
- **Safety-Check Anchor:** Normalization constants (`PV_MAX`, `LAT_MIN`, `LAT_MAX`), `PVI-NORTH` Spearman $\rho$ (`0.33610` T00, `0.34269` T06), and MK $p$-values (`0.92984` T00, `0.57712` T06).

***

### 07. `notebooks/07_unlinked_pv_comparison.ipynb`
- **Original path:** `3_UnlinkedPV_MaxPV_Regional_vs_Characterized.ipynb`
- **Title:** *07. Unlinked PV Maxima — Regional vs. Characterized Comparison*
- **Purpose:** Self-contained unlinked (PV-only) analysis that detects the strongest local 320 K PV maximum per 6-hourly map across both the broad regional domain and characterized percentile boxes (`q5–q95`, `q10–q90`, `q15–q85`, `q25–q75`), computes seasonal PV frequency/intensity trends ($\text{PV} \ge 0$ and $\ge 4$ PVU), and evaluates **fixed-parameter transfer** of the `PVI-NORTH` exponents from Notebook `06` without refitting (using dataset-specific normalization per search box before PV thresholding).
- **Dependencies & Inputs:**
  - *Upstream notebooks:* `01_slice_era5.ipynb` (data), `06_pvi_formula_development.ipynb` (fixed `PVI-NORTH` exponents)
  - *Packages:* `xarray`, `pandas`, `numpy`, `scipy.ndimage`, `scipy.stats`, `pymannkendall`, `metpy`, `matplotlib`, `cartopy`, `tqdm`, `src`
  - *Reads:* Sliced ERA5 `DATA_DIR/raw/pv/CUTpv_*.nc` and `DATA_DIR/Rain/rain.pkl` (caches combined maxima in `DATA_DIR/processed/unlinked_pv_maxpv_comparison/`)
- **Outputs Written:**
  - `DATA_DIR/processed/unlinked_pv_maxpv_comparison/UnlinkedPV_maxpv_v4_*` (`_maxima.pkl`, `_validation.csv`, `_coverage.csv`, `_threshold_summary.csv`, `_same_maximum_summary.csv`, `_paired_differences.csv`, `_ks_intensity.csv`, `_trend_daily.csv`, `_trend_seasonal.csv`, `_trend_summary.csv`, `_fixed_pvi_results.csv`, `_fixed_pvi_pairwise.csv`)
- **Execution Snapshot (legacy):** Created `2026-07-05 21:30` · Last modified `2026-08-11 20:14` · 1,361 KB · 19/19 code cells executed (`max_ec=24`, 7 plots, 0 errors)
- **Role in Final Thesis:** **Core Results — Unlinked PV Trends & Fixed-Parameter Transfer to Unlinked PV Data.** Demonstrates significant decline of strong PV ($\ge 4$ PVU) in `focused_q15_q85` (`-3.97%`/decade in days, MK $p = 0.011$) and verifies fixed `PVI-NORTH` transfer achieves $\rho = 0.360$ ($p = 0.015$) in `focused_q15_q85` vs. $\rho = 0.233$ ($p = 0.123$) in `regional_PV` (evaluated over the same 45-season rainfall record $R$).
- **Safety-Check Anchor:** Paired count (`9,281`), `focused_q15_q85` trend (`-3.965%`/decade, MK $p = 0.011$), and fixed `PVI-NORTH` $\rho$ (`0.3603` at $\text{PV}\ge 0$, `0.3586` at $\text{PV}\ge 4$).

***

### 08. `notebooks/08_rain_trends_sen.ipynb`
- **Original path:** `0_Rain_Trends_Sen.ipynb`
- **Title:** *08. Rainfall Trends with Theil–Sen Slopes (Section 4.4)*
- **Purpose:** Produces the final §4.4 precipitation trend diagnostics and publication figures (Figures 4.8–4.10) for daily and seasonal DJF Mountain ($M$), Coastal ($C$), and $R = M/C$ rainfall using Theil–Sen trend lines, tie-corrected Mann–Kendall tests, and Spearman correlation against time.
- **Dependencies & Inputs:**
  - *Upstream notebooks:* None (standalone precipitation analysis)
  - *Packages:* `pandas`, `numpy`, `scipy.stats`, `matplotlib`, `src`
  - *Reads:* `DATA_DIR/Rain/rain.pkl` (or `rain.xlsx`)
- **Outputs Written:**
  - `rain_M_C_daily_Sen.png` (Figure 4.8)
  - `rain_M_C_seasonal_Sen.png` (Figure 4.9)
  - `rain_R_Sen.png` (Figure 4.10)
- **Execution Snapshot (legacy):** Created `2026-08-07 01:04` · Last modified `2026-08-11 19:12` · 386 KB · 7/7 code cells executed (`max_ec=8`, 3 plots, 0 errors)
- **Role in Final Thesis:** **Results Chapter §4.4 (Figures 4.8–4.10).** Establishes the precipitation baseline against which PVI and Cyprus-low signals are interpreted.
- **Safety-Check Anchor:** Daily $n=2{,}724$; seasonal $n=45$; `M` Sen `+1.0267` ($p=0.5249$), `C` Sen `+1.1470` ($p=0.2214$), `R` Sen `-0.001871` ($p=0.1619$, $\rho=-0.2130$).

***

## Part B — Archived / Redundant / Legacy Files (`archive/`)

Preserved locally for auditability and excluded from GitHub via `.gitignore`. Listed with both **Created** and **Last Modified** timestamps to preserve exact development chronology.

| File (`archive/...`) | Created | Last Modified | Size | Exec Status | Purpose & Inputs | Why Archived / Superseded By |
|---|---|---|---:|---|---|---|
| `F_HelperFunctions.ipynb` | `2026-05-05 12:09` | `2026-05-18 11:29` | 292 KB | 14/14 (`max_ec=14`, 1 plot) | Original shared utility notebook (`plot_map`, `calculate_3d_vorticity_avg`, `haversine`, `LinkedPVMax`, `choose_pv_stats`, `daily_from`, `to_seasonal`). | Extracted into modular Python package **`src/`**. |
| `NoLows/1_MaximaDetection.ipynb` | `2026-05-08 00:06` | `2026-07-16 23:48` | 897 KB | 8/8 (`max_ec=9`, `NameError` in cell 6) | Parallel PV-only regional maxima detection (various `circle_r5/r9/r10/r15` masks). Wrote `Data/processed/no_lows_pipeline/1/AllTimesPV_*.pkl`. | Later consolidated into self-contained **`notebooks/07_unlinked_pv_comparison.ipynb`** (finalized Aug 11). |
| `NoLows/2_PVOnly_Trends.ipynb` | `2026-06-15 14:41` | `2026-07-16 12:11` | 965 KB | 7/8 (`max_ec=8`, 3 plots) | Regional PV trend analysis on `no_lows_pipeline/1/AllTimesPV_*_r10_latshift2_lonshift-2_s.pkl`. | Superseded by **`notebooks/07_unlinked_pv_comparison.ipynb`** (Step 6 trends, finalized Aug 11). |
| `NoLows/2_PVOnly_PVI_FormulaDevelopment.ipynb` | `2026-06-15 16:23` | `2026-06-21 18:24` | 2.3 MB | 16/17 (`max_ec=23`, 14 plots) | June PV-only PVI exploration on `circle_r15_latshift2.5` (fixed point `35°N, 33°E`). | Final thesis derives PVI in **`06`** and applies fixed exponents in **`07`**. |
| `Print_PV_Maps_NoLows_FixedPoint.ipynb` | `2026-06-15 22:42` | `2026-06-16 11:51` | **280 MB** | 6/6 (`max_ec=6`, **360 PNGs**) | Visual date-validation spot-check printing 360 PV/Laplacian map panels for winter 2013–2014 (no-low mode). | Visual QA spot-check only (not part of quantitative pipeline; exceeds GitHub 100 MB limit). |
| `NoLows/2_2ndPVOnly_PVI_FormulaDevelopment.ipynb` | `2026-06-16 12:06` | `2026-06-21 18:44` | 1.4 MB | 15/17 (`max_ec=19`, `KeyboardInterrupt` + 2 `NameError`s) | Variant of `2_PVOnly` on `circle_r10_latshift2_lonshift-2` (fixed point `37°N, 34°E`). | Aborted variant of `2_PVOnly`; superseded by **`06`** + **`07`**. |
| `Lows/4_PVI_LowEventTrends_FormulaDevelopment.ipynb` | `2026-06-19 01:15` | `2026-07-31 23:10` | 5.4 MB | 14/22 (`max_ec=22`, `NameError` in `PVI-8`) | Unnormalized `PVI-0`..`PVI-9` grid search on `s0F1979-2024.pkl` + `rain.pkl`. Fed `PVI-3` (`x1=0.75, x2=5.75`) to `3_CharacterizedPV`. | Superseded by normalized **`notebooks/06_pvi_formula_development.ipynb`** (`4c`, finalized Aug 6). |
| `3_CharacterizedPV_FixedPVI_Comparison.ipynb` | `2026-07-02 15:31` | `2026-07-05 20:45` | 1.4 MB | 11/12 (`max_ec=13`, 9 plots) | Prototype comparing characterized PV vs. old `no_lows_pipeline/1` maxima using unnormalized `PVI-3` (`x1=0.75, x2=5.75`). Wrote `Data/processed/characterized_pv_pipeline/1/`. | Successor **`notebooks/07_unlinked_pv_comparison.ipynb`** was started 45 min later (`2026-07-05 21:30`) and iterated through `2026-08-11 20:14`. |
| `Lows/compare_vorticity_vs_vor3x3.py` | `2026-07-13 15:21` | `2026-07-13 15:23` | 17 KB | Standalone `.py` script | Compares single-point `vorticity` vs. `vor3x3` reliability/noise/stability on `Centers_Cyprus_DJF_1980-2024_vor.pkl`. | Supporting methodology diagnostic script (complements Notebook `02`/`03`). |
| `Lows/4b_PVI_LowEventTrends_ComponentFramework.ipynb` | `2026-07-31 10:27` | `2026-07-31 10:27` | 45 KB | **0/11 (Never run)** | Draft component-based PVI framework selecting daily max by PV before computing PVI. | Never executed; superseded by **`notebooks/06_pvi_formula_development.ipynb`**. |
| `Lows/4d_PVI_LowEventTrends_ModularFormulaLab.ipynb` | `2026-08-01 14:05` | `2026-08-01 15:10` | 1.8 MB | 14/14 (`max_ec=23`, 36 plots) | One-day Aug 1 experiment testing pivot/logistic PVI families (`PIVOT-I-DIAGNOSTIC`, `logistic_I * logistic_lat`) on `s0F1979-2024.pkl`. | Exploratory detour; work returned to **`notebooks/06_pvi_formula_development.ipynb`** on Aug 6. |
| `Lows/4d2_PVI_LowEventTrends_SimpleFormulaLab.ipynb` | `2026-08-01 14:40` | `2026-08-01 14:40` | 26 KB | **0/8 (Never run)** | Simplified Hebrew template version of `4d`. | Never executed; superseded by **`notebooks/06_pvi_formula_development.ipynb`**. |

### Chronological Summary
1. **May 2026:** ERA5 slicing (`01`), shared helpers (`F_HelperFunctions`), and initial PV-only maxima detection (`NoLows/1`).
2. **June 2026:** Parallel development of the PV-only branch (`NoLows/2_*`, `Print_PV_Maps`) and the Cyprus-lows pipeline (`02`, `04`, `05`, unnormalized `4_`, and `03` filtering validation).
3. **July 2026:** Characterized-PV comparison (`3_CharacterizedPV`, Jul 2–5) followed by creating `07_unlinked_pv_comparison` (started Jul 5 21:30); final runs of `03` (Jul 13), `NoLows/1` & `NoLows/2_PVOnly_Trends` (Jul 16), `05` (Jul 18), `04` (Jul 26); start of normalized PVI development `06` (`4c`, Jul 31).
4. **August 2026:** Brief `4d`/`4d2` experiment (Aug 1), final `02` run (Aug 5), final `06` (`4c`) convergence on `PVI-NORTH` (Aug 6), and final runs of `08_rain_trends_sen` and `07_unlinked_pv_comparison` (Aug 11).

***

## Part C — Legacy Baseline & Safety-Check Workflow

- **Frozen baseline:** `notebooks_legacy/` contains the untouched, read-only (`chmod a-w`) original canonical notebooks before any content edits or `src/` wiring.
- **Working directory:** `notebooks/` contains the cleaned canonical notebooks wired to `src/` with configurable paths (`RESEARCH_DATA_DIR`).
- **Automated parity checks:** `tests/test_pvi_equivalence.py` verifies `src/pvi.py` against the exact numerical anchor values from `notebooks_legacy/06` and `notebooks_legacy/07` whenever local data are present.
