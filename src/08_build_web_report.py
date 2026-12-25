"""
Stage 5B: Interactive GitHub Pages Web Research Report Generator
================================================================
Generates index.html at repository root directly from verified CSV/JSON data
and all nine 300-DPI figures. Designed for instant GitHub Pages deployment
(https://truthman25.github.io/nigeria-inflation-forecasting/).
Features:
- Editorial academic design (Playfair Display / Inter, navy-teal-crimson palette)
- Sticky navigation with active section indicator & responsive layout
- Direct download buttons for Word (.docx), Master CSV, and GitHub source
- Interactive Chart.js Macro Series Explorer (2016-2026) & Interactive Horizon
  Forecast Switcher (Track A h=1, h=3, h=6 & Track B 2023-2026M5)
- Click-to-zoom lightbox gallery for all 9 publication figures (fig01-fig09)
- Complete 16-deliverable academic text, empirical tables, and verified APA references
"""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_CSV = ROOT_DIR / "data" / "processed" / "nigeria_macro_monthly.csv"
TAB_DIR = ROOT_DIR / "outputs" / "tables"
OUT_HTML = ROOT_DIR / "index.html"

REPO_URL = "https://github.com/truthman25/nigeria-inflation-forecasting"


def build_embedded_payload() -> str:
    df = pd.read_csv(DATA_CSV, parse_dates=["date"]).sort_values("date")
    fc_a = pd.read_csv(TAB_DIR / "stage4_all_forecasts_track_a.csv")
    fc_b = pd.read_csv(TAB_DIR / "stage4_all_forecasts_track_b.csv")
    metrics = pd.read_csv(TAB_DIR / "stage4_model_comparison_metrics.csv")
    dm = pd.read_csv(TAB_DIR / "stage4_diebold_mariano_tests.csv")
    fevd = pd.read_csv(TAB_DIR / "stage3_var_fevd.csv")

    payload = {
        "macro": {
            "dates": df["date"].dt.strftime("%Y-%m").tolist(),
            "inflation": df["inflation_yoy"].round(2).tolist(),
            "fx": df["fx_usd_central_mean"].round(2).tolist(),
            "pms": df["pms_price_ngn"].round(2).tolist(),
        },
        "forecasts": {},
        "metrics": {},
        "fevd": {
            "horizons": fevd["horizon"].tolist(),
            "own": fevd["share_own_infl_pct"].tolist(),
            "fx": fevd["share_fx_pct"].tolist(),
            "pms": fevd["share_pms_pct"].tolist(),
        },
        "dm_highlights": dm[
            (
                (dm["track"] == "Track_A_2023_2024")
                & (dm["loss"] == "L2")
                & (
                    dm["comparison"].isin(
                        [
                            "VAR vs. SARIMA",
                            "XGBoost-Multi vs. SARIMA",
                            "XGBoost-Multi vs. XGBoost-Uni (FX/PMS Ablation)",
                            "VAR vs. VECM",
                            "VAR vs. Naive RW",
                        ]
                    )
                )
            )
        ].to_dict(orient="records"),
    }

    for h in (1, 3, 6):
        sub = fc_a[fc_a["horizon"] == h].sort_values("target_date")
        payload["forecasts"][f"A_h{h}"] = {
            "label": f"Track A (2023–2024 Consistent 2009-Base CPI) — h = {h} Month{'s' if h > 1 else ''}",
            "dates": sub["target_date"].str.slice(0, 7).tolist(),
            "actual": sub["actual"].round(2).tolist(),
            "sarima": sub["pred_sarima"].round(2).tolist(),
            "var": sub["pred_var"].round(2).tolist(),
            "vecm": sub["pred_vecm"].round(2).tolist(),
            "xgb_multi": sub["pred_xgb_multi"].round(2).tolist(),
            "xgb_uni": sub["pred_xgb_uni"].round(2).tolist(),
        }
        m_sub = metrics[(metrics["track"] == "Track_A_2023_2024") & (metrics["horizon"] == h)]
        payload["metrics"][f"A_h{h}"] = m_sub[
            ["model", "mae", "rmse", "mape_pct", "mase", "err_sd", "dir_acc_pct"]
        ].to_dict(orient="records")

    sub_b = fc_b.sort_values("target_date")
    payload["forecasts"]["B_h1"] = {
        "label": "Track B (2023–2026M5 Full Sample Incl. Jan 2025 CPI Rebasing) — h = 1 Month",
        "dates": sub_b["target_date"].str.slice(0, 7).tolist(),
        "actual": sub_b["actual"].round(2).tolist(),
        "sarima": sub_b["pred_sarima"].round(2).tolist(),
        "var": sub_b["pred_var"].round(2).tolist(),
        "vecm": sub_b["pred_vecm"].round(2).tolist(),
        "xgb_multi": sub_b["pred_xgb_multi"].round(2).tolist(),
        "xgb_uni": sub_b["pred_xgb_uni"].round(2).tolist(),
    }
    m_b = metrics[metrics["track"] == "Track_B_2023_2026M5"]
    payload["metrics"]["B_h1"] = m_b[
        ["model", "mae", "rmse", "mape_pct", "mase", "err_sd", "dir_acc_pct"]
    ].to_dict(orient="records")

    return json.dumps(payload)


def build_html() -> None:
    embedded_json = build_embedded_payload()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Comparative Forecasting of Headline Inflation in Nigeria | SARIMA, VAR &amp; XGBoost</title>
  <meta name="description" content="Reproducible econometric and machine learning study comparing SARIMA, VAR/VECM, and XGBoost for forecasting Nigeria's headline inflation using CBN &amp; NBS data (2016–2026)." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {{
      --navy: #1B4F72;
      --navy-dark: #102F45;
      --teal: #117A65;
      --crimson: #B03A2E;
      --purple: #6C3483;
      --amber: #D35400;
      --bg: #F8FAFC;
      --surface: #FFFFFF;
      --ink: #1A202C;
      --muted: #4A5568;
      --border: #E2E8F0;
      --shadow: 0 4px 20px rgba(16, 47, 69, 0.06);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.68;
      font-size: 15.5px;
    }}
    /* Hero */
    .hero {{
      background: linear-gradient(135deg, var(--navy-dark) 0%, var(--navy) 62%, #155E63 100%);
      color: #fff;
      padding: 4.2rem 1.5rem 3.5rem;
      border-bottom: 4px solid var(--teal);
    }}
    .hero-inner {{
      max-width: 1120px;
      margin: 0 auto;
    }}
    .eyebrow {{
      display: inline-block;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #A3E4D7;
      background: rgba(255,255,255,0.08);
      border: 1px solid rgba(163,228,215,0.35);
      padding: 0.3rem 0.75rem;
      border-radius: 999px;
      margin-bottom: 1.1rem;
    }}
    .hero h1 {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: clamp(1.9rem, 3.6vw, 2.85rem);
      line-height: 1.2;
      margin: 0 0 1rem;
      max-width: 960px;
    }}
    .hero .subtitle {{
      font-size: 1.08rem;
      color: #D6EAF8;
      max-width: 820px;
      margin: 0 0 1.8rem;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin-bottom: 2.2rem;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      gap: 0.45rem;
      padding: 0.68rem 1.15rem;
      border-radius: 8px;
      font-weight: 600;
      font-size: 0.9rem;
      text-decoration: none;
      transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    .btn:hover {{ transform: translateY(-1px); box-shadow: 0 6px 18px rgba(0,0,0,0.2); }}
    .btn-primary {{ background: #fff; color: var(--navy-dark); }}
    .btn-secondary {{ background: rgba(255,255,255,0.13); color: #fff; border: 1px solid rgba(255,255,255,0.3); }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
      gap: 1rem;
    }}
    .kpi-card {{
      background: rgba(255,255,255,0.1);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255,255,255,0.18);
      border-radius: 10px;
      padding: 1rem 1.15rem;
    }}
    .kpi-val {{
      font-size: 1.65rem;
      font-weight: 700;
      color: #fff;
      line-height: 1.15;
    }}
    .kpi-label {{
      font-size: 0.8rem;
      color: #D6EAF8;
      margin-top: 0.35rem;
    }}

    /* Layout */
    .layout {{
      max-width: 1180px;
      margin: 2rem auto 4rem;
      padding: 0 1.25rem;
      display: grid;
      grid-template-columns: 240px minmax(0, 1fr);
      gap: 2rem;
      align-items: start;
    }}
    @media (max-width: 960px) {{
      .layout {{ grid-template-columns: 1fr; }}
      .toc {{ position: static !important; }}
    }}
    .toc {{
      position: sticky;
      top: 1.25rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.1rem 1rem;
      box-shadow: var(--shadow);
    }}
    .toc h3 {{
      margin: 0 0 0.7rem;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.09em;
      color: var(--muted);
    }}
    .toc a {{
      display: block;
      padding: 0.36rem 0.55rem;
      color: var(--muted);
      text-decoration: none;
      font-size: 0.85rem;
      border-radius: 6px;
      margin-bottom: 0.12rem;
      border-left: 2px solid transparent;
    }}
    .toc a:hover, .toc a.active {{
      color: var(--navy);
      background: #EBF5FB;
      border-left-color: var(--navy);
      font-weight: 600;
    }}

    /* Cards & Sections */
    main {{ min-width: 0; }}
    section.card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.85rem 2rem;
      margin-bottom: 1.6rem;
      box-shadow: var(--shadow);
    }}
    @media (max-width: 640px) {{
      section.card {{ padding: 1.25rem 1.1rem; }}
    }}
    h2 {{
      font-family: 'Playfair Display', Georgia, serif;
      color: var(--navy);
      font-size: 1.55rem;
      margin: 0 0 0.9rem;
      padding-bottom: 0.45rem;
      border-bottom: 2px solid #EBF5FB;
    }}
    h3 {{
      color: var(--teal);
      font-size: 1.08rem;
      margin: 1.35rem 0 0.5rem;
    }}
    .callout {{
      background: #F0F7FB;
      border-left: 4px solid var(--navy);
      padding: 1rem 1.2rem;
      border-radius: 0 8px 8px 0;
      margin: 1rem 0;
    }}
    .callout.warn {{
      background: #FDF2F2;
      border-left-color: var(--crimson);
    }}
    .callout.teal {{
      background: #EEF8F5;
      border-left-color: var(--teal);
    }}
    .badge {{
      display: inline-block;
      font-size: 0.74rem;
      font-weight: 600;
      padding: 0.16rem 0.55rem;
      border-radius: 999px;
      background: #EBF5FB;
      color: var(--navy);
    }}
    .badge.win {{ background: #D1F2EB; color: #0E6251; }}
    .badge.sig {{ background: #FADBD8; color: #922B21; }}

    /* Interactive Tabs & Charts */
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      margin: 0.9rem 0 1.1rem;
    }}
    .tab-btn {{
      border: 1px solid var(--border);
      background: #F8FAFC;
      color: var(--ink);
      padding: 0.48rem 0.9rem;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.85rem;
      transition: all 0.15s ease;
    }}
    .tab-btn.active {{
      background: var(--navy);
      color: #fff;
      border-color: var(--navy);
    }}
    .chart-box {{
      position: relative;
      height: 360px;
      margin: 0.75rem 0 1.25rem;
    }}

    /* Tables */
    .table-wrap {{
      overflow-x: auto;
      margin: 1rem 0;
      border: 1px solid var(--border);
      border-radius: 10px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.86rem;
    }}
    th {{
      background: var(--navy);
      color: #fff;
      text-align: left;
      padding: 0.65rem 0.75rem;
      font-weight: 600;
      white-space: nowrap;
    }}
    td {{
      padding: 0.58rem 0.75rem;
      border-top: 1px solid var(--border);
    }}
    tr:nth-child(even) td {{ background: #F8FAFC; }}
    tr.highlight td {{ background: #EBF5FB; font-weight: 600; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}

    /* Figures */
    .fig-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 1.1rem;
      margin-top: 1rem;
    }}
    figure {{
      margin: 0;
      background: #FBFCFD;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.75rem;
    }}
    figure img {{
      width: 100%;
      height: auto;
      border-radius: 6px;
      cursor: zoom-in;
      display: block;
    }}
    figcaption {{
      font-size: 0.82rem;
      color: var(--muted);
      margin-top: 0.55rem;
      line-height: 1.45;
    }}

    /* Policy Cards */
    .policy-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 1rem;
      margin-top: 0.8rem;
    }}
    .policy-item {{
      border: 1px solid var(--border);
      border-top: 3px solid var(--teal);
      border-radius: 10px;
      padding: 1rem 1.05rem;
      background: #FCFDFE;
    }}
    .policy-item h4 {{
      margin: 0 0 0.45rem;
      color: var(--navy);
      font-size: 0.96rem;
    }}
    .policy-item p {{ margin: 0; font-size: 0.88rem; color: var(--muted); }}

    code {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.83em;
      background: #EDF2F7;
      padding: 0.12rem 0.35rem;
      border-radius: 4px;
      color: var(--navy-dark);
    }}
    ul.refs {{
      padding-left: 1.25rem;
      font-size: 0.88rem;
    }}
    ul.refs li {{ margin-bottom: 0.5rem; }}

    /* Lightbox */
    .lightbox {{
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(10, 22, 34, 0.88);
      z-index: 9999;
      align-items: center;
      justify-content: center;
      padding: 1.5rem;
      cursor: zoom-out;
    }}
    .lightbox.open {{ display: flex; }}
    .lightbox img {{
      max-width: 95vw;
      max-height: 92vh;
      border-radius: 8px;
      box-shadow: 0 20px 50px rgba(0,0,0,0.45);
      background: #fff;
    }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 0.85rem;
      padding: 2rem 1rem 3rem;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>

<header class="hero">
  <div class="hero-inner">
    <span class="eyebrow">Computational Econometrics &amp; Machine Learning Research Report</span>
    <h1>Comparative Forecasting of Headline Inflation in Nigeria Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models</h1>
    <p class="subtitle">Evaluating the Predictive Contribution of Naira/USD Exchange Rates and Nigerian Petrol (PMS) Pump Prices Across the 2023 Policy Reforms and January 2025 CPI Rebasing (2016–2026)</p>
    <div class="actions">
      <a class="btn btn-primary" href="docs/Masters_Thesis_Nigeria_Inflation_Forecasting.docx" download>🎓 Download Master's Thesis (.docx)</a>
      <a class="btn btn-secondary" href="docs/Nigeria_Inflation_Forecasting_Study.docx" download>⬇ Download Executive Report (.docx)</a>
      <a class="btn btn-secondary" href="data/processed/nigeria_macro_monthly.csv" download>📊 Audited Dataset (.csv)</a>
      <a class="btn btn-secondary" href="{REPO_URL}" target="_blank" rel="noopener">💻 Python Code on GitHub</a>
    </div>
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-val">125 Months</div>
        <div class="kpi-label">Audited CBN &amp; NBS Panel (Jan 2016 – May 2026; 0 Missing)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-val">25.71% FEVD</div>
        <div class="kpi-label">12-Month Inflation Variance Explained Jointly by FX + PMS Shocks</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-val">−19.8% RMSE</div>
        <div class="kpi-label">6-Month Error Reduction: XGBoost-Multi vs. SARIMA (p = 0.021 Ablation)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-val">−20.3% RMSE</div>
        <div class="kpi-label">Track B (2023–2026M5) Error Reduction: VAR(1) vs. SARIMA</div>
      </div>
    </div>
  </div>
</header>

<div class="layout">
  <nav class="toc" aria-label="Table of Contents">
    <h3>Report Sections</h3>
    <a href="#abstract">Executive Summary</a>
    <a href="#background">1. Background &amp; Objectives</a>
    <a href="#data-explorer">2. Data &amp; Macro Explorer</a>
    <a href="#stat-tests">3. Unit Roots &amp; Causality</a>
    <a href="#models">4. SARIMA, VAR &amp; XGBoost</a>
    <a href="#interactive-eval">5. Interactive Forecast Eval</a>
    <a href="#dm-tests">6. Diebold–Mariano Tests</a>
    <a href="#gallery">7. Publication Figures (1–9)</a>
    <a href="#policy">8. Discussion &amp; Policy</a>
    <a href="#code">9. Reproducible Code</a>
    <a href="#references">10. Verified References</a>
  </nav>

  <main>
    <section id="abstract" class="card">
      <h2>Executive Summary</h2>
      <p>Building on an earlier undergraduate study forecasting Nigeria's inflation univariately with SARIMA, this study evaluates whether incorporating monthly <strong>Naira/US Dollar exchange rates</strong> and <strong>Nigerian petrol (PMS) pump prices</strong> improves out-of-sample inflation forecasting accuracy across three paradigms: <strong>SARIMA(2,1,2)(0,0,1)<sub>12</sub></strong>, stationary <strong>VAR(1)</strong> (with a <strong>VECM(r=1)</strong> cointegration check), and a leakage-free, difference-target <strong>XGBoost</strong> model (with a Univariate XGBoost ablation and Random Forest check).</p>
      <div class="callout teal">
        <strong>Central Empirical Verdict (Horizon-Dependent Frontier):</strong>
        <ul style="margin:0.45rem 0 0; padding-left:1.2rem;">
          <li><strong>Granger Causality (H<sub>01</sub> Rejected):</strong> Both petrol price growth (<code>p = 0.0008–0.0012</code> at lags 1–3) and Naira depreciation (<code>p = 0.011–0.043</code> at lag 1) strongly Granger-cause monthly inflation changes.</li>
          <li><strong>Short Horizon (h = 1 Month, Track A):</strong> <strong>VAR(1)</strong> (<code>RMSE = 0.5564</code>) and <strong>SARIMA</strong> (<code>RMSE = 0.5573</code>) tie for first while significantly outperforming Naive Random Walk (<code>HLN-DM p ≤ 0.019</code>).</li>
          <li><strong>Medium Horizons (h = 3 &amp; 6 Months, Track A):</strong> <strong>VAR(1)</strong> leads at <code>h = 3</code> (<code>RMSE = 1.8792</code>, significantly beating VECM, <code>p = 0.029</code>). At <code>h = 6</code>, <strong>XGBoost-Multivariate</strong> leads primary accuracy &amp; stability (<code>RMSE = 2.8745</code>, <code>−19.8%</code> RMSE and <code>−31.1%</code> error SD vs. SARIMA; Random Forest confirms at <code>2.6776</code>). Controlled ablation confirms FX+PMS significantly improves XGBoost at <code>h = 3</code> (one-sided <code>p = 0.026</code>) and <code>h = 6</code> (<code>p = 0.021</code> in L<sub>2</sub>; <code>p = 0.001</code> in L<sub>1</sub>).</li>
          <li><strong>2025 CPI Rebasing Resilience (Track B, 2023–2026M5):</strong> <strong>VAR(1)</strong> achieves the lowest overall RMSE (<code>1.4422</code>, <code>−20.3%</code> vs. SARIMA), while <strong>XGBoost-Multivariate</strong> delivers the best post-rebasing stability (<code>2025M2–2026M5 RMSE = 1.1191</code>, <code>MaxAE = 2.21 pp</code> vs. SARIMA <code>7.19 pp</code>).</li>
        </ul>
      </div>
    </section>

    <section id="background" class="card">
      <h2>1. Background, Objectives &amp; Testable Hypotheses</h2>
      <p>Following the May 29, 2023 removal of Nigeria's federal petrol subsidy and the June 14, 2023 CBN foreign-exchange unification, official NGN/USD rates rose from <strong>₦460.70</strong> (May 2023) to <strong>₦1,670.28</strong> (Nov 2024), while national retail petrol prices jumped <strong>+129.2%</strong> in June 2023 alone (<code>₦238.11 → ₦545.83/L</code>) before reaching <strong>₦1,596.25/L</strong> in May 2026. Headline inflation surged to <strong>34.80%</strong> (Dec 2024) before stepping down by <strong>−7.19 pp</strong> to 27.61% in January 2025 under the NBS <strong>2024 = 100 CPI rebasing</strong> (934 varieties, COICOP 2018, 2023 NLSS weights).</p>
      <h3>Formal Testable Hypotheses</h3>
      <ul>
        <li><strong>H<sub>01</sub> (Predictive Precedence):</strong> Lagged exchange-rate and petrol-price changes do not Granger-cause monthly headline inflation changes. <span class="badge sig">Rejected (p ≤ 0.0037)</span></li>
        <li><strong>H<sub>02</sub> (Exogenous Predictor Gain):</strong> Multivariate models incorporating FX &amp; PMS do not achieve lower out-of-sample forecast loss than univariate benchmarks. <span class="badge win">Rejected at h = 3, 6 (ML Ablation p = 0.026, 0.021)</span></li>
        <li><strong>H<sub>03</sub> (Linear vs. Nonlinear Parity):</strong> Out-of-sample forecast loss does not differ significantly between VAR and XGBoost. <span class="badge">Complementary (VAR h=1–3; XGB h=6 &amp; post-break)</span></li>
      </ul>
    </section>

    <section id="data-explorer" class="card">
      <h2>2. Audited Primary Data &amp; Interactive Macro Explorer (2016–2026)</h2>
      <p>All data were acquired programmatically via <code>src/01_acquire_data.py</code> from official <strong>CBN</strong> JSON APIs and <strong>66 official NBS</strong> PMS &amp; CPI spreadsheets (<strong>125 consecutive months, 0 missing values, 0 imputed values</strong>). Forensic reconciliation across 41 overlapping months caught and corrected one CBN API duplication error in June 2025 (CBN repeated <code>26.06%</code> vs. statutory NBS Table 1 <code>25.29%</code>).</p>
      <div class="tabs" id="macroTabs">
        <button class="tab-btn active" data-series="inflation">Headline Inflation (%)</button>
        <button class="tab-btn" data-series="fx">Official CBN NGN/USD (₦)</button>
        <button class="tab-btn" data-series="pms">NBS Petrol Pump Price (₦/L)</button>
      </div>
      <div class="chart-box"><canvas id="macroChart"></canvas></div>
      <div class="callout warn">
        <strong>Structural Break Audit:</strong> Zivot–Andrews endogenous break tests independently pinpoint <strong>2023-05</strong> (<code>p &lt; 0.001</code>) as the exact break for both <code>ln(FX)</code> and <code>ln(PMS)</code>, while January 2025's <code>−7.19 pp</code> CPI rebasing drop (modified <code>z = −13.90</code>) justifies our <strong>Dual-Track evaluation design</strong> (Consistent 2009-base Track A <code>2016–2024</code> vs. Full-Sample Track B <code>2016–2026M5</code>).
      </div>
    </section>

    <section id="stat-tests" class="card">
      <h2>3. Preliminary Statistical Tests (ADF, PP, KPSS, Zivot–Andrews, Granger &amp; Johansen)</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Track</th><th>Variable</th><th>Form</th><th class="num">ADF (p)</th><th class="num">PP Z<sub>τ</sub> (p)</th><th class="num">KPSS (p)</th><th>ZA Break [p]</th><th>Order</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>Track A</td><td><code>inflation_yoy</code></td><td>Level</td><td class="num">0.964 (0.994)</td><td class="num">0.641 (0.989)</td><td class="num">1.047 (0.010*)</td><td>2017-11 [0.987]</td><td>I(1)</td></tr>
            <tr><td>Track A</td><td><code>ln_fx</code></td><td>Level</td><td class="num">0.284 (0.977)</td><td class="num">0.838 (0.992)</td><td class="num">1.237 (0.010*)</td><td><strong>2023-05 [&lt;0.001*]</strong></td><td>I(1) w/ break</td></tr>
            <tr><td>Track A</td><td><code>ln_pms</code></td><td>Level</td><td class="num">1.283 (0.997)</td><td class="num">1.600 (0.998)</td><td class="num">1.092 (0.010*)</td><td><strong>2023-05 [&lt;0.001*]</strong></td><td>I(1) w/ break</td></tr>
            <tr class="highlight"><td>Track A</td><td><code>d_infl</code></td><td>1st Diff</td><td class="num">-1.375 (0.594)</td><td class="num">-4.332 (0.0004*)</td><td class="num">0.320 (0.100)</td><td>—</td><td>Stationary I(0)</td></tr>
            <tr class="highlight"><td>Track A</td><td><code>d_ln_fx_pct</code></td><td>1st Diff</td><td class="num">-2.287 (0.176)</td><td class="num">-8.352 (&lt;0.0001*)</td><td class="num">0.326 (0.100)</td><td>—</td><td>Stationary I(0)</td></tr>
            <tr class="highlight"><td>Track A</td><td><code>d_ln_pms_pct</code></td><td>1st Diff</td><td class="num">-9.592 (&lt;0.0001*)</td><td class="num">-9.575 (&lt;0.0001*)</td><td class="num">0.457 (0.053)</td><td>—</td><td>Stationary I(0)</td></tr>
            <tr class="highlight"><td>Track B</td><td><code>d_infl</code></td><td>1st Diff</td><td class="num">-6.663 (&lt;0.0001*)</td><td class="num">-6.602 (&lt;0.0001*)</td><td class="num">0.233 (0.100)</td><td>—</td><td>Stationary I(0)</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Johansen Cointegration:</strong> At the BIC-optimal lag (<code>k_ar_diff = 1</code>), zero cointegrating vectors exist in Track A (<code>Trace = 24.39 &lt; 29.80</code>) and Track B (<code>Trace = 23.96 &lt; 29.80</code>); weak lag-sensitive rank-1 evidence emerges only at <code>k_ar_diff = 2</code>. Thus, stationary <strong>VAR(1) in first differences</strong> is our primary econometric model, with <strong>VECM(r=1)</strong> tested explicitly as a robustness alternative.</p>
    </section>

    <section id="models" class="card">
      <h2>4. Estimated SARIMA, VAR(1), and XGBoost Models</h2>
      <ul>
        <li><strong>SARIMA(2,1,2)(0,0,1)<sub>12</sub> (Univariate Benchmark):</strong> Selected strictly inside <code>2016–2022</code> by AICc (<code>50.689</code>) and BIC (<code>64.097</code>). Passes all Ljung–Box white-noise tests across lags 6–24 (<code>p = 0.514–0.856</code>) and ARCH-LM (<code>p = 0.986</code>).</li>
        <li><strong>VAR(1) (Multivariate Primary):</strong> Unanimously selected by AIC, BIC, HQIC, and FPE; strictly stable (max eigenvalue modulus <code>0.7138</code>). Joint block exogeneity Wald test: <code>F(2, 306) = 6.515, p = 0.0017</code>. Over 12 months, 1-SD FX and PMS shocks raise headline inflation cumulatively by <strong>+0.574 pp</strong> and <strong>+0.533 pp</strong>, jointly explaining <strong>25.71%</strong> of inflation forecast error variance.</li>
        <li><strong>XGBoost-Multivariate (Primary ML):</strong> Direct <em>h</em>-step difference target (<code>π<sub>t+h</sub> − π<sub>t</sub></code>) reconstructed to levels so decision trees extrapolate cleanly above training ceilings. Chronologically tuned via 5-fold <code>TimeSeriesSplit</code> (<code>max_depth = 2–3, lr = 0.03, n_estimators = 60</code>). Combined FX (<code>24.3%</code>), PMS (<code>20.3%</code>), and FX×PMS interaction (<code>1.7%</code>) features supply <strong>46.3%</strong> of tree-splitting Gain.</li>
      </ul>
      <h3>Interactive VAR(1) Forecast Error Variance Decomposition (FEVD)</h3>
      <div class="chart-box" style="height:290px;"><canvas id="fevdChart"></canvas></div>
    </section>

    <section id="interactive-eval" class="card">
      <h2>5. Interactive Out-of-Sample Forecast Comparison</h2>
      <p>Switch horizons below to inspect strictly chronological expanding-window trajectories and accuracy metrics (reconstructed in original inflation percentage points, zero data leakage):</p>
      <div class="tabs" id="horizonTabs">
        <button class="tab-btn active" data-key="A_h1">Track A: h = 1 Month</button>
        <button class="tab-btn" data-key="A_h3">Track A: h = 3 Months</button>
        <button class="tab-btn" data-key="A_h6">Track A: h = 6 Months</button>
        <button class="tab-btn" data-key="B_h1">Track B: 2023–2026M5 (h = 1)</button>
      </div>
      <div id="horizonTitle" style="font-weight:600; color:var(--navy); margin-bottom:0.35rem;"></div>
      <div class="chart-box"><canvas id="forecastChart"></canvas></div>
      <div class="table-wrap">
        <table id="metricsTable">
          <thead>
            <tr>
              <th>Model</th><th class="num">MAE (pp)</th><th class="num">RMSE (pp)</th><th class="num">MAPE (%)</th><th class="num">MASE</th><th class="num">Error SD</th><th class="num">Dir. Acc.</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </section>

    <section id="dm-tests" class="card">
      <h2>6. Harvey–Leybourne–Newbold (1997) Modified Diebold–Mariano Tests</h2>
      <p>Negative HLN-DM statistics indicate that Model 1 achieves lower out-of-sample forecast loss than Model 2:</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Track &amp; Horizon</th><th>Comparison (M1 vs. M2)</th><th class="num">L<sub>2</sub> HLN-DM</th><th class="num">L<sub>2</sub> p (2-s / 1-s)</th><th class="num">L<sub>1</sub> p (2-s / 1-s)</th><th>Empirical Verdict</th></tr>
          </thead>
          <tbody>
            <tr><td>Track A, h = 1</td><td>VAR(1) vs. Naive RW</td><td class="num">-2.528</td><td class="num">0.019** / 0.009</td><td class="num">0.006*** / 0.003</td><td>VAR significantly beats Naive</td></tr>
            <tr><td>Track A, h = 1</td><td>VAR(1) vs. SARIMA</td><td class="num">-0.013</td><td class="num">0.990 / 0.495</td><td class="num">0.988 / 0.506</td><td>Statistically tied at h = 1</td></tr>
            <tr class="highlight"><td>Track A, h = 3</td><td>VAR(1) vs. VECM(r=1)</td><td class="num">-2.325</td><td class="num"><strong>0.029**</strong> / 0.015</td><td class="num"><strong>0.022**</strong> / 0.011</td><td>Differenced VAR beats VECM</td></tr>
            <tr class="highlight"><td>Track A, h = 3</td><td>XGBoost-Multi vs. XGBoost-Uni</td><td class="num">-2.045</td><td class="num">0.053* / <strong>0.026**</strong></td><td class="num">0.135 / 0.067*</td><td>FX + PMS improves ML</td></tr>
            <tr class="highlight"><td>Track A, h = 6</td><td>XGBoost-Multi vs. XGBoost-Uni</td><td class="num">-2.482</td><td class="num"><strong>0.021**</strong> / 0.010</td><td class="num"><strong>0.001***</strong> / 0.0005</td><td>FX + PMS strongly improves ML</td></tr>
            <tr><td>Track A, h = 6</td><td>XGBoost-Multi vs. SARIMA</td><td class="num">-1.329</td><td class="num">0.197 / 0.098*</td><td class="num">0.375 / 0.188</td><td>-19.8% RMSE (small n = 24)</td></tr>
            <tr><td>Track B, h = 1</td><td>VAR(1) vs. SARIMA</td><td class="num">-1.156</td><td class="num">0.255 / 0.127</td><td class="num">0.136 / 0.068*</td><td>-20.3% RMSE across rebase</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="gallery" class="card">
      <h2>7. Complete Publication Figures (Click Any Figure to Zoom)</h2>
      <div class="fig-grid">
        <figure><img src="outputs/figures/fig01_series_levels_and_regimes.png" alt="Figure 1" loading="lazy" /><figcaption><strong>Figure 1.</strong> Levels of Headline Inflation, NGN/USD FX, and PMS Pump Price with structural regime breaks (2016–2026).</figcaption></figure>
        <figure><img src="outputs/figures/fig02_changes_and_rolling_volatility.png" alt="Figure 2" loading="lazy" /><figcaption><strong>Figure 2.</strong> Stationary monthly changes and 12-month rolling volatility clustering across regimes.</figcaption></figure>
        <figure><img src="outputs/figures/fig03_inflation_stl_and_seasonality.png" alt="Figure 3" loading="lazy" /><figcaption><strong>Figure 3.</strong> STL decomposition (Track A), calendar-month seasonal distribution, and cross-regime boxplots.</figcaption></figure>
        <figure><img src="outputs/figures/fig04_correlations_ccf_and_acf_pacf.png" alt="Figure 4" loading="lazy" /><figcaption><strong>Figure 4.</strong> Level correlations, lagged pass-through CCF (lags 1–2), and ACF/PACF of Δ Inflation.</figcaption></figure>
        <figure><img src="outputs/figures/fig05_sarima_diagnostics.png" alt="Figure 5" loading="lazy" /><figcaption><strong>Figure 5.</strong> SARIMA(2,1,2)(0,0,1)<sub>12</sub> residual diagnostics and Ljung–Box white-noise verification.</figcaption></figure>
        <figure><img src="outputs/figures/fig06_var_irf_and_fevd.png" alt="Figure 6" loading="lazy" /><figcaption><strong>Figure 6.</strong> VAR(1) orthogonalised impulse responses (95% CIs), cumulative pass-through, and FEVD.</figcaption></figure>
        <figure><img src="outputs/figures/fig07_xgboost_feature_importance.png" alt="Figure 7" loading="lazy" /><figcaption><strong>Figure 7.</strong> XGBoost-Multivariate split Gain importance vs. out-of-sample Permutation Importance.</figcaption></figure>
        <figure><img src="outputs/figures/fig08_forecast_comparison_track_a.png" alt="Figure 8" loading="lazy" /><figcaption><strong>Figure 8.</strong> Track A (2023–2024) forecast trajectories, multi-horizon RMSE bars, and cumulative squared errors.</figcaption></figure>
        <figure><img src="outputs/figures/fig09_forecast_comparison_track_b_and_errors.png" alt="Figure 9" loading="lazy" /><figcaption><strong>Figure 9.</strong> Track B (2023–2026M5) robustness trajectories and monthly forecast errors across the 2025 CPI rebasing.</figcaption></figure>
      </div>
    </section>

    <section id="policy" class="card">
      <h2>8. Policy Implications &amp; Study Limitations</h2>
      <div class="policy-grid">
        <div class="policy-item">
          <h4>1. Horizon-Stratified CBN Suite</h4>
          <p>Use parsimonious <strong>VAR(1)</strong> (benchmarked against SARIMA) for 1–3 month MPC nowcasting, and <strong>XGBoost-Multivariate / Random Forest</strong> for 6-month medium-term inflation projections.</p>
        </div>
        <div class="policy-item">
          <h4>2. Pre-Emptive Shock Calibration</h4>
          <p>Because FX and PMS pass-through peaks in 1–2 months and drives 25.7% of 12-month inflation variance, treat sharp NFEM or pump-price jumps as leading 1–2 quarter inflation signals.</p>
        </div>
        <div class="policy-item">
          <h4>3. FX &amp; Refining Coordination</h4>
          <p>Stabilising NFEM liquidity and competitive domestic refining dampens FX-to-PMS import-parity pass-through (<code>Corr = +0.323</code>), curbing cost-push amplification.</p>
        </div>
        <div class="policy-item">
          <h4>4. Linked CPI Back-Casting (NBS)</h4>
          <p>Publish back-casted linked CPI series concurrently with future rebasings so forecasters can isolate genuine disinflation from base-year jumps like Jan 2025's <code>−7.19 pp</code> drop.</p>
        </div>
      </div>
      <h3>Limitations &amp; Future Directions</h3>
      <p>Limitations include official vs. pre-2023 parallel FX spreads, modest post-rebasing history (17 months), and exclusion of diesel (AGO), broad money (M<sub>3</sub>), and agricultural security shocks. Future research should explore Bayesian VARs, MIDAS daily-FX regressions, hybrid VAR–XGBoost ensembles, and SHAP attribution.</p>
    </section>

    <section id="code" class="card">
      <h2>9. Reproducible Python Implementation</h2>
      <p>Every statistic, test, table, and figure in this study reproduces deterministically (<code>RANDOM_SEED = 42</code>) via six modular scripts hosted in the <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub repository</a>:</p>
      <ul>
        <li><code>src/01_acquire_data.py</code> — Official CBN API &amp; NBS PMS/CPI acquisition, reconciliation, and audit JSON.</li>
        <li><code>src/02_eda_and_stat_tests.py</code> — EDA, ADF/PP/KPSS/Zivot–Andrews, Granger causality, Johansen, Figures 1–4.</li>
        <li><code>src/03_sarima_model.py</code> — Training-only AICc/BIC SARIMA selection, Ljung–Box checks, Figure 5.</li>
        <li><code>src/04_var_vecm_models.py</code> — VAR(1) &amp; VECM(r=1), stability, block exogeneity, IRFs, FEVD, Figure 6.</li>
        <li><code>src/05_xgboost_model.py</code> — Causal feature engineering, 5-fold <code>TimeSeriesSplit</code> tuning, ablation, RF check, Figure 7.</li>
        <li><code>src/06_evaluation_and_plots.py</code> — Unified MAE/RMSE/MAPE/MASE, HLN Diebold–Mariano tests, Figures 8–9.</li>
        <li><code>src/07_build_word_report.py</code> &amp; <code>src/08_build_web_report.py</code> — Automated Word (.docx) &amp; GitHub Pages builders.</li>
      </ul>
    </section>

    <section id="references" class="card">
      <h2>10. Verifiable Academic References</h2>
      <ul class="refs">
        <li>Adebiyi, M. A., Adenuga, A. O., Abeng, M. O., Omanukwue, P. N., &amp; Ononugbo, M. C. (2010). <em>Inflation Forecasting Models for Nigeria</em>. Central Bank of Nigeria Occasional Paper No. 36, Abuja.</li>
        <li>Box, G. E. P., Jenkins, G. M., Reinsel, G. C., &amp; Ljung, G. M. (2015). <em>Time Series Analysis: Forecasting and Control</em> (5th ed.). John Wiley &amp; Sons.</li>
        <li>Central Bank of Nigeria (CBN). (2026). <em>Inflation Rates Database</em> &amp; <em>Daily Exchange Rates Database</em>. https://www.cbn.gov.ng/</li>
        <li>Chen, T., &amp; Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. <em>Proceedings of the 22nd ACM SIGKDD (KDD '16)</em>, 785–794. https://doi.org/10.1145/2939672.2939785</li>
        <li>Dickey, D. A., &amp; Fuller, W. A. (1979). Distribution of the Estimators for Autoregressive Time Series with a Unit Root. <em>Journal of the American Statistical Association</em>, 74(366a), 427–431.</li>
        <li>Diebold, F. X., &amp; Mariano, R. S. (1995). Comparing Predictive Accuracy. <em>Journal of Business &amp; Economic Statistics</em>, 13(3), 253–263.</li>
        <li>Doguwa, S. I., &amp; Alade, S. O. (2013). Short-term Inflation Forecasting Models for Nigeria. <em>CBN Journal of Applied Statistics</em>, 4(2), 1–29. https://doi.org/10.33429/2476-8472.1290</li>
        <li>Goldberg, P. K., &amp; Knetter, M. M. (1997). Goods Prices and Exchange Rates: What Have We Learned? <em>Journal of Economic Literature</em>, 35(3), 1243–1272.</li>
        <li>Granger, C. W. J. (1969). Investigating Causal Relations by Econometric Models and Cross-spectral Methods. <em>Econometrica</em>, 37(3), 424–438.</li>
        <li>Harvey, D., Leybourne, S., &amp; Newbold, P. (1997). Testing the Equality of Prediction Mean Squared Errors. <em>International Journal of Forecasting</em>, 13(2), 281–291.</li>
        <li>Hyndman, R. J., &amp; Koehler, A. B. (2006). Another look at measures of forecast accuracy. <em>International Journal of Forecasting</em>, 22(4), 679–688.</li>
        <li>Johansen, S. (1988). Statistical analysis of cointegration vectors. <em>Journal of Economic Dynamics and Control</em>, 12(2–3), 231–254.</li>
        <li>Kwiatkowski, D., Phillips, P. C. B., Schmidt, P., &amp; Shin, Y. (1992). Testing the null hypothesis of stationarity against the alternative of a unit root. <em>Journal of Econometrics</em>, 54(1–3), 159–178.</li>
        <li>Medeiros, M. C., Vasconcelos, G. F. R., Veiga, Á., &amp; Zilberman, E. (2021). Forecasting Inflation in a Data-Rich Environment: The Benefits of Machine Learning Methods. <em>Journal of Business &amp; Economic Statistics</em>, 39(1), 98–119.</li>
        <li>National Bureau of Statistics (NBS). (2026). <em>CPI Monthly Reports (Base: 2024 = 100)</em> &amp; <em>Premium Motor Spirit (Petrol) Price Watch</em>. https://nigerianstat.gov.ng/</li>
        <li>Phillips, P. C. B., &amp; Perron, P. (1988). Testing for a Unit Root in Time Series Regression. <em>Biometrika</em>, 75(2), 335–346.</li>
        <li>Sims, C. A. (1980). Macroeconomics and Reality. <em>Econometrica</em>, 48(1), 1–48.</li>
        <li>Taylor, J. B. (2000). Low inflation, pass-through, and the pricing power of firms. <em>European Economic Review</em>, 44(7), 1389–1408.</li>
        <li>Zivot, E., &amp; Andrews, D. W. K. (1992). Further Evidence on the Great Crash, the Oil-Price Shock, and the Unit-Root Hypothesis. <em>Journal of Business &amp; Economic Statistics</em>, 10(3), 251–270.</li>
      </ul>
    </section>
  </main>
</div>

<div class="lightbox" id="lightbox"><img id="lightboxImg" src="" alt="Expanded Figure" /></div>

<footer>
  Comparative Forecasting of Headline Inflation in Nigeria (2016–2026) &middot; Audited CBN &amp; NBS Primary Data &middot;
  <a href="{REPO_URL}" target="_blank" rel="noopener" style="color:var(--navy);">GitHub Repository</a> &middot;
  <a href="docs/Masters_Thesis_Nigeria_Inflation_Forecasting.docx" download style="color:var(--navy);">Download Master's Thesis (.docx)</a>
</footer>

<script>
const STUDY_DATA = {embedded_json};

// 1. Macro Series Explorer
const macroCtx = document.getElementById('macroChart').getContext('2d');
const macroMeta = {{
  inflation: {{ label: 'Headline Inflation (YoY %)', color: '#1B4F72', unit: '%' }},
  fx: {{ label: 'Official CBN NGN/USD Monthly Mean (₦)', color: '#117A65', unit: '₦/USD' }},
  pms: {{ label: 'NBS National Retail Petrol Price (₦/Litre)', color: '#B03A2E', unit: '₦/L' }}
}};
let macroChart = new Chart(macroCtx, {{
  type: 'line',
  data: {{
    labels: STUDY_DATA.macro.dates,
    datasets: [{{
      label: macroMeta.inflation.label,
      data: STUDY_DATA.macro.inflation,
      borderColor: macroMeta.inflation.color,
      backgroundColor: 'rgba(27, 79, 114, 0.10)',
      borderWidth: 2.3,
      pointRadius: 1.8,
      fill: true,
      tension: 0.15
    }}]
  }},
  options: {{
    responsive: true,
    maintainAspectRatio: false,
    interaction: {{ mode: 'index', intersect: false }},
    plugins: {{ legend: {{ position: 'top' }} }},
    scales: {{
      x: {{ ticks: {{ maxTicksLimit: 12 }} }},
      y: {{ title: {{ display: true, text: macroMeta.inflation.unit }} }}
    }}
  }}
}});

document.querySelectorAll('#macroTabs .tab-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#macroTabs .tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    const key = btn.dataset.series;
    const m = macroMeta[key];
    macroChart.data.datasets[0].label = m.label;
    macroChart.data.datasets[0].data = STUDY_DATA.macro[key];
    macroChart.data.datasets[0].borderColor = m.color;
    macroChart.data.datasets[0].backgroundColor = m.color + '1A';
    macroChart.options.scales.y.title.text = m.unit;
    macroChart.update();
  }});
}});

// 2. FEVD Stacked Bar Chart
new Chart(document.getElementById('fevdChart').getContext('2d'), {{
  type: 'bar',
  data: {{
    labels: STUDY_DATA.fevd.horizons.map(h => 'h=' + h),
    datasets: [
      {{ label: 'Own Inflation Shocks (%)', data: STUDY_DATA.fevd.own, backgroundColor: '#1B4F72' }},
      {{ label: 'Exchange Rate Shocks (%)', data: STUDY_DATA.fevd.fx, backgroundColor: '#117A65' }},
      {{ label: 'Petrol (PMS) Shocks (%)', data: STUDY_DATA.fevd.pms, backgroundColor: '#B03A2E' }}
    ]
  }},
  options: {{
    responsive: true,
    maintainAspectRatio: false,
    scales: {{
      x: {{ stacked: true }},
      y: {{ stacked: true, max: 100, title: {{ display: true, text: 'Variance Share (%)' }} }}
    }}
  }}
}});

// 3. Interactive Horizon Forecast Switcher
const fcCtx = document.getElementById('forecastChart').getContext('2d');
let fcChart = new Chart(fcCtx, {{
  type: 'line',
  data: {{ labels: [], datasets: [] }},
  options: {{
    responsive: true,
    maintainAspectRatio: false,
    interaction: {{ mode: 'index', intersect: false }},
    plugins: {{ legend: {{ position: 'top' }} }},
    scales: {{ y: {{ title: {{ display: true, text: 'Headline Inflation (YoY %)' }} }} }}
  }}
}});

function renderHorizon(key) {{
  const fc = STUDY_DATA.forecasts[key];
  const rows = STUDY_DATA.metrics[key];
  document.getElementById('horizonTitle').textContent = fc.label;
  fcChart.data.labels = fc.dates;
  fcChart.data.datasets = [
    {{ label: 'Actual (NBS/CBN)', data: fc.actual, borderColor: '#111827', borderWidth: 2.8, pointRadius: 3.2, tension: 0.1 }},
    {{ label: 'SARIMA', data: fc.sarima, borderColor: '#2E86C1', borderDash: [6, 4], borderWidth: 2.0, pointRadius: 1.5, tension: 0.1 }},
    {{ label: 'VAR(1)', data: fc.var, borderColor: '#117A65', borderDash: [8, 3, 2, 3], borderWidth: 2.2, pointRadius: 1.8, tension: 0.1 }},
    {{ label: 'XGBoost-Multi', data: fc.xgb_multi, borderColor: '#C0392B', borderWidth: 2.2, pointRadius: 1.8, tension: 0.1 }},
    {{ label: 'VECM (r=1)', data: fc.vecm, borderColor: '#7D3C98', borderDash: [2, 3], borderWidth: 1.7, pointRadius: 1.2, tension: 0.1 }}
  ];
  fcChart.update();

  // Populate metrics table, highlighting minimum RMSE row
  const minRmse = Math.min(...rows.map(r => r.rmse));
  const tbody = document.querySelector('#metricsTable tbody');
  tbody.innerHTML = rows.map(r => `
    <tr class="${{r.rmse === minRmse ? 'highlight' : ''}}">
      <td>${{r.model}} ${{r.rmse === minRmse ? '<span class="badge win">Best RMSE</span>' : ''}}</td>
      <td class="num">${{Number(r.mae).toFixed(4)}}</td>
      <td class="num">${{Number(r.rmse).toFixed(4)}}</td>
      <td class="num">${{Number(r.mape_pct).toFixed(2)}}%</td>
      <td class="num">${{Number(r.mase).toFixed(3)}}</td>
      <td class="num">${{Number(r.err_sd).toFixed(4)}}</td>
      <td class="num">${{r.dir_acc_pct > 0 ? Number(r.dir_acc_pct).toFixed(1) + '%' : '—'}}</td>
    </tr>
  `).join('');
}}

document.querySelectorAll('#horizonTabs .tab-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#horizonTabs .tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderHorizon(btn.dataset.key);
  }});
}});
renderHorizon('A_h1');

// 4. Lightbox for figures
const lb = document.getElementById('lightbox');
const lbImg = document.getElementById('lightboxImg');
document.querySelectorAll('figure img').forEach(img => {{
  img.addEventListener('click', () => {{
    lbImg.src = img.src;
    lb.classList.add('open');
  }});
}});
lb.addEventListener('click', () => lb.classList.remove('open'));

// 5. Scrollspy TOC
const sections = document.querySelectorAll('section.card');
const navLinks = document.querySelectorAll('.toc a');
const obs = new IntersectionObserver(entries => {{
  entries.forEach(e => {{
    if (e.isIntersecting) {{
      navLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + e.target.id));
    }}
  }});
}}, {{ rootMargin: '-20% 0px -65% 0px' }});
sections.forEach(s => obs.observe(s));
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Saved interactive GitHub Pages web report: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_html()
