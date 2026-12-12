# Data Availability, Provenance & Stage-by-Stage Reproducibility

This document catalogs every dataset required for—and produced by—the **canonical 8-notebook thesis workflow** (`notebooks/01`–`08`), explains data provenance and known limitations, documents the Excel rainfall preparation lineage, states licensing and attribution terms, and provides step-by-step reproduction and Zenodo archiving instructions.

> **Zenodo Dataset DOI:** *Pending publication — local staging archives prepared; DOI will be inserted upon deposit approval.*  
> **Code Repository:** `https://github.com/ReyA44/cyprus-lows-pv-research`  
> **Manuscript:** [`Thesis_OmryAdi.pdf`](../Thesis_OmryAdi.pdf) *(under peer review; full source details in §3.1–3.2, Bibliography, and Appendix 4)*

***

## 1. Data Organization (Four-Tier Provenance)

Only datasets belonging to the **canonical workflow** are archived. Superseded exploratory outputs (`v1`–`v3` unlinked runs, `no_lows_pipeline/`, `characterized_pv_pipeline/`, `Centers(old)/`, `old rain wrong averages.*`, and March-only unsliced ERA5 files) are intentionally excluded.

| Tier | Description | Canonical Datasets |
|---|---|---|
| **Tier 0 — Original External Sources** | Upstream public/institutional providers (not redistributed in full where raw global files are absent) | Global ERA5 reanalysis (Copernicus CDS), IMS 113-station daily rainfall records (`ims.gov.il`; Yosef et al., 2019), 925 hPa cyclone-tracking catalog (`Thesis_OmryAdi.pdf` §3.2.1). |
| **Tier 1 — Earliest Available Archived Inputs** | Earliest inputs archived on Zenodo for reproducing NB02–NB08 | 180 sliced ERA5 320 K PV files (`CUTpv_*.nc`), 180 sliced ERA5 925 hPa Z files (`CUTz_*.nc`), `Centers_6hr19790101T00-20241231T18.csv`, and IMS rainfall workbooks/tables (`Raw_Rain1980-2024.xlsx`, `rain+equations.xlsx`, `rain.xlsx`, `rain_daily_197912-202402.csv`, `rain.pkl`). |
| **Tier 2 — Intermediate Canonical Outputs** | Stage outputs written by NB02–NB05 | `lows_pipeline/1/` (`Centers_Cyprus_DJF_1980-2024_vor.pkl`, `Lows_Cyprus_DJF_1980-2024.pkl`), `lows_pipeline/2/` (`sLows+PV>=0To2024.{csv,pkl}`, diagnostics), `lows_pipeline/3/` (`s0F1979-2024.{csv,pkl}`). |
| **Tier 3 — Final Analysis-Ready Tables & Reports** | Final statistical summaries produced by NB03, NB06, NB07 (`v4`), and NB08 | `low_day_trend_report.csv`, `rain_validation_report.csv`, `low_filtering_season_cmp.csv`, and all 20 `UnlinkedPV_maxpv_v4_*` tables/JSONs (`fixed_pvi_results.csv`, `trend_summary.csv`, etc.). |

***

## 2. Transparent Limitation: NB01 (ERA5 Slicing)

- **Original unsliced global DJF ERA5 NetCDF files are unavailable** in the local and Zenodo archives (only March-only unsliced files were retained locally in an external scratch folder and are not part of DJF).
- Consequently, **`notebooks/01_slice_era5.ipynb` cannot be re-executed from the archived Zenodo dataset alone**.
- The sliced monthly **`CUTpv_*.nc`** (320 K PV, $0^\circ\text{–}50^\circ\text{E}, 25^\circ\text{–}60^\circ\text{N}$) and **`CUTz_*.nc`** (925 hPa geopotential height) files are the **earliest available ERA5 inputs**, and full end-to-end reproduction starts cleanly at **Notebook 02** (and standalone **Notebook 08**).
- Users wishing to reproduce NB01 from scratch can download 6-hourly ERA5 potential vorticity on the 320 K potential-temperature level and geopotential on the 925 hPa pressure level ($1.25^\circ \times 1.25^\circ$, DJF 1979/80–2023/24) directly from the [Copernicus Climate Data Store (CDS)](https://cds.climate.copernicus.eu/).

***

## 3. Zenodo Archive Inventory (Canonical Bundle)

All canonical datasets are organized into six self-contained ZIP archives matching the expected directory tree under `RESEARCH_DATA_DIR`:

| Zenodo Archive | Tier | Contents | Key Files / Counts | Target Path under `DATA_DIR` |
|---|---|---|---|---|
| `01_era5_sliced_pv_320K.zip` | Tier 1 | Sliced ERA5 320 K isentropic PV | 180 monthly `CUTpv_*.nc` files (Dec–Mar, 1979–2024; 55 MB raw) | `raw/pv/` |
| `02_era5_sliced_z_925hPa.zip` | Tier 1 | Sliced ERA5 925 hPa geopotential height | 180 monthly `CUTz_*.nc` files (Dec–Mar, 1979–2024; 56 MB raw) | `raw/z/` |
| `03_cyclone_centers_raw.zip` | Tier 1 | Raw 6-hourly Eastern Mediterranean cyclone centers | `Centers_6hr19790101T00-20241231T18.csv` (893,909 rows × 12 cols; 70 MB raw) | `raw/` |
| `04_rainfall_ims_and_excel.zip` | Tier 1 | IMS rainfall tables, metadata, and Excel processing workbooks | `rain_daily_197912-202402.csv`, `rain.xlsx`, `rain.pkl`, `rain+equations.xlsx`, `Raw_Rain1980-2024.xlsx`*, IMS metadata docs | `Rain/` and `raw/` |
| `05_processed_lows_pipeline.zip` | Tiers 2–3 | Exact NB02, NB03, NB04, and NB05 outputs | `lows_pipeline/1/` (2 files), `lows_pipeline/2/` (9 files), `lows_pipeline/3/` (`s0F1979-2024.{csv,pkl}`) | `processed/lows_pipeline/` |
| `06_processed_unlinked_pv_v4.zip` | Tiers 2–3 | Exact canonical `v4` outputs of NB07 | 20 `UnlinkedPV_maxpv_v4_*` files (maxima, trends, coverage, fixed-PVI results, JSON summary; 3.8 MB zipped) | `processed/unlinked_pv_maxpv_comparison/` |

*\*Before publishing `04_rainfall_ims_and_excel.zip`, verify whether raw station-level `Raw_Rain1980-2024.xlsx` requires any additional Yosef et al. (2019) / IMS clearance beyond standard IMS attribution (see §6).*  
*Note on formats:* Where both `.csv` and `.pkl` exist for NB02–NB05, open `.csv` is archived for long-term readability; `.pkl` files produced by NB02–NB05/NB07 are included for exact drop-in notebook reload compatibility. If re-running NB02 from `Centers_6hr19790101T00-20241231T18.csv`, convert once to `.pkl` via `pd.read_csv(...).to_pickle(...)` or switch `RAW_IN` to `pd.read_csv`.

***

## 4. Excel Rainfall Processing Lineage (Verified)

Daily Mountain ($M$) and Coastal ($C$) precipitation (collected at 06 UTC from 113 IMS stations across northern/central Israel; see `Thesis_OmryAdi.pdf` §3.1.4 & Appendix 4) passed through a multi-file Excel preparation workflow before entering Python:

1. **`Raw_Rain1980-2024.xlsx`** *(8.05 MB; sheets: `stations`, `precipitation`, `missing periods`)*:
   - Maps each station record to its regional group (`NC`, `NM`, `SC`, `SM`) using **221,123 `VLOOKUP` formulas** linking `precipitation` to the `stations` lookup table.
2. **Verified missing processing link (flagged transparently):**
   - No archived script or Excel pivot sheet explicitly links the station-level `precipitation` table in `Raw_Rain1980-2024.xlsx` to the daily sub-region means (`NC`, `NM`, `SC`, `SM`) and active station counts (`NC_stations`, `NM_stations`, `SC_stations`, `SM_stations`) that appear as static input columns in `rain+equations.xlsx`. This intermediate station-to-subregion aggregation step is documented as an unarchived step rather than assumed to be automated inside the workbooks.
3. **`rain+equations.xlsx`** *(682 KB; sheets: `Sheet1`, `Sheet2`)*:
   - Computes station-count-weighted regional averages (`N`, `S`, `M`, `C`) from the four sub-regions with missing-day protection and rounding using **32,865 `IFERROR`** and **32,688 `ROUND`** formulas (e.g., `=IFERROR((C2*K2+B2*J2)/(K2+J2),"")`).
4. **`rain.xlsx`** *(203 KB; 0 formulas)*:
   - Values-only export of the final `2,724 × 13` daily DJF rainfall table (`1979-12-04` to `2024-02-27`).
5. **`rain.pkl` & `rain_daily_197912-202402.csv`**:
   - Analysis-ready tabular inputs read by Notebooks `03`, `06`, `07`, and `08` (verified bit-for-bit identical on `M` and `C`: max absolute difference = `0.0`).

***

## 5. Stage-by-Stage Reproducibility Map

Configure your local data directory once via `.env` (copy `.env.example` → `.env`) or `export RESEARCH_DATA_DIR="/path/to/extracted/Data"`, then unpack the Zenodo archives into that directory.

| Stage | Notebook | Inputs Required | Key Outputs Produced | Thesis Section / Figures | Reproducible from Zenodo? |
|---|---|---|---|---|---|
| **01** | `notebooks/01_slice_era5.ipynb` | Global unsliced ERA5 PV & Z (CDS) | `raw/pv/CUTpv_*.nc`, `raw/z/CUTz_*.nc` | Ch. 3 (Data & Methods) | **No** (global ERA5 not archived; download from CDS) |
| **02** | `notebooks/02_detect_cyprus_lows.ipynb` | `raw/Centers_6hr*.{csv,pkl}`, `raw/z/CUTz_*.nc` | `lows_pipeline/1/Centers_Cyprus_*_vor.pkl`, `Lows_Cyprus_*.pkl` | Ch. 3–4 (Cyprus Low catalog) | **Yes** |
| **03** | `notebooks/03_low_filtering_validation.ipynb` | `lows_pipeline/1/Centers_Cyprus_*_vor.pkl`, `Rain/rain.pkl` | `lows_pipeline/2/low_day_trend_report.csv`, `rain_validation_report.csv`, `low_filtering_season_cmp.csv` | Ch. 4 (Vorticity filter & hydrological validation) | **Yes** |
| **04** | `notebooks/04_link_pv_maxima.ipynb` | `lows_pipeline/1/Lows_Cyprus_*.pkl`, `raw/pv/CUTpv_*.nc` | `lows_pipeline/2/sLows+PV>=0To2024.{csv,pkl}`, `_metadata.json`, `s_choose_pv_*.csv`, `s_missing_pv_links.csv` | Ch. 3–4 (PV–low linkage; 6,553 / 7,320 linked) | **Yes** |
| **05** | `notebooks/05_build_low_event_series.ipynb` | `lows_pipeline/2/sLows+PV>=0To2024.pkl`, `raw/pv/CUTpv_*.nc` | `lows_pipeline/3/s0F1979-2024.{csv,pkl}` | Ch. 3–4 (6-hourly DJF event timeline) | **Yes** |
| **06** | `notebooks/06_pvi_formula_development.ipynb` | `lows_pipeline/3/s0F1979-2024.pkl`, `Rain/rain.pkl` | Inline tables & figures (`PVI-NORTH` T00/T06 optimal exponents) | Ch. 4 (PVI formula selection) | **Yes** |
| **07** | `notebooks/07_unlinked_pv_comparison.ipynb` | `raw/pv/CUTpv_*.nc`, `Rain/rain.pkl`, fixed exponents from NB06 | `unlinked_pv_maxpv_comparison/UnlinkedPV_maxpv_v4_*` (20 files) | Ch. 4 (Unlinked PV trends & fixed-parameter transfer) | **Yes** |
| **08** | `notebooks/08_rain_trends_sen.ipynb` | `Rain/rain.pkl` (or `rain.xlsx`) | Figures 4.8–4.10 (`rain_M_C_daily_Sen.png`, `rain_M_C_seasonal_Sen.png`, `rain_R_Sen.png`) | §4.4 (Figures 4.8–4.10) | **Yes** |

For exact numerical safety-check anchors for every notebook, see [`NOTEBOOK_INVENTORY.md`](../NOTEBOOK_INVENTORY.md) and run `pytest` (which automatically executes `tests/test_pvi_equivalence.py` whenever `RESEARCH_DATA_DIR` contains the processed tables).

***

## 6. Source Citations, Licensing & Disclaimers

### ERA5 Atmospheric Reanalysis (Copernicus Climate Change Service)
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**, https://creativecommons.org/licenses/by/4.0/). Redistribution and derivative products are permitted with attribution and indication of modifications.
- **Required Disclaimer:** *Contains modified Copernicus Climate Change Service information (1979–2024). Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains.*
- **Citations:**
  - Copernicus Climate Change Service (C3S) (2017). *ERA5: Fifth generation of ECMWF atmospheric reanalyses of the global climate.* Copernicus Climate Change Service Climate Data Store (CDS). https://cds.climate.copernicus.eu/
  - Hersbach, H., Bell, B., Berrisford, P., Biavati, G., Horányi, A., Muñoz Sabater, J., Nicolas, J., Peubey, C., Radu, R., Rozum, I., Schepers, D., Simmons, A., Soci, C., Dee, D., & Thépaut, J.-N. (2023). *ERA5 hourly data on pressure levels from 1940 to present.* Copernicus Climate Change Service (C3S) Climate Data Store (CDS).

### Israel Meteorological Service (IMS) Precipitation Records
- **Source:** Israel Meteorological Service (IMS), Ministry of Transport and Road Safety, State of Israel (https://ims.gov.il/he), 113 daily rain gauges (06 UTC accumulation), prioritizing stations homogenized by Yosef et al. (2019). Station list appears in `Thesis_OmryAdi.pdf` Appendix 4.
- **Terms & Attribution:** Under IMS open-use terms, public meteorological data may be copied, distributed, and transformed into derivative works provided clear, non-misleading attribution credits the **Israel Meteorological Service (IMS)** as source. Data are provided *"as is"* without warranty or liability by the State of Israel.
- **Pre-publication verification check:** While aggregated regional indices (`rain_daily_197912-202402.csv`, `rain.xlsx`) constitute a non-retrievable value-added derivative, confirm with your advisor (or `ims@ims.gov.il`) whether any bilateral research-only restriction applies to the raw station-level homogenized workbook (`Raw_Rain1980-2024.xlsx`) before making that specific file public on Zenodo.
- **Citations:**
  - Israel Meteorological Service (IMS) (2019). *Climatic Atlas of Israel — Rainfall Normals.* https://ims.gov.il/he
  - Yosef, Y., Aguilar, E., & Alpert, P. (2019). Changes in extreme temperature and precipitation indices: using an innovative daily homogenized database in Israel. *International Journal of Climatology*, 39(13), 5022–5045.

### Cyprus Cyclone Center Catalog
- **Source & Methodology:** 6-hourly 925 hPa cyclone-center tracks (1979–2024) filtered to the Cyprus Low domain ($32^\circ\text{–}41.25^\circ\text{N}, 28.75^\circ\text{–}40^\circ\text{E}$) following Alpert et al. (2004) and Saaroni et al. (2010), as detailed in `Thesis_OmryAdi.pdf` §3.2.1.

***

## 7. Zenodo Deposit & GitHub DOI Guide (Manual Steps)

Local staging archives are prepared in `../zenodo_staging/` (outside the Git repository) along with `SHA256SUMS.txt` and `DATA_MANIFEST.md`. **Nothing has been published.** When ready:

### A. Publish the Research Dataset Deposit (Data DOI)
1. Sign in to [Zenodo](https://zenodo.org/) (recommended: sign in with **ORCID** or **GitHub**).
2. Click **New upload** → **Resource type: Dataset**.
3. Upload the curated archives from `zenodo_staging/` (`01_era5_sliced_pv_320K.zip` through `06_processed_unlinked_pv_v4.zip`, `DATA_MANIFEST.md`, and `SHA256SUMS.txt` — confirm `Raw_Rain1980-2024.xlsx` inclusion per §6 first).
4. Fill metadata:
   - **Title:** *Cyprus Lows, 320 K Potential Vorticity, and Winter Orographic Rainfall Dataset (DJF 1980–2024)*
   - **License:** CC BY 4.0 (with ERA5 & IMS attribution notices in the description)
   - **Related identifier:** Link `https://github.com/ReyA44/cyprus-lows-pv-research` with relation *"is supplemented by"*
5. Click **Reserve DOI** (optional preview) → review carefully → **Publish** when approved.
6. Paste the minted **Data DOI** into `README.md` and the top of `data/README.md`.

### B. Mint a Companion Code Release DOI via GitHub ↔ Zenodo
1. On Zenodo, go to **Account → GitHub** and flip the switch **ON** for `ReyA44/cyprus-lows-pv-research`.
2. On GitHub, create a release (e.g., tag `v1.0.0`, title *"Thesis submission code snapshot"*).
3. Zenodo automatically archives the GitHub release and mints a permanent **Software DOI** badge you can paste at the top of `README.md`.
