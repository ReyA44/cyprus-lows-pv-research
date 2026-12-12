# Thesis Exam Study Guide

A distraction-free linear walkthrough of the final methodology, exact numbers, figure-to-notebook mapping, and likely committee questions. Only the **8 canonical notebooks** in [`notebooks/`](notebooks/) are needed for exam preparation.

***

## 1. Linear Study Sequence (Read in Order)

| Stage | Notebook | What to review | Key numbers to know |
|---|---|---|---|
| **1. Data Slicing** | [`01_slice_era5.ipynb`](notebooks/01_slice_era5.ipynb) | Domain & vertical levels | ERA5 6-hourly, $0^\circ\text{–}50^\circ\text{E}$, $25^\circ\text{–}60^\circ\text{N}$; PV at **320 K**, Z at **925 hPa**; 45 DJF winters (**1980–2024**). |
| **2. Rainfall Baseline** | [`08_rain_trends_sen.ipynb`](notebooks/08_rain_trends_sen.ipynb) | Figures 4.8–4.10 (§4.4) | $n = 2{,}724$ DJF days, $45$ seasons. No significant trend in $M$ ($+1.03$ mm/season, MK $p=0.525$), $C$ ($+1.15$ mm/season, $p=0.221$), or $R=M/C$ (Sen $-0.00187$/season, $\rho=-0.213$, MK $p=0.162$). |
| **3. Cyprus Low Detection** | [`02_detect_cyprus_lows.ipynb`](notebooks/02_detect_cyprus_lows.ipynb) | Geographic box, `vor3x3`, multiple-low rule | Cyprus box: $32^\circ\text{–}41.25^\circ\text{N}, 28.75^\circ\text{–}40^\circ\text{E}$; threshold `vor3x3 >= 1.75`; reference point $(35^\circ\text{N}, 36^\circ\text{E})$ used to pick closest low when multiple exist. |
| **4. Filter Validation** | [`03_low_filtering_validation.ipynb`](notebooks/03_low_filtering_validation.ipynb) | Low-day trends + hydrological check | Low days: $3{,}595 \to 2{,}824$ (**$-21.4\%$**; $79.9 \to 62.8$/season), no trend (MK $p=0.516$). Removed rain: only **$1.8\%$ of $M$** ($8.0$ mm) and **$1.9\%$ of $C$** ($7.5$ mm); max single-season removal in 1998 ($9.7\%$ $M$, $10.3\%$ $C$). |
| **5. PV–Low Linking** | [`04_link_pv_maxima.ipynb`](notebooks/04_link_pv_maxima.ipynb) | Gaussian smoothing, 5×5 max filter, consensus ranking | **$6{,}553 / 7{,}320$** low timesteps linked to a 320 K PV maximum ($767$ missing). |
| **6. Event Timeline** | [`05_build_low_event_series.ipynb`](notebooks/05_build_low_event_series.ipynb) | Complete 6-hourly DJF grid + `06date` | `06date` shifts 00 UTC back one calendar day to match the 06 UTC–06 UTC rain-day convention. |
| **7. PVI Formula Dev** | [`06_pvi_formula_development.ipynb`](notebooks/06_pvi_formula_development.ipynb) | Normalized candidate comparison (`PVI-1` to `PVI-TANH`) | Selected **`PVI-NORTH`**: $I^{x_1} N^{x_2}$. `T06` ($x_1=1.00, x_2=5.50$): **$\rho=0.343, p=0.021$**; `T00` ($x_1=1.25, x_2=7.25$): **$\rho=0.336, p=0.024$**. No trend in seasonal PVI itself (MK $p=0.577$ at `T06`). |
| **8. Unlinked PV Check** | [`07_unlinked_pv_comparison.ipynb`](notebooks/07_unlinked_pv_comparison.ipynb) | Regional vs. focused boxes (`q15–q85`), fixed-parameter `PVI-NORTH` transfer | Strong PV ($\ge 4$ PVU) in `focused_q15_q85` declines: **$-3.97\%$/decade** in PV days (MK $p=0.011$), **$-3.86\%$/decade** in maps ($p=0.048$). Fixed-parameter `PVI-NORTH` transfer achieves **$\rho=0.360$ ($p=0.015$)** in `focused_q15_q85` vs. $\rho=0.233$ ($p=0.123$) in `regional_PV`. |

***

## 2. Candidate PVI Formula Comparison (from Notebook 06)

| Formula | Equation | Best T00 $\rho$ ($p$) | Best T06 $\rho$ ($p$) | Key Takeaway |
|---|---|---|---|---|
| `PVI-1` | $I^{x_1}$ | $0.095$ ($0.534$) | $0.104$ ($0.496$) | Intensity alone is insufficient. |
| `PVI-2` | $I^{x_1}(1+S)^{x_2}$ | $0.099$ ($x_2=0$) | $0.120$ ($x_2=0$) | Sharpness (Laplacian) collapses to $x_2 = 0$; adds no skill. |
| `PVI-7` | $I^{x_1}(1-D)^{x_2}$ | $0.332$ ($0.026$) | $0.337$ ($0.024$) | Free point hits northern boundary ($52^\circ\text{N}$), pointing to latitude/northness rather than a localized point. |
| `PVI-DLAT` | $I^{x_1}(1-D_{\text{lat}})^{x_2}$ | $0.342$ ($0.022$) | $0.376$ ($0.011$) | Optimal reference latitude sits at $51.25^\circ\text{–}51.5^\circ\text{N}$ (near top of domain). |
| **`PVI-NORTH`** | **$I^{x_1} N^{x_2}$** | **$0.336$ ($0.024$)** | **$0.343$ ($0.021$)** | **Most parsimonious (only 2 parameters), no boundary-hitting artifact, consistent across `T00` and `T06`.** |
| `PVI-TANH` | $I^{x_1}[1+\tanh(x_2(\phi-x_3))]$ | $0.336$ ($0.024$) | $0.366$ ($0.013$) | Confirms monotonic latitude transition with 3 parameters; minimal gain over `PVI-NORTH`. |

***

## 3. Anticipated Defense Questions & Concise Answers

1. **Why use `vor3x3 >= 1.75` instead of raw point vorticity?**
   - Point vorticity is noisy at grid scale. A $3\times 3$ spatial average isolates coherent synoptic cyclones. Hydrological validation (Notebook 03) proves cutting weak centers removes $21.4\%$ of low days while losing less than $2\%$ of total Mountain or Coastal precipitation.

2. **Why evaluate both `T00` (calendar day) and `T06` (`06date`)?**
   - Israeli daily rain gauges accumulate from 06 UTC to 06 UTC. Testing both verifies that correlations are physically robust rather than an artifact of day-boundary alignment (and `T06` slightly strengthens the signal).

3. **Aren't the Spearman $p$-values in Notebook 06 inflated by parameter tuning?**
   - **Yes—acknowledge this upfront.** Grid-search $p$-values in Notebook 06 are nominal/exploratory because exponents are selected on the same 45-season sample. Three safeguards support the result: (a) broad, smooth parameter plateaus rather than isolated spikes; (b) consistency across `T00` and `T06`; and (c) **fixed-parameter transfer to unlinked PV data** in Notebook 07, where applying the fixed `PVI-NORTH` exponents (`x1=1.0, x2=5.5`, without refitting) to unlinked PV maxima reproduces $\rho = 0.360$ ($p = 0.015$). *(Note: because Notebook 07 evaluates against the same 45-season rainfall record $R$, this is a fixed-parameter transfer test rather than true temporal out-of-sample validation.)*

4. **Why pick `PVI-NORTH` over `PVI-DLAT` or `PVI-TANH` when `PVI-DLAT` reached $\rho = 0.376$?**
   - `PVI-NORTH` has only 2 parameters (vs. 3 for `PVI-DLAT`/`PVI-TANH` and 4 for `PVI-7`), avoids free reference-point overfitting near the domain edge, maintains identical aggregation (`daily_max__seasonal_mean`) across both `T00` and `T06`, and captures the same physical mechanism: stronger, more northerly upper-level PV intrusions favor higher mountain-to-coast rainfall ratios.

5. **Why does strong unlinked PV ($\ge 4$ PVU) decrease in `focused_q15_q85` while Cyprus-low days and seasonal $R$ show no significant trend?**
   - Because `focused_q15_q85` isolates the core corridor of strong upper-level PV maxima independently of surface-cyclone occurrence; fewer strong PV days ($\ge 4$ PVU, $-3.97\%$/decade, $p=0.011$) do not necessarily change total low-day counts (which include weaker systems), and seasonal $R = M/C$ shows a weak negative tendency ($\rho=-0.213, p=0.162$) that does not cross $\alpha = 0.05$ over 45 seasons.

6. **What happened to the earlier exploratory notebooks (`archive/`)?**
   - `archive/Lows/4_` used unnormalized components; `archive/Lows/4d` tested alternative pivot/logistic parameterizations on Aug 1 before converging back to normalized `PVI-NORTH` in `06_pvi_formula_development.ipynb`; `archive/NoLows/` and `archive/3_CharacterizedPV_*` were parallel/earlier unlinked-PV workflows consolidated into the self-contained `07_unlinked_pv_comparison.ipynb`.
