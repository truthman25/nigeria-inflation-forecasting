"""
Stage 4: Unified Out-of-Sample Model Evaluation, Diebold-Mariano (HLN) Tests,
         Stability Analysis, and Publication-Grade Comparative Figures
=============================================================================
Covers Section 5 of the research protocol:
1. Merges all strictly chronological expanding-window out-of-sample forecasts on
   identical target dates across:
   - Random Walk Naive benchmark
   - SARIMA (univariate benchmark)
   - VAR(p) (primary multivariate econometric model)
   - VECM(r=1) (cointegration robustness check)
   - XGBoost-Multivariate (primary nonlinear ML model)
   - XGBoost-Univariate (ablation benchmark isolating FX & PMS ML gain)
   - Random Forest-Multivariate (secondary ML robustness check)
2. Computes unified accuracy metrics in original inflation percentage points:
   MAE, RMSE, MAPE (%), MASE (Hyndman & Koehler, 2006), MaxAE, Error SD,
   Bias (Mean Error), and Directional Accuracy (%).
3. Evaluates forecasting stability across horizons (h = 1, 3, 6) and regimes
   (Pre-Shock 2023M1-M5, Post-Subsidy/FX Surge 2023M6-2024M12, Post-Rebase 2025M1-2026M5).
4. Conducts pairwise Diebold-Mariano (1995) tests with Harvey, Leybourne, & Newbold (1997)
   finite-sample correction (both L2 squared-error and L1 absolute-error loss).
5. Produces fig08_forecast_comparison_track_a.png and fig09_forecast_comparison_track_b_and_errors.png.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT_DIR / "data" / "processed" / "nigeria_macro_monthly.csv"
FIG_DIR = ROOT_DIR / "outputs" / "figures"
TAB_DIR = ROOT_DIR / "outputs" / "tables"

plt.rcParams.update(
    {
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.family": "DejaVu Sans",
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
    }
)


def compute_metrics(
    actual: np.ndarray,
    pred: np.ndarray,
    origin_actual: np.ndarray,
    mase_denom: float,
) -> dict[str, float]:
    err = actual - pred
    abs_err = np.abs(err)
    mae = float(np.mean(abs_err))
    rmse = float(np.sqrt(np.mean(err**2)))
    mape = float(np.mean(abs_err / np.maximum(np.abs(actual), 1e-9)) * 100.0)
    mase = float(mae / mase_denom)
    bias = float(np.mean(err))
    err_sd = float(np.std(err, ddof=1)) if len(err) > 1 else 0.0
    max_ae = float(np.max(abs_err))
    # Directional accuracy: sign(actual - origin) == sign(pred - origin)
    da = float(np.mean(np.sign(actual - origin_actual) == np.sign(pred - origin_actual)) * 100.0)
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mape_pct": round(mape, 3),
        "mase": round(mase, 4),
        "bias": round(bias, 4),
        "err_sd": round(err_sd, 4),
        "max_ae": round(max_ae, 4),
        "dir_acc_pct": round(da, 1),
    }


def diebold_mariano_hln(
    actual: np.ndarray,
    pred_1: np.ndarray,
    pred_2: np.ndarray,
    h: int = 1,
    loss: str = "L2",
) -> dict[str, float]:
    """
    Diebold-Mariano (1995) test with Harvey, Leybourne, & Newbold (1997)
    small-sample modification.
    Negative DM statistic => Model 1 has LOWER forecast loss (more accurate) than Model 2.
    """
    e1 = actual - pred_1
    e2 = actual - pred_2
    if loss == "L2":
        d = e1**2 - e2**2
    elif loss == "L1":
        d = np.abs(e1) - np.abs(e2)
    else:
        raise ValueError("loss must be 'L2' or 'L1'")

    T = len(d)
    d_bar = float(np.mean(d))
    d_c = d - d_bar
    gamma_0 = float(np.dot(d_c, d_c) / T)
    lrv = gamma_0
    for k in range(1, h):
        weight = 1.0 - k / float(h)
        gamma_k = float(np.dot(d_c[k:], d_c[:-k]) / T)
        lrv += 2.0 * weight * gamma_k
    var_dbar = max(lrv / T, 1e-12)
    dm_stat = d_bar / np.sqrt(var_dbar)

    # HLN (1997) finite-sample factor
    hln_factor = np.sqrt((T + 1.0 - 2.0 * h + (h * (h - 1.0)) / T) / T)
    dm_hln = float(hln_factor * dm_stat)
    p_two_sided = float(2.0 * stats.t.sf(abs(dm_hln), df=T - 1))
    p_one_sided_m1_better = float(stats.t.cdf(dm_hln, df=T - 1))
    return {
        "mean_loss_diff": round(d_bar, 5),
        "dm_hln_stat": round(dm_hln, 4),
        "p_two_sided": round(p_two_sided, 4),
        "p_one_sided_m1_better": round(p_one_sided_m1_better, 4),
    }


def merge_forecasts() -> tuple[pd.DataFrame, pd.DataFrame, float]:
    raw_df = pd.read_csv(DATA_PATH, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    # In-sample 1-step random-walk MAE scaling denominator (Hyndman & Koehler, 2006)
    tr_infl = raw_df[raw_df["date"] <= "2022-12-01"]["inflation_yoy"].values
    mase_denom = float(np.mean(np.abs(np.diff(tr_infl))))

    # Track A (2023-01 to 2024-12, h = 1, 3, 6)
    s_a = pd.read_csv(TAB_DIR / "stage3_forecasts_sarima_track_a.csv")
    v_a = pd.read_csv(TAB_DIR / "stage3_forecasts_var_vecm_track_a.csv")
    m_a = pd.read_csv(TAB_DIR / "stage3_forecasts_ml_track_a.csv")

    merged_a = (
        s_a.merge(v_a[["origin_date", "target_date", "horizon", "pred_var", "pred_vecm"]], on=["origin_date", "target_date", "horizon"])
        .merge(
            m_a[["origin_date", "target_date", "horizon", "pred_xgb_multi", "pred_xgb_uni", "pred_rf_multi"]],
            on=["origin_date", "target_date", "horizon"],
        )
        .sort_values(["horizon", "target_date"])
        .reset_index(drop=True)
    )
    merged_a.to_csv(TAB_DIR / "stage4_all_forecasts_track_a.csv", index=False)

    # Track B (2023-01 to 2026-05, h = 1)
    s_b = pd.read_csv(TAB_DIR / "stage3_forecasts_sarima_track_b.csv")
    v_b = pd.read_csv(TAB_DIR / "stage3_forecasts_var_vecm_track_b.csv")
    m_b = pd.read_csv(TAB_DIR / "stage3_forecasts_ml_track_b.csv")

    merged_b = (
        s_b.merge(v_b[["origin_date", "target_date", "horizon", "pred_var", "pred_vecm", "pred_varx_break"]], on=["origin_date", "target_date", "horizon"])
        .merge(
            m_b[["origin_date", "target_date", "horizon", "pred_xgb_multi", "pred_xgb_uni", "pred_rf_multi", "pred_xgb_multi_break"]],
            on=["origin_date", "target_date", "horizon"],
        )
        .sort_values("target_date")
        .reset_index(drop=True)
    )
    merged_b.to_csv(TAB_DIR / "stage4_all_forecasts_track_b.csv", index=False)
    return merged_a, merged_b, mase_denom


def build_metrics_and_dm_tables(merged_a: pd.DataFrame, merged_b: pd.DataFrame, mase_denom: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    models_a = [
        ("pred_naive", "Naive Random Walk"),
        ("pred_sarima", "SARIMA (Univariate Benchmark)"),
        ("pred_var", "VAR (Multivariate Primary)"),
        ("pred_vecm", "VECM (Cointegration Check)"),
        ("pred_xgb_multi", "XGBoost-Multivariate (Primary ML)"),
        ("pred_xgb_uni", "XGBoost-Univariate (Ablation)"),
        ("pred_rf_multi", "Random Forest-Multivariate (ML Check)"),
    ]

    # 1. Track A metrics across h = 1, 3, 6
    metric_rows = []
    for h in (1, 3, 6):
        sub = merged_a[merged_a["horizon"] == h]
        for col, name in models_a:
            m = compute_metrics(sub["actual"].values, sub[col].values, sub["pred_naive"].values, mase_denom)
            metric_rows.append({"track": "Track_A_2023_2024", "horizon": h, "n_eval": len(sub), "model": name, "col": col, **m})

    # Track B metrics (h = 1, full 41 mos + break-aware variants + post-rebase subperiod)
    models_b = models_a + [
        ("pred_sarimax_break", "SARIMAX (+2025 Rebase Dummy)"),
        ("pred_varx_break", "VARX (+2025 Rebase Dummy)"),
        ("pred_xgb_multi_break", "XGBoost-Multi (+2025 Rebase Dummy)"),
    ]
    for col, name in models_b:
        m = compute_metrics(merged_b["actual"].values, merged_b[col].values, merged_b["pred_naive"].values, mase_denom)
        metric_rows.append({"track": "Track_B_2023_2026M5", "horizon": 1, "n_eval": len(merged_b), "model": name, "col": col, **m})

    metrics_df = pd.DataFrame(metric_rows)
    metrics_df.to_csv(TAB_DIR / "stage4_model_comparison_metrics.csv", index=False)

    # 2. Sub-regime stability breakdown (h = 1)
    merged_b_dt = merged_b.copy()
    merged_b_dt["dt"] = pd.to_datetime(merged_b_dt["target_date"])
    regimes = [
        ("Pre-Shock (2023M1–2023M5)", merged_b_dt[merged_b_dt["dt"] <= "2023-05-01"]),
        ("Post-Subsidy/FX Surge (2023M6–2024M12)", merged_b_dt[(merged_b_dt["dt"] >= "2023-06-01") & (merged_b_dt["dt"] <= "2024-12-01")]),
        ("Post-2025 Rebase (2025M1–2026M5)", merged_b_dt[merged_b_dt["dt"] >= "2025-01-01"]),
        ("Post-Rebase Excl. Jan 2025 Jump (2025M2–2026M5)", merged_b_dt[merged_b_dt["dt"] >= "2025-02-01"]),
    ]
    stab_rows = []
    for r_name, sub in regimes:
        for col, name in models_a:
            m = compute_metrics(sub["actual"].values, sub[col].values, sub["pred_naive"].values, mase_denom)
            stab_rows.append({"regime": r_name, "n": len(sub), "model": name, "mae": m["mae"], "rmse": m["rmse"], "mase": m["mase"], "bias": m["bias"], "max_ae": m["max_ae"]})
    stab_df = pd.DataFrame(stab_rows)
    stab_df.to_csv(TAB_DIR / "stage4_regime_stability.csv", index=False)

    # 3. Diebold-Mariano (HLN 1997) pairwise tests
    dm_pairs = [
        ("pred_var", "pred_sarima", "VAR vs. SARIMA"),
        ("pred_xgb_multi", "pred_sarima", "XGBoost-Multi vs. SARIMA"),
        ("pred_xgb_multi", "pred_var", "XGBoost-Multi vs. VAR"),
        ("pred_xgb_multi", "pred_xgb_uni", "XGBoost-Multi vs. XGBoost-Uni (FX/PMS Ablation)"),
        ("pred_rf_multi", "pred_sarima", "RF-Multi vs. SARIMA"),
        ("pred_var", "pred_vecm", "VAR vs. VECM"),
        ("pred_var", "pred_naive", "VAR vs. Naive RW"),
        ("pred_xgb_multi", "pred_naive", "XGBoost-Multi vs. Naive RW"),
        ("pred_sarima", "pred_naive", "SARIMA vs. Naive RW"),
    ]
    dm_rows = []
    for h in (1, 3, 6):
        sub = merged_a[merged_a["horizon"] == h]
        for c1, c2, label in dm_pairs:
            for loss in ("L2", "L1"):
                res = diebold_mariano_hln(sub["actual"].values, sub[c1].values, sub[c2].values, h=h, loss=loss)
                dm_rows.append({"track": "Track_A_2023_2024", "horizon": h, "comparison": label, "loss": loss, **res})

    for c1, c2, label in dm_pairs:
        for loss in ("L2", "L1"):
            res = diebold_mariano_hln(merged_b["actual"].values, merged_b[c1].values, merged_b[c2].values, h=1, loss=loss)
            dm_rows.append({"track": "Track_B_2023_2026M5", "horizon": 1, "comparison": label, "loss": loss, **res})

    dm_df = pd.DataFrame(dm_rows)
    dm_df.to_csv(TAB_DIR / "stage4_diebold_mariano_tests.csv", index=False)
    return metrics_df, stab_df, dm_df


def plot_fig08_track_a(merged_a: pd.DataFrame, metrics_df: pd.DataFrame) -> None:
    sub1 = merged_a[merged_a["horizon"] == 1].copy()
    sub1["dt"] = pd.to_datetime(sub1["target_date"])

    fig = plt.figure(figsize=(12.6, 8.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0], hspace=0.36, wspace=0.25)

    # Top spanning panel: Actual vs Forecasts (h=1, Track A 2023-01 to 2024-12)
    ax_top = fig.add_subplot(gs[0, :])
    ax_top.fill_between(sub1["dt"], sub1["ci_low_95"], sub1["ci_high_95"], color="#5DADE2", alpha=0.14, label="SARIMA 95% Forecast Interval")
    ax_top.plot(sub1["dt"], sub1["actual"], color="black", linewidth=2.5, marker="o", markersize=4.5, label="Actual Headline Inflation (NBS/CBN)", zorder=5)
    ax_top.plot(sub1["dt"], sub1["pred_sarima"], color="#2E86C1", linestyle="--", linewidth=1.8, label="SARIMA (Univariate)")
    ax_top.plot(sub1["dt"], sub1["pred_var"], color="#117A65", linestyle="-.", linewidth=2.0, label="VAR(1) (Multivariate)")
    ax_top.plot(sub1["dt"], sub1["pred_xgb_multi"], color="#C0392B", linestyle="-", linewidth=2.0, label="XGBoost-Multivariate")
    ax_top.plot(sub1["dt"], sub1["pred_vecm"], color="#7D3C98", linestyle=":", linewidth=1.6, label="VECM (r=1, Robustness)")
    ax_top.axvline(pd.Timestamp("2023-06-01"), color="#922B21", linestyle="--", linewidth=1.0, alpha=0.7)
    ax_top.annotate("Jun 2023:\nSubsidy Removal &\nFX Unification", xy=(pd.Timestamp("2023-06-01"), 22.79),
                    xytext=(pd.Timestamp("2023-07-15"), 21.5), fontsize=8.3, color="#922B21", fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color="#922B21", lw=0.9))
    ax_top.set_ylabel("Headline Inflation (YoY %)")
    ax_top.set_title("A. 1-Step-Ahead Recursive Out-of-Sample Inflation Forecasts (Track A: Consistent 2009-Base CPI, 2023–2024)", loc="left")
    ax_top.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax_top.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax_top.legend(loc="upper left", ncol=2, frameon=True, facecolor="white")

    # Bottom-left: Multi-horizon RMSE comparison (h = 1, 3, 6)
    ax_bl = fig.add_subplot(gs[1, 0])
    plot_models = [
        ("SARIMA (Univariate Benchmark)", "#2E86C1", "SARIMA"),
        ("VAR (Multivariate Primary)", "#117A65", "VAR"),
        ("VECM (Cointegration Check)", "#7D3C98", "VECM"),
        ("XGBoost-Multivariate (Primary ML)", "#C0392B", "XGBoost-Multi"),
        ("XGBoost-Univariate (Ablation)", "#E67E22", "XGBoost-Uni"),
    ]
    sub_m = metrics_df[metrics_df["track"] == "Track_A_2023_2024"]
    x = np.arange(3)
    w = 0.16
    for i, (m_name, col, short_lbl) in enumerate(plot_models):
        vals = [sub_m[(sub_m["model"] == m_name) & (sub_m["horizon"] == h)]["rmse"].iloc[0] for h in (1, 3, 6)]
        bars = ax_bl.bar(x + (i - 2) * w, vals, width=w, color=col, alpha=0.9, label=short_lbl)
        for b in bars:
            ax_bl.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.06, f"{b.get_height():.2f}", ha="center", va="bottom", fontsize=7.0, rotation=90)
    ax_bl.set_xticks(x)
    ax_bl.set_xticklabels(["h = 1 Month", "h = 3 Months", "h = 6 Months"])
    ax_bl.set_ylabel("Out-of-Sample RMSE (pp)")
    ax_bl.set_ylim(0, ax_bl.get_ylim()[1] * 1.18)
    ax_bl.set_title("B. Multi-Horizon Forecast Accuracy (RMSE Across h = 1, 3, 6)", loc="left")
    ax_bl.legend(loc="upper left", frameon=True, facecolor="white", fontsize=7.8)

    # Bottom-right: Cumulative Squared Forecast Error (h=1) over 2023-2024
    ax_br = fig.add_subplot(gs[1, 1])
    for col, lbl, clr, ls in [
        ("pred_sarima", "SARIMA", "#2E86C1", "--"),
        ("pred_var", "VAR(1)", "#117A65", "-."),
        ("pred_xgb_multi", "XGBoost-Multi", "#C0392B", "-"),
        ("pred_xgb_uni", "XGBoost-Uni", "#E67E22", ":"),
        ("pred_vecm", "VECM", "#7D3C98", ":"),
    ]:
        csfe = np.cumsum((sub1["actual"].values - sub1[col].values) ** 2)
        ax_br.plot(sub1["dt"], csfe, color=clr, linestyle=ls, linewidth=2.0, label=lbl)
    ax_br.axvline(pd.Timestamp("2023-06-01"), color="#922B21", linestyle="--", linewidth=0.9, alpha=0.7)
    ax_br.set_ylabel("Cumulative Squared Error (pp²)")
    ax_br.set_title("C. Cumulative Squared Forecast Error (h = 1)", loc="left")
    ax_br.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax_br.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax_br.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.0)

    fig.suptitle(
        "Out-of-Sample Comparative Forecasting Performance — Track A (2023–2024 Consistent CPI Base)",
        fontsize=12.8,
        fontweight="bold",
        y=0.98,
    )
    fig.subplots_adjust(top=0.91, bottom=0.07, left=0.07, right=0.97)
    fig.savefig(FIG_DIR / "fig08_forecast_comparison_track_a.png")
    plt.close(fig)


def plot_fig09_track_b(merged_b: pd.DataFrame) -> None:
    df_b = merged_b.copy()
    df_b["dt"] = pd.to_datetime(df_b["target_date"])

    fig, axes = plt.subplots(2, 1, figsize=(12.2, 8.2), sharex=True, gridspec_kw={"height_ratios": [1.35, 1.0]})

    # Top panel: Full Track B Trajectory (2023-01 to 2026-05)
    axes[0].axvspan(pd.Timestamp("2025-01-01"), df_b["dt"].max(), color="#7D3C98", alpha=0.08, label="Post-2025 Rebased CPI Regime")
    axes[0].axvline(pd.Timestamp("2025-01-01"), color="#7D3C98", linestyle="--", linewidth=1.2)
    axes[0].plot(df_b["dt"], df_b["actual"], color="black", linewidth=2.4, marker="o", markersize=3.8, label="Actual Inflation (Reconciled NBS/CBN)", zorder=5)
    axes[0].plot(df_b["dt"], df_b["pred_sarima"], color="#2E86C1", linestyle="--", linewidth=1.7, label="SARIMA")
    axes[0].plot(df_b["dt"], df_b["pred_var"], color="#117A65", linestyle="-.", linewidth=1.9, label="VAR(1)")
    axes[0].plot(df_b["dt"], df_b["pred_xgb_multi"], color="#C0392B", linestyle="-", linewidth=1.9, label="XGBoost-Multivariate")
    axes[0].annotate("Jan 2025 CPI Rebase\nMethodological Drop (-7.19 pp)", xy=(pd.Timestamp("2025-01-01"), 27.61),
                     xytext=(pd.Timestamp("2025-04-01"), 32.5), fontsize=8.4, color="#6C3483", fontweight="bold",
                     arrowprops=dict(arrowstyle="->", color="#6C3483", lw=1.0))
    axes[0].set_ylabel("Headline Inflation (YoY %)")
    axes[0].set_title("A. Full-Sample Recursive 1-Step-Ahead Forecasts Across the 2023 Reform & 2025 CPI Rebasing (2023–2026M5)", loc="left")
    axes[0].legend(loc="lower left", ncol=2, frameon=True, facecolor="white")

    # Bottom panel: Signed Forecast Errors (Actual - Predicted)
    axes[1].axvspan(pd.Timestamp("2025-01-01"), df_b["dt"].max(), color="#7D3C98", alpha=0.08)
    axes[1].axvline(pd.Timestamp("2025-01-01"), color="#7D3C98", linestyle="--", linewidth=1.2)
    axes[1].axhline(0, color="black", linewidth=0.9)
    axes[1].plot(df_b["dt"], df_b["actual"] - df_b["pred_sarima"], color="#2E86C1", linestyle="--", linewidth=1.5, label="SARIMA Error")
    axes[1].plot(df_b["dt"], df_b["actual"] - df_b["pred_var"], color="#117A65", linestyle="-.", linewidth=1.7, label="VAR(1) Error")
    axes[1].plot(df_b["dt"], df_b["actual"] - df_b["pred_xgb_multi"], color="#C0392B", linestyle="-", linewidth=1.7, label="XGBoost-Multi Error")
    axes[1].set_ylabel("Forecast Error (Actual − Pred, pp)")
    axes[1].set_title("B. Monthly 1-Step Forecast Errors — Isolating the Unpredictable Jan 2025 Methodological Rebasing Shock", loc="left")
    axes[1].xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    axes[1].set_xlabel("Target Forecast Month (January 2023 – May 2026)")
    axes[1].legend(loc="lower left", ncol=3, frameon=True, facecolor="white")

    fig.suptitle(
        "Track B Robustness: Forecast Behaviour Across Nigeria's 2025 CPI Rebasing Structural Break",
        fontsize=12.6,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    fig.savefig(FIG_DIR / "fig09_forecast_comparison_track_b_and_errors.png")
    plt.close(fig)


def main() -> None:
    merged_a, merged_b, mase_denom = merge_forecasts()
    metrics_df, stab_df, dm_df = build_metrics_and_dm_tables(merged_a, merged_b, mase_denom)
    plot_fig08_track_a(merged_a, metrics_df)
    plot_fig09_track_b(merged_b)

    print(f"In-sample Naive MASE denominator (2016-2022): {mase_denom:.4f} pp\n")
    print("================ TRACK A (2023-01 to 2024-12) METRICS ================")
    print(
        metrics_df[metrics_df["track"] == "Track_A_2023_2024"][
            ["horizon", "model", "mae", "rmse", "mape_pct", "mase", "err_sd", "dir_acc_pct"]
        ].to_string(index=False)
    )
    print("\n================ TRACK B (2023-01 to 2026-05, h=1) METRICS ================")
    print(
        metrics_df[metrics_df["track"] == "Track_B_2023_2026M5"][
            ["model", "mae", "rmse", "mape_pct", "mase", "bias", "max_ae"]
        ].to_string(index=False)
    )
    print("\n================ SUB-REGIME STABILITY (h=1) ================")
    print(stab_df.to_string(index=False))
    print("\n================ DIEBOLD-MARIANO (HLN) TESTS — TRACK A (L2 & L1, h=1) ================")
    print(
        dm_df[(dm_df["track"] == "Track_A_2023_2024") & (dm_df["horizon"] == 1)][
            ["comparison", "loss", "dm_hln_stat", "p_two_sided", "p_one_sided_m1_better"]
        ].to_string(index=False)
    )
    print("\n================ DIEBOLD-MARIANO (HLN) TESTS — TRACK A (h=3,6, L2) ================")
    print(
        dm_df[(dm_df["track"] == "Track_A_2023_2024") & (dm_df["horizon"].isin([3, 6])) & (dm_df["loss"] == "L2")][
            ["horizon", "comparison", "dm_hln_stat", "p_two_sided", "p_one_sided_m1_better"]
        ].to_string(index=False)
    )
    print("\nStage 4 evaluation and figures completed successfully.")


if __name__ == "__main__":
    main()
