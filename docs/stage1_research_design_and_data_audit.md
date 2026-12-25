# Stage 1: Research Design, Data Acquisition, and Preprocessing Protocol

**Status:** Stage 1 Completed (Empirical data acquired and audited; **model estimation deferred until Stage 1 design and preprocessing choices are confirmed**, per systematic workflow).

---

## 1. Refined Research Title

> **Comparative Forecasting of Headline Inflation in Nigeria Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models: Evaluating the Predictive Contribution of Exchange Rates and Petrol Pump Prices**

*Rationale for refinement:* Replacing "Inflation" with "Headline Inflation" specifies the exact target indicator (All-Items Year-on-Year CPI inflation), and framing the subtitle around "Evaluating the Predictive Contribution" maintains strict epistemological separation between **out-of-sample predictive accuracy** and **structural causal inference**.

---

## 2. Research Background and Problem Statement

Persistent and volatile inflation remains one of Nigeria's most consequential macroeconomic policy challenges. Between January 2003 and November 2026, Nigeria's monthly headline inflation averaged **14.5%** overall, but experienced a dramatic structural surge after May 2023—rising from **22.41%** in May 2023 to a three-decade peak of **34.80%** in December 2024 before moderating following the National Bureau of Statistics (NBS) January 2025 Consumer Price Index (CPI) rebasing (2024 = 100 base year) and tightening monetary policy.

Conventional univariate time-series models such as Seasonal Autoregressive Integrated Moving Average (SARIMA) have long served as the operational baseline for short-term inflation forecasting in Nigeria (Adebiyi et al., 2010; Doguwa & Alade, 2013). While SARIMA models capture autoregressive persistence and monthly seasonal patterns parsimoniously, they rely exclusively on inflation's own history. In a small, import-dependent, oil-exporting economy like Nigeria, inflation dynamics are heavily exposed to two external and cost-push transmission channels:

1. **Exchange Rate Pass-Through (ERPT):** Because Nigeria imports a large share of refined petroleum products, industrial raw materials, machinery, and processed foods, Naira depreciations directly raise landed import costs and feed rapidly into domestic retail prices. Official CBN NGN/USD rates underwent discrete regime adjustments in June–July 2016 (₦196.50 → ₦294.07/USD), April 2020 (₦360.50/USD), June–July 2023 FX market unification (₦460.70 → ₦769.82/USD), and February 2024 market-clearing convergence (reaching ₦1,505.62/USD and peaking at ₦1,670.28/USD in November 2024).
2. **Domestic Petrol (PMS) Cost-Push Transmission:** Premium Motor Spirit (PMS) powers road freight, agricultural logistics, passenger transport, and off-grid micro-enterprise electricity generation across Nigeria. Following the May 29, 2023 removal of the federal petrol subsidy, the NBS national average retail pump price jumped by **+129.2%** in a single month—from **₦238.11/litre** (May 2023) to **₦545.83/litre** (June 2023)—before climbing to **₦1,261.65/litre** in March 2025 and **₦1,596.25/litre** in May 2026.

**Problem Statement:** Building on an earlier undergraduate study that modelled Nigeria's inflation univariately via SARIMA, it remains an empirical question whether expanding the information set to incorporate monthly Naira/USD exchange rates and petrol pump prices yields **statistically significant** out-of-sample forecasting gains—especially across severe macroeconomic regime shifts—and whether linear multivariate econometrics (VAR/VECM) or nonlinear gradient-boosted machine learning (XGBoost) exploits these predictors most reliably without overfitting small monthly macroeconomic samples.

---

## 3. Research Aim, Objectives, and Research Questions

### Aim
To rigorously evaluate whether incorporating Naira/USD exchange rates and Nigerian petrol pump prices improves the out-of-sample forecasting accuracy of Nigeria's monthly headline inflation relative to a univariate SARIMA benchmark, comparing linear multivariate econometrics (VAR/VECM) and nonlinear machine learning (XGBoost) under a strictly chronological, leakage-free evaluation protocol.

### Specific Objectives
1. Acquire, audit, and document an authoritative, reproducible monthly dataset of Nigerian headline inflation, official NGN/USD exchange rates, and national retail petrol (PMS) pump prices from primary institutional sources (CBN and NBS).
2. Characterise the distributional properties, seasonal structure, volatility, cross-correlations, and structural breaks of all three series through Exploratory Data Analysis (EDA) and unit-root/stationarity, Granger-causality, and Johansen cointegration testing.
3. Estimate and validate a univariate **SARIMA** benchmark model with full residual diagnostics (ACF/PACF, Ljung–Box tests).
4. Construct and estimate a multivariate **VAR** (or **VECM**, contingent on cointegration test outcomes) system capturing dynamic interdependencies via lag-order selection (AIC, BIC, HQIC), stability checks, Granger causality, Impulse Response Functions (IRFs), and Forecast Error Variance Decomposition (FEVD).
5. Design and tune a leakage-free **XGBoost** time-series regression model incorporating lagged target/predictor features, rolling statistics, and seasonal indicators via chronological `TimeSeriesSplit` cross-validation.
6. Compare out-of-sample forecasting accuracy and stability across all three model families using MAE, RMSE, MAPE, MASE, and Harvey–Leybourne–Newbold modified Diebold–Mariano tests, explicitly isolating the impact of the 2023 policy shocks and the January 2025 CPI rebasing.

### Research Questions
- **RQ1:** What are the stationarity properties, dynamic causal (Granger-predictive) linkages, and potential long-run cointegrating relationships among Nigeria's headline inflation, Naira/USD exchange rate, and petrol pump price?
- **RQ2:** Does incorporating exchange rates and petrol pump prices improve out-of-sample inflation forecasting accuracy compared with a conventional univariate SARIMA benchmark?
- **RQ3:** Between a linear multivariate econometric framework (VAR/VECM) and a nonlinear machine learning framework (XGBoost), which delivers superior out-of-sample predictive accuracy and stability across horizons and macroeconomic regimes?
- **RQ4:** How do structural breaks—specifically the May–June 2023 subsidy/FX reforms and the January 2025 NBS CPI rebasing—affect model forecast errors and policy interpretability?

---

## 4. Testable Research Hypotheses

- **$H_{01}$ (Predictive Causality):** Lagged changes in the Naira/USD exchange rate and Nigerian petrol pump price do not Granger-cause monthly headline inflation in Nigeria.  
  **$H_{11}$:** At least one of lagged exchange rate changes or petrol pump price changes Granger-causes monthly headline inflation in Nigeria.
- **$H_{02}$ (Value of Exogenous Macroeconomic Predictors):** Multivariate models incorporating exchange rates and petrol pump prices (VAR/VECM and XGBoost) do not achieve significantly lower out-of-sample forecast loss than the univariate SARIMA benchmark ($\mathbb{E}[d_t] \ge 0$ in a Diebold–Mariano loss-differential test, where $d_t = L(e_{\text{multi}, t}) - L(e_{\text{SARIMA}, t})$).  
  **$H_{12}$:** At least one multivariate model achieves significantly lower out-of-sample forecast loss than the univariate SARIMA benchmark ($\mathbb{E}[d_t] < 0$).
- **$H_{03}$ (Linear vs. Nonlinear Forecast Accuracy):** There is no statistically significant difference in out-of-sample forecast accuracy between the multivariate VAR/VECM model and the nonlinear XGBoost model ($\mathbb{E}[L(e_{\text{XGB}, t}) - L(e_{\text{VAR}, t})] = 0$).  
  **$H_{13}$:** Out-of-sample forecast accuracy differs significantly between VAR/VECM and XGBoost ($\mathbb{E}[L(e_{\text{XGB}, t}) - L(e_{\text{VAR}, t})] \neq 0$).

---

## 5. Literature Review & Theoretical Justification (Stage 1 Foundation)

### Theoretical Channels
- **Exchange Rate Pass-Through (ERPT):** Under open-economy cost-push and purchasing-power mechanisms, nominal currency depreciation raises the domestic-currency cost of imported final goods and intermediate inputs (Goldberg & Knetter, 1997; Taylor, 2000). In high-inflation economies with weaker nominal anchors, ERPT tends to be larger, faster, and potentially nonlinear—accelerating sharply once depreciation crosses perceived threshold magnitudes.
- **Energy Cost-Push Transmission:** Retail fuel (PMS) functions as an economy-wide general-purpose input in Nigeria, directly entering the CPI energy/transport divisions and indirectly shifting food distribution margins and backup power generation costs. Because retail price adjustments are often asymmetric (upward shocks pass through faster than downward corrections), linear models may under-predict acute upside inflation surges.

### Empirical & Methodological Progression
1. **Univariate Benchmark (SARIMA):** Box–Jenkins ARIMA/SARIMA frameworks (Box, Jenkins, Reinsel, & Ljung, 2015) have been validated as tough short-term benchmarks for Nigerian inflation by Central Bank of Nigeria researchers. Adebiyi et al. (2010) and Doguwa & Alade (2013) demonstrated that while pure SARIMA performs strongly for core and food sub-indices, headline inflation forecasts often benefit from adding exogenous cost-push variables including fuel prices.
2. **Multivariate Linear Econometrics (VAR / VECM):** Introduced by Sims (1980) and extended to cointegrated systems by Johansen (1988), VAR/VECM frameworks treat macroeconomic variables endogenously—allowing feedback loops between inflation, exchange rates, and energy prices—while offering interpretable structural diagnostics (Granger causality, IRFs, FEVD).
3. **Nonlinear Machine Learning (XGBoost):** Medeiros et al. (2021, *JBES*) established that tree-based machine learning ensembles can substantially outperform linear econometric benchmarks for inflation forecasting precisely because they capture nonlinearities and interaction effects across macroeconomic predictors. Gradient boosted decision trees—specifically **XGBoost** (Chen & Guestrin, 2016)—provide regularised L1/L2 shrinkage ($L_1$/$L_2$ leaf weights, subsampling, depth constraints) that is especially critical in moderate-sample macroeconomic time series ($T \approx 100\text{--}150$) to guard against variance blow-up.
4. **Rigorous Forecast Comparison:** Following Hyndman & Koehler (2006), scale-free accuracy must be assessed via **MASE** alongside **MAE**, **RMSE**, and **MAPE**, and formal statistical significance of predictive differences must be evaluated using the **Diebold–Mariano (1995)** test with the **Harvey, Leybourne, & Newbold (1997)** finite-sample correction.

---

## 6. Programming Language Selection

**Selected Language:** **Python 3.14** (isolated project virtual environment `.venv`, pinned in `requirements.txt`).

**Justification:**
1. **Verified Local Environment:** Python 3.14.3 is natively available in the workspace (R is not installed), with full verified package availability (`pandas 3.1.2`, `numpy 2.5.5`, `scipy 1.18.1`, `statsmodels 0.15.0`, `scikit-learn 1.10.0`, `xgboost 3.5.0`, `matplotlib`, `seaborn`, `openpyxl`, `requests`).
2. **End-to-End Reproducibility:** Python seamlessly integrates programmatic HTTP/JSON/Excel ingestion from CBN and NBS portals, classical time-series econometrics (`statsmodels` SARIMAX, VAR, VECM, ADF/KPSS/Johansen/Granger/Ljung–Box), and native `xgboost` with `scikit-learn` `TimeSeriesSplit` in one unified, version-pinned pipeline.
3. **Deterministic Reproducibility:** All stochastic components (XGBoost tree subsampling, column subsampling, hyperparameter search) are pinned via a single fixed global seed (`RANDOM_SEED = 42`).

---

## 7. Verified Data Sources, Structure, and Stage 1 Quality Audit

All datasets were acquired programmatically via [`src/01_acquire_data.py`](../src/01_acquire_data.py) directly from primary Nigerian institutional portals and archived unmodified in `data/raw/`. **Zero observations were fabricated or imputed.**

### 7.1 Variable Inventory & Institutional Sources

| Variable | Code Name | Frequency | Measurement Unit | Primary Institutional Source | Full Source Coverage | Common Study Window |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Headline Inflation Rate** | `inflation_yoy` | Monthly | Percent (%, Year-on-Year All-Items CPI change) | **NBS** CPI Catalog 154 (`cpi_1New_November2026.xlsx`, Table 1) reconciled with **CBN** Inflation API (`GetAllInflationRates`) | Jan 2003 – Nov 2026 (287 mos) | **Jan 2016 – May 2026 (125 mos)** |
| **Naira/USD Exchange Rate** | `fx_usd_central_mean` | Monthly (aggregated from daily quotes) | Nigerian Naira per US Dollar (₦ / USD, monthly arithmetic mean of official CBN central rate) | **CBN** Official Exchange Rates API (`GetAllExchangeRates`, 6,130 daily USD quotes) | Dec 2001 – Dec 2026 (301 mos) | **Jan 2016 – May 2026 (125 mos)** |
| **Petrol (PMS) Pump Price** | `pms_price_ngn` | Monthly | Nigerian Naira per Litre (₦ / Litre, national average retail price across 36 states + FCT) | **NBS** Premium Motor Spirit (Petrol) Price Watch (66 official Excel/ZIP tables via NBS e-Library & Microdata Catalog 157) | Jan 2016 – May 2026 (125 mos) | **Jan 2016 – May 2026 (125 mos)** |

*Supplementary reference series retained in `data/processed/nigeria_macro_monthly.csv` for robustness and diagnostics:* `nbs_cpi_index_2024base` (2023–2026), `nbs_cpi_mom`, `food_inflation_yoy`, `core_ex_farm_energy_yoy`, `fx_usd_central_eom`, `fx_usd_central_std` (within-month FX volatility), and `fx_daily_obs`.

### 7.2 Empirical Data Integrity & Forensic Audit Results

Executing [`src/01_acquire_data.py`](../src/01_acquire_data.py) produced a balanced monthly panel (`data/processed/nigeria_macro_monthly.csv`):

- **Sample Span:** `2016-01` to `2026-05` (**$T = 125$ consecutive monthly observations**).
- **Completeness:** **125 / 125 complete cases (0 missing values)** across all three core series.
- **FX Daily Quote Density:** Every month contains between **12 and 23** official CBN trading-day USD quotes (mean = **20.36** trading days/month); zero low-coverage months.
- **Cross-Release NBS PMS Verification:** All overlapping months reported across multiple NBS spreadsheets (`t-12`, `t-1`, `t`) were cross-checked; after correcting two NBS spreadsheet layout quirks (range headers like `(Feb 2016-Feb 2017)` and a side-by-side pivot layout in Feb 2023), cross-release discrepancies are **0.00 NGN** across all 125 months (`max_diff < 0.01 NGN`).
- **CBN vs. NBS Inflation Reconciliation (Key Audit Catch):** Across all 41 overlapping months (`2023-01` to `2026-05`), CBN's API and NBS's primary CPI workbook match within `±0.005` percentage points for **40 of 41 months**, with **one discrepancy in June 2025**: CBN's web API duplicated May 2025's value (`26.06%`), whereas NBS's statutory Table 1 workbook reports **`25.29%` (`25.2867%`)**. Because NBS is the statutory primary producer of Nigeria's CPI, `inflation_yoy` adopts NBS's official `25.29%` while preserving raw `cbn_inflation_yoy` for complete audit transparency.

### 7.3 Preliminary Level Summary Statistics (`2016-01` to `2026-05`, $T = 125$)

| Statistic | Headline Inflation (`inflation_yoy`, %) | Exchange Rate (`fx_usd_central_mean`, ₦/USD) | Petrol Pump Price (`pms_price_ngn`, ₦/Litre) |
| :--- | :---: | :---: | :---: |
| **Count** | 125 | 125 | 125 |
| **Mean** | 18.44 | 629.99 | 391.30 |
| **Std. Dev.** | 6.64 | 486.06 | 392.21 |
| **Min** | 9.62 (Jan 2016) | 196.50 (Feb–May 2016) | 99.80 (Feb 2016) |
| **25th Percentile** | 13.22 | 305.90 | 146.82 |
| **Median (50th)** | 16.48 | 379.50 | 165.91 |
| **75th Percentile** | 21.82 | 796.44 | 630.63 |
| **Max** | 34.80 (Dec 2024) | 1,670.28 (Nov 2024) | 1,596.25 (May 2026) |

---

## 8. Structural Breaks & Institutional Regime Audit

Inspection of the verified data confirms **four major structural/methodological shifts** inside the 2016–2026 window that directly govern modelling and evaluation choices:

| Date | Regime / Methodological Event | Observed Empirical Signature in Verified Dataset |
| :--- | :--- | :--- |
| **Jun–Jul 2016** | Abandonment of ₦197/$ peg; flexible interbank FX market | Official FX jumped `+17.7%` (Jun 2016) and `+27.2%` (Jul 2016) to ~₦305/USD |
| **Apr 2020** | COVID-19 oil shock official FX adjustment | Official FX rose `+10.2%` to ₦360.50–₦380/USD |
| **May–Jul 2023 & Feb 2024** | **Fuel subsidy removal (May 29, 2023) & CBN FX unification (Jun 14, 2023)** | PMS surged **`+129.2%`** in Jun 2023 (₦238.11 → ₦545.83/L); FX jumped `+31.9%` (Jun 2023), `+26.7%` (Jul 2023), and `+60.0%` (Feb 2024 to ₦1,505.62/USD). Headline inflation climbed from 22.41% to 34.80%. |
| **Jan 2025** | **NBS CPI Rebasing (2024 = 100 base year, COICOP 2018, 934 varieties, 2023 NLSS weights)** | Methodological discontinuity: headline YoY inflation dropped **`−7.19 pp`** in a single month (34.80% in Dec 2024 → 27.61% in Jan 2025), falling to 15.06%–15.93% in early 2026 despite PMS rising again to ₦1,596.25/L. |

---

## 9. Proposed Preprocessing, Transformation, and Validation Protocol (For Confirmation Before Stage 2/3)

To ensure statistical validity, avoid spurious regression, and prevent data leakage, the following preprocessing and evaluation design is proposed:

1. **Variable Transformations (To Be Confirmed Empirically by Stage 2 Unit-Root & Cointegration Tests):**
   - **Inflation ($\pi_t$):** Measured in percentage points (`inflation_yoy`). Likely $I(1)$ over 2016–2026; first-differenced ($\Delta \pi_t = \pi_t - \pi_{t-1}$) when required for stationary SARIMA/VAR estimation (while evaluating forecasts back in **original inflation percentage-point levels** $\hat{\pi}_t$ so MAE/RMSE/MAPE/MASE are strictly comparable across all models).
   - **Exchange Rate ($e_t$) & Petrol Price ($p_t$):** Strongly right-skewed and multiplicative across regimes (₦196 → ₦1,670/USD; ₦100 → ₦1,596/L). Apply natural logarithms ($\ln e_t, \ln p_t$) to stabilise variance and yield economically interpretable elasticities; first-difference log-levels ($\Delta \ln e_t \times 100$, $\Delta \ln p_t \times 100$, approximate monthly percentage changes) for stationary VAR/ML inputs unless Johansen tests support a cointegrated VECM in log-levels.
2. **Dual-Track Chronological Evaluation Design (Handling the Jan 2025 CPI Rebasing Rigorously):**
   - **Track A — Consistent-Methodology Sample (`2016-01` to `2024-12`, $T = 108$ months, 2009-base CPI throughout):**
     - Initial training window: `2016-01` to `2022-12` ($n = 84$ months).
     - Out-of-sample evaluation window: **`2023-01` to `2024-12` ($n_{\text{test}} = 24$ months)** using **expanding-window (recursive) forecasting** at $h = 1$ month (primary) plus multi-step $h = 3, 6$ months (stability check). This cleanly evaluates whether exchange rates and petrol prices improve forecasting during the 2023–2024 policy-shock era without distortion from the 2025 CPI rebasing break.
   - **Track B — Full-Sample Robustness Through May 2026 (`2016-01` to `2026-05`, $T = 125$ months):**
     - Extends recursive out-of-sample evaluation across **`2023-01` to `2026-05` ($n_{\text{test}} = 41$ months)**, explicitly contrasting unadjusted forecasts vs. regime-aware specifications incorporating the known public methodological break indicator (`D_rebase_2025 = 1` for $t \ge \text{2025-01}$).
3. **Strict Leakage Prevention (Especially for XGBoost):**
   - Every predictor for target $\pi_t$ (or $\Delta \pi_t$) uses **strictly lagged information available at or before $t - h$** (`lag_1, lag_2, lag_3, lag_6, lag_12`, rolling means/stds computed strictly on shifted past windows, cyclical month-of-year `sin/cos` encodings).
   - Hyperparameter tuning uses chronological `TimeSeriesSplit` **exclusively inside the training window**; test observations are never touched during scaling, differencing, lag selection, or hyperparameter search.
   - Multi-step forecasts ($h > 1$) use either direct $h$-step models (for XGBoost) or iterative endogenous system forecasts (for VAR/SARIMA) — never peeking at future realised FX or fuel prices!
4. **Unified Comparison Metrics:**
   - Computed in original headline inflation percentage points ($\pi_t$): **MAE**, **RMSE**, **MAPE (%)**, and **MASE** (scaled by in-sample seasonal/naive MAE per Hyndman & Koehler, 2006).
   - Pairwise forecast accuracy tests via **Diebold–Mariano (1995)** with **Harvey–Leybourne–Newbold (1997)** finite-sample correction.

---

## 10. Verified Stage 1 References

- Adebiyi, M. A., Adenuga, A. O., Abeng, M. O., Omanukwue, P. N., & Ononugbo, M. C. (2010). *Inflation Forecasting Models for Nigeria*. Central Bank of Nigeria Occasional Paper No. 36, Abuja.
- Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). *Time Series Analysis: Forecasting and Control* (5th ed.). John Wiley & Sons.
- Central Bank of Nigeria (CBN). (2026). *Inflation Rates Database* (`GetAllInflationRates`) and *Daily Exchange Rates Database* (`GetAllExchangeRates`). Retrieved December 2026 from https://www.cbn.gov.ng/
- Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '16)*, 785–794. https://doi.org/10.1145/2939672.2939785
- Diebold, F. X., & Mariano, R. S. (1995). Comparing Predictive Accuracy. *Journal of Business & Economic Statistics*, 13(3), 253–263. https://doi.org/10.1080/07350015.1995.10524599
- Doguwa, S. I., & Alade, S. O. (2013). Short-term Inflation Forecasting Models for Nigeria. *CBN Journal of Applied Statistics*, 4(2), 1–29. https://doi.org/10.33429/2476-8472.1290
- Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the Equality of Prediction Mean Squared Errors. *International Journal of Forecasting*, 13(2), 281–291. https://doi.org/10.1016/S0169-2070(96)00719-4
- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting*, 22(4), 679–688.
- Johansen, S. (1988). Statistical analysis of cointegration vectors. *Journal of Economic Dynamics and Control*, 12(2–3), 231–254.
- Medeiros, M. C., Vasconcelos, G. F. R., Veiga, Á., & Zilberman, E. (2021). Forecasting Inflation in a Data-Rich Environment: The Benefits of Machine Learning Methods. *Journal of Business & Economic Statistics*, 39(1), 98–119.
- National Bureau of Statistics (NBS). (2026). *Consumer Price Index (CPI) Monthly Reports (Base: 2024 = 100)* [Catalog 154] and *Premium Motor Spirit (Petrol) Price Watch* [e-Library & Catalog 157]. Abuja: NBS. Retrieved December 2026 from https://nigerianstat.gov.ng/ and https://microdata.nigerianstat.gov.ng/
- Sims, C. A. (1980). Macroeconomics and Reality. *Econometrica*, 48(1), 1–48.
