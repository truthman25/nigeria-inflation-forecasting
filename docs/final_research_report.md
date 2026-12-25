# Comparative Forecasting of Headline Inflation in Nigeria Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models: Evaluating the Predictive Contribution of Exchange Rates and Petrol Pump Prices

---

## Executive Abstract

This study investigates whether incorporating monthly Naira/US Dollar exchange rates and Nigerian retail petrol (Premium Motor Spirit, PMS) pump prices improves the out-of-sample forecasting accuracy of Nigeria's headline inflation relative to a conventional univariate SARIMA benchmark. Constructing an audited, 100% primary-source monthly dataset from the Central Bank of Nigeria (CBN) and National Bureau of Statistics (NBS) spanning **January 2016 to May 2026 ($T = 125$ consecutive months, zero missing or imputed values)**, the analysis systematically compares three methodological paradigms: (i) a Box–Jenkins **$\text{SARIMA}(2,1,2)(0,0,1)_{12}$** benchmark; (ii) a stationary multivariate **$\text{VAR}(1)$** system (alongside a cointegrated **$\text{VECM}(r=1)$** robustness check); and (iii) a leakage-free, difference-target **XGBoost** regression model (supplemented by a **Univariate XGBoost ablation** and a **Random Forest** robustness check). To rigorously account for the **January 2025 NBS CPI rebasing (2024 = 100 base year)**—which induced an abrupt `−7.19 pp` single-month methodological discontinuity—expanding-window out-of-sample evaluation is conducted across both a **Consistent 2009-Base Track A (`2023-01`–`2024-12`, $h = 1, 3, 6$ months)** and a **Full-Sample Robustness Track B (`2023-01`–`2026-05`, $h = 1$ month)**.

Empirical findings establish a **clear, horizon-dependent hierarchy**:
1. **Granger-Predictive Precedence ($H_{01}$ Rejected):** Both lagged petrol price growth ($p = 0.0008\text{--}0.0012$ at lags 1–3) and lagged Naira depreciation ($p = 0.011\text{--}0.043$ at lag 1) strongly Granger-cause monthly headline inflation changes. Within the stable $\text{VAR}(1)$ system, combined exchange-rate and petrol shocks account for **25.71%** of 12-month inflation forecast error variance (invariant to Cholesky ordering), with 1-SD FX and PMS shocks raising headline inflation cumulatively by **`+0.574 pp`** and **`+0.533 pp`**, respectively.
2. **Short Horizon ($h = 1$ month, Track A):** All models significantly beat the Naive Random Walk (`HLN-DM p ≤ 0.019`). **$\text{VAR}(1)$** (`RMSE = 0.5564 pp`, `MAPE = 1.487%`) and **$\text{SARIMA}(2,1,2)(0,0,1)_{12}$** (`RMSE = 0.5573 pp`, `MAE = 0.4359 pp`) are statistically indistinguishable (`HLN-DM = -0.013, p = 0.990`), outperforming higher-variance tree ensembles at 1-step ahead.
3. **Medium Horizons ($h = 3$ and $h = 6$ months, Track A):** Incorporating exchange rates and petrol prices yields substantial gains precisely over the 3–6 month cost-push transmission window. At **$h = 3$**, **$\text{VAR}(1)$** ranks #1 (`RMSE = 1.8792`, `MAE = 1.5335`, `-8.5%` MAE vs. SARIMA) and significantly outperforms $\text{VECM}$ (`HLN-DM = -2.325, p = 0.029`). At **$h = 6$**, **XGBoost-Multivariate** dominates (`RMSE = 2.8745`, `MAE = 2.4313`, `-19.8%` RMSE and `-31.1%` error dispersion vs. SARIMA; Random Forest confirms at `RMSE = 2.6776`). Critically, controlled ablation confirms that **XGBoost-Multivariate significantly beats XGBoost-Univariate** at both $h = 3$ (`HLN-DM = -2.045, one-sided p = 0.026`) and $h = 6$ (`HLN-DM = -2.482, two-sided p = 0.021`; $L_1$ `p = 0.001`).
4. **Structural-Break Robustness (Track B, `2023-01`–`2026-05`):** Across the post-2025 CPI rebasing turbulence, **$\text{VAR}(1)$** achieves the lowest overall error (`MAE = 0.7998`, `RMSE = 1.4422`, `-20.3%` RMSE vs. SARIMA), while **XGBoost-Multivariate** exhibits the highest post-break stability (`2025M2–2026M5` `RMSE = 1.1191`, `MaxAE = 2.21 pp` vs. `SARIMA 7.19 pp`).

---

## 1. Refined Research Title

> **Comparative Forecasting of Headline Inflation in Nigeria Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models: Evaluating the Predictive Contribution of Exchange Rates and Petrol Pump Prices**

---

## 2. Research Background and Problem Statement

Persistent and volatile inflation erodes household purchasing power, complicates monetary policy transmission, and elevates macroeconomic uncertainty across Nigeria. Between January 2003 and November 2026, official monthly All-Items Year-on-Year headline inflation averaged `14.5%`, yet entered a historically severe cost-push regime following Nigeria's twin macroeconomic reforms of mid-2023. Following the May 29, 2023 removal of the federal petrol subsidy and the June 14, 2023 unification of Central Bank of Nigeria (CBN) foreign exchange windows, official NGN/USD rates rose from `₦460.70/USD` (May 2023) to `₦1,670.28/USD` (November 2024), while national average retail petrol (PMS) pump prices surged `+129.2%` in June 2023 alone (`₦238.11 → ₦545.83/L`) before reaching `₦1,214.17/L` in November 2024 and `₦1,596.25/L` in May 2026. Headline inflation climbed correspondingly from `22.41%` (May 2023) to a peak of `34.80%` (December 2024), prior to an abrupt methodological re-anchoring to `27.61%` in January 2025 (`−7.19 pp`) under the National Bureau of Statistics (NBS) **2024 = 100 CPI rebasing**.

Building on an earlier undergraduate study that modelled Nigeria's inflation univariately using SARIMA, this study addresses a central empirical and methodological problem: **univariate Box–Jenkins models exploit inflation's autoregressive persistence and seasonal structure, but are structurally blind to exogenous exchange-rate depreciations and energy price shocks until they have already materialised in CPI releases.** Conversely, expanding to multivariate econometric (VAR/VECM) or nonlinear machine learning (XGBoost) frameworks introduces parameter proliferation and overfitting risks on moderate monthly macroeconomic samples ($T \approx 100\text{--}125$), especially across severe structural breaks. Rigorous, leakage-free comparative evidence is therefore required to determine whether—and at which forecast horizons—incorporating exchange rates and petrol prices improves predictive accuracy and stability in Nigeria.

---

## 3. Research Aim, Objectives, and Research Questions

### Aim
To rigorously assess whether incorporating monthly Naira/USD exchange rates and Nigerian petrol pump prices improves out-of-sample forecasting accuracy for Nigeria's headline inflation relative to a univariate SARIMA benchmark, comparing linear multivariate econometrics (VAR/VECM) and nonlinear machine learning (XGBoost) under a strictly chronological evaluation framework.

### Specific Objectives
1. Acquire, cross-verify, and document a complete, primary-source monthly dataset of Nigerian headline inflation, official NGN/USD exchange rates, and national retail petrol pump prices from CBN and NBS portals.
2. Characterise trends, seasonality, volatility clustering, outliers, correlations, unit-root/structural-break properties (ADF, PP, KPSS, Zivot–Andrews), Granger causality, and Johansen cointegration.
3. Estimate and validate a parsimonious univariate **SARIMA** benchmark with complete residual adequacy diagnostics.
4. Construct and estimate a multivariate **VAR** system (plus a **VECM** robustness check) examining lag selection, eigenvalue stability, block exogeneity, Impulse Response Functions (IRFs), and Forecast Error Variance Decomposition (FEVD).
5. Implement and chronologically tune a leakage-free **XGBoost** model (with univariate XGBoost ablation and Random Forest check), evaluating both split-gain and out-of-sample permutation feature importance.
6. Compare out-of-sample accuracy (MAE, RMSE, MAPE, MASE), regime stability, and statistical significance via Harvey–Leybourne–Newbold (HLN) modified Diebold–Mariano tests across horizons ($h = 1, 3, 6$) and across the 2025 CPI rebasing break.

### Central Research Questions
- **RQ1:** What are the stationarity, structural-break, Granger-predictive, and cointegration properties linking Nigeria's headline inflation, Naira/USD exchange rate, and petrol pump price?
- **RQ2:** Does incorporating exchange rates and petrol pump prices improve out-of-sample inflation forecasting accuracy relative to univariate SARIMA?
- **RQ3:** Between multivariate VAR/VECM and nonlinear XGBoost, which model family achieves superior accuracy and stability across short ($h=1$) and medium ($h=3, 6$) horizons?
- **RQ4:** How do Nigeria's 2023 exchange-rate/fuel reforms and January 2025 CPI rebasing impact relative model performance and policy utility?

---

## 4. Testable Research Hypotheses

- **$H_{01}$ (Predictive Causality):** Lagged changes in Naira/USD exchange rates and petrol pump prices do not Granger-cause monthly headline inflation changes in Nigeria. *(Alternative $H_{11}$: At least one predictor Granger-causes headline inflation changes.)*
- **$H_{02}$ (Predictive Value of Exogenous Predictors):** Multivariate models incorporating exchange rates and petrol prices (VAR/VECM, XGBoost-Multivariate) do not achieve significantly lower out-of-sample forecast loss than univariate benchmarks (SARIMA and XGBoost-Univariate), i.e., $\mathbb{E}[L(e_{\text{multi},t}) - L(e_{\text{uni},t})] \ge 0$. *(Alternative $H_{12}$: $\mathbb{E}[d_t] < 0$.)*
- **$H_{03}$ (Linear Econometrics vs. Nonlinear ML):** Out-of-sample forecast loss does not differ significantly between multivariate VAR and nonlinear XGBoost ($\mathbb{E}[L(e_{\text{XGB},t}) - L(e_{\text{VAR},t})] = 0$). *(Alternative $H_{13}$: $\mathbb{E}[d_t] \neq 0$.)*

---

## 5. Literature Review and Theoretical Justification

### 5.1 Theoretical Transmission Channels
Open-economy inflation models emphasise two structural cost-push mechanisms relevant to import-dependent emerging economies:
1. **Exchange Rate Pass-Through (ERPT):** Nominal currency depreciation increases the local-currency price of imported consumer goods and intermediate industrial inputs (Goldberg & Knetter, 1997). Taylor (2000) demonstrated that ERPT is higher and more persistent in high-inflation, weaker-anchor environments because firms perceive cost shocks as permanent rather than transitory.
2. **Energy Cost-Push & Second-Round Amplification:** Retail petrol (PMS) enters Nigeria's CPI both directly (transport and energy divisions) and indirectly through inter-state agricultural haulage, informal power generation, and wholesale distribution margins. Because Nigeria historically imported refined fuel while pegging or subsidising pump prices, currency depreciation and subsidy reforms interact nonlinearly to shift economy-wide price expectations.

### 5.2 Empirical Progression: SARIMA → VAR/VECM → Machine Learning
- **Univariate SARIMA Benchmarks in Nigeria:** Following the Box–Jenkins methodology (Box, Jenkins, Reinsel, & Ljung, 2015), Central Bank of Nigeria researchers established SARIMA as an authoritative short-term benchmark. Adebiyi et al. (2010) and Doguwa & Alade (2013) demonstrated that while pure SARIMA excels for core and food sub-indices, incorporating exogenous cost-push variables (including petrol pump prices) improves headline inflation forecasts over short-to-medium horizons.
- **Multivariate VAR & Cointegration Frameworks:** Sims (1980) introduced unrestricted VAR systems to model joint macroeconomic dynamics without arbitrary exclusion restrictions, while Johansen (1988) provided maximum-likelihood cointegration tests for $I(1)$ systems. Prior Nigerian VAR/ARDL studies consistently document incomplete but economically substantial ERPT and positive petrol-price pass-through, though structural breaks frequently destabilise linear long-run level equilibria—highlighting the importance of empirically testing VECM against stationary differenced VARs out-of-sample.
- **Machine Learning for Inflation Forecasting:** Medeiros et al. (2021, *JBES*) demonstrated in a landmark U.S. evaluation that tree-based machine learning ensembles (notably Random Forests and gradient boosting) outperform linear econometric benchmarks by capturing nonlinearities and threshold interactions across macroeconomic predictors. **XGBoost** (Chen & Guestrin, 2016) adds explicit $L_1$/$L_2$ leaf-weight regularisation and shrinkage, helping prevent overfitting in moderate-sample macroeconomic settings.
- **Rigorous Forecast Comparison:** Hyndman & Koehler (2006) established **MASE** as a scale-free accuracy standard alongside MAE, RMSE, and MAPE, while Diebold & Mariano (1995) and Harvey, Leybourne, & Newbold (1997) provide formal finite-sample hypothesis tests for equal predictive accuracy.

---

## 6. Detailed Computational Methodology

### 6.1 Programming Language & Reproducibility Protocol
**Python 3.14.3** (isolated `.venv`, pinned in [`requirements.txt`](../requirements.txt): `pandas 3.1.2`, `numpy 2.5.5`, `scipy 1.18.1`, `statsmodels 0.15.0`, `scikit-learn 1.10.0`, `xgboost 3.5.0`, `matplotlib`, `seaborn`, `openpyxl`, `requests`) was selected over R because Python is natively available in the workspace and unifies programmatic CBN/NBS API and Excel ingestion, classical state-space/VAR econometrics, and regularised gradient boosting in a single reproducible codebase with deterministic seeding (`RANDOM_SEED = 42`).

### 6.2 Primary Data Sources, Forensic Reconciliation & Transformations
All observations were acquired programmatically from official primary portals via [`src/01_acquire_data.py`](../src/01_acquire_data.py) and archived unmodified in `data/raw/`:
- **Headline Inflation (`inflation_yoy`, %):** Official All-Items YoY CPI inflation from **NBS** CPI Microdata Catalog 154 (`cpi_1New_November2026.xlsx`, Table 1) reconciled with the **CBN** Inflation API (`GetAllInflationRates`, 287 months, Jan 2003 – Nov 2026). Forensic cross-checking across all 41 overlapping months (`2023-01`–`2026-05`) confirmed exact agreement (`±0.005 pp`) for 40 months and caught **one CBN API transcription error in June 2025** (CBN repeated May 2025's `26.06%`, whereas NBS's statutory Table 1 reports **`25.29%`**). The master series uses NBS's official `25.29%` while preserving `cbn_inflation_yoy` for auditability.
- **NGN/USD Exchange Rate (`fx_usd_central_mean`, ₦/USD):** Monthly arithmetic average of daily official CBN central USD/NGN rates from **CBN** Exchange Rates API (`GetAllExchangeRates`, 6,130 daily quotes, 12–23 trading days/month; zero low-density months).
- **Petrol Pump Price (`pms_price_ngn`, ₦/Litre):** National average retail PMS price across 36 states + FCT consolidated from **66 official NBS Premium Motor Spirit Price Watch** Excel/ZIP spreadsheets (`nigerianstat.gov.ng/elibrary` and `microdata.nigerianstat.gov.ng/index.php/catalog/157`). Cross-release reconciliation verified **zero discrepancies (`max_diff < ₦0.01/L`)** across all **125 consecutive months (`2016-01` to `2026-05`)**.

**Transformations:** Guided by Stage 2 unit-root tests, FX and PMS are log-transformed ($\ln e_t, \ln p_t$) to stabilise multiplicative variance across 8×–16× regime shifts, and first-differenced ($\Delta\pi_t$, $\Delta\ln e_t \times 100$, $\Delta\ln p_t \times 100$) for stationary econometric and ML modelling. **All forecasts are reconstructed back into original headline inflation percentage-point levels ($\hat{\pi}_{t+h}$)** for strictly apples-to-apples comparison.

### 6.3 Dual-Track Chronological Evaluation & Leakage Prevention
Random train–test splitting is strictly prohibited. All models are evaluated via **expanding-window (recursive) forecasting** where, to forecast target month $T$ at horizon $h$, models are estimated strictly on observations available at or before origin $t = T - h$:
- **Track A (Primary, Consistent 2009-Base CPI: `2016-01`–`2024-12`, $T = 108$):** Initial training window `2016-01`–`2022-12` ($n = 84$); recursive test window **`2023-01`–`2024-12` ($n_{\text{test}} = 24$)** evaluated across **$h = 1, 3, 6$ months**.
- **Track B (Full-Sample Robustness Through May 2026: `2016-01`–`2026-05`, $T = 125$):** Recursive test window **`2023-01`–`2026-05` ($n_{\text{test}} = 41$)** at $h = 1$, testing unadjusted models and break-aware variants with a public methodological indicator (`D_rebase_2025 = 1` for $t \ge \text{2025-01}$), plus sub-regime splits isolating the January 2025 rebasing shock.
- **Solving Tree Extrapolation Failure in XGBoost:** Because decision trees cannot extrapolate beyond maximum training values (`21.47%` in `2016–2022`) when forecasting the `2023–2024` surge (`21.8%–34.8%`), XGBoost predicts direct $h$-step inflation changes $y_{t+h}^{(h)} = \pi_{t+h} - \pi_t$ from strictly lagged causal features ($\le t$) and reconstructs $\hat{\pi}_{t+h} = \pi_t + \hat{y}_{t+h}^{(h)}$. Hyperparameters are tuned **once inside the initial training set (`≤ 2022-12`)** using chronological 5-fold `TimeSeriesSplit` (`tree_method="exact"`).

---

## 7. Complete Python Implementation

The full, modular, executable Python implementation is organised across six reproducible pipeline stages (plus a one-command runner [`run_all.py`](../run_all.py)):

1. [`src/01_acquire_data.py`](../src/01_acquire_data.py) — Programmatic CBN API & NBS CPI/PMS ingestion, cross-release validation, reconciliation, and audit JSON generation.
2. [`src/02_eda_and_stat_tests.py`](../src/02_eda_and_stat_tests.py) — Descriptive statistics, Jarque–Bera, outlier audit, correlations/CCF, ADF, exact Phillips–Perron $Z_\tau$, KPSS, Zivot–Andrews, Granger causality, Johansen cointegration, and Figures 1–4.
3. [`src/03_sarima_model.py`](../src/03_sarima_model.py) — Training-only AICc/BIC SARIMA grid search, Ljung–Box/ARCH-LM diagnostics, Figure 5, and recursive Track A ($h=1,3,6$) & Track B ($h=1$) forecasts.
4. [`src/04_var_vecm_models.py`](../src/04_var_vecm_models.py) — VAR lag selection, stability roots, block exogeneity Wald tests, orthogonalised IRFs & FEVD (with Cholesky ordering sensitivity), Figure 6, and recursive VAR & VECM($r=1$) forecasts.
5. [`src/05_xgboost_model.py`](../src/05_xgboost_model.py) — Causal feature engineering, 5-fold `TimeSeriesSplit` tuning (`tree_method="exact"`), recursive XGBoost-Multivariate, XGBoost-Univariate ablation, Random Forest check, Gain + Permutation importance, and Figure 7.
6. [`src/06_evaluation_and_plots.py`](../src/06_evaluation_and_plots.py) — Unified MAE/RMSE/MAPE/MASE computation, sub-regime stability tables, Harvey–Leybourne–Newbold (1997) modified Diebold–Mariano tests ($L_2$ & $L_1$), and Figures 8–9.

---

## 8. Descriptive Statistics and Exploratory Visualisations

### Table 1: Distributional Summary Across Evaluation Tracks and Macroeconomic Regimes

| Sample / Regime | $N$ | Inflation YoY Mean (SD) | Official FX Mean (SD) | PMS Price Mean (SD) | $\Delta\pi_t$ Mean (SD) [JB $p$] | $\Delta\ln e_t$ (%) Mean (SD) | $\Delta\ln p_t$ (%) Mean (SD) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Track A (Consistent 2009-Base: 2016–2024)** | 108 | 18.04% (6.78) | ₦496.80 (375.74) | ₦270.30 (253.77) | +0.24 pp (0.62) [`0.265`] | +1.93% (6.91) | +2.23% (9.93) |
| **Track B (Full Sample: 2016–2026M5)** | 125 | 18.44% (6.64) | ₦629.99 (486.06) | ₦391.30 (392.21) | +0.05 pp (0.99) [`<0.001`] | +1.57% (6.52) | +2.16% (9.72) |
| **Regime 1: Pre-Reform (2016M1–2023M5)** | 89 | 15.35% (3.38) | ₦342.51 (65.39) | ₦161.31 (29.09) | +0.15 pp (0.54) [`0.021`] | +0.97% (3.38) | +0.88% (5.94) |
| **Regime 2: Post-Reform Surge (2023M6–2024M12)** | 19 | 30.63% (3.82) | ₦1,219.53 (386.36) | ₦780.82 (211.78) | +0.65 pp (0.76) [`0.283`] | +6.40% (14.15) | +8.46% (18.98) |
| **Regime 3: Post-2025 Rebase (2025M1–2026M5)** | 17 | 21.00% (5.11) | ₦1,476.15 (79.53) | ₦1,160.04 (186.55) | −1.11 pp (1.85) [`<0.001`] | −0.74% (2.15) | +1.73% (8.51) |

*Full descriptive tables and outlier audit in [`stage2_descriptive_stats.csv`](../outputs/tables/stage2_descriptive_stats.csv) and [`stage2_outliers.csv`](../outputs/tables/stage2_outliers.csv).*

### Exploratory Visualisations
- **Figure 1 ([`fig01_series_levels_and_regimes.png`](../outputs/figures/fig01_series_levels_and_regimes.png)):** Levels across 2016–2026 illustrating the 2016 FX float, 2020 COVID adjustment, June 2023 subsidy removal (`+129.2%` PMS) & FX unification, February 2024 NAFEM convergence (`₦1,505.6/USD`), and the shaded post-January 2025 rebased CPI regime.
- **Figure 2 ([`fig02_changes_and_rolling_volatility.png`](../outputs/figures/fig02_changes_and_rolling_volatility.png)):** Monthly log-changes and 12-month rolling SDs highlighting acute volatility clustering (FX rolling SD peaking `>17%`, PMS `>24%`, inflation change SD spiking `>2.3 pp` post-rebasing).
- **Figure 3 ([`fig03_inflation_stl_and_seasonality.png`](../outputs/figures/fig03_inflation_stl_and_seasonality.png)):** STL decomposition confirming trend dominance with moderate 12-month seasonal modulation (`±1.5–2.0 pp`).
- **Figure 4 ([`fig04_correlations_ccf_and_acf_pacf.png`](../outputs/figures/fig04_correlations_ccf_and_acf_pacf.png)):** Contrasts spurious non-stationary level correlations ($r = 0.923\text{--}0.953$) against genuine stationary cross-correlations peaking at **lag 1 for FX ($r = +0.328, p = 0.0006$)** and **lags 1–2 for PMS ($r_1 = +0.315, r_2 = +0.330, p \le 0.001$)**, alongside ACF/PACF of $\Delta\pi_t$.

---

## 9. Statistical Test Results and Interpretations

### Table 2: Unit-Root, Stationarity & Structural-Break Tests (Constant Spec `c`)

| Track | Variable | Form | ADF ($p$) | PP $Z_\tau$ ($p$) | KPSS ($p$) | Zivot–Andrews $p$ [Break] | Order |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Track A** | `inflation_yoy` | Level | `0.964` (`0.994`) | `0.641` (`0.989`) | `1.047` (`0.010*`) | `0.987` [`2017-11`] | $I(1)$ |
| **Track A** | `ln_fx` | Level | `0.284` (`0.977`) | `0.838` (`0.992`) | `1.237` (`0.010*`) | `<0.001*` [`2023-05`] | $I(1)$ w/ break |
| **Track A** | `ln_pms` | Level | `1.283` (`0.997`) | `1.600` (`0.998`) | `1.092` (`0.010*`) | `<0.001*` [`2023-05`] | $I(1)$ w/ break |
| **Track A** | `d_infl` | 1st Diff | `-1.375` (`0.594`)† | **`-4.332` (`0.0004*`)** | **`0.320` (`0.100`)** | — | $I(0)$ |
| **Track A** | `d_ln_fx_pct` | 1st Diff | `-2.287` (`0.176`)† | **`-8.352` (`<0.0001*`)** | **`0.326` (`0.100`)** | — | $I(0)$ |
| **Track A** | `d_ln_pms_pct` | 1st Diff | **`-9.592` (`<0.0001*`)** | **`-9.575` (`<0.0001*`)** | **`0.457` (`0.053`)** | — | $I(0)$ |
| **Track B** | `d_infl` | 1st Diff | **`-6.663` (`<0.0001*`)** | **`-6.602` (`<0.0001*`)** | **`0.233` (`0.100`)** | — | $I(0)$ |
| **Track B** | `d_ln_fx_pct` | 1st Diff | `-2.389` (`0.145`)† | **`-8.952` (`<0.0001*`)** | **`0.135` (`0.100`)** | — | $I(0)$ |
| **Track B** | `d_ln_pms_pct` | 1st Diff | **`-10.046` (`<0.0001*`)** | **`-10.025` (`<0.0001*`)** | **`0.349` (`0.099`)** | — | $I(0)$ |

*†Parametric ADF selects 7–12 lags under clustered regime shocks, reducing power; nonparametric Phillips–Perron ($p \le 0.0004$) and KPSS ($p \ge 0.053$) jointly confirm $I(1)$ integration. Zivot–Andrews endogenously identifies **`2023-05`** as the exact structural break for both $\ln(\text{FX})$ and $\ln(\text{PMS})$ ($p < 0.001$).*

### Granger Causality & Johansen Cointegration Verdict
- **Pairwise Granger Causality ([`stage2_granger_causality.csv`](../outputs/tables/stage2_granger_causality.csv)):** Strongly rejects $H_{01}$. In Track A, $\Delta\ln(\text{PMS}) \to \Delta\pi$ is significant at **every lag tested** (`lag 1: F = 11.65, p = 0.0009`; `lag 2: F = 7.19, p = 0.0012`; `lag 3: F = 6.04, p = 0.0008`), and $\Delta\ln(\text{FX}) \to \Delta\pi$ is significant at `lag 1` (`F = 4.19, p = 0.043` Track A; `F = 6.70, p = 0.011` Track B) and `lag 12` (`p ≤ 0.014`). Reverse causality $\Delta\pi \to \Delta\ln(\text{PMS})$ is absent ($p > 0.10$).
- **Johansen Cointegration ([`stage2_johansen_cointegration.csv`](../outputs/tables/stage2_johansen_cointegration.csv)):** Under BIC-optimal parsimonious lag ($k_{\text{diff}} = 1$), **zero cointegrating vectors** ($r = 0$) are found in both Track A (`Trace = 24.39 < 29.80`) and Track B (`Trace = 23.96 < 29.80`). At $k_{\text{diff}} = 2$, fragile lag-sensitive rank-1 evidence appears (`Trace = 30.05` Track A, `32.26` Track B). Accordingly, a **stationary VAR in first differences** is selected as the primary econometric specification, while a **VECM($r=1$)** is retained as a direct robustness comparator.

---

## 10. Estimated SARIMA, VAR/VECM, and XGBoost Models

### 10.1 Univariate Benchmark: $\text{SARIMA}(2, 1, 2)(0, 0, 1)_{12}$
Grid search strictly inside the `2016-01`–`2022-12` training set ([`stage3_sarima_grid_search.csv`](../outputs/tables/stage3_sarima_grid_search.csv)) selected **$\text{SARIMA}(2, 1, 2)(0, 0, 1)_{12}$** (lowest $\text{AICc} = 50.689$, lowest $\text{BIC} = 64.097$ among adequate models):
- **Training Estimates (`2016–2022`):** All five parameters highly significant (`ar.L1 = +1.541`, `ar.L2 = -0.675`, `ma.L1 = -0.963`, `ma.L2 = +0.518`, `ma.S.L12 = -0.490`, all $p \le 0.00044$; $\hat{\sigma}^2 = 0.0867$).
- **Diagnostic Adequacy ([`fig05_sarima_diagnostics.png`](../outputs/figures/fig05_sarima_diagnostics.png)):** Residuals are white noise across all horizons (`Ljung–Box lag 6: p = 0.514`, `lag 12: p = 0.811`, `lag 18: p = 0.856`, `lag 24: p = 0.711`) with zero ARCH-LM heteroskedasticity (`p = 0.986`). However, positive right-tail Q-Q outliers coincide precisely with unmodelled fuel/FX shock months (`2016`, `2023-06`, `2024-09`), raising residual variance $\hat{\sigma}^2$ by `+41%` (`0.0867 → 0.1226`) when extended through 2024.

### 10.2 Multivariate Econometric Model: $\text{VAR}(1)$ & $\text{VECM}(r=1)$
All four criteria (AIC, BIC, HQIC, FPE) unanimously selected **$\text{VAR}(1)$** on the `2016–2022` training set (`BIC=1, HQIC=1` on Track A as well; [`stage3_var_lag_selection.csv`](../outputs/tables/stage3_var_lag_selection.csv)):
- **Stability:** Strictly stable; maximum companion-matrix eigenvalue modulus = **`0.7138 < 1.0`**.
- **Inflation Equation (`Track A`, [`stage3_var_inflation_equation.csv`](../outputs/tables/stage3_var_inflation_equation.csv)):**
  $$\Delta\hat{\pi}_t = 0.0213 + \underset{(t=10.82,\;p<0.001)}{0.6776\,\Delta\pi_{t-1}} + \underset{(t=2.92,\;p=0.0035)}{0.01154\,\Delta\ln p_{t-1}(\%)} + \underset{(t=1.16,\;p=0.247)}{0.00681\,\Delta\ln e_{t-1}(\%)}$$
- **Multivariate Block Exogeneity Wald Tests ([`stage3_var_granger_block_exogeneity.csv`](../outputs/tables/stage3_var_granger_block_exogeneity.csv)):** Joint exclusion of FX and PMS is strongly rejected ($F(2, 306) = 6.515, \mathbf{p = 0.0017}$); direct conditional PMS pass-through is highly significant ($F = 8.538, \mathbf{p = 0.0037}$), while FX exerts both direct effects and indirect transmission via domestic petrol import parity ($\text{Corr}(\Delta\ln e, \Delta\ln p) = +0.323, p = 0.0007$). Reverse block exogeneity from inflation to FX ($p = 0.381$) and PMS ($p = 0.376$) is rejected.
- **IRF & FEVD ([`fig06_var_irf_and_fevd.png`](../outputs/figures/fig06_var_irf_and_fevd.png), [`stage3_var_fevd.csv`](../outputs/tables/stage3_var_fevd.csv)):** A 1-SD FX shock raises headline inflation significantly across months 0–4, peaking at `+0.143 pp` in month 1 and reaching **`+0.574 pp` cumulatively** over 12 months; a 1-SD PMS shock peaks at `+0.135 pp` in month 1 and reaches **`+0.533 pp` cumulatively**. Combined FX + PMS shocks explain **`6.29%`** of inflation variance at $h = 1$, rising rapidly to **`23.09%`** at $h = 3$, **`25.42%`** at $h = 6$, and **`25.71%`** at $h = 12$—**100% invariant to Cholesky ordering** (`FX 13.78% + PMS 11.93%` under FX-first vs. `PMS 19.65% + FX 6.06%` under PMS-first).

### 10.3 Machine Learning Model: XGBoost (Multivariate, Univariate Ablation, & Random Forest)
Chronological 5-fold `TimeSeriesSplit` tuning inside `2016–2022` selected strongly regularised, shallow trees (`max_depth = 2–3`, `learning_rate = 0.03`, `n_estimators = 60`, `min_child_weight = 3–5`, `reg_alpha = 0.1–1.0`, `reg_lambda = 2.0–5.0`; [`stage3_xgboost_hyperparameters.json`](../outputs/tables/stage3_xgboost_hyperparameters.json)):
- **Feature Importance ([`fig07_xgboost_feature_importance.png`](../outputs/figures/fig07_xgboost_feature_importance.png), [`stage3_xgboost_feature_importance.csv`](../outputs/tables/stage3_xgboost_feature_importance.csv)):** Across total split Gain, **Inflation History accounts for `51.6%`** (`Δ Inflation Lag 1 = 20.1%`, `3m Rolling Mean = 8.5%`, `Lag 2 = 7.3%`), **Exchange Rate features contribute `24.3%`** (`Δ ln(FX) Lag 2 = 6.4%`, `6m Rolling Volatility = 5.3%`, `6m Cumulative Depreciation = 5.2%`), **Petrol Price features contribute `20.3%`** (`6m Rolling Volatility = 5.8%`, `6m Cumulative Growth = 5.4%`, `3m Cumulative Growth = 3.4%`), **Seasonality `2.1%`**, and **FX × PMS 3m Interaction `1.7%`**. Combined FX + PMS features therefore supply **`46.3%`** of tree-splitting gain! Out-of-sample permutation importance at $h = 1$ confirms that `Δ Inflation (Lag 1)` dominates 1-month-ahead accuracy (`+0.090 pp` RMSE impact), explaining why linear autoregressive models match or edge XGBoost at $h = 1$ whereas cumulative FX/PMS features pay off dramatically at $h = 3$ and $h = 6$.

---

## 11. Comparative Out-of-Sample Forecasting Results

### Table 3: Track A — Consistent 2009-Base CPI Out-of-Sample Performance (`2023-01`–`2024-12`, $n = 24$, In-Sample Naive Scale = `0.4087 pp`)

| Horizon | Model | MAE (pp) | RMSE (pp) | MAPE (%) | MASE | Error SD (pp) | Dir. Acc. (%) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **$h = 1$** | Naive Random Walk | 0.7308 | 0.8860 | 2.511 | 1.788 | 0.7007 | — |
| **$h = 1$** | **SARIMA(2,1,2)(0,0,1)₁₂** | **0.4359** | 0.5573 | 1.534 | **1.067** | **0.5580** | **87.5%** |
| **$h = 1$** | **VAR(1) (FX + PMS)** | 0.4368 | **0.5564** | **1.487** | 1.069 | 0.5666 | **87.5%** |
| **$h = 1$** | VECM($r=1$) Robustness | 0.4936 | 0.6029 | 1.688 | 1.208 | 0.6032 | 75.0% |
| **$h = 1$** | XGBoost-Multivariate | 0.5353 | 0.6909 | 1.826 | 1.310 | 0.6780 | 79.2% |
| **$h = 1$** | XGBoost-Univariate (Ablation) | 0.4929 | 0.6081 | 1.677 | 1.206 | 0.5910 | 79.2% |
| **$h = 1$** | Random Forest-Multivariate | 0.5200 | 0.6456 | 1.775 | 1.273 | 0.6502 | **87.5%** |
| **$h = 3$** | Naive Random Walk | 1.9392 | 2.3050 | 6.595 | 4.745 | 1.6537 | — |
| **$h = 3$** | SARIMA(2,1,2)(0,0,1)₁₂ | 1.6767 | 1.9898 | 5.804 | 4.103 | 1.9071 | 62.5% |
| **$h = 3$** | **VAR(1) (FX + PMS)** | **1.5335** | **1.8792** | **5.103** | **3.752** | **1.8734** | 75.0% |
| **$h = 3$** | VECM($r=1$) Robustness | 1.8009 | 2.1409 | 6.056 | 4.407 | 2.0210 | 62.5% |
| **$h = 3$** | XGBoost-Multivariate | 1.5612 | 1.9381 | 5.247 | 3.820 | 1.8863 | **79.2%** |
| **$h = 3$** | XGBoost-Univariate (Ablation) | 1.7251 | 2.1305 | 5.743 | 4.221 | 2.0039 | 75.0% |
| **$h = 3$** | Random Forest-Multivariate | 1.6148 | 1.9972 | 5.428 | 3.951 | 1.9826 | 75.0% |
| **$h = 6$** | Naive Random Walk | 3.2375 | 3.9655 | 11.107 | 7.922 | 2.3982 | — |
| **$h = 6$** | SARIMA(2,1,2)(0,0,1)₁₂ | 3.0106 | 3.5833 | 10.713 | 7.367 | 3.2540 | 54.2% |
| **$h = 6$** | VAR(1) (FX + PMS) | 2.4648 | 3.2592 | 8.332 | 6.031 | 3.2308 | **91.7%** |
| **$h = 6$** | VECM($r=1$) Robustness | 3.3015 | 3.9924 | 11.221 | 8.079 | 3.6180 | 75.0% |
| **$h = 6$** | **XGBoost-Multivariate** | **2.4313** | **2.8745** | **8.255** | **5.949** | **2.2425** | 87.5% |
| **$h = 6$** | XGBoost-Univariate (Ablation) | 2.8195 | 3.2174 | 9.622 | 6.899 | 2.4307 | 87.5% |
| **$h = 6$** | *Random Forest-Multi (ML Check)* | *2.4120* | *2.6776* | *8.218* | *5.902* | *2.3975* | *87.5%* |

### Table 4: Track B — Full-Sample Robustness Across the 2025 CPI Rebasing (`2023-01`–`2026-05`, $h = 1$, $n = 41$) & Sub-Regime Stability

| Model | Full Track B (`n=41`) MAE | Full Track B (`n=41`) RMSE | Full Track B MAPE (%) | Peak Surge (`23M6–24M12`, `n=19`) RMSE | Post-Rebase Excl. Jan 2025 (`25M2–26M5`, `n=16`) RMSE [MaxAE] |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Naive Random Walk | 0.9832 | 1.5199 | 3.985 | 0.9872 | 1.2294 [`2.18`] |
| SARIMA(2,1,2)(0,0,1)₁₂ | 0.9814 | 1.8088 | 4.131 | 0.6086 | 2.2226 [`7.19`] |
| **VAR(1) (FX + PMS)** | **0.7998** | **1.4422** | **3.249** | **0.5986** | 1.2488 [`3.30`] |
| VECM($r=1$) | 0.9291 | 1.6320 | 3.758 | 0.6570 | 1.7385 [`4.57`] |
| **XGBoost-Multivariate** | 0.8758 | 1.4514 | 3.717 | 0.7589 | **1.1191 [`2.21`]** |
| XGBoost-Univariate | 0.8408 | 1.4598 | 3.519 | 0.6645 | 1.1612 [`2.46`] |
| SARIMAX (+2025 Rebase Dummy) | 0.9228 | 1.7646 | 3.751 | — | — |
| XGBoost-Multi (+2025 Rebase Dummy) | 0.8696 | 1.4531 | 3.699 | — | — |

### Table 5: Key Harvey–Leybourne–Newbold (1997) Modified Diebold–Mariano Tests (Negative Stat = Model 1 More Accurate)

| Track & Horizon | Pairwise Comparison (Model 1 vs. Model 2) | $L_2$ HLN-DM ($p$ two-sided / one-sided) | $L_1$ HLN-DM ($p$ two-sided / one-sided) | Statistical Verdict |
| :--- | :--- | :---: | :---: | :--- |
| Track A, $h=1$ | VAR(1) vs. Naive RW | **`-2.528` (`0.019**` / `0.009`)** | **`-3.006` (`0.006***` / `0.003`)** | VAR significantly beats Naive |
| Track A, $h=1$ | SARIMA vs. Naive RW | **`-2.591` (`0.016**` / `0.008`)** | **`-2.933` (`0.008***` / `0.004`)** | SARIMA significantly beats Naive |
| Track A, $h=1$ | XGBoost-Multi vs. Naive RW | **`-2.616` (`0.015**` / `0.008`)** | **`-2.766` (`0.011**` / `0.006`)** | XGBoost significantly beats Naive |
| Track A, $h=1$ | VAR(1) vs. SARIMA | `-0.013` (`0.990` / `0.495`) | `+0.015` (`0.988` / `0.506`) | Statistically tied at $h=1$ |
| Track A, $h=3$ | **VAR(1) vs. VECM($r=1$)** | **`-2.325` (`0.029**` / `0.015`)** | **`-2.450` (`0.022**` / `0.011`)** | **VAR significantly beats VECM** |
| Track A, $h=3$ | **XGBoost-Multi vs. XGBoost-Uni** | **`-2.045` (`0.053*` / `0.026**`)** | `-1.550` (`0.135` / `0.067*`) | **FX+PMS significantly improves ML** |
| Track A, $h=6$ | **XGBoost-Multi vs. XGBoost-Uni** | **`-2.482` (`0.021**` / `0.010**`)** | **`-3.753` (`0.001***` / `0.0005`)** | **FX+PMS strongly improves ML ($p \le 0.021$)** |
| Track A, $h=6$ | XGBoost-Multi vs. SARIMA | `-1.329` (`0.197` / `0.098*`) | `-0.905` (`0.375` / `0.188`) | Large `-19.8%` RMSE drop; modest $n=24$ power |
| Track A, $h=6$ | VAR(1) vs. VECM($r=1$) | `-1.276` (`0.215` / `0.107`) | **`-2.063` (`0.051*` / `0.025**`)** | Differenced VAR beats VECM |
| Track B, $h=1$ | VAR(1) vs. SARIMA | `-1.156` (`0.255` / `0.127`) | `-1.523` (`0.136` / `0.068*`) | `-20.3%` RMSE reduction (borderline $L_1$ $p=0.068$) |
| Track B, $h=1$ | VAR(1) vs. VECM($r=1$) | `-1.506` (`0.140` / `0.070*`) | **`-1.978` (`0.055*` / `0.027**`)** | Differenced VAR more resilient across rebase |

---

## 12. Forecast Visualisations

- **Figure 8 ([`fig08_forecast_comparison_track_a.png`](../outputs/figures/fig08_forecast_comparison_track_a.png)):** Displays (A) 1-step recursive actual vs. forecast trajectories across `2023–2024`, (B) multi-horizon RMSE bars across $h = 1, 3, 6$ illustrating the clear crossover from linear parsimony at $h=1$ to VAR at $h=3$ and multivariate ML (XGBoost/RF) at $h=6$, and (C) cumulative squared forecast error trajectories over time.
- **Figure 9 ([`fig09_forecast_comparison_track_b_and_errors.png`](../outputs/figures/fig09_forecast_comparison_track_b_and_errors.png)):** Shows Track B (`2023–2026M5`) trajectories and signed monthly errors, visually isolating the unpredictable `−7.19 pp` January 2025 CPI rebasing discontinuity and revealing why SARIMA suffers a violent `+6.9 pp` rebound error in February 2025 (`MA(12)`/AR overhang) while VAR(1) and XGBoost-Multivariate re-anchor rapidly.

---

## 13. Discussion of Findings

### 13.1 Answering the Central Research Question
1. **Do exchange rates and petrol prices improve inflation forecasting in Nigeria?**  
   **Yes—decisively at medium horizons ($h = 3\text{--}6$ months) and across severe structural breaks**, though **not significantly at $h = 1$ month** during continuous regimes. At $h = 1$, headline YoY inflation's high serial persistence (`AR` inertia) makes univariate SARIMA (`RMSE = 0.557`) and $\text{VAR}(1)$ (`RMSE = 0.556`) practically tied. Once the horizon spans 3 to 6 months—matching the 1–3 month cost-push lag structure verified by Stage 2 CCF and Granger causality—models incorporating FX and PMS pull decisively ahead: $\text{VAR}(1)$ cuts 3-month MAE by `-8.5%` and 6-month MAE by `-18.1%`, while **XGBoost-Multivariate cuts 6-month RMSE by `-19.8%` vs. SARIMA** and beats its own **univariate XGBoost ablation with strong statistical significance ($p = 0.021$ in $L_2$; $p = 0.001$ in $L_1$)**!
2. **Which modelling approach performs best (Accuracy vs. Stability)?**
   - **Best Overall Short-to-Medium Econometric Performer:** **Stationary $\text{VAR}(1)$** — #1 RMSE at $h = 1$ (`0.5564`), #1 MAE & RMSE at $h = 3$ (`1.5335` / `1.8792`), #1 directional accuracy at $h = 6$ (`91.7%`), and #1 overall across Track B (`MAE = 0.7998`, `RMSE = 1.4422`).
   - **Best 6-Month Accuracy & Post-Break Stability:** **XGBoost-Multivariate** (corroborated by Random Forest) — #1 primary RMSE (`2.8745`), #1 MAE (`2.4313`), and **31% lower error dispersion (`SD = 2.24 vs 3.25`)** at $h = 6$, plus the **lowest post-rebasing RMSE (`1.1191`) and MaxAE (`2.21 pp`)** during `2025M2–2026M5`.
   - **Why $\text{VECM}(r=1)$ Underperformed:** Consistent with Stage 2's fragile Johansen results, forcing a linear long-run cointegrating relationship across the 2023 subsidy/FX regime break degraded accuracy across every horizon (`HLN-DM p = 0.029` at $h=3$ vs. $\text{VAR}(1)$).
3. **Hypothesis Verdicts ($H_{01}$–$H_{03}$):**
   - **$H_{01}$:** **Rejected** ($p \le 0.0037$ for PMS; $p \le 0.043$ bivariate FX; $p = 0.0017$ joint VAR block exogeneity).
   - **$H_{02}$:** **Partially rejected (horizon-dependent).** Fails to reject at $h=1$ (`VAR vs SARIMA p = 0.990`), but **rejected within the ML family at $h = 3$ ($p = 0.026$ one-sided) and $h = 6$ ($p = 0.021$ two-sided, $L_1\ p = 0.001$)**, with substantial economic RMSE reductions (`-19.8%` to `-20.3%`) against SARIMA at $h = 6$ and Track B (where small test-set $n = 24$ limits asymptotic DM power).
   - **$H_{03}$:** **Not rejected** in direct head-to-head DM tests between $\text{VAR}(1)$ and XGBoost-Multi ($p > 0.10$ across horizons)—indicating **complementarity rather than dominance**: linear $\text{VAR}(1)$ excels at 1–3 month horizons due to low variance, while nonlinear XGBoost excels at 6-month cumulative horizons and post-break stability.
4. **Prediction vs. Causality:** All Granger tests, VAR coefficients, and XGBoost importance scores identify **predictive precedence and dynamic covariance** conditional on the three-variable information set, **not structural causal identification** (omitted factors such as monetary aggregates $M_3$, fiscal deficits, agricultural insecurity, and global food prices also co-drive inflation).

---

## 14. Conclusion and Policy Recommendations

This study demonstrates a clear methodological progression from univariate SARIMA forecasting to multivariate econometrics (VAR/VECM) and regularised machine learning (XGBoost) on verified Nigerian macroeconomic data (`2016–2026`). Rather than a single universal winner, the empirical evidence establishes a **horizon-specific forecasting frontier** driven by Nigeria's structural cost-push dynamics.

### Practical Recommendations for Nigerian Economic Policy
1. **Adopt a Horizon-Stratified Dual Forecasting Suite at the CBN Monetary Policy Committee (MPC):** Rely on parsimonious **$\text{VAR}(1)$** (cross-checked against **SARIMA**) for 1-to-3-month inflation nowcasting and immediate policy-rate decisions, while deploying **XGBoost-Multivariate / Random Forest** (incorporating 3–6 month cumulative FX and PMS shocks) for **6-month medium-term inflation path projections** where cost-push nonlinearities dominate.
2. **Pre-Emptive Monetary Calibration Around Energy & FX Shocks:** Because orthogonalised VAR IRFs show FX and PMS pass-through peaking within **1–2 months** and accumulating to `>0.53 pp` per 1-SD shock over 12 months (explaining `25.7%` of inflation variance), monetary authorities should treat acute Naira depreciations and retail fuel adjustments as leading 1–2 quarter inflation indicators rather than waiting for headline CPI confirmation.
3. **Coordinated FX Liquidity & Domestic Refining Policy:** Stabilising NFEM exchange-rate volatility and sustaining competitive domestic refining supply (reducing FX-to-PMS import-parity transmission, $\text{Corr} = +0.323$) addresses the single largest joint non-inflationary driver of headline inflation variance.
4. **Transparent Statistical Continuity for CPI Rebasing (NBS):** Future CPI rebasings should publish a **linked back-casted historical index** simultaneously with the rebased series so policy forecasters and market participants can distinguish genuine disinflation from base-year re-anchoring discontinuities (such as January 2025's `−7.19 pp` drop).

---

## 15. Study Limitations and Suggestions for Further Research

1. **Official vs. Parallel Exchange Rates:** This study uses official CBN central USD/NGN rates for institutional credibility and continuous daily coverage; prior to June 2023 FX unification, wide official–parallel (BDC) spreads meant import pricing partially tracked parallel rates not reflected in official pegs. Future work should incorporate parallel/NFEM spread premia.
2. **January 2025 CPI Rebasing Break & Moderate Sample Size ($T = 125$):** Only 17 post-rebasing months (`2025M1–2026M5`) exist to date, limiting power for formal DM tests ($n_{\text{test}} = 24$ in Track A) and preventing separate post-rebase model training. As post-2024 CPI history lengthens, regime-switching models (Markov-Switching VAR) or Time-Varying Parameter VARs (TVP-VAR) will become feasible.
3. **Omitted Macroeconomic & Supply-Side Drivers:** Automotive Gas Oil (Diesel, AGO—critical for heavy freight and telecom/industrial power), broad money ($M_3$), CBN Monetary Policy Rate (MPR), food-supply/insecurity shocks, and international commodity indices were outside the parsimonious 3-variable scope.
4. **Methodological Extensions:** Future studies should investigate **Bayesian VARs (BVAR)** with Minnesota shrinkage, **Mixed-Data Sampling (MIDAS)** exploiting daily FX quotes directly without monthly averaging, **hybrid SARIMAX–XGBoost / VAR–XGBoost residual ensembles**, and **SHAP (SHapley Additive exPlanations)** for observation-level policy attribution during shock months.

---

## 16. Verifiable Academic References

- Adebiyi, M. A., Adenuga, A. O., Abeng, M. O., Omanukwue, P. N., & Ononugbo, M. C. (2010). *Inflation Forecasting Models for Nigeria*. Central Bank of Nigeria Occasional Paper No. 36, Research and Statistics Department, Abuja.
- Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). *Time Series Analysis: Forecasting and Control* (5th ed.). John Wiley & Sons.
- Central Bank of Nigeria (CBN). (2026). *Inflation Rates Database* (`GetAllInflationRates`) and *Daily Exchange Rates Database* (`GetAllExchangeRates`). Abuja: CBN. Retrieved December 2026 from https://www.cbn.gov.ng/
- Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '16)*, 785–794. https://doi.org/10.1145/2939672.2939785
- Dickey, D. A., & Fuller, W. A. (1979). Distribution of the Estimators for Autoregressive Time Series with a Unit Root. *Journal of the American Statistical Association*, 74(366a), 427–431. https://doi.org/10.1080/01621459.1979.10482531
- Diebold, F. X., & Mariano, R. S. (1995). Comparing Predictive Accuracy. *Journal of Business & Economic Statistics*, 13(3), 253–263. https://doi.org/10.1080/07350015.1995.10524599
- Doguwa, S. I., & Alade, S. O. (2013). Short-term Inflation Forecasting Models for Nigeria. *CBN Journal of Applied Statistics*, 4(2), 1–29. https://doi.org/10.33429/2476-8472.1290
- Goldberg, P. K., & Knetter, M. M. (1997). Goods Prices and Exchange Rates: What Have We Learned? *Journal of Economic Literature*, 35(3), 1243–1272.
- Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. *Econometrica*, 37(3), 424–438.
- Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the Equality of Prediction Mean Squared Errors. *International Journal of Forecasting*, 13(2), 281–291. https://doi.org/10.1016/S0169-2070(96)00719-4
- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting*, 22(4), 679–688.
- Johansen, S. (1988). Statistical analysis of cointegration vectors. *Journal of Economic Dynamics and Control*, 12(2–3), 231–254.
- Kwiatkowski, D., Phillips, P. C. B., Schmidt, P., & Shin, Y. (1992). Testing the null hypothesis of stationarity against the alternative of a unit root: How sure are we that economic time series have a unit root? *Journal of Econometrics*, 54(1–3), 159–178.
- Medeiros, M. C., Vasconcelos, G. F. R., Veiga, Á., & Zilberman, E. (2021). Forecasting Inflation in a Data-Rich Environment: The Benefits of Machine Learning Methods. *Journal of Business & Economic Statistics*, 39(1), 98–119.
- National Bureau of Statistics (NBS). (2026). *Consumer Price Index (CPI) Monthly Reports (Base: 2024 = 100)* [Microdata Catalog 154] and *Premium Motor Spirit (Petrol) Price Watch* [e-Library & Microdata Catalog 157]. Abuja: NBS. Retrieved December 2026 from https://nigerianstat.gov.ng/ and https://microdata.nigerianstat.gov.ng/
- Phillips, P. C. B., & Perron, P. (1988). Testing for a Unit Root in Time Series Regression. *Biometrika*, 75(2), 335–346.
- Sims, C. A. (1980). Macroeconomics and Reality. *Econometrica*, 48(1), 1–48.
- Taylor, J. B. (2000). Low inflation, pass-through, and the pricing power of firms. *European Economic Review*, 44(7), 1389–1408.
- Zivot, E., & Andrews, D. W. K. (1992). Further Evidence on the Great Crash, the Oil-Price Shock, and the Unit-Root Hypothesis. *Journal of Business & Economic Statistics*, 10(3), 251–270.
