# Comparative Forecasting of Headline Inflation in Nigeria: SARIMA, VAR, and Machine Learning Models

- **Interactive Web Report (GitHub Pages):** https://truthman25.github.io/nigeria-inflation-forecasting/
- **Comprehensive Master's Thesis (`.docx`, 12pt Times New Roman, 1.5 Spacing):** [docs/Masters_Thesis_Nigeria_Inflation_Forecasting.docx](docs/Masters_Thesis_Nigeria_Inflation_Forecasting.docx)
- **Executive Word Report (`.docx`):** [docs/Nigeria_Inflation_Forecasting_Study.docx](docs/Nigeria_Inflation_Forecasting_Study.docx)
- **Complete Markdown Report:** [docs/final_research_report.md](docs/final_research_report.md)
- **Audited Primary Dataset (`T = 125`, Jan 2016 – May 2026):** [data/processed/nigeria_macro_monthly.csv](data/processed/nigeria_macro_monthly.csv)

## Overview

This reproducible computational econometrics and machine learning study investigates whether incorporating monthly **Naira/US Dollar exchange rates** (CBN) and **Nigerian retail petrol (PMS) pump prices** (NBS) improves out-of-sample forecasting accuracy for Nigeria's monthly headline inflation compared with a conventional univariate **SARIMA** benchmark.

### Key Empirical Findings
- **Granger Causality:** Both lagged petrol price growth (`p = 0.0008–0.0012` at lags 1–3) and lagged Naira depreciation (`p = 0.011–0.043` at lag 1) strongly Granger-cause monthly inflation changes. In the stable **VAR(1)** system, combined FX + PMS shocks account for **25.71%** of 12-month headline inflation forecast error variance (invariant to Cholesky ordering).
- **Short Horizon (`h = 1`, Track A `2023–2024`):** **VAR(1)** (`RMSE = 0.5564 pp`) and **SARIMA(2,1,2)(0,0,1)₁₂** (`RMSE = 0.5573 pp`) tie for first while significantly beating Naive Random Walk (`HLN-DM p ≤ 0.019`).
- **Medium Horizons (`h = 3, 6`, Track A):** **VAR(1)** leads at `h = 3` (`RMSE = 1.8792`, significantly beating VECM, `p = 0.029`). At `h = 6`, **XGBoost-Multivariate** achieves `-19.8%` RMSE and `-31.1%` lower error dispersion vs. SARIMA (`RMSE = 2.8745`), with controlled ablation confirming FX + PMS significantly improves XGBoost at `h = 3` (`one-sided p = 0.026`) and `h = 6` (`p = 0.021` in L2; `p = 0.001` in L1).
- **2025 CPI Rebasing Resilience (Track B `2023–2026M5`):** **VAR(1)** delivers the lowest overall RMSE (`1.4422`, `-20.3%` vs. SARIMA), while **XGBoost-Multivariate** achieves the highest post-rebase stability (`2025M2–2026M5 RMSE = 1.1191`, `MaxAE = 2.21 pp`).

## Repository Structure

```text
├── index.html                                  # Interactive GitHub Pages web report
├── docs/
│   ├── Nigeria_Inflation_Forecasting_Study.docx # Formatted Word manuscript (all 9 figures & tables)
│   ├── final_research_report.md                # Complete 16-deliverable Markdown report
│   ├── stage1_research_design_and_data_audit.md
│   └── stage2_eda_and_statistical_tests.md
├── data/processed/                             # Cleaned CBN & NBS monthly panel (zero imputation)
├── outputs/
│   ├── figures/                                # 9 publication-grade 300 DPI figures (fig01–fig09)
│   └── tables/                                 # Empirical test statistics, forecasts & DM tests
├── src/
│   ├── 01_acquire_data.py                      # CBN API & NBS CPI/PMS programmatic ingestion
│   ├── 02_eda_and_stat_tests.py                # EDA, ADF/PP/KPSS/ZA, Granger, Johansen, Figs 1–4
│   ├── 03_sarima_model.py                      # SARIMA(2,1,2)(0,0,1)_12 benchmark, Fig 5
│   ├── 04_var_vecm_models.py                   # VAR(1) & VECM(r=1), IRFs, FEVD, Fig 6
│   ├── 05_xgboost_model.py                     # XGBoost-Multi, Uni ablation, RF check, Fig 7
│   ├── 06_evaluation_and_plots.py              # Unified metrics, HLN DM tests, Figs 8–9
│   ├── 07_build_word_report.py                 # Automated Word (.docx) generator
│   └── 08_build_web_report.py                  # Interactive GitHub Pages HTML generator
├── run_all.py                                  # End-to-end execution runner
└── requirements.txt                            # Pinned Python 3.14 stack
```

## Reproduce Locally

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python run_all.py
```
