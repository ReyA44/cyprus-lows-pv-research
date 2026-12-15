# M.Sc. Research in Code — Cyprus Lows, Potential Vorticity & Rainfall Distribution (1980–2024)

[![Dataset DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128382.svg)](https://doi.org/10.5281/zenodo.25128382)

This repository presents the algorithms and computational methodologies developed during my M.Sc. research in Geophysics at Tel Aviv University, translating complex physical concepts into quantitative analysis. The original research algorithms were developed independently, prior to my adoption of AI-based coding tools, and subsequently refactored, organized, documented and validated using multiple AI-assisted development tools.

The repository is intended to facilitate scientific scrutiny and reproducibility, demonstrate my capabilities in algorithm development, scientific programming and quantitative research, and provide a structured record of the research methodology.

The research investigates how upper-level potential vorticity (PV) anomalies can be used to characterize Cyprus Lows, quantify the contribution of their polar source, and examine its relationship with winter precipitation distribution in Israel across 45 winter seasons (1979/80–2023/24) using 6-hourly ERA5 reanalysis and station rainfall records.

> **Manuscript:** [Thesis_OmryAdi.pdf](Thesis_OmryAdi.pdf) *(under review)* · **Data & Reproducibility:** [data/README.md](data/README.md) · **Migration Validation:** [docs/migration-validation.md](docs/migration-validation.md) · **Zenodo Dataset DOI:** [10.5281/zenodo.25128382](https://doi.org/10.5281/zenodo.25128382)

<!-- TODO: Add links to the dedicated scientific and professional project presentations once the Quarto website is ready. -->

<!-- Algorithm illustration: insert the selected actual research map at assets/pv_detection_example.png once supplied. Suggested Markdown: ![PV anomaly detection and association with a Cyprus Low](assets/pv_detection_example.png) -->

*Planned algorithm illustration: a 320 K PV map showing the Cyprus Low center, search domain, candidate local PV maxima and the selected maximum. The figure will illustrate how the algorithm converts a continuous atmospheric field into quantitative anomaly characteristics.*

***

## Executive Summary & Key Findings

- **Data Integration & Processing:** Developed Python and Excel workflows integrating 45 DJF winters of six-hourly ERA5 reanalysis (320 K PV and 925 hPa geopotential height) with daily precipitation measurements from 113 Israel Meteorological Service stations. Processing includes multidimensional data extraction, spatial filtering, temporal alignment, aggregation and validation.
- **Physics-Based Algorithm Development:** Developed a targeted methodology for detecting and characterizing upper-level PV anomalies associated with significant Cyprus Lows, using a single isentropic PV surface (320 K), rather than multiple isentropic levels as in some contemporary approaches. A suitable PV maximum was identified at approximately 90% of the sampling times (6,553 of 7,320), and in approximately 93% of cases the selected maximum was also the strongest candidate.
- **Hydrological Validation:** Filtering Cyprus Low candidates by mean geostrophic relative vorticity at 925 hPa (threshold $1.75 \times 10^{-5}\,\mathrm{s}^{-1}$) removed 21.4% of low days while excluding only about 1.8% of mountain and 1.9% of coastal precipitation, supporting the selection of significant lows.
- **Quantitative Index Development & Optimization:** Developed and compared empirical indices combining PV intensity, sharpness and location. Systematic parameter searches, sensitivity analysis and diagnostic visualizations were used to investigate their mathematical behavior and physical interpretation.
- **Relationship with Precipitation:** PV intensity alone showed a weak relationship with the mountain-to-coast precipitation ratio ($R=M/C$). Incorporating location improved the correlation, with relative latitude emerging as the dominant spatial characteristic. The selected PVI combines relative intensity ($I$) and relative latitude ($N$), $\mathrm{PVI}=I^{x_1}N^{x_2}$, achieving a Spearman correlation of $\rho=0.34$ in the development sample. The analysis day was aligned with precipitation measurements beginning at 06 UTC.
- **Targeted Spatial Sampling:** Used the spatial distribution of cyclone-associated PV maxima to define a focused search domain without requiring cyclone detection. Applying the selected PVI yielded a significant correlation ($\rho=0.36$, $p=0.015$), compared with a nonsignificant $\rho=0.23$ in the broad-domain baseline.
- **Statistical Analysis & Long-Term Trends:** Applied Mann–Kendall tests and Sen's slope. In the focused domain, the frequency of days with strong PV maxima ($\geq 4$ PVU) declined significantly by approximately 4% per decade, at one of the thresholds examined. No significant trend was found in the frequency of significant Cyprus Lows or in precipitation amounts. The mountain-to-coast precipitation ratio showed a nonsignificant downward tendency. The decline in strong PV maxima may indicate changing cyclone characteristics and polar-source contribution, but requires further validation.
- **Critical Evaluation & Reproducibility:** Examined methodological limitations, parameter sensitivity and in-sample selection bias. Documented data lineage, assumptions and migration-validation checks to support transparent examination of the research and its computational implementation.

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
