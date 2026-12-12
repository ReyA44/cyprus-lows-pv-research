# Migration Validation Report — Legacy Research Code vs. Refactored Repository

This document records the systematic verification that refactoring the thesis analysis into a modular `src/` package and standardized `notebooks/` pipeline preserves the exact scientific behavior and published results of the untouched legacy notebooks (`notebooks_legacy/`) and original helper definitions (`archive/F_HelperFunctions.ipynb`).

> **Machine-Readable Baseline Report:** [`docs/migration_validation_report.json`](migration_validation_report.json)  
> **Tested Git Baseline:** `1d89cb45ae11e3f74168fe7ff5b26a8d4c76d235` (working tree validated before commit)  
> **Result:** **20 / 20 tests PASSED (0 failed, 0 skipped)** — `8/8` lightweight CI tests + `12/12` local migration & data-parity checks · **14 / 14** legacy & data files proven unchanged via pre/post SHA-256 checksums.

***

## 1. Validation Design & Safeguards

- **Strict isolation:** Every test executes against temporary directories (`tmp_path` / `TemporaryDirectory`) and never writes into `Data/processed/` or `notebooks_legacy/`.
- **SHA-256 immutability proof:** Before and after the test suite runs, SHA-256 checksums of all **8** `notebooks_legacy/*.ipynb` files and **6** canonical datasets are verified to guarantee zero mutation.
- **No silent skips:** Lightweight unit tests run in CI via `pytest -m "not local_data"`. Local migration tests are marked `@pytest.mark.local_data` and **fail explicitly** if any required local dataset or legacy file is missing.
- **Honest coverage distinction:** Heavy 180-file ERA5 NetCDF loops (`NB02` vorticity, `NB04` PV linking, `NB07` Step 3 detection) are verified computationally across **4 representative edge-case seasons** (`1980`, `1998`, `2004`, `2024` — deliberately covering 3 leap years with Feb 29 lows, 62 missing PV links, 300+ multi-candidate cases, and 70+ near-threshold `vor3x3` cases), paired with **full 45-season** downstream/output parity. An optional `RUN_FULL_45Y_ERA5=1` mode enables full 45-season NetCDF re-execution.

***

## 2. Original-to-Refactored Code Mapping & Function Equivalence

Every migrated function in `src/` was tested directly against its original implementation extracted dynamically from `notebooks_legacy/` or `archive/F_HelperFunctions.ipynb` on identical real local inputs:

| Refactored Function (`src/`) | Original Source(s) | Real Input Tested | Tolerance | Status |
|---|---|---|---|---|
| `src.geo.haversine_km` | `notebooks_legacy/02`, `06` | All 6,553 linked low–PV pairs (incl. `object`-dtype Series) | `atol = 1e-12` | **PASSED** (`0.0` diff) |
| `src.geo.assign_djf_season` | `notebooks_legacy/03`, `06` | All 15,358 Cyprus center timestamps | Exact equality | **PASSED** |
| `src.geo.djf_day` | `notebooks_legacy/08` | All 2,724 DJF rainfall dates | Exact equality | **PASSED** |
| `src.geo.set_direction` | `archive/F_HelperFunctions` | All 6,553 linked rows + synthetic `distance == 0` edge case | `atol = 1e-12` | **PASSED** |
| `src.data_io.load_pv_path` | `notebooks_legacy/04`, `05`, `07` | All 180 monthly dates (1979–2024, incl. leap Feb 29) | Exact string match | **PASSED** |
| `src.data_io.load_z_path` | `notebooks_legacy/02`, `04` | All 180 monthly dates (`YYYYMMDD` format) | Exact string match | **PASSED** *(bug caught & fixed)* |
| `src.data_io.load_rain` | `notebooks_legacy/07`, `08` | Local `Rain/rain.pkl` (2,724 rows) | Exact DataFrame equality | **PASSED** |
| `src.atmospheric.calculate_3d_vorticity_avg` | `notebooks_legacy/02`, `F_HelperFunctions` | Real ERA5 925 hPa `CUTz_19800201_19800229.nc` | `atol = 1e-12` | **PASSED** |
| `src.atmospheric.smooth_pv` | `notebooks_legacy/04`, `07` | Real ERA5 320 K `CUTpv_1980-01-01_1980-01-31.nc` | `atol = 1e-12` | **PASSED** |
| `src.atmospheric.linked_pv_max` | `notebooks_legacy/04` | Real smoothed ERA5 320 K PV slice | `atol = 1e-12` (`distance`: `float32/64`) | **PASSED** *(bug caught & fixed)* |
| `src.atmospheric.choose_pv_stats` | `notebooks_legacy/04` | All 5 consensus branches (`all_3_same` .. `default_rank0`) | Exact tuple equality | **PASSED** |
| `src.atmospheric.is_polar` | `archive/F_HelperFunctions` | Real multi-candidate PV table | Exact flag + values | **PASSED** |
| `src.pvi.*` (6 functions) | `notebooks_legacy/06`, `07` | Full 45-season linked (6,553 rows) & unlinked (`v4`) tables | `atol = 1e-6` | **PASSED** (`5.55e-17` diff) |
| `src.stats.mann_kendall_test`, `simple_sen_slope`, `trend_stats` | `notebooks_legacy/02`, `03`, `08` | Full 45-season `M`, `C`, and `R` series | `atol = 1e-9` | **PASSED** |
| `src.plotting.plot_map`, `plot_corr_timeseries` | `archive/F_HelperFunctions` | Smoke check (axis creation & PNG write to `tmp_path`) | Render without error | **PASSED** *(visual diff not automated)* |

***

## 3. Notebook & Pipeline Equivalence Matrix (NB02–NB08)

NB01 (`01_slice_era5.ipynb`) is excluded from automated re-execution because the original unsliced global DJF ERA5 files are not archived (see [`data/README.md`](../data/README.md#2-transparent-limitation-nb01-era5-slicing)); all checks start from the archived sliced `CUT*.nc` files.

| Stage | Notebook | Computational Parity Scope | Output Parity Scope | Key Measured Differences | Status |
|---|---|---|---|---|---|
| **NB02** | `02_detect_cyprus_lows` | **Partial (4 seasons: 1980, 1998, 2004, 2024)** raw `CUTz_*.nc` vorticity (`1,380` rows) + **Full 45y** filter/group | **Full 45y** (`7,320` low timesteps) | `max |Δvor3x3| = 0.0`, `max |Δvorticity| = 0.0`, exact index & list parity | **PASSED** |
| **NB03** | `03_low_filtering_validation` | **Full 45y** refactored notebook executed into `tmp_path` | **Full 45y** CSV reports & thesis anchors | Exact match (`3,595 → 2,824` days, MK `p = 0.516`, `1.825%` M / `1.882%` C) | **PASSED** |
| **NB04** | `04_link_pv_maxima` | **Partial (4 seasons)** raw `CUTpv_*.nc` linking (`616` linked, `62` missing) | **Full 45y** archived consistency (`6,553` linked + `767` missing = `7,320`) | `max |Δlonpv, Δlatpv, Δpv, Δlaplacian| = 0.0`; `62/62` missing links exact; `distance` `max |Δ| = 2.92e-4 km` (`float64` vs `float32`); 2 benign symmetric-tie labels (§5) | **PASSED** |
| **NB05** | `05_build_low_event_series` | **Full 45y** rebuilt from all 135 DJF `CUTpv_*.nc` files into `tmp_path` | **Full 45y** (`s0F1979-2024.pkl`) | Exact row count, timestamps, `linked_pv_exists` (`6,553`), `date`, `06date` | **PASSED** |
| **NB06** | `06_pvi_formula_development` | **Full 45y** (`6,553` linked rows, 45 seasons) | **Full 45y** `PVI-1` & `PVI-NORTH` (T00 & T06) | `T00`: $\rho = 0.336100$ ($p = 0.023990$, MK $p = 0.929844$); `T06`: $\rho = 0.342688$ ($p = 0.021201$, MK $p = 0.577123$) | **PASSED** |
| **NB07** | `07_unlinked_pv_comparison` | **Partial (4 full February months: `1980-02`, `1998-02`, `2004-02`, `2024-02` × 5 boxes = `2,300` box-timesteps)** raw `CUTpv_*.nc` detection + **Full 45y** Step 6 trends & Step 7 fixed PVI/pairwise | **Full 45y** archived `v4` CSVs (`trend_summary.csv` 30 rows, `fixed_pvi_results.csv` 4 rows, `fixed_pvi_pairwise.csv` 2 rows) | Step 3 detection `max |Δpv| = 0.0`, `max |Δlaplacian| = 0.0`; Step 6 trends `max |Δsen_slope| = 0.0`, `max |Δmk_p| = 0.0`; Step 7 fixed `PVI-NORTH` `max |Δρ| = 5.55e-17`, pairwise `max |Δ(Δρ)| = 6.94e-17` | **PASSED** |
| **NB08** | `08_rain_trends_sen` | **Full 45y** refactored notebook executed | **Full 45y** Figures 4.8–4.10 summary table | Exact match on all 5 series (`M/C` daily `n=2,724`, seasonal `n=45`, `R` Sen `-0.001871`, MK `p=0.1619`, $\rho=-0.2130$) | **PASSED** |

***

## 4. Documented Numerical Tolerances & Justifications

| Tolerance Constant | Value | Applied To | Justification |
|---|---|---|---|
| Exact equality (`==`) | `0` | Row counts, timestamps, `season`, `djf_day`, `chosen_pv_idx`, missing-link sets, file paths | Discrete indices and deterministic identifiers must match identically. |
| `FLOAT_ATOL_STRICT` | `1e-12` | Algebraic & IEEE-754 `float64` calculations (`haversine_km`, `set_direction`, `smooth_pv`, `calculate_3d_vorticity_avg`) | Allows only machine-epsilon operation-reordering noise in double precision. |
| `FLOAT_ATOL_STATS` | `1e-9` | Mann–Kendall $p$, Theil–Sen slope/intercept, Spearman $\rho$ & $p$ | Deterministic rank/median statistics computed on identical `float64` arrays. |
| `FLOAT_ATOL_METPY` | `1e-6` | NetCDF-derived `vorticity`, `vor3x3`, `pv`, `laplacian` across library versions | Conservative guard for MetPy `geospatial_laplacian` / SciPy filter float rounding (actual measured max diff was `0.0`). |
| `FLOAT32_DIST` | `rtol = 1e-6`, `atol = 1e-3 km` | NB04 `distance` (`src` `float64` vs legacy `float32`) | ERA5 coordinates are stored as `float32` (~$10^{-7}$ relative precision). Legacy `haversine` retained `float32`; `src.geo.haversine_km` upcasts to `float64` (measured max diff: `0.00029 km` = 29 cm over ~1,000 km, `rtol = 4.99e-7`). |

***

## 5. Real Migration Bugs Caught & Benign Precision Differences

Running migration checks against the real local datasets caught **three genuine defects** in the initial `src/` extraction — all fixed and verified before sign-off:

1. **`src/data_io.py:load_z_path` filename format bug:** Initially formatted Z filenames with hyphens (`1979-12-01_1979-12-31.nc`), whereas actual ERA5 `CUTz_*.nc` files use compact `YYYYMMDD_YYYYMMDD` dates (`19791201_19791231.nc`). Fixed and verified across all 180 monthly files.
2. **`src/atmospheric.py:linked_pv_max` mask-order bug:** Initially extracted from the older `archive/F_HelperFunctions.ipynb` (which masked the PV field *before* running `maximum_filter`, creating artificial local maxima along the circular boundary and producing 0 missing links instead of 62). Updated to match canonical `notebooks_legacy/04_link_pv_maxima.ipynb` (full-field `maximum_filter` first, spatial mask afterward), restoring exact `62/62` missing-link and `616/616` linked-maxima parity.
3. **`src/geo.py:haversine_km` & `set_direction` dtype bug:** Legacy pickled `sLows+PV>=0To2024.pkl` stores `latpv`/`lonpv` as `object`-dtype Series, causing `TypeError` under `np.radians`. Added explicit `float64` coercion while preserving scalar/array ergonomics.

### Investigated Benign Differences (Zero Scientific Impact)
- **NB04 `distance` precision:** Upcasting `float32` ERA5 coordinates to `float64` yields a max difference of `0.00029 km` (`rtol = 4.99e-7`).
- **NB04 `chosen_pv_reason` diagnostic label on 2 / 616 rows (`1980-02-13 18:00` and `1998-02-22 12:00`):** Both timesteps feature two candidate PV maxima situated symmetrically east/west of the low center at identical latitude (mathematically equidistant; `float64` vs `float32` 1-ULP rounding breaks the sub-nanometer distance tie differently). In both cases, candidates 0 (`max_pv`) and 1 (`min_laplacian`) already agreed, so `chosen_pv_idx = 0` and the **selected PV maximum (`lonpv`, `latpv`, `pv`, `laplacian`) are 100% identical**; only the diagnostic label shifted from `0_equals_1` to `all_3_same`.

***

## 6. Limitations & Untested Functionality

- **NB01 (`01_slice_era5.ipynb`):** Not re-executed automatically because unsliced global DJF ERA5 files are unavailable.
- **Visual figure pixel-diffing:** `src.plotting.plot_map` and `plot_corr_timeseries` are verified via render/smoke tests; figure aesthetics are not pixel-diffed.
- **Full 45-season raw NetCDF reruns:** Default local validation checks 4 representative edge-case seasons for NB02/NB04 (`1980`, `1998`, `2004`, `2024`) and all 4 corresponding full February months for NB07 (`2,300` box-timesteps), paired with full 45-season downstream/output parity. Set `RUN_FULL_45Y_ERA5=1` to run all 45 seasons from raw NetCDF.

***

## 7. How to Rerun Validation Checks

```bash
# 1. Lightweight CI suite (runs anywhere, 0 external data, 0 skips)
pytest -v -m "not local_data"

# 2. Full local migration validation suite (requires Zenodo/local data + notebooks_legacy/)
pytest -v -m local_data

# 3. Generate a fresh machine-readable JSON report (writes to /tmp by default — never mutates tracked docs)
python scripts/run_migration_validation.py

# 4. Optional: run the full 45-season raw ERA5 NetCDF loops (takes several minutes)
RUN_FULL_45Y_ERA5=1 python scripts/run_migration_validation.py
```
