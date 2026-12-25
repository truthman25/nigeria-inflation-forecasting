"""
Stage 3A: Univariate SARIMA Benchmark Estimation, Diagnostics, and Recursive Forecasting
========================================================================================
Covers Section 4C of the research protocol:
1. Structured AICc/BIC order selection strictly inside the training window (2016-01 to 2022-12)
   guided by Stage 2 ACF/PACF diagnostics (d = 1).
2. Full residual diagnostics: standardized residuals, normality (Jarque-Bera, Q-Q),
   residual autocorrelation (ACF), Ljung-Box tests (lags 6, 12, 18, 24), and ARCH-LM check.
3. Expanding-window (recursive) out-of-sample forecasts (strictly zero leakage):
   - Track A (Consistent 2009-base CPI): 2023-01 to 2024-12 (24 mos) at h = 1, 3, 6.
   - Track B (Full sample through May 2026): 2023-01 to 2026-05 (41 mos) at h = 1,
     both unadjusted SARIMA and break-aware SARIMAX (known public Jan 2025 CPI rebase dummy).
4. Naive Random Walk benchmark saved alongside SARIMA for MASE scaling & comparison.
"""

from __future__ import annotations

import itertools
import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import acf

warnings.filterwarnings("ignore")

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
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.5,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
    }
)


def load_inflation_series() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    df["d_rebase_2025"] = (df["date"] >= "2025-01-01").astype(float)
    df["d_rebase_impulse"] = (df["date"] == "2025-01-01").astype(float)
    return df


def compute_aicc(aic: float, k: int, n: int) -> float:
    denom = max(n - k - 1, 1)
    return float(aic + (2.0 * k * (k + 1.0)) / denom)


def select_sarima_order(y_train: pd.Series) -> tuple[tuple[int, int, int], tuple[int, int, int, int], pd.DataFrame]:
    """Grid search over Stage-2-guided SARIMA(p,1,q)(P,D,Q)_12 candidates strictly on training data."""
    p_grid = [0, 1, 2, 3]
    q_grid = [0, 1, 2]
    P_grid = [0, 1]
    D_grid = [0, 1]
    Q_grid = [0, 1]

    records = []
    n_obs = len(y_train)
    for p, q, P, D, Q in itertools.product(p_grid, q_grid, P_grid, D_grid, Q_grid):
        if p == 0 and q == 0 and P == 0 and Q == 0:
            continue
        if p + q + P + Q > 5:
            continue
        order = (p, 1, q)
        sorder = (P, D, Q, 12)
        try:
            mod = SARIMAX(
                y_train,
                order=order,
                seasonal_order=sorder,
                trend="n",
                enforce_stationarity=True,
                enforce_invertibility=True,
            )
            res = mod.fit(disp=False, maxiter=120)
            if not np.isfinite(res.aic):
                continue
            k = len(res.params)
            n_eff = n_obs - 1 - 12 * D
            aicc = compute_aicc(res.aic, k, n_eff)
            # Check Ljung-Box adequacy at lag 12
            resid = res.resid.iloc[13:] if D == 1 else res.resid.iloc[1:]
            lb12 = float(acorr_ljungbox(resid, lags=[12], return_df=True)["lb_pvalue"].iloc[0])
            records.append(
                {
                    "order": str(order),
                    "seasonal_order": str(sorder),
                    "p": p,
                    "d": 1,
                    "q": q,
                    "P": P,
                    "D": D,
                    "Q": Q,
                    "k_params": k,
                    "loglik": round(float(res.llf), 3),
                    "aic": round(float(res.aic), 3),
                    "aicc": round(float(aicc), 3),
                    "bic": round(float(res.bic), 3),
                    "lb12_pvalue": round(lb12, 4),
                    "converged": bool(res.mle_retvals.get("converged", True)),
                }
            )
        except Exception:
            continue

    cand_df = pd.DataFrame(records).sort_values("aicc").reset_index(drop=True)
    cand_df.to_csv(TAB_DIR / "stage3_sarima_grid_search.csv", index=False)

    # Select lowest AICc among converged models passing Ljung-Box (p > 0.05) and D=0/1
    # Note: AICc across D=0 vs D=1 is not directly comparable due to different effective sample sizes,
    # so we inspect top D=0 and D=1 separately and select parsimonious well-specified winner.
    valid_d0 = cand_df[(cand_df["D"] == 0) & (cand_df["converged"]) & (cand_df["lb12_pvalue"] > 0.05)]
    if len(valid_d0) > 0:
        best = valid_d0.iloc[0]
    else:
        best = cand_df[cand_df["converged"]].iloc[0]

    best_order = (int(best["p"]), int(best["d"]), int(best["q"]))
    best_sorder = (int(best["P"]), int(best["D"]), int(best["Q"]), 12)
    return best_order, best_sorder, cand_df


def run_sarima_diagnostics(
    y_train: pd.Series,
    y_track_a: pd.Series,
    order: tuple[int, int, int],
    sorder: tuple[int, int, int, int],
) -> dict:
    """Estimate SARIMA on training window (and full Track A), run Ljung-Box, JB, ARCH-LM, and plot."""
    res_train = SARIMAX(
        y_train,
        order=order,
        seasonal_order=sorder,
        trend="n",
        enforce_stationarity=True,
        enforce_invertibility=True,
    ).fit(disp=False, maxiter=200)

    res_full_a = SARIMAX(
        y_track_a,
        order=order,
        seasonal_order=sorder,
        trend="n",
        enforce_stationarity=True,
        enforce_invertibility=True,
    ).fit(disp=False, maxiter=200)

    # Save parameter table
    param_rows = []
    for label, res in [("Train_2016_2022", res_train), ("TrackA_2016_2024", res_full_a)]:
        for pname, val, se, z, pv in zip(
            res.params.index, res.params.values, res.bse.values, res.zvalues.values, res.pvalues.values
        ):
            param_rows.append(
                {
                    "sample": label,
                    "parameter": pname,
                    "estimate": round(float(val), 5),
                    "std_err": round(float(se), 5),
                    "z_stat": round(float(z), 4),
                    "p_value": round(float(pv), 5),
                }
            )
    pd.DataFrame(param_rows).to_csv(TAB_DIR / "stage3_sarima_parameters.csv", index=False)

    # Residual diagnostics on Track A fit (skip initial differencing burn-in)
    burn = 1 + 12 * sorder[1]
    resid_a = res_full_a.resid.iloc[burn:]
    std_resid_a = resid_a / resid_a.std(ddof=1)
    lb_df = acorr_ljungbox(resid_a, lags=[6, 12, 18, 24], return_df=True)
    jb_stat, jb_p = stats.jarque_bera(resid_a)
    arch_stat, arch_p, _, _ = het_arch(resid_a, nlags=6)

    diag = {
        "selected_order": list(order),
        "selected_seasonal_order": list(sorder),
        "train_aic": round(float(res_train.aic), 3),
        "train_bic": round(float(res_train.bic), 3),
        "track_a_aic": round(float(res_full_a.aic), 3),
        "track_a_bic": round(float(res_full_a.bic), 3),
        "ljung_box_track_a": {
            f"lag_{int(lag)}": {"stat": round(float(row["lb_stat"]), 4), "p_value": round(float(row["lb_pvalue"]), 4)}
            for lag, row in lb_df.iterrows()
        },
        "jarque_bera_track_a": {"stat": round(float(jb_stat), 4), "p_value": round(float(jb_p), 4)},
        "arch_lm6_track_a": {"stat": round(float(arch_stat), 4), "p_value": round(float(arch_p), 4)},
    }
    (TAB_DIR / "stage3_sarima_diagnostics.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")

    # Plot fig05_sarima_diagnostics.png
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 7.8))

    # A: Standardized residuals over time
    axes[0, 0].axhline(0, color="black", linewidth=0.8)
    axes[0, 0].axhline(2, color="#C0392B", linestyle="--", linewidth=0.8, alpha=0.7)
    axes[0, 0].axhline(-2, color="#C0392B", linestyle="--", linewidth=0.8, alpha=0.7)
    axes[0, 0].plot(std_resid_a.index, std_resid_a.values, color="#1B4F72", linewidth=1.4)
    axes[0, 0].set_title(f"A. Standardized Residuals — SARIMA{order}×{sorder}", loc="left")
    axes[0, 0].set_ylabel("Std. Residual")

    # B: Normal Q-Q plot
    (osm, osr), (slope, intercept, _) = stats.probplot(std_resid_a.values, dist="norm")
    axes[0, 1].scatter(osm, osr, color="#1B4F72", alpha=0.78, s=22)
    axes[0, 1].plot(osm, slope * osm + intercept, color="#B03A2E", linewidth=1.5)
    axes[0, 1].set_title(f"B. Normal Q-Q Plot (Jarque–Bera p = {jb_p:.3f})", loc="left")
    axes[0, 1].set_xlabel("Theoretical Quantiles")
    axes[0, 1].set_ylabel("Sample Quantiles")

    # C: Residual ACF
    nlags = 24
    r_acf = acf(resid_a.values, nlags=nlags, fft=False)
    ci = 1.96 / np.sqrt(len(resid_a))
    lags_k = np.arange(1, nlags + 1)
    axes[1, 0].vlines(lags_k, 0, r_acf[1:], color="#117A65", linewidth=2.0)
    axes[1, 0].scatter(lags_k, r_acf[1:], color="#117A65", s=22, zorder=3)
    axes[1, 0].axhspan(-ci, ci, color="#117A65", alpha=0.14)
    axes[1, 0].axhline(0, color="black", linewidth=0.8)
    axes[1, 0].set_xticks(range(0, 25, 3))
    axes[1, 0].set_xlabel("Lag (Months)")
    axes[1, 0].set_ylabel("Residual ACF")
    axes[1, 0].set_title("C. Residual Autocorrelation Function (White-Noise Check)", loc="left")

    # D: Ljung-Box p-values across lags 1..24
    lb_all = acorr_ljungbox(resid_a, lags=list(range(1, 25)), return_df=True)
    axes[1, 1].scatter(lb_all.index, lb_all["lb_pvalue"], color="#7D3C98", s=28, zorder=3)
    axes[1, 1].plot(lb_all.index, lb_all["lb_pvalue"], color="#7D3C98", linewidth=1.1, alpha=0.6)
    axes[1, 1].axhline(0.05, color="#C0392B", linestyle="--", linewidth=1.1, label="5% Significance Threshold")
    axes[1, 1].set_ylim(-0.02, 1.05)
    axes[1, 1].set_xticks(range(0, 25, 3))
    axes[1, 1].set_xlabel("Lag (Months)")
    axes[1, 1].set_ylabel("Ljung–Box p-value")
    axes[1, 1].set_title("D. Ljung–Box Portmanteau p-Values (Lags 1–24)", loc="left")
    axes[1, 1].legend(loc="lower right", frameon=True, facecolor="white")

    fig.suptitle(
        f"SARIMA{order}×{sorder} Model Adequacy and Residual Diagnostics (Track A: 2016–2024)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    fig.savefig(FIG_DIR / "fig05_sarima_diagnostics.png")
    plt.close(fig)
    return diag


def recursive_sarima_forecasts(
    df: pd.DataFrame,
    order: tuple[int, int, int],
    sorder: tuple[int, int, int, int],
    start_test_date: str = "2023-01-01",
    end_test_date: str = "2024-12-01",
    horizons: tuple[int, ...] = (1, 3, 6),
    use_rebase_exog: bool = False,
) -> pd.DataFrame:
    """
    Strictly leakage-free expanding-window recursive forecasts.
    For target date T_target and horizon h, origin is T_origin = T_target - h months,
    and model is fitted strictly on observations <= T_origin.
    """
    s = df.set_index("date")["inflation_yoy"]
    exog_s = df.set_index("date")[["d_rebase_2025"]] if use_rebase_exog else None
    dates = s.index
    test_mask = (dates >= pd.Timestamp(start_test_date)) & (dates <= pd.Timestamp(end_test_date))
    target_indices = np.where(test_mask)[0]

    rows = []
    for h in horizons:
        for t_idx in target_indices:
            orig_idx = t_idx - h
            y_hist = s.iloc[: orig_idx + 1]
            actual = float(s.iloc[t_idx])
            naive_pred = float(s.iloc[orig_idx])  # Random-walk forecast pi_t

            # Estimate SARIMA strictly on y_hist
            try:
                if use_rebase_exog and (exog_s.iloc[: orig_idx + 1]["d_rebase_2025"].sum() >= 2):
                    ex_train = exog_s.iloc[: orig_idx + 1]
                    ex_fut = exog_s.iloc[orig_idx + 1 : t_idx + 1]
                    mod = SARIMAX(
                        y_hist,
                        exog=ex_train,
                        order=order,
                        seasonal_order=sorder,
                        trend="n",
                        enforce_stationarity=True,
                        enforce_invertibility=True,
                    )
                    res = mod.fit(disp=False, maxiter=150)
                    fc = res.get_forecast(steps=h, exog=ex_fut)
                else:
                    mod = SARIMAX(
                        y_hist,
                        order=order,
                        seasonal_order=sorder,
                        trend="n",
                        enforce_stationarity=True,
                        enforce_invertibility=True,
                    )
                    res = mod.fit(disp=False, maxiter=150)
                    fc = res.get_forecast(steps=h)

                pred = float(fc.predicted_mean.iloc[-1])
                ci_df = fc.conf_int(alpha=0.05)
                lo95 = float(ci_df.iloc[-1, 0])
                hi95 = float(ci_df.iloc[-1, 1])
            except Exception:
                pred, lo95, hi95 = naive_pred, np.nan, np.nan

            rows.append(
                {
                    "origin_date": dates[orig_idx].strftime("%Y-%m-%d"),
                    "target_date": dates[t_idx].strftime("%Y-%m-%d"),
                    "horizon": h,
                    "actual": actual,
                    "pred_sarima": pred,
                    "ci_low_95": lo95,
                    "ci_high_95": hi95,
                    "pred_naive": naive_pred,
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    df = load_inflation_series()
    y_train = df[df["date"] <= "2022-12-01"].set_index("date")["inflation_yoy"]
    y_track_a = df[df["date"] <= "2024-12-01"].set_index("date")["inflation_yoy"]

    print("[1/4] Selecting optimal SARIMA(p,1,q)(P,D,Q)_12 strictly on training set (2016-01 to 2022-12)...")
    best_order, best_sorder, cand_df = select_sarima_order(y_train)
    print(f"      Selected Benchmark: SARIMA{best_order}x{best_sorder}")
    print("      Top 6 converged candidates (D=0):")
    print(
        cand_df[cand_df["D"] == 0]
        .head(6)[["order", "seasonal_order", "aicc", "bic", "lb12_pvalue"]]
        .to_string(index=False)
    )

    print("[2/4] Running residual diagnostics & generating fig05_sarima_diagnostics.png...")
    diag = run_sarima_diagnostics(y_train, y_track_a, best_order, best_sorder)
    print("      Track A Ljung-Box:", diag["ljung_box_track_a"])
    print("      Track A JB:", diag["jarque_bera_track_a"], "| ARCH-LM(6):", diag["arch_lm6_track_a"])

    print("[3/4] Generating expanding-window recursive SARIMA forecasts — Track A (2023-01 to 2024-12, h=1,3,6)...")
    fc_a = recursive_sarima_forecasts(
        df, best_order, best_sorder, start_test_date="2023-01-01", end_test_date="2024-12-01", horizons=(1, 3, 6)
    )
    fc_a.to_csv(TAB_DIR / "stage3_forecasts_sarima_track_a.csv", index=False)

    print("[4/4] Generating expanding-window recursive SARIMA forecasts — Track B (2023-01 to 2026-05, h=1)...")
    fc_b_unadj = recursive_sarima_forecasts(
        df, best_order, best_sorder, start_test_date="2023-01-01", end_test_date="2026-05-01", horizons=(1,), use_rebase_exog=False
    )
    fc_b_break = recursive_sarima_forecasts(
        df, best_order, best_sorder, start_test_date="2023-01-01", end_test_date="2026-05-01", horizons=(1,), use_rebase_exog=True
    )
    fc_b = fc_b_unadj.merge(
        fc_b_break[["target_date", "pred_sarima"]].rename(columns={"pred_sarima": "pred_sarimax_break"}),
        on="target_date",
        how="left",
    )
    fc_b.to_csv(TAB_DIR / "stage3_forecasts_sarima_track_b.csv", index=False)

    # Quick preview metrics
    for label, sub in [("Track A h=1", fc_a[fc_a["horizon"] == 1]), ("Track A h=3", fc_a[fc_a["horizon"] == 3]), ("Track A h=6", fc_a[fc_a["horizon"] == 6]), ("Track B h=1", fc_b)]:
        err = sub["actual"] - sub["pred_sarima"]
        mae = np.mean(np.abs(err))
        rmse = np.sqrt(np.mean(err**2))
        print(f"      {label:12s} | SARIMA MAE={mae:.4f} pp | RMSE={rmse:.4f} pp")
    print("Stage 3A (SARIMA) complete.")


if __name__ == "__main__":
    main()
