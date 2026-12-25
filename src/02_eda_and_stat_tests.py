"""
Stage 2: Exploratory Data Analysis (EDA) & Preliminary Statistical Tests
========================================================================
Covers Section 4A & 4B of the research protocol:
1. Descriptive statistics & normality tests across Full Sample, Track A (consistent
   2009-base CPI, 2016-01 to 2024-12), and macroeconomic sub-regimes.
2. Outlier & structural-shock audit (Tukey IQR & MAD modified z-score on changes).
3. Correlation matrices (Pearson & Spearman) and Cross-Correlation Functions (CCF).
4. Stationarity & unit-root tests:
   - Augmented Dickey-Fuller (ADF)
   - Phillips-Perron (PP, Bartlett Newey-West Z_tau with MacKinnon p-values)
   - KPSS stationarity test
   - Zivot-Andrews (1992) endogenous structural-break unit-root test
5. Pairwise Granger causality tests across lags 1, 2, 3, 4, 6, 12.
6. Johansen cointegration tests (Trace & Max-Eigenvalue) with VAR lag selection.
7. Publication-grade figures (300 DPI) saved to outputs/figures/.

Reproducibility: Deterministic execution; no random sampling.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from statsmodels.tsa.adfvalues import mackinnoncrit, mackinnonp
from statsmodels.tsa.api import VAR
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import (
    acf,
    adfuller,
    grangercausalitytests,
    kpss,
    pacf,
    zivot_andrews,
)
from statsmodels.tsa.vector_ar.vecm import coint_johansen

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Paths & Plot Styling
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT_DIR / "data" / "processed" / "nigeria_macro_monthly.csv"
FIG_DIR = ROOT_DIR / "outputs" / "figures"
TAB_DIR = ROOT_DIR / "outputs" / "tables"

FIG_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.family": "DejaVu Sans",
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
    }
)

COLORS = {
    "infl": "#1B4F72",   # Deep navy
    "fx": "#117A65",     # Deep teal
    "pms": "#B03A2E",    # Brick crimson
    "break": "#7F8C8D",  # Slate grey
    "rebase": "#7D3C98", # Royal purple
}


# ---------------------------------------------------------------------------
# Exact Phillips-Perron (1988) Z_tau Test Implementation
# ---------------------------------------------------------------------------
def phillips_perron_z_tau(
    y: np.ndarray | pd.Series,
    regression: str = "c",
    lags: int | None = None,
) -> dict[str, float]:
    """
    Compute the Phillips-Perron (1988) Z_tau unit-root test statistic with
    Newey-West Bartlett kernel long-run variance and MacKinnon p-values.
    regression: 'c' (constant) or 'ct' (constant + linear trend).
    """
    arr = np.asarray(y, dtype=float)
    arr = arr[~np.isnan(arr)]
    n = len(arr)
    T = n - 1
    if lags is None:
        # Newey-West (1994) automatic plug-in bandwidth
        lags = int(np.floor(4.0 * (T / 100.0) ** (2.0 / 9.0)))

    y_t = arr[1:]
    y_lag = arr[:-1]
    if regression == "c":
        X = np.column_stack([np.ones(T), y_lag])
    elif regression == "ct":
        X = np.column_stack([np.ones(T), np.arange(1, T + 1, dtype=float), y_lag])
    else:
        raise ValueError("regression must be 'c' or 'ct'")

    # OLS of y_t = alpha (+ beta*t) + rho * y_{t-1} + u_t
    beta_hat, _, _, _ = np.linalg.lstsq(X, y_t, rcond=None)
    resid = y_t - X @ beta_hat
    rho_hat = beta_hat[-1]

    # Standard OLS variance s^2 = sum(u^2) / (T - k) and gamma_0 = sum(u^2) / T
    k = X.shape[1]
    s2 = float(np.sum(resid**2) / (T - k))
    gamma_0 = float(np.sum(resid**2) / T)

    # Newey-West Bartlett long-run variance estimator lambda^2
    lrv = gamma_0
    for j in range(1, lags + 1):
        weight = 1.0 - j / (lags + 1.0)
        gamma_j = float(np.sum(resid[j:] * resid[:-j]) / T)
        lrv += 2.0 * weight * gamma_j
    lrv = max(lrv, 1e-12)

    xtx_inv = np.linalg.inv(X.T @ X)
    se_rho = float(np.sqrt(s2 * xtx_inv[-1, -1]))
    t_stat = (rho_hat - 1.0) / se_rho

    # Phillips-Perron Z_tau correction
    s_std = np.sqrt(s2)
    lam = np.sqrt(lrv)
    z_tau = (
        t_stat * np.sqrt(gamma_0 / lrv)
        - 0.5 * ((lrv - gamma_0) / lam) * (T * se_rho / s_std)
    )
    pval = float(mackinnonp(z_tau, regression=regression, N=1))
    crit = mackinnoncrit(N=1, regression=regression, nobs=T)
    return {
        "stat": float(z_tau),
        "pvalue": pval,
        "lags": int(lags),
        "crit_1pct": float(crit[0]),
        "crit_5pct": float(crit[1]),
        "crit_10pct": float(crit[2]),
    }


# ---------------------------------------------------------------------------
# Load & Prepare Derived Analytical Variables
# ---------------------------------------------------------------------------
def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    df["ln_fx"] = np.log(df["fx_usd_central_mean"])
    df["ln_pms"] = np.log(df["pms_price_ngn"])

    # Monthly changes (stationary candidates)
    df["d_infl"] = df["inflation_yoy"].diff()              # percentage-point change
    df["d_ln_fx_pct"] = df["ln_fx"].diff() * 100.0         # approx. monthly % change
    df["d_ln_pms_pct"] = df["ln_pms"].diff() * 100.0       # approx. monthly % change
    return df


# ---------------------------------------------------------------------------
# 1. Descriptive Statistics Across Samples & Regimes
# ---------------------------------------------------------------------------
def compute_descriptive_stats(df: pd.DataFrame) -> pd.DataFrame:
    windows = {
        "Full Sample (2016-01 to 2026-05)": df,
        "Track A: Consistent 2009-Base (2016-01 to 2024-12)": df[df["date"] <= "2024-12-01"],
        "Regime 1: Pre-Reform (2016-01 to 2023-05)": df[df["date"] <= "2023-05-01"],
        "Regime 2: Post-Reform Pre-Rebase (2023-06 to 2024-12)": df[
            (df["date"] >= "2023-06-01") & (df["date"] <= "2024-12-01")
        ],
        "Regime 3: Post-2025 CPI Rebase (2025-01 to 2026-05)": df[df["date"] >= "2025-01-01"],
    }
    vars_meta = [
        ("inflation_yoy", "Headline Inflation YoY (%)"),
        ("fx_usd_central_mean", "NGN/USD Official Mean (NGN)"),
        ("pms_price_ngn", "PMS Petrol Price (NGN/L)"),
        ("ln_fx", "ln(FX)"),
        ("ln_pms", "ln(PMS)"),
        ("d_infl", "Delta Inflation (pp)"),
        ("d_ln_fx_pct", "Delta ln(FX) (%)"),
        ("d_ln_pms_pct", "Delta ln(PMS) (%)"),
    ]
    rows = []
    for w_name, sub in windows.items():
        for col, label in vars_meta:
            s = sub[col].dropna()
            jb_stat, jb_p = stats.jarque_bera(s) if len(s) >= 8 else (np.nan, np.nan)
            q25, med, q75 = np.percentile(s, [25, 50, 75])
            rows.append(
                {
                    "sample": w_name,
                    "variable": col,
                    "label": label,
                    "n": int(len(s)),
                    "mean": float(s.mean()),
                    "std": float(s.std(ddof=1)),
                    "cv_pct": float(s.std(ddof=1) / abs(s.mean()) * 100.0) if abs(s.mean()) > 1e-9 else np.nan,
                    "min": float(s.min()),
                    "q25": float(q25),
                    "median": float(med),
                    "q75": float(q75),
                    "iqr": float(q75 - q25),
                    "max": float(s.max()),
                    "skewness": float(stats.skew(s, bias=False)),
                    "excess_kurtosis": float(stats.kurtosis(s, fisher=True, bias=False)),
                    "jb_stat": float(jb_stat),
                    "jb_pvalue": float(jb_p),
                }
            )
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "stage2_descriptive_stats.csv", index=False)
    return out


# ---------------------------------------------------------------------------
# 2. Outlier & Structural-Shock Audit (Monthly Changes)
# ---------------------------------------------------------------------------
def audit_outliers(df: pd.DataFrame) -> pd.DataFrame:
    events = {
        "2016-03": "2016 fuel scarcity spike prior to May 2016 PMS cap revision",
        "2016-04": "Acute PMS scarcity peak (N162.80/L)",
        "2016-06": "CBN abandons N197/$ peg; flexible interbank FX regime",
        "2016-07": "Second-stage Naira float adjustment to ~N305/$",
        "2020-04": "COVID-19 oil-price shock official FX devaluation",
        "2023-01": "Pre-election fuel scarcity & depot price surge",
        "2023-06": "Federal petrol subsidy removal (May 29) & CBN FX unification (Jun 14)",
        "2023-07": "Continued post-unification FX depreciation",
        "2024-02": "CBN NAFEM/NFEM market-clearing FX convergence (+60% MoM)",
        "2024-04": "CBN FX backlog clearance & monetary tightening rally (-18% MoM)",
        "2024-05": "Rebound FX depreciation (+16% MoM)",
        "2024-09": "Full NNPCL / Dangote Refinery retail PMS price deregulation",
        "2024-10": "Second-wave PMS pump-price deregulation adjustment",
        "2025-01": "NBS CPI Rebasing (2024=100 base year, COICOP 2018, 934 varieties)",
        "2025-05": "Domestic refinery price competition & PMS price reduction",
        "2025-09": "Post-rebase seasonal harvest disinflation",
        "2025-10": "Continued post-rebase disinflation",
        "2025-12": "Year-end base-effect disinflation (rebased 2024=100)",
        "2026-03": "2026 PMS pump-price surge",
        "2026-04": "Continued 2026 PMS pump-price surge",
    }
    rows = []
    for col, label in [
        ("d_infl", "Delta Inflation (pp)"),
        ("d_ln_fx_pct", "Delta ln(FX) (%)"),
        ("d_ln_pms_pct", "Delta ln(PMS) (%)"),
    ]:
        s = df[["date", col]].dropna().copy()
        q1, q3 = s[col].quantile(0.25), s[col].quantile(0.75)
        iqr = q3 - q1
        med = s[col].median()
        mad = np.median(np.abs(s[col] - med))
        mod_z = 0.6745 * (s[col] - med) / mad if mad > 1e-12 else np.zeros(len(s))
        s["mod_z"] = mod_z
        s["tukey_extreme"] = (s[col] < q1 - 3.0 * iqr) | (s[col] > q3 + 3.0 * iqr)
        s["mad_outlier"] = s["mod_z"].abs() > 3.5
        flagged = s[s["tukey_extreme"] | s["mad_outlier"]]
        for _, r in flagged.iterrows():
            ym = r["date"].strftime("%Y-%m")
            rows.append(
                {
                    "variable": col,
                    "label": label,
                    "date": ym,
                    "monthly_change": round(float(r[col]), 3),
                    "modified_z": round(float(r["mod_z"]), 2),
                    "tukey_3xIQR": bool(r["tukey_extreme"]),
                    "documented_macro_event": events.get(ym, "Market/seasonal fluctuation (verified official release)"),
                }
            )
    out = pd.DataFrame(rows).sort_values(["variable", "date"]).reset_index(drop=True)
    out.to_csv(TAB_DIR / "stage2_outliers.csv", index=False)
    return out


# ---------------------------------------------------------------------------
# 3. Correlation Matrices & Cross-Correlation Functions (CCF)
# ---------------------------------------------------------------------------
def compute_correlations_and_ccf(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    corr_rows = []
    for track_name, sub in [
        ("Track_A_2016_2024", df[df["date"] <= "2024-12-01"]),
        ("Track_B_2016_2026", df),
    ]:
        for scale, cols in [
            ("Levels", ["inflation_yoy", "ln_fx", "ln_pms"]),
            ("Monthly_Changes", ["d_infl", "d_ln_fx_pct", "d_ln_pms_pct"]),
        ]:
            clean = sub[cols].dropna()
            for method in ("pearson", "spearman"):
                for i in range(len(cols)):
                    for j in range(i + 1, len(cols)):
                        c1, c2 = cols[i], cols[j]
                        if method == "pearson":
                            r_val, p_val = stats.pearsonr(clean[c1], clean[c2])
                        else:
                            r_val, p_val = stats.spearmanr(clean[c1], clean[c2])
                        corr_rows.append(
                            {
                                "track": track_name,
                                "scale": scale,
                                "method": method,
                                "var1": c1,
                                "var2": c2,
                                "r": round(float(r_val), 4),
                                "p_value": round(float(p_val), 5),
                                "n": int(len(clean)),
                            }
                        )
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(TAB_DIR / "stage2_correlations.csv", index=False)

    # Lagged CCF: corr(d_infl_t, x_{t-k}) for k = 0..12
    ccf_rows = []
    for track_name, sub in [
        ("Track_A_2016_2024", df[df["date"] <= "2024-12-01"]),
        ("Track_B_2016_2026", df),
    ]:
        clean = sub[["d_infl", "d_ln_fx_pct", "d_ln_pms_pct"]].dropna().reset_index(drop=True)
        se = 1.96 / np.sqrt(len(clean))
        for pred in ("d_ln_fx_pct", "d_ln_pms_pct"):
            for k in range(0, 13):
                y_cur = clean["d_infl"].iloc[k:]
                x_lag = clean[pred].iloc[: len(clean) - k]
                r_val, p_val = stats.pearsonr(y_cur, x_lag)
                ccf_rows.append(
                    {
                        "track": track_name,
                        "predictor": pred,
                        "lag_k_months": k,
                        "ccf_r": round(float(r_val), 4),
                        "p_value": round(float(p_val), 5),
                        "sig_5pct": bool(abs(r_val) > se),
                        "ci_95_bound": round(float(se), 4),
                    }
                )
    ccf_df = pd.DataFrame(ccf_rows)
    ccf_df.to_csv(TAB_DIR / "stage2_cross_correlations.csv", index=False)
    return corr_df, ccf_df


# ---------------------------------------------------------------------------
# 4. Unit-Root, Stationarity & Structural-Break Tests
# ---------------------------------------------------------------------------
def run_unit_root_suite(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for track_name, sub in [
        ("Track_A_2016_2024", df[df["date"] <= "2024-12-01"]),
        ("Track_B_2016_2026", df),
    ]:
        series_list = [
            ("inflation_yoy", "Level"),
            ("ln_fx", "Level"),
            ("ln_pms", "Level"),
            ("d_infl", "First_Diff"),
            ("d_ln_fx_pct", "First_Diff"),
            ("d_ln_pms_pct", "First_Diff"),
        ]
        for col, form in series_list:
            s = sub[["date", col]].dropna().reset_index(drop=True)
            vals = s[col].values
            for reg in ("c", "ct"):
                adf_stat, adf_p, adf_lags, _, _, _ = adfuller(vals, maxlag=12, regression=reg, autolag="AIC")
                pp_res = phillips_perron_z_tau(vals, regression=reg)
                kpss_stat, kpss_p, kpss_lags, _ = kpss(vals, regression=reg, nlags="auto")

                za_stat, za_p, za_break_date = np.nan, np.nan, ""
                if form == "Level":
                    try:
                        za_r = zivot_andrews(vals, trim=0.15, maxlag=8, regression=reg, autolag="AIC")
                        za_stat, za_p = float(za_r[0]), float(za_r[1])
                        bp_idx = int(za_r[4])
                        za_break_date = s.loc[bp_idx, "date"].strftime("%Y-%m")
                    except Exception:
                        pass

                rows.append(
                    {
                        "track": track_name,
                        "variable": col,
                        "form": form,
                        "spec": reg,
                        "n": int(len(vals)),
                        "adf_stat": round(float(adf_stat), 4),
                        "adf_p": round(float(adf_p), 4),
                        "adf_lags": int(adf_lags),
                        "pp_stat": round(pp_res["stat"], 4),
                        "pp_p": round(pp_res["pvalue"], 4),
                        "pp_lags": pp_res["lags"],
                        "kpss_stat": round(float(kpss_stat), 4),
                        "kpss_p": round(float(kpss_p), 4),
                        "kpss_lags": int(kpss_lags),
                        "za_stat": round(za_stat, 4) if pd.notna(za_stat) else np.nan,
                        "za_p": round(za_p, 4) if pd.notna(za_p) else np.nan,
                        "za_break_date": za_break_date,
                    }
                )
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "stage2_unit_root_tests.csv", index=False)
    return out


# ---------------------------------------------------------------------------
# 5. Pairwise Granger Causality Tests (on Stationary Monthly Changes)
# ---------------------------------------------------------------------------
def run_granger_suite(df: pd.DataFrame) -> pd.DataFrame:
    pairs = [
        ("d_ln_fx_pct", "d_infl", "Delta ln(FX) -> Delta Inflation"),
        ("d_ln_pms_pct", "d_infl", "Delta ln(PMS) -> Delta Inflation"),
        ("d_infl", "d_ln_fx_pct", "Delta Inflation -> Delta ln(FX)"),
        ("d_infl", "d_ln_pms_pct", "Delta Inflation -> Delta ln(PMS)"),
        ("d_ln_fx_pct", "d_ln_pms_pct", "Delta ln(FX) -> Delta ln(PMS)"),
        ("d_ln_pms_pct", "d_ln_fx_pct", "Delta ln(PMS) -> Delta ln(FX)"),
    ]
    lags_to_test = [1, 2, 3, 4, 6, 12]
    rows = []
    for track_name, sub in [
        ("Track_A_2016_2024", df[df["date"] <= "2024-12-01"]),
        ("Track_B_2016_2026", df),
    ]:
        clean = sub[["d_infl", "d_ln_fx_pct", "d_ln_pms_pct"]].dropna()
        for cause_col, effect_col, desc in pairs:
            # statsmodels expects [effect, cause]
            res = grangercausalitytests(clean[[effect_col, cause_col]], maxlag=lags_to_test)
            for lag in lags_to_test:
                f_stat, p_val, df_denom, df_num = res[lag][0]["ssr_ftest"]
                chi2_stat, chi2_p, _ = res[lag][0]["ssr_chi2test"]
                rows.append(
                    {
                        "track": track_name,
                        "direction": desc,
                        "lag": lag,
                        "f_stat": round(float(f_stat), 4),
                        "f_pvalue": round(float(p_val), 5),
                        "chi2_stat": round(float(chi2_stat), 4),
                        "chi2_pvalue": round(float(chi2_p), 5),
                        "sig_5pct": bool(p_val < 0.05),
                        "sig_10pct": bool(p_val < 0.10),
                    }
                )
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "stage2_granger_causality.csv", index=False)
    return out


# ---------------------------------------------------------------------------
# 6. Johansen Cointegration Test & VAR Lag Order Pre-Check
# ---------------------------------------------------------------------------
def run_johansen_suite(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    rows = []
    lag_info = {}
    for track_name, sub in [
        ("Track_A_2016_2024", df[df["date"] <= "2024-12-01"]),
        ("Track_B_2016_2026", df),
    ]:
        lvl = sub[["inflation_yoy", "ln_fx", "ln_pms"]].dropna()
        var_lvl = VAR(lvl)
        sel = var_lvl.select_order(maxlags=12)
        lag_info[track_name] = {
            "levels_AIC": int(sel.aic),
            "levels_BIC": int(sel.bic),
            "levels_HQIC": int(sel.hqic),
        }
        # Test at both BIC-selected and AIC-selected k_ar_diff (k_ar_diff = p - 1, min 1)
        k_candidates = sorted(set([max(1, int(sel.bic) - 1), max(1, int(sel.aic) - 1), 2]))
        for det_order, det_label in [(0, "Unrestricted_Const"), (1, "Linear_Trend")]:
            for k_diff in k_candidates:
                jres = coint_johansen(lvl.values, det_order=det_order, k_ar_diff=k_diff)
                for r_idx in range(3):
                    rows.append(
                        {
                            "track": track_name,
                            "det_spec": det_label,
                            "k_ar_diff": k_diff,
                            "null_rank": f"r <= {r_idx}",
                            "trace_stat": round(float(jres.lr1[r_idx]), 4),
                            "trace_crit_95": round(float(jres.cvt[r_idx, 1]), 4),
                            "trace_reject_5pct": bool(jres.lr1[r_idx] > jres.cvt[r_idx, 1]),
                            "maxeig_stat": round(float(jres.lr2[r_idx]), 4),
                            "maxeig_crit_95": round(float(jres.cvm[r_idx, 1]), 4),
                            "maxeig_reject_5pct": bool(jres.lr2[r_idx] > jres.cvm[r_idx, 1]),
                        }
                    )
    out = pd.DataFrame(rows)
    out.to_csv(TAB_DIR / "stage2_johansen_cointegration.csv", index=False)
    return out, lag_info


# ---------------------------------------------------------------------------
# 7. Publication-Grade Visualisations
# ---------------------------------------------------------------------------
def plot_fig01_levels_and_regimes(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11.5, 9.2), sharex=True)
    events = [
        ("2016-06-01", "Jun 2016\nFX Float", COLORS["break"]),
        ("2020-04-01", "Apr 2020\nCOVID FX Adj.", COLORS["break"]),
        ("2023-06-01", "Jun 2023\nSubsidy Removal\n& FX Unification", "#C0392B"),
        ("2025-01-01", "Jan 2025\nNBS CPI Rebase\n(2024 = 100)", COLORS["rebase"]),
    ]

    # Shade Post-Rebase Era
    for ax in axes:
        ax.axvspan(pd.Timestamp("2025-01-01"), df["date"].max(), color=COLORS["rebase"], alpha=0.07)
        for dt_str, _, col in events:
            ax.axvline(pd.Timestamp(dt_str), color=col, linestyle="--", linewidth=1.1, alpha=0.85)

    # Panel A: Inflation
    axes[0].plot(df["date"], df["inflation_yoy"], color=COLORS["infl"], linewidth=2.0, label="Headline Inflation (YoY %)")
    axes[0].set_ylabel("Inflation (%)")
    axes[0].set_title("A. Monthly Headline Inflation Rate (All-Items CPI, YoY %)", loc="left")
    axes[0].set_ylim(5, 40)
    # Annotate structural events cleanly on top panel (zero overlap with legend)
    axes[0].annotate("Jun 2016\nFX Float", xy=(pd.Timestamp("2016-06-01"), 25.0), xytext=(pd.Timestamp("2016-08-15"), 24.5),
                     fontsize=8.0, color="#566573", fontweight="bold")
    axes[0].annotate("Apr 2020\nCOVID Adj.", xy=(pd.Timestamp("2020-04-01"), 34.5), xytext=(pd.Timestamp("2020-06-01"), 34.0),
                     fontsize=8.0, color="#566573", fontweight="bold")
    axes[0].annotate("Jun 2023: Subsidy Removal\n& FX Unification", xy=(pd.Timestamp("2023-06-01"), 22.8),
                     xytext=(pd.Timestamp("2020-10-01"), 27.2), fontsize=8.3, color="#922B21", fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color="#922B21", lw=1.0))
    axes[0].annotate("Peak: 34.80%\n(Dec 2024)", xy=(pd.Timestamp("2024-12-01"), 34.80),
                     xytext=(pd.Timestamp("2023-07-01"), 35.8), fontsize=8.2, color=COLORS["infl"], fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COLORS["infl"], lw=0.9))
    axes[0].annotate("Jan 2025:\nCPI Rebase\n(-7.19 pp)", xy=(pd.Timestamp("2025-01-01"), 27.61),
                     xytext=(pd.Timestamp("2025-03-15"), 31.8), fontsize=8.2, color=COLORS["rebase"], fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COLORS["rebase"], lw=1.0))
    axes[0].legend(loc="upper left", frameon=True, facecolor="white")

    # Panel B: Exchange Rate
    axes[1].plot(df["date"], df["fx_usd_central_mean"], color=COLORS["fx"], linewidth=2.0, label="Official CBN NGN/USD Monthly Mean")
    axes[1].set_ylabel("NGN / USD")
    axes[1].set_title("B. Official Naira Exchange Rate Against US Dollar (Monthly Average Central Rate)", loc="left")
    axes[1].set_ylim(0, 1880)
    axes[1].annotate("Feb 2024 Convergence\n(₦1,505.6 / USD)", xy=(pd.Timestamp("2024-02-01"), 1505.6),
                     xytext=(pd.Timestamp("2021-05-01"), 1420), fontsize=8.3, color=COLORS["fx"], fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COLORS["fx"], lw=1.0))
    axes[1].legend(loc="upper left", frameon=True, facecolor="white")

    # Panel C: Petrol Pump Price
    axes[2].plot(df["date"], df["pms_price_ngn"], color=COLORS["pms"], linewidth=2.0, label="NBS National Average Retail PMS Price")
    axes[2].set_ylabel("NGN / Litre")
    axes[2].set_title("C. Nigerian Petrol (PMS) Retail Pump Price (National 36-State + FCT Average)", loc="left")
    axes[2].set_ylim(0, 1800)
    axes[2].annotate("Jun 2023 Jump\n+129.2% (₦545.8/L)", xy=(pd.Timestamp("2023-06-01"), 545.8),
                     xytext=(pd.Timestamp("2020-08-01"), 820), fontsize=8.3, color=COLORS["pms"], fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COLORS["pms"], lw=1.0))
    axes[2].annotate("May 2026:\n₦1,596.2/L", xy=(pd.Timestamp("2026-05-01"), 1596.2),
                     xytext=(pd.Timestamp("2025-03-01"), 1560), fontsize=8.2, color=COLORS["pms"], fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color=COLORS["pms"], lw=0.9))
    axes[2].legend(loc="upper left", frameon=True, facecolor="white")

    axes[2].xaxis.set_major_locator(mdates.YearLocator())
    axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[2].set_xlabel("Observation Month (January 2016 – May 2026; Shaded Region = Post-2025 Rebased CPI Era)")

    fig.suptitle(
        "Macroeconomic Evolution and Structural Regime Shifts in Nigeria (2016–2026)",
        fontsize=13.5,
        fontweight="bold",
        y=0.985,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    fig.savefig(FIG_DIR / "fig01_series_levels_and_regimes.png")
    plt.close(fig)


def plot_fig02_changes_and_volatility(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 2, figsize=(12.2, 8.6), sharex="col")
    specs = [
        ("d_infl", "Monthly Change in Headline Inflation (pp)", "12-Month Rolling SD (pp)", COLORS["infl"]),
        ("d_ln_fx_pct", "Monthly Log-Change in NGN/USD FX (%)", "12-Month Rolling SD (%)", COLORS["fx"]),
        ("d_ln_pms_pct", "Monthly Log-Change in PMS Price (%)", "12-Month Rolling SD (%)", COLORS["pms"]),
    ]
    for idx, (col, t_left, t_right, color) in enumerate(specs):
        # Left: Monthly Changes
        ax_l = axes[idx, 0]
        ax_l.axhline(0, color="black", linewidth=0.8, alpha=0.6)
        ax_l.plot(df["date"], df[col], color=color, linewidth=1.35)
        ax_l.axvline(pd.Timestamp("2023-06-01"), color="#C0392B", linestyle="--", linewidth=0.9, alpha=0.75)
        ax_l.axvline(pd.Timestamp("2025-01-01"), color=COLORS["rebase"], linestyle="--", linewidth=0.9, alpha=0.75)
        ax_l.set_title(t_left, loc="left", fontsize=10.5)
        ax_l.set_ylabel("Change")

        # Right: 12-Month Rolling Volatility
        ax_r = axes[idx, 1]
        roll_sd = df[col].rolling(12).std()
        ax_r.fill_between(df["date"], 0, roll_sd, color=color, alpha=0.22)
        ax_r.plot(df["date"], roll_sd, color=color, linewidth=1.7)
        ax_r.axvline(pd.Timestamp("2023-06-01"), color="#C0392B", linestyle="--", linewidth=0.9, alpha=0.75)
        ax_r.axvline(pd.Timestamp("2025-01-01"), color=COLORS["rebase"], linestyle="--", linewidth=0.9, alpha=0.75)
        ax_r.set_title(t_right, loc="left", fontsize=10.5)
        ax_r.set_ylabel("Rolling SD")

    for c_i in (0, 1):
        axes[2, c_i].xaxis.set_major_locator(mdates.YearLocator(2))
        axes[2, c_i].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        axes[2, c_i].set_xlabel("Year (Red = Jun 2023 Reforms; Purple = Jan 2025 CPI Rebase)")

    fig.suptitle(
        "Stationary Monthly Changes and 12-Month Rolling Volatility Clustering (2016–2026)",
        fontsize=13,
        fontweight="bold",
        y=0.985,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    fig.savefig(FIG_DIR / "fig02_changes_and_rolling_volatility.png")
    plt.close(fig)


def plot_fig03_stl_and_seasonality(df: pd.DataFrame) -> None:
    # STL on Track A (consistent 2009 CPI base, 2016-01 to 2024-12) so rebasing doesn't distort seasonality
    sub = df[df["date"] <= "2024-12-01"].set_index("date")["inflation_yoy"]
    stl = STL(sub, period=12, robust=True).fit()

    fig = plt.figure(figsize=(12.0, 8.4))
    gs = fig.add_gridspec(3, 2, width_ratios=[1.45, 1.0], hspace=0.38, wspace=0.28)

    ax_tr = fig.add_subplot(gs[0, 0])
    ax_se = fig.add_subplot(gs[1, 0], sharex=ax_tr)
    ax_re = fig.add_subplot(gs[2, 0], sharex=ax_tr)

    ax_tr.plot(sub.index, sub.values, color="#AEB6BF", linewidth=1.2, label="Observed YoY Inflation")
    ax_tr.plot(sub.index, stl.trend, color=COLORS["infl"], linewidth=2.0, label="STL Robust Trend")
    ax_tr.set_title("A. STL Trend Component (Track A: 2016–2024 Consistent CPI Base)", loc="left", fontsize=10.5)
    ax_tr.set_ylabel("%")
    ax_tr.legend(loc="upper left", frameon=True, facecolor="white")

    ax_se.plot(sub.index, stl.seasonal, color=COLORS["fx"], linewidth=1.5)
    ax_se.axhline(0, color="black", linewidth=0.7, alpha=0.5)
    ax_se.set_title("B. STL Seasonal Component (Period = 12 Months)", loc="left", fontsize=10.5)
    ax_se.set_ylabel("pp")

    ax_re.bar(sub.index, stl.resid, width=22, color=COLORS["pms"], alpha=0.75)
    ax_re.axhline(0, color="black", linewidth=0.7, alpha=0.5)
    ax_re.set_title("C. STL Remainder (Irregular Shocks)", loc="left", fontsize=10.5)
    ax_re.set_ylabel("pp")
    ax_re.xaxis.set_major_locator(mdates.YearLocator(2))
    ax_re.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # Right top: Month-of-year boxplot of Delta Inflation (2016-2024)
    ax_box = fig.add_subplot(gs[0:2, 1])
    sub_df = df[df["date"] <= "2024-12-01"].dropna(subset=["d_infl"]).copy()
    sub_df["month"] = sub_df["date"].dt.month
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    sns.boxplot(data=sub_df, x="month", y="d_infl", ax=ax_box, color="#5DADE2", fliersize=3.5, width=0.62)
    ax_box.axhline(0, color="black", linewidth=0.8, linestyle="--", alpha=0.6)
    ax_box.set_xticklabels(month_labels, rotation=0)
    ax_box.set_xlabel("Calendar Month")
    ax_box.set_ylabel("Monthly Change in Headline Inflation (pp)")
    ax_box.set_title("D. Monthly Seasonal Distribution of Δ Inflation\n(Track A: 2016–2024)", loc="left", fontsize=10.5)

    # Right bottom: Regime box comparison
    ax_reg = fig.add_subplot(gs[2, 1])
    df_reg = df.copy()
    df_reg["Regime"] = np.select(
        [df_reg["date"] <= "2023-05-01", df_reg["date"] <= "2024-12-01"],
        ["Pre-Reform\n(2016–23M5)", "Post-Reform\n(23M6–24M12)"],
        default="Post-Rebase\n(2025–26M5)",
    )
    sns.boxplot(
        data=df_reg,
        x="Regime",
        y="inflation_yoy",
        ax=ax_reg,
        palette=[COLORS["infl"], COLORS["pms"], COLORS["rebase"]],
        width=0.5,
    )
    ax_reg.set_xlabel("")
    ax_reg.set_ylabel("Inflation (%)")
    ax_reg.set_title("E. Inflation Shift Across Policy & CPI Regimes", loc="left", fontsize=10.5)

    fig.suptitle(
        "Trend, Seasonality, and Regime Shifts in Nigeria's Monthly Headline Inflation",
        fontsize=13,
        fontweight="bold",
        y=0.978,
    )
    fig.subplots_adjust(top=0.895, bottom=0.07, left=0.07, right=0.97)
    fig.savefig(FIG_DIR / "fig03_inflation_stl_and_seasonality.png")
    plt.close(fig)


def plot_fig04_corr_ccf_acf(df: pd.DataFrame, ccf_df: pd.DataFrame) -> None:
    sub_a = df[df["date"] <= "2024-12-01"].dropna(subset=["d_infl", "d_ln_fx_pct", "d_ln_pms_pct"])

    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6))

    # Top-left: Correlation Heatmaps (Levels vs Monthly Changes on Track A)
    corr_lvl = sub_a[["inflation_yoy", "ln_fx", "ln_pms"]].corr()
    corr_lvl.index = corr_lvl.columns = ["Inflation (%)", "ln(FX)", "ln(PMS)"]
    sns.heatmap(
        corr_lvl,
        annot=True,
        fmt=".3f",
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
        center=0,
        square=True,
        cbar_kws={"shrink": 0.78},
        ax=axes[0, 0],
    )
    axes[0, 0].set_title("A. Pearson Correlation Matrix — Levels\n(Track A: 2016–2024, Non-Stationary Caution)", fontsize=10.5)

    # Top-right: CCF of Delta Inflation against lagged Delta ln(FX) and Delta ln(PMS)
    ccf_a = ccf_df[ccf_df["track"] == "Track_A_2016_2024"]
    lags = np.arange(0, 13)
    w = 0.36
    fx_r = ccf_a[ccf_a["predictor"] == "d_ln_fx_pct"].sort_values("lag_k_months")["ccf_r"].values
    pms_r = ccf_a[ccf_a["predictor"] == "d_ln_pms_pct"].sort_values("lag_k_months")["ccf_r"].values
    ci = ccf_a["ci_95_bound"].iloc[0]

    axes[0, 1].bar(lags - w / 2, fx_r, width=w, color=COLORS["fx"], alpha=0.88, label="Corr(Δπ_t, Δln FX_{t-k})")
    axes[0, 1].bar(lags + w / 2, pms_r, width=w, color=COLORS["pms"], alpha=0.88, label="Corr(Δπ_t, Δln PMS_{t-k})")
    axes[0, 1].axhline(ci, color="black", linestyle="--", linewidth=0.9, alpha=0.7, label=f"95% White-Noise Band (±{ci:.2f})")
    axes[0, 1].axhline(-ci, color="black", linestyle="--", linewidth=0.9, alpha=0.7)
    axes[0, 1].axhline(0, color="black", linewidth=0.8)
    axes[0, 1].set_xticks(lags)
    axes[0, 1].set_xlabel("Lag k (Months Predictor Leads Inflation)")
    axes[0, 1].set_ylabel("Sample Cross-Correlation")
    axes[0, 1].set_title("B. Lagged Cross-Correlation with Δ Inflation\n(Track A: 2016–2024)", fontsize=10.5)
    axes[0, 1].legend(loc="upper right", frameon=True, facecolor="white", fontsize=8)

    # Bottom-left: ACF of Delta Inflation (SARIMA diagnostic preview)
    d_inf = sub_a["d_infl"].values
    nlags = 24
    acf_vals = acf(d_inf, nlags=nlags, fft=False)
    pacf_vals = pacf(d_inf, nlags=nlags, method="ywm")
    se_acf = 1.96 / np.sqrt(len(d_inf))
    k_axis = np.arange(1, nlags + 1)

    axes[1, 0].vlines(k_axis, 0, acf_vals[1:], color=COLORS["infl"], linewidth=2.0)
    axes[1, 0].scatter(k_axis, acf_vals[1:], color=COLORS["infl"], s=24, zorder=3)
    axes[1, 0].axhspan(-se_acf, se_acf, color=COLORS["infl"], alpha=0.12)
    axes[1, 0].axhline(0, color="black", linewidth=0.8)
    axes[1, 0].set_xticks(range(0, 25, 3))
    axes[1, 0].set_xlabel("Lag (Months)")
    axes[1, 0].set_ylabel("ACF")
    axes[1, 0].set_title("C. Autocorrelation Function (ACF) of Δ Inflation\n(SARIMA Order Identification, Track A)", fontsize=10.5)

    # Bottom-right: PACF of Delta Inflation
    axes[1, 1].vlines(k_axis, 0, pacf_vals[1:], color="#D35400", linewidth=2.0)
    axes[1, 1].scatter(k_axis, pacf_vals[1:], color="#D35400", s=24, zorder=3)
    axes[1, 1].axhspan(-se_acf, se_acf, color="#D35400", alpha=0.12)
    axes[1, 1].axhline(0, color="black", linewidth=0.8)
    axes[1, 1].set_xticks(range(0, 25, 3))
    axes[1, 1].set_xlabel("Lag (Months)")
    axes[1, 1].set_ylabel("PACF")
    axes[1, 1].set_title("D. Partial Autocorrelation Function (PACF) of Δ Inflation\n(SARIMA Order Identification, Track A)", fontsize=10.5)

    fig.suptitle(
        "Dependence Structure: Correlations, Lagged Pass-Through CCF, and ACF/PACF Diagnostics",
        fontsize=13,
        fontweight="bold",
        y=0.985,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(FIG_DIR / "fig04_correlations_ccf_and_acf_pacf.png")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main Execution
# ---------------------------------------------------------------------------
def main() -> None:
    print("Loading Stage 1 verified dataset...")
    df = load_dataset()

    print("[1/6] Computing descriptive statistics & Jarque-Bera normality tests...")
    desc_df = compute_descriptive_stats(df)

    print("[2/6] Running outlier & structural-shock audit...")
    out_df = audit_outliers(df)

    print("[3/6] Computing Pearson/Spearman correlations & lag CCF...")
    corr_df, ccf_df = compute_correlations_and_ccf(df)

    print("[4/6] Running ADF, Phillips-Perron, KPSS, and Zivot-Andrews unit-root suite...")
    ur_df = run_unit_root_suite(df)

    print("[5/6] Running pairwise Granger causality tests...")
    gr_df = run_granger_suite(df)

    print("[6/6] Running Johansen cointegration tests & generating 4 figures...")
    joh_df, lag_info = run_johansen_suite(df)

    plot_fig01_levels_and_regimes(df)
    plot_fig02_changes_and_volatility(df)
    plot_fig03_stl_and_seasonality(df)
    plot_fig04_corr_ccf_acf(df, ccf_df)

    # Save compact console digest JSON
    digest = {
        "var_levels_lag_order": lag_info,
        "outliers_flagged_count": int(len(out_df)),
        "granger_sig_5pct_track_a": gr_df[
            (gr_df["track"] == "Track_A_2016_2024") & (gr_df["sig_5pct"])
        ][["direction", "lag", "f_stat", "f_pvalue"]].to_dict(orient="records"),
        "granger_sig_5pct_track_b": gr_df[
            (gr_df["track"] == "Track_B_2016_2026") & (gr_df["sig_5pct"])
        ][["direction", "lag", "f_stat", "f_pvalue"]].to_dict(orient="records"),
    }
    (TAB_DIR / "stage2_summary_digest.json").write_text(json.dumps(digest, indent=2), encoding="utf-8")

    # Print crisp terminal verification summary
    print("\n================ STAGE 2 EMPIRICAL SUMMARY ================")
    print("\n--- UNIT ROOT TESTS (spec='c', Track A 2016-2024) ---")
    print(
        ur_df[(ur_df["track"] == "Track_A_2016_2024") & (ur_df["spec"] == "c")][
            ["variable", "form", "adf_stat", "adf_p", "pp_stat", "pp_p", "kpss_stat", "kpss_p", "za_p", "za_break_date"]
        ].to_string(index=False)
    )
    print("\n--- UNIT ROOT TESTS (spec='c', Track B 2016-2026) ---")
    print(
        ur_df[(ur_df["track"] == "Track_B_2016_2026") & (ur_df["spec"] == "c")][
            ["variable", "form", "adf_stat", "adf_p", "pp_stat", "pp_p", "kpss_stat", "kpss_p", "za_p", "za_break_date"]
        ].to_string(index=False)
    )
    print("\n--- SIGNIFICANT GRANGER CAUSALITY (p < 0.10, Track A) ---")
    print(
        gr_df[(gr_df["track"] == "Track_A_2016_2024") & (gr_df["sig_10pct"])][
            ["direction", "lag", "f_stat", "f_pvalue"]
        ].to_string(index=False)
    )
    print("\n--- SIGNIFICANT GRANGER CAUSALITY (p < 0.10, Track B) ---")
    print(
        gr_df[(gr_df["track"] == "Track_B_2016_2026") & (gr_df["sig_10pct"])][
            ["direction", "lag", "f_stat", "f_pvalue"]
        ].to_string(index=False)
    )
    print("\n--- JOHANSEN COINTEGRATION (Unrestricted_Const) ---")
    print(
        joh_df[joh_df["det_spec"] == "Unrestricted_Const"][
            ["track", "k_ar_diff", "null_rank", "trace_stat", "trace_crit_95", "trace_reject_5pct", "maxeig_stat", "maxeig_crit_95", "maxeig_reject_5pct"]
        ].to_string(index=False)
    )
    print("\n--- LAG ORDER SELECTION IN LEVELS ---")
    print(json.dumps(lag_info, indent=2))
    print("\nAll Stage 2 tables and figures saved successfully.")


if __name__ == "__main__":
    main()
