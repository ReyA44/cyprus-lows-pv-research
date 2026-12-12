# Cyprus Lows, Upper-Level Potential Vorticity & Orographic Rainfall Trends (1980–2024)

[![Dataset DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128382.svg)](https://doi.org/10.5281/zenodo.25128382)

Atmospheric data-science repository investigating how **320 K isentropic Potential Vorticity (PV)** intrusions and **Cyprus Lows** relate to winter (DJF) precipitation and the **Mountain-to-Coast rainfall ratio ($R = M/C$)** across **45 winter seasons (1980–2024)** using 6-hourly ERA5 reanalysis and station rainfall records.

> **Manuscript:** [`Thesis_OmryAdi.pdf`](Thesis_OmryAdi.pdf) *(under peer review)* · **Data & Reproducibility:** [`data/README.md`](data/README.md) · **Migration Validation:** [`docs/migration-validation.md`](docs/migration-validation.md) · **Zenodo Dataset DOI:** [10.5281/zenodo.25128382](https://doi.org/10.5281/zenodo.25128382)

***

## Executive Summary & Key Findings

- **Study Domain & Period:** 45 DJF winters (1980–2024), 6-hourly ERA5 320 K PV & 925 hPa geopotential height ($0^\circ\text{–}50^\circ\text{E}$, $25^\circ\text{–}60^\circ\text{N}$), paired with daily Mountain ($M$) and Coastal ($C$) precipitation ($n = 2{,}724$ DJF days).
- **Precipitation Baseline (§4.4):** Neither daily nor seasonal $M$, $C$, or $R = M/C$ shows a statistically significant monotonic trend over 1980–2024 (Mann–Kendall $p = 0.525$ for $M$, $p = 0.221$ for $C$, $p = 0.162$ for $R$; Sen slope for $R = -0.00187\text{ season}^{-1}$).
- **Hydrological Validation of Vorticity Filtering:** Filtering Cyprus Low candidates by 3×3 spatial-average geostrophic vorticity ($\text{vor}_{3\times 3} \ge 1.75$) removes **21.4%** of raw low days ($3{,}595 \to 2{,}824$; $79.9 \to 62.8$ days/season) while removing only **1.8% of Mountain** and **1.9% of Coastal** rainfall—confirming weak lows contribute negligibly to winter rain.
- **Potential Vorticity Index (`PVI-NORTH`):** Across 6,553 PV-linked low timesteps, a parsimonious normalized index combining PV intensity ($I$) and direct northness ($N$),
  $$\text{PVI} = I^{x_1} \cdot N^{x_2},$$
  yields significant seasonal rank correlation with $R = M/C$ at both 06 UTC (`T06`, $x_1 = 1.00, x_2 = 5.50$: Spearman $\rho = 0.343$, $p = 0.021$) and 00 UTC (`T00`, $x_1 = 1.25, x_2 = 7.25$: $\rho = 0.336$, $p = 0.024$), outperforming intensity-only and sharpness-augmented formulas.
- **Fixed-Parameter Transfer to Unlinked PV & Trends:** Applying the fixed `PVI-NORTH` exponents ($x_1=1.00, x_2=5.50$, `T06`, without refitting) to unlinked max-PV maxima (with dataset-specific normalization per search box) confirms that a **focused percentile box (`q15–q85`)** outperforms the broad regional domain ($\rho = 0.360, p = 0.015$ vs. $\rho = 0.233, p = 0.123$ at $\text{PV} \ge 0$). Within `focused_q15_q85`, strong PV events ($\ge 4\text{ PVU}$) exhibit a significant declining trend in both active days ($-3.97\%\text{/decade}$, MK $p = 0.011$) and 6-hourly maps ($-3.86\%\text{/decade}$, MK $p = 0.048$).

***

## Linear Analysis Pipeline

```mermaid
flowchart LR
    N1["01_slice_era5<br/>Slice ERA5 320K PV & 925hPa Z"]
    N2["02_detect_cyprus_lows<br/>Filter lows (vor3x3 >= 1.75)"]
    N3["03_low_filtering_validation<br/>Low-day & rain-removal validation"]
    N4["04_link_pv_maxima<br/>Link 320K PV maxima to lows"]
    N5["05_build_low_event_series<br/>Build complete 6h DJF timeline"]
    N6["06_pvi_formula_development<br/>Develop normalized PVI-NORTH"]
    N7["07_unlinked_pv_comparison<br/>Unlinked PV trends & fixed PVI"]
    N8["08_rain_trends_sen<br/>Rainfall Sen slopes & MK tests"]

    N1 --> N2 --> N4 --> N5 --> N6
    N2 --> N3
    N1 --> N7
    N6 -->|fixed PVI-NORTH exponents| N7
    N6 -.-> N8
    N7 -.-> N8
```

### Canonical Notebooks

| Step | Notebook | Purpose |
|---|---|---|
| **01** | [`notebooks/01_slice_era5.ipynb`](notebooks/01_slice_era5.ipynb) | Slice global ERA5 NetCDF fields to 320 K PV and 925 hPa Z over $0^\circ\text{–}50^\circ\text{E}, 25^\circ\text{–}60^\circ\text{N}$. |
| **02** | [`notebooks/02_detect_cyprus_lows.ipynb`](notebooks/02_detect_cyprus_lows.ipynb) | Filter 6-hourly cyclone centers to Cyprus Lows (DJF 1980–2024, box $32^\circ\text{–}41.25^\circ\text{N}, 28.75^\circ\text{–}40^\circ\text{E}$, $\text{vor}_{3\times 3} \ge 1.75$). |
| **03** | [`notebooks/03_low_filtering_validation.ipynb`](notebooks/03_low_filtering_validation.ipynb) | Daily/seasonal validation of the vorticity cut and hydrological impact on $M$ and $C$ rainfall. |
| **04** | [`notebooks/04_link_pv_maxima.ipynb`](notebooks/04_link_pv_maxima.ipynb) | Detect smoothed local PV maxima and link each Cyprus Low timestep to its upper-level PV maximum ($6{,}553 / 7{,}320$ linked). |
| **05** | [`notebooks/05_build_low_event_series.ipynb`](notebooks/05_build_low_event_series.ipynb) | Merge PV-linked lows into a complete 6-hourly DJF timeline with both 00 UTC (`date`) and 06 UTC (`06date`) conventions. |
| **06** | [`notebooks/06_pvi_formula_development.ipynb`](notebooks/06_pvi_formula_development.ipynb) | Normalized PVI grid-search across candidate families (`PVI-1`, `PVI-2`, `PVI-7`, `PVI-DLAT`, `PVI-NORTH`, `PVI-TANH`). |
| **07** | [`notebooks/07_unlinked_pv_comparison.ipynb`](notebooks/07_unlinked_pv_comparison.ipynb) | Self-contained unlinked PV max-PV detection comparing regional vs. characterized percentile boxes and fixed-parameter `PVI-NORTH` transfer. |
| **08** | [`notebooks/08_rain_trends_sen.ipynb`](notebooks/08_rain_trends_sen.ipynb) | Daily and seasonal DJF precipitation trends (Figures 4.8–4.10) with Theil–Sen slopes and Mann–Kendall tests. |

***

## Repository Structure

```text
.
├── README.md                    # Project overview, key results, and pipeline map
├── Thesis_OmryAdi.pdf           # Thesis manuscript (under peer review)
├── THESIS_EXAM_GUIDE.md         # Defense prep: figure mapping, design rationale & Q&A notes
├── NOTEBOOK_INVENTORY.md        # Read-only inventory of all canonical & archived notebooks
├── data/
│   └── README.md                # Data provenance, Excel lineage, licenses, Zenodo & reproduction
├── docs/
│   ├── migration-validation.md  # Legacy vs. refactored equivalence evidence & tolerances
│   └── migration_validation_report.json  # Machine-readable validation report & SHA-256 checksums
├── scripts/
│   └── run_migration_validation.py       # Isolated validation runner (non-destructive)
├── _quarto.yml                  # Quarto website configuration for GitHub Pages
├── environment.yml              # Conda environment specification
├── requirements.txt             # Pip requirements
├── notebooks/                   # 8 canonical notebooks in strict execution order (wired to src/)
├── src/                         # Modular Python package with verified notebook parity
│   ├── atmospheric.py           # Geostrophic vorticity, Gaussian PV smoothing, local maxima
│   ├── data_io.py               # Configurable DATA_DIR resolver, ERA5 paths, rain loader
│   ├── geo.py                   # Haversine distance, DJF calendar mapping, NW direction score
│   ├── pvi.py                   # Linked & unlinked PV prep, normalization, PVI-NORTH, aggregation
│   ├── stats.py                 # Tie-corrected Mann-Kendall test, Theil-Sen slope, Spearman
│   └── plotting.py              # Cartopy regional maps and scaled correlation time series
├── examples/                    # Zero-data synthetic walkthrough of the PVI & trend pipeline
│   └── demo_pvi_pipeline.py
└── tests/                       # Unit tests + local real-data numerical equivalence checks
```

> Exploratory iterations (`archive/`) and the frozen read-only baseline (`notebooks_legacy/`) are kept locally and excluded via `.gitignore` so the public repository stays concise and linear.

***

## Tech Stack

- **Atmospheric / Geospatial:** `xarray`, `netCDF4`, `metpy`, `cartopy`, `scipy.ndimage`
- **Data & Statistics:** `pandas`, `numpy`, `scipy.stats` (Theil–Sen, Spearman), `pymannkendall`
- **Visualization & Publishing:** `matplotlib`, Jupyter, Quarto (GitHub Pages)
- **Quality:** modular `src/` Python package + `pytest` unit & equivalence tests

***

## Quick Start & Reproducibility Scope

### What runs immediately (no external data needed)

```bash
# 1. Install dependencies
conda env create -f environment.yml
conda activate cyprus-lows-pv
# Or with pip:
pip install -r requirements.txt

# 2. Run lightweight CI unit tests (0 external data required, 0 skips)
pytest -m "not local_data"

# 3. Run the lightweight synthetic end-to-end PVI & trend demo
python examples/demo_pvi_pipeline.py
```

### Verification & Migration Validation

All refactored `src/` modules and canonical notebooks (`NB02`–`NB08`) were validated against the untouched legacy baselines in strict `tmp_path` isolation with SHA-256 immutability checks (**20/20 tests passing: 8 CI unit tests + 12 local migration checks, 0 skips**). See **[`docs/migration-validation.md`](docs/migration-validation.md)** for full numerical evidence, documented tolerances, and the 3 migration bugs caught and resolved during validation, or inspect [`docs/migration_validation_report.json`](docs/migration_validation_report.json).

### Full notebook reproduction & Data Availability

Full stage-by-stage data provenance, licensing, reproduction instructions, and Zenodo archive details are documented in **[`data/README.md`](data/README.md)**.

- **Zenodo dataset:** Canonical raw inputs, intermediate stage tables, and final analysis outputs are publicly archived in six stage-aligned ZIP bundles on Zenodo ([`10.5281/zenodo.25128382`](https://doi.org/10.5281/zenodo.25128382)); code is hosted here on GitHub.
- **Known limitation (NB01):** Original unsliced global DJF ERA5 NetCDF files are unavailable in the archive, so [`01_slice_era5.ipynb`](notebooks/01_slice_era5.ipynb) cannot be reproduced from archived data alone. The sliced regional `CUTpv_*.nc` and `CUTz_*.nc` files are the earliest archived ERA5 inputs, enabling full reproduction of **NB02–NB08**.
- **Rainfall data processing (Excel → Python):** Prior to Python analysis, 113-station IMS daily rainfall records were organized and aggregated across Excel workbooks using `VLOOKUP` station-to-region mapping (`Raw_Rain1980-2024.xlsx`) and `IFERROR`/`ROUND` station-weighted regional averages (`rain+equations.xlsx`), then exported to `rain.xlsx` / `rain.pkl` / `rain_daily_197912-202402.csv` (see [`data/README.md`](data/README.md#4-excel-rainfall-processing-lineage-verified) for exact lineage and verified processing boundaries).
- **Path configuration:** Copy `.env.example` to `.env` (gitignored) or export `RESEARCH_DATA_DIR`:

```bash
export RESEARCH_DATA_DIR="/path/to/your/Data"
jupyter lab
```
