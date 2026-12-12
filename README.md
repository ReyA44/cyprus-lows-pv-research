# Cyprus Lows, Upper-Level Potential Vorticity & Orographic Rainfall Trends (1980–2024)

Reproducible atmospheric data-science pipeline investigating how **320 K isentropic Potential Vorticity (PV)** intrusions and **Cyprus Lows** relate to winter (DJF) precipitation and the **Mountain-to-Coast rainfall ratio ($R = M/C$)** across **45 winter seasons (1980–2024)** using 6-hourly ERA5 reanalysis and station rainfall records.

---

## Executive Summary & Key Findings

- **Study Domain & Period:** 45 DJF winters (1980–2024), 6-hourly ERA5 320 K PV & 925 hPa geopotential height ($0^\circ\text{–}50^\circ\text{E}$, $25^\circ\text{–}60^\circ\text{N}$), paired with daily Mountain ($M$) and Coastal ($C$) precipitation ($n = 2{,}724$ DJF days).
- **Precipitation Baseline (§4.4):** Neither daily nor seasonal $M$, $C$, or $R = M/C$ shows a statistically significant monotonic trend over 1980–2024 (Mann–Kendall $p = 0.525$ for $M$, $p = 0.221$ for $C$, $p = 0.162$ for $R$; Sen slope for $R = -0.00187\text{ season}^{-1}$).
- **Hydrological Validation of Vorticity Filtering:** Filtering Cyprus Low candidates by 3×3 spatial-average geostrophic vorticity ($\text{vor}_{3\times 3} \ge 1.75$) removes **21.4%** of raw low days ($3{,}595 \to 2{,}824$; $79.9 \to 62.8$ days/season) while removing only **1.8% of Mountain** and **1.9% of Coastal** rainfall—confirming weak lows contribute negligibly to winter rain.
- **Potential Vorticity Index (`PVI-NORTH`):** Across 6,553 PV-linked low timesteps, a parsimonious normalized index combining PV intensity ($I$) and direct northness ($N$),
  $$\text{PVI} = I^{x_1} \cdot N^{x_2},$$
  yields significant seasonal rank correlation with $R = M/C$ at both 06 UTC (`T06`, $x_1 = 1.00, x_2 = 5.50$: Spearman $\rho = 0.343$, $p = 0.021$) and 00 UTC (`T00`, $x_1 = 1.25, x_2 = 7.25$: $\rho = 0.336$, $p = 0.024$), outperforming intensity-only and sharpness-augmented formulas.
- **Unlinked / PV-Only Transfer & Trends:** Applying the fixed `PVI-NORTH` formula (without refitting) to unlinked max-PV maxima confirms that a **focused percentile box (`q15–q85`)** outperforms the broad regional domain ($\rho = 0.360, p = 0.015$ vs. $\rho = 0.233, p = 0.123$ at $\text{PV} \ge 0$). Within `focused_q15_q85`, strong PV events ($\ge 4\text{ PVU}$) exhibit a significant declining trend in both active days ($-3.97\%\text{/decade}$, MK $p = 0.011$) and 6-hourly maps ($-3.86\%\text{/decade}$, MK $p = 0.048$).

---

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
    N6 -->|fixed PVI-NORTH| N7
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
| **07** | [`notebooks/07_unlinked_pv_comparison.ipynb`](notebooks/07_unlinked_pv_comparison.ipynb) | Self-contained unlinked PV max-PV detection comparing regional vs. characterized percentile boxes and fixed `PVI-NORTH` performance. |
| **08** | [`notebooks/08_rain_trends_sen.ipynb`](notebooks/08_rain_trends_sen.ipynb) | Daily and seasonal DJF precipitation trends (Figures 4.8–4.10) with Theil–Sen slopes and Mann–Kendall tests. |

---

## Repository Structure

```text
.
├── README.md                    # Project overview, key results, and pipeline map
├── THESIS_EXAM_GUIDE.md         # Defense prep: figure mapping, design rationale & Q&A notes
├── _quarto.yml                  # Quarto website configuration for GitHub Pages
├── environment.yml              # Conda environment specification
├── requirements.txt             # Pip requirements
├── notebooks/                   # 8 canonical notebooks in strict execution order
├── src/                         # Modular Python package extracted from shared helpers
│   ├── atmospheric.py           # Geostrophic vorticity, Gaussian PV smoothing, local maxima
│   ├── data_io.py               # ERA5 path builders and precipitation data loaders
│   ├── geo.py                   # Haversine distance, DJF calendar mapping, NW direction score
│   ├── pvi.py                   # PVI-NORTH normalization, scoring, and seasonal aggregation
│   ├── stats.py                 # Tie-corrected Mann-Kendall test, Theil-Sen slope, Spearman
│   └── plotting.py              # Cartopy regional maps and scaled correlation time series
└── tests/                       # Unit tests for core src/ functions (pytest)
```

> Exploratory iterations and oversized map-dump notebooks are kept locally in `archive/` (excluded via `.gitignore`) so the repository stays concise and linear.

---

## Tech Stack

- **Atmospheric / Geospatial:** `xarray`, `netCDF4`, `metpy`, `cartopy`, `scipy.ndimage`
- **Data & Statistics:** `pandas`, `numpy`, `scipy.stats` (Theil–Sen, Spearman), `pymannkendall`
- **Visualization & Publishing:** `matplotlib`, Jupyter, Quarto (GitHub Pages)
- **Quality:** modular `src/` Python package + `pytest` unit tests

---

## Quick Start & Reproduction

```bash
# 1. Create environment
conda env create -f environment.yml
conda activate cyprus-lows-pv

# Or with pip:
pip install -r requirements.txt

# 2. Verify core utilities
pytest

# 3. (Optional) Preview the Quarto static site locally
quarto preview
```

### Data Availability

Raw ERA5 reanalysis files (`320 K` isentropic PV and `925 hPa` geopotential height) are obtained from the [Copernicus Climate Data Store (CDS)](https://cds.climate.copernicus.eu/). Update `BASE_PATH` / `DATA_DIR` in the first configuration cell of each notebook to point to your local data directory.
