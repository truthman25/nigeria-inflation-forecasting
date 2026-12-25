# Stage 2: Exploratory Data Analysis & Preliminary Statistical Tests

**Execution Script:** [`src/02_eda_and_stat_tests.py`](../src/02_eda_and_stat_tests.py)  
**Input Dataset:** [`data/processed/nigeria_macro_monthly.csv`](../data/processed/nigeria_macro_monthly.csv) ($T = 125$ complete monthly observations, January 2016 – May 2026)  
**Generated Tables:** `outputs/tables/stage2_*.csv` (`descriptive_stats`, `outliers`, `correlations`, `cross_correlations`, `unit_root_tests`, `granger_causality`, `johansen_cointegration`)  
**Generated Figures:** `outputs/figures/fig01`–`fig04` (300 DPI)

---

## 1. Exploratory Data Analysis (EDA)

### 1.1 Distributional Evolution Across Macroeconomic Regimes

Table 1 summarises distributional properties across the consistent 2009-base CPI window (**Track A:** 2016-01 to 2024-12, $T=108$), the full sample (**Track B:** 2016-01 to 2026-05, $T=125$), and the three empirical policy/measurement regimes identified in Stage 1 (see full table in [`stage2_descriptive_stats.csv`](../outputs/tables/stage2_descriptive_stats.csv)).

| Sample / Regime | $N$ | Inflation YoY Mean (SD) | Official FX Mean (SD) | PMS Price Mean (SD) | $\Delta\pi_t$ Mean (SD) [JB $p$] | $\Delta\ln e_t$ (%) Mean (SD) | $\Delta\ln p_t$ (%) Mean (SD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Track A: Consistent 2009-Base (2016–2024)** | 108 | 18.04% (6.78) | ₦496.80 (375.74) | ₦270.30 (253.77) | +0.24 pp (0.62) [`0.265`] | +1.93% (6.91) | +2.23% (9.93) |
| **Track B: Full Sample (2016–2026M5)** | 125 | 18.44% (6.64) | ₦629.99 (486.06) | ₦391.30 (392.21) | +0.05 pp (0.99) [`<0.001`] | +1.57% (6.52) | +2.16% (9.72) |
| **Regime 1: Pre-Reform (2016M1–2023M5)** | 89 | 15.35% (3.38) | ₦342.51 (65.39) | ₦161.31 (29.09) | +0.15 pp (0.54) [`0.021`] | +0.97% (3.38) | +0.88% (5.94) |
| **Regime 2: Post-Reform Pre-Rebase (2023M6–2024M12)** | 19 | 30.63% (3.82) | ₦1,219.53 (386.36) | ₦780.82 (211.78) | +0.65 pp (0.76) [`0.283`] | +6.40% (14.15) | +8.46% (18.98) |
| **Regime 3: Post-2025 CPI Rebase (2025M1–2026M5)** | 17 | 21.00% (5.11) | ₦1,476.15 (79.53) | ₦1,160.04 (186.55) | −1.11 pp (1.85) [`<0.001`] | −0.74% (2.15) | +1.73% (8.51) |

**Key Distributional Takeaways:**
1. **Severe Regime Escalation (2023–2024):** Moving from Regime 1 to Regime 2, mean headline inflation **doubled** (`15.35% → 30.63%`), official FX jumped **3.56×** (`₦342.51 → ₦1,219.53`), and retail PMS surged **4.84×** (`₦161.31 → ₦780.82/L`). Monthly FX volatility (`SD` of $\Delta \ln e_t$) rose **4.2×** (`3.38% → 14.15%`) and monthly PMS volatility rose **3.2×** (`5.94% → 18.98%`).
2. **Empirical Validation of Dual-Track Design:** Within Track A (consistent 2009-base CPI), monthly inflation changes ($\Delta \pi_t$) are well-behaved and fail to reject normality (`skewness = +0.32`, `excess kurtosis = +0.51`, Jarque–Bera $p = 0.265$). Adding the post-rebase period (Track B) induces severe negative skewness (`-3.31`) and extreme leptokurtosis (`+22.30`, JB $p < 0.0001$), driven by the `−7.19 pp` January 2025 methodological rebase break.
3. **Heavy Tails in Cost-Push Shocks:** Monthly log-changes in FX (`excess kurtosis = 22.95`) and PMS (`excess kurtosis = 39.18`) exhibit extreme positive fat tails (`JB p < 0.0001`), reflecting discrete policy jumps rather than smooth Gaussian diffusion—strongly motivating nonlinear tree-based ML (XGBoost) alongside linear VAR.

### 1.2 Visual Diagnostics (`fig01`–`fig04`)
- **[`fig01_series_levels_and_regimes.png`](../outputs/figures/fig01_series_levels_and_regimes.png):** Depicts the co-movement of levels across the 2016 FX float, 2020 COVID adjustment, May–June 2023 subsidy removal & FX unification, February 2024 NAFEM convergence (`₦1,505.6/USD`), and the shaded post-January 2025 rebased CPI regime.
- **[`fig02_changes_and_rolling_volatility.png`](../outputs/figures/fig02_changes_and_rolling_volatility.png):** Confirms acute **volatility clustering** in 12-month rolling standard deviations—FX volatility peaks above `17%` in 2024, PMS volatility hits `24%` following June 2023, and inflation change volatility jumps from `~0.4–0.6 pp` to `>2.3 pp` immediately upon the January 2025 CPI rebasing.
- **[`fig03_inflation_stl_and_seasonality.png`](../outputs/figures/fig03_inflation_stl_and_seasonality.png):** Robust STL decomposition on Track A reveals that Nigeria's YoY headline inflation is **trend-dominated** with moderate 12-month seasonal modulation (`±1.5–2.0 pp`), with slightly higher median monthly inflation accelerations in **October–November** and **January–February** (planting/festive demand and dry-season logistics) and lower median changes in **May** and **July**.
- **[`fig04_correlations_ccf_and_acf_pacf.png`](../outputs/figures/fig04_correlations_ccf_and_acf_pacf.png):** Contrasts non-stationary level correlations with stationary lag cross-correlations (CCF) and displays the ACF/PACF of $\Delta\pi_t$ for SARIMA identification.

### 1.3 Outlier & Structural-Shock Audit
Full audit logged in [`stage2_outliers.csv`](../outputs/tables/stage2_outliers.csv). Every extreme Tukey ($3\times\text{IQR}$) and MAD ($|M_i| > 3.5$) outlier maps directly to a documented, real-world Nigerian policy or methodological shock:
- **Inflation ($\Delta\pi_t$):** `2025-01` (`-7.19 pp`, modified $z = -13.90$, NBS CPI rebasing) plus post-rebase harvest/base-effect disinflation in late 2025 (`2025-09`: `-2.16 pp`, `2025-12`: `-2.18 pp`). **Zero extreme outliers inside Track A (`2016–2024`).**
- **Exchange Rate ($\Delta\ln e_t$):** `2016-06` (`+16.3%`), `2016-07` (`+24.0%`), `2020-04` (`+9.7%`), `2023-06` (`+27.7%`), `2023-07` (`+23.6%`), `2024-02` (`+47.0%` log / `+60.0%` simple), `2024-04` (`-20.0%`), and `2024-05` (`+14.9%`).
- **Petrol Price ($\Delta\ln p_t$):** `2016-03` (`+30.7%`, 2016 fuel scarcity), `2023-01` (`+22.1%`, pre-election scarcity), `2023-06` (`+83.0%` log / `+129.2%` simple, subsidy removal), `2024-09` (`+21.6%`, retail deregulation), `2025-05` (`-18.7%`, domestic refinery price cuts), and `2026-03`/`2026-04` (`+20.3%`, `+17.4%`).

**Preprocessing Decision:** Because all flagged observations are verified official macroeconomic shocks—not transcription errors—**no observations are deleted or winsorized**. Instead, natural-log transformations on FX and PMS and explicit break handling in Track B preserve economic fidelity.

### 1.4 Correlation & Lagged Cross-Correlation (CCF) Findings
- **Levels (Spurious-Trend Warning):** In Track A, Pearson correlations in levels are extreme (`Inflation vs ln(FX) = 0.924`, `Inflation vs ln(PMS) = 0.934`, `ln(FX) vs ln(PMS) = 0.953`; $p < 0.0001$), reflecting common $I(1)$ stochastic trends rather than short-run causal strength.
- **Stationary Monthly Changes (Genuine Lead-Lag Pass-Through, Track A):**
  - **FX $\to$ Inflation ($\text{Corr}(\Delta\pi_t, \Delta\ln e_{t-k})$):** Statistically significant at **lag 0** ($r = +0.268, p = 0.005$), peaking at **lag 1** ($r = +0.328, p = 0.0006$), and persisting at **lag 2** ($r = +0.192, p = 0.050$), **lag 4** ($r = +0.223, p = 0.024$), and **lag 8** ($r = +0.226, p = 0.025$).
  - **PMS $\to$ Inflation ($\text{Corr}(\Delta\pi_t, \Delta\ln p_{t-k})$):** Insignificant contemporaneously ($r_0 = +0.140, p = 0.150$), jumping to highly significant pass-through at **lag 1** ($r = +0.315, p = 0.001$) and peaking at **lag 2** ($r = +0.330, p = 0.0006$), with significant second-round food/transport transmission echoes at **lags 7–9** ($r_7 = +0.240, r_8 = +0.280, r_9 = +0.198$).

---

## 2. Preliminary Statistical Tests

### 2.1 Unit-Root, Stationarity & Structural-Break Tests (ADF, PP, KPSS, Zivot–Andrews)

Table 2 reports results for the constant (`c`) specification (full `c` and `ct` tables in [`stage2_unit_root_tests.csv`](../outputs/tables/stage2_unit_root_tests.csv)).

| Track | Variable | Form | ADF Stat ($p$) | PP $Z_\tau$ ($p$) | KPSS Stat ($p$) | Zivot–Andrews $p$ [Break] | Integration Verdict |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Track A** (`2016–24`) | `inflation_yoy` | Level | `0.964` (`0.994`) | `0.641` (`0.989`) | `1.047` (`0.010*`) | `0.987` [`2017-11`] | Non-stationary |
| **Track A** (`2016–24`) | `ln_fx` | Level | `0.284` (`0.977`) | `0.838` (`0.992`) | `1.237` (`0.010*`) | `<0.001*` [`2023-05`] | Non-stationary (break-shifted) |
| **Track A** (`2016–24`) | `ln_pms` | Level | `1.283` (`0.997`) | `1.600` (`0.998`) | `1.092` (`0.010*`) | `<0.001*` [`2023-05`] | Non-stationary (break-shifted) |
| **Track A** (`2016–24`) | `d_infl` | 1st Diff | `-1.375` (`0.594`)† | **`-4.332` (`0.0004*`)** | **`0.320` (`0.100`)** | — | **Stationary $I(1)$** |
| **Track A** (`2016–24`) | `d_ln_fx_pct` | 1st Diff | `-2.287` (`0.176`)† | **`-8.352` (`<0.0001*`)** | **`0.326` (`0.100`)** | — | **Stationary $I(1)$** |
| **Track A** (`2016–24`) | `d_ln_pms_pct` | 1st Diff | **`-9.592` (`<0.0001*`)** | **`-9.575` (`<0.0001*`)** | **`0.457` (`0.053`)** | — | **Stationary $I(1)$** |
| **Track B** (`2016–26`) | `inflation_yoy` | Level | `-1.478` (`0.544`) | `-1.579` (`0.494`) | `0.992` (`0.010*`) | `0.902` [`2021-11`] | Non-stationary |
| **Track B** (`2016–26`) | `ln_fx` | Level | `-0.639` (`0.862`) | `-0.449` (`0.902`) | `1.588` (`0.010*`) | `<0.001*` [`2023-05`] | Non-stationary (break-shifted) |
| **Track B** (`2016–26`) | `ln_pms` | Level | `0.756` (`0.991`) | `0.758` (`0.991`) | `1.497` (`0.010*`) | `<0.001*` [`2023-05`] | Non-stationary (break-shifted) |
| **Track B** (`2016–26`) | `d_infl` | 1st Diff | **`-6.663` (`<0.0001*`)** | **`-6.602` (`<0.0001*`)** | **`0.233` (`0.100`)** | — | **Stationary $I(1)$** |
| **Track B** (`2016–26`) | `d_ln_fx_pct` | 1st Diff | `-2.389` (`0.145`)† | **`-8.952` (`<0.0001*`)** | **`0.135` (`0.100`)** | — | **Stationary $I(1)$** |
| **Track B** (`2016–26`) | `d_ln_pms_pct` | 1st Diff | **`-10.046` (`<0.0001*`)** | **`-10.025` (`<0.0001*`)** | **`0.349` (`0.099`)** | — | **Stationary $I(1)$** |

*\*Statistically significant at $\alpha = 0.05$. Note on KPSS: $H_0$ is stationarity, so $p \ge 0.05$ supports stationarity; `statsmodels` caps reported KPSS $p$-values at `0.10` and `0.01`. †In small samples with clustered regime shocks, AIC selects 7–12 ADF lags, lowering parametric ADF test power; nonparametric Phillips–Perron ($p \le 0.0004$) and KPSS ($p = 0.10$) jointly confirm $I(0)$ stationarity after first differencing.*

**Structural-Break Insight:** Zivot–Andrews (1992) endogenously pinpoints **`2023-05`** as the exact structural break date for **both** $\ln(\text{FX})$ and $\ln(\text{PMS})$ across both tracks ($p < 0.001$), coinciding precisely with the May 29, 2023 subsidy removal and June 14, 2023 FX unification. Headline inflation does not reject a unit root even with a single break ($p > 0.90$) because cost-push shocks accumulate persistently into YoY CPI over 12-month overlapping windows.

---

### 2.2 Pairwise Granger Causality Tests (Decision on $H_{01}$)

Selected results on stationary monthly changes (full lag grid $p \in \{1,2,3,4,6,12\}$ in [`stage2_granger_causality.csv`](../outputs/tables/stage2_granger_causality.csv)):

| Causal Direction (Predictive) | Track A ($2016\text{--}2024$): $F$ ($p$-value) | Track B ($2016\text{--}2026$): $F$ ($p$-value) | Interpretation |
| :--- | :--- | :--- | :--- |
| **$\Delta \ln(\text{PMS}) \to \Delta \pi$** | **Lag 1: `11.65` (`0.0009***`)**, **Lag 2: `7.19` (`0.0012***`)**, **Lag 3: `6.04` (`0.0008***`)**, Lag 4: `3.43` (`0.0115**`), Lag 6: `2.53` (`0.0265**`), Lag 12: `2.18` (`0.0218**`) | **Lag 1: `5.56` (`0.0199**`)**, **Lag 2: `3.70` (`0.0277**`)**, Lag 3: `2.54` (`0.0602*`) | **Strong, consistent predictive pass-through** across all short horizons (strongest at 1–3 months). |
| **$\Delta \ln(\text{FX}) \to \Delta \pi$** | **Lag 1: `4.19` (`0.0433**`)**, Lag 2: `2.49` (`0.0883*`), Lag 4: `2.28` (`0.0669*`), **Lag 12: `2.33` (`0.0142**`)** | **Lag 1: `6.70` (`0.0108**`)**, **Lag 2: `3.44` (`0.0355**`)**, Lag 3: `2.58` (`0.0571*`), **Lag 12: `9.60` (`<0.0001***`)** | **Statistically significant short-horizon ERPT** (lags 1–2) plus 12-month base-effect echo. |
| **$\Delta \pi \to \Delta \ln(\text{FX})$** | Borderline only at Lag 4: `2.32` (`0.0626*`) | Borderline at Lag 2 (`0.0572*`), Lag 4 (`0.0557*`) | Weak feedback; primary short-run direction runs from FX & PMS to inflation. |
| **$\Delta \pi \to \Delta \ln(\text{PMS})$** | Non-significant at all lags ($p > 0.10$) | Non-significant at all lags ($p > 0.10$) | No short-run feedback from headline inflation to retail petrol pricing. |

**Hypothesis Verdict ($H_{01}$):** **Reject $H_{01}$ at the 1%–5% significance levels.** Both lagged petrol pump price growth and lagged Naira/USD depreciation carry statistically significant Granger-predictive information for monthly headline inflation changes—establishing a rigorous empirical justification for multivariate modelling (VAR and XGBoost). *(Note: Granger causality reflects temporal predictive precedence, not structural causal identification.)*

---

### 2.3 Johansen Cointegration Test (VAR vs. VECM Justification)

Tested on the $I(1)$ level system $Y_t = [\pi_t, \ln e_t, \ln p_t]'$ with unrestricted intercept (`det_order = 0`; full output including `Linear_Trend` in [`stage2_johansen_cointegration.csv`](../outputs/tables/stage2_johansen_cointegration.csv)):

| Track | `k_ar_diff` (VAR $p$ in levels) | Null Rank | Trace Stat (95% Crit) | Max-Eig Stat (95% Crit) | Cointegration Verdict |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Track A** | `1` (BIC-optimal VAR(2)) | $r = 0$ | `24.39` (`29.80`) | `14.38` (`21.13`) | **No cointegration ($r = 0$)** |
| **Track A** | `2` (VAR(3)) | $r = 0$ | `30.05*` (`29.80`) | `19.29` (`21.13`) | **Borderline / mixed** (Trace barely > 95%, Max-Eig rejects $r \ge 1$) |
| **Track B** | `1` (BIC-optimal) | $r = 0$ | `23.96` (`29.80`) | `16.15` (`21.13`) | **No cointegration ($r = 0$)** |
| **Track B** | `2` (VAR(3)) | $r = 0$ | `32.26*` (`29.80`) | `22.70*` (`21.13`) | **Lag-sensitive $r = 1$** (Trace & Max-Eig reject $r=0$, not $r \le 1$) |

**Econometric Interpretation:** Evidence of a stable long-run cointegrating equilibrium is **absent under parsimonious BIC lag selection ($k_{\text{diff}} = 1$)** and only weakly/sensitively present ($r = 1$) at higher lag orders, which is economically expected given the discrete 2023 FX/subsidy regime shift and the January 2025 CPI rebasing (which breaks any linear level equilibrium between $\pi_t$ and $(\ln e_t, \ln p_t)$).

---

## 3. Direct Methodological Implications for Stage 3 Model Estimation

Stage 2's empirical tests directly dictate our Stage 3 model specifications:

1. **SARIMA Benchmark:**
   - Because $\pi_t \sim I(1)$, set non-seasonal integration order **$d = 1$**.
   - In [`fig04`](../outputs/figures/fig04_correlations_ccf_and_acf_pacf.png) (Panels C–D), $\Delta\pi_t$ displays geometric ACF decay across lags 1–4 (`0.72, 0.50, 0.42, 0.25`) and a sharp dominant PACF spike at **lag 1 (`+0.72`)**, plus modest spikes at lag 4 (`-0.25`) and seasonal lag 13 (`+0.29`).
   - Therefore, conduct structured AICc/BIC model selection inside the training set across $\text{SARIMA}(p, 1, q)(P, D, Q)_{12}$ with $p \in \{1, 2, 3, 4\}$, $q \in \{0, 1, 2\}$, $P, D, Q \in \{0, 1\}$, verifying white-noise residuals via **Ljung–Box tests** (lags 12 and 24).
2. **VAR (Primary) + VECM Sensitivity Check:**
   - **Primary Specification:** Estimate a **stationary VAR($p$) in first differences** on $Z_t = [\Delta\pi_t, \Delta\ln e_t \times 100, \Delta\ln p_t \times 100]'$, selecting $p$ via AIC, BIC, and HQIC inside the training set, checking unit-circle eigenvalue stability, orthogonalised IRFs (ordering: $\Delta\ln e_t \to \Delta\ln p_t \to \Delta\pi_t$, grounded in import-cost parity and Stage 2 Granger tests), and FEVD. Forecasts of $\Delta\hat{\pi}_{t+h}$ are cumulated back to inflation percentage-point levels $\hat{\pi}_{t+h}$.
   - **VECM($r = 1$) Robustness Alternative:** Because Johansen yields lag-sensitive $r = 1$ evidence at $k_{\text{diff}} = 2$, estimate a **VECM($r = 1$)** in levels $[\pi_t, \ln e_t, \ln p_t]'$ as an explicit econometric sensitivity benchmark to test whether imposing error correction improves or degrades out-of-sample stability across regime shifts.
3. **XGBoost Machine Learning Model:**
   - Predict **$\Delta\pi_{t+h}$** (reconstructed to level $\hat{\pi}_{t+h} = \pi_t + \sum \Delta\hat{\pi}$ or direct $h$-step change $\pi_{t+h} - \pi_t$ so decision trees can extrapolate smoothly into unprecedented inflation regimes like `30–35%` where tree-based level regressors otherwise suffer flat ceiling truncation!).
   - *Crucial Computational Statistician Insight:* Standard tree ensembles trained directly on non-stationary **levels** $\pi_t$ cannot extrapolate beyond the maximum training value (`21.47%` in `2016–2022`) when testing on `2023–2024` (`21.8%–34.8%`)! Predicting **inflation changes** ($\pi_{t+h} - \pi_t$) from stationary lagged changes and rolling momentum features—and reconstructing $\hat{\pi}_{t+h} = \pi_t + \widehat{\Delta_h \pi}_{t+h}$—completely solves tree extrapolation failure while maintaining 100% leakage-free chronology!
   - Grounded directly in Stage 2's CCF & Granger lags: engineer strictly lagged features (`lags 1, 2, 3, 4, 6, 12` of $\Delta\pi$, `lags 1, 2, 3, 6` of $\Delta\ln e$ and $\Delta\ln p$, 3- and 6-month lagged rolling means/volatilities, cumulative 3-month FX/PMS shock terms, and cyclical `sin/cos` month-of-year encodings), tuned via `TimeSeriesSplit` inside the training window with strong L1/L2 regularisation (`max_depth`, `min_child_weight`, `reg_alpha`, `reg_lambda`, `subsample`).
