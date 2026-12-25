"""
Stage 3B: Multivariate Econometric Framework — VAR(p) & VECM(r=1) Robustness
=============================================================================
Covers Section 4D of the research protocol:
1. Construct stationary 3-variable VAR system on Z_t = [Delta ln(FX)%, Delta ln(PMS)%, Delta Inflation]
   (Cholesky ordering grounded in import-cost parity & Stage 2 Granger precedence).
2. Lag-order selection via AIC, BIC, HQIC, and FPE strictly on training set (2016-01 to 2022-12)
   and full Track A (2016-01 to 2024-12).
3. Full VAR diagnostics:
   - Eigenvalue stability (all inverse roots strictly inside unit circle)
   - Multivariate Portmanteau residual autocorrelation & Jarque-Bera normality tests
   - VAR Granger causality / Block Exogeneity Wald tests (individual & joint FX + PMS -> Inflation)
   - Orthogonalised Impulse Response Functions (IRFs, 12-month horizon, 95% CIs)
     + sensitivity check under reverse Cholesky ordering (PMS -> FX -> Inflation)
   - Forecast Error Variance Decomposition (FEVD) at h = 1, 3, 6, 12 months
4. Expanding-window (recursive) strictly endogenous multi-step forecasts:
   - Track A (2023-01 to 2024-12, 24 mos) at h = 1, 3, 6 (cumulated back to level pi_{t+h})
   - Track B (2023-01 to 2026-05, 41 mos) at h = 1 (unadjusted VAR + break-aware VARX with D_rebase_2025)
5. VECM(r=1) robustness check on levels [pi_t, ln(FX), ln(PMS)] for direct out-of-sample comparison.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR
from statsmodels.tsa.vector_ar.vecm import VECM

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
        "axes.titlesize": 10.8,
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


def load_system_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    df["ln_fx"] = np.log(df["fx_usd_central_mean"])
    df["ln_pms"] = np.log(df["pms_price_ngn"])
    df["d_infl"] = df["inflation_yoy"].diff()
    df["d_ln_fx_pct"] = df["ln_fx"].diff() * 100.0
    df["d_ln_pms_pct"] = df["ln_pms"].diff() * 100.0
    df["d_rebase_2025"] = (df["date"] >= "2025-01-01").astype(float)
    df["d_rebase_impulse"] = (df["date"] == "2025-01-01").astype(float)
    return df


def select_var_lag_order(df: pd.DataFrame) -> tuple[int, dict]:
    """Evaluate AIC, BIC, HQIC, FPE for stationary VAR(p) on Training (2016-22) and Track A (2016-24)."""
    cols = ["d_ln_fx_pct", "d_ln_pms_pct", "d_infl"]
    train_z = df[df["date"] <= "2022-12-01"][cols].dropna()
    track_a_z = df[df["date"] <= "2024-12-01"][cols].dropna()

    rows = []
    sel_summary = {}
    for label, z in [("Train_2016_2022", train_z), ("TrackA_2016_2024", track_a_z)]:
        mod = VAR(z)
        sel = mod.select_order(maxlags=8)
        sel_summary[label] = {
            "aic": int(sel.aic),
            "bic": int(sel.bic),
            "hqic": int(sel.hqic),
            "fpe": int(sel.fpe),
        }
        for p in range(1, 9):
            res = mod.fit(p)
            rows.append(
                {
                    "sample": label,
                    "lag_p": p,
                    "aic": round(float(res.aic), 4),
                    "bic": round(float(res.bic), 4),
                    "hqic": round(float(res.hqic), 4),
                    "fpe": float(res.fpe),
                    "is_stable": bool(res.is_stable()),
                    "max_root_mod": round(float(np.max(np.abs(res.roots))) if len(res.roots) else 0.0, 4),
                }
            )
    pd.DataFrame(rows).to_csv(TAB_DIR / "stage3_var_lag_selection.csv", index=False)

    # Select lag order using training BIC/HQIC/AIC consensus (ensure p >= 2 to capture Stage-2 1-2 month pass-through
    # unless strictly dominated; check BIC/HQIC first)
    p_train_hqic = sel_summary["Train_2016_2022"]["hqic"]
    p_train_aic = sel_summary["Train_2016_2022"]["aic"]
    p_train_bic = sel_summary["Train_2016_2022"]["bic"]
    # Choose parsimonious consensus lag (typically p = 2 or 3)
    selected_p = max(1, min(p_train_aic, 4)) if p_train_hqic == 1 and p_train_aic <= 4 else max(1, p_train_hqic)
    # Guard against lag=0
    if selected_p < 2 and p_train_aic >= 2:
        selected_p = 2
    sel_summary["selected_var_p"] = int(selected_p)
    return int(selected_p), sel_summary


def analyze_var_system(df: pd.DataFrame, p: int) -> dict:
    """Fit VAR(p) on Track A (consistent CPI base), run stability/Granger/IRF/FEVD diagnostics & plot."""
    cols = ["d_ln_fx_pct", "d_ln_pms_pct", "d_infl"]
    z_a = df[df["date"] <= "2024-12-01"].set_index("date")[cols].dropna()
    res = VAR(z_a).fit(p)

    # Stability: statsmodels roots are eigenvalues of companion matrix? Actually res.roots are roots of det(I - A1 z - ...),
    # so stability requires all |roots| > 1, equivalently inverse roots (eigenvalues) < 1!
    inv_roots = 1.0 / np.abs(res.roots)
    max_eig_mod = float(np.max(inv_roots))
    is_stable = bool(res.is_stable())

    # Residual diagnostics
    whiteness = res.test_whiteness(nlags=min(12, len(z_a) // 5))
    normality = res.test_normality()

    # VAR Granger causality / Block exogeneity Wald tests
    gc_fx = res.test_causality("d_infl", ["d_ln_fx_pct"], kind="f")
    gc_pms = res.test_causality("d_infl", ["d_ln_pms_pct"], kind="f")
    gc_joint = res.test_causality("d_infl", ["d_ln_fx_pct", "d_ln_pms_pct"], kind="f")
    gc_rev_fx = res.test_causality("d_ln_fx_pct", ["d_infl"], kind="f")
    gc_rev_pms = res.test_causality("d_ln_pms_pct", ["d_infl"], kind="f")

    gc_table = pd.DataFrame(
        [
            {"hypothesis": "Delta ln(FX) -> Delta Inflation", "f_stat": round(float(gc_fx.test_statistic), 4), "df": str(gc_fx.df), "p_value": round(float(gc_fx.pvalue), 5)},
            {"hypothesis": "Delta ln(PMS) -> Delta Inflation", "f_stat": round(float(gc_pms.test_statistic), 4), "df": str(gc_pms.df), "p_value": round(float(gc_pms.pvalue), 5)},
            {"hypothesis": "Joint [FX, PMS] -> Delta Inflation", "f_stat": round(float(gc_joint.test_statistic), 4), "df": str(gc_joint.df), "p_value": round(float(gc_joint.pvalue), 5)},
            {"hypothesis": "Delta Inflation -> Delta ln(FX)", "f_stat": round(float(gc_rev_fx.test_statistic), 4), "df": str(gc_rev_fx.df), "p_value": round(float(gc_rev_fx.pvalue), 5)},
            {"hypothesis": "Delta Inflation -> Delta ln(PMS)", "f_stat": round(float(gc_rev_pms.test_statistic), 4), "df": str(gc_rev_pms.df), "p_value": round(float(gc_rev_pms.pvalue), 5)},
        ]
    )
    gc_table.to_csv(TAB_DIR / "stage3_var_granger_block_exogeneity.csv", index=False)

    # Save Inflation equation coefficients
    infl_eq = pd.DataFrame(
        {
            "term": res.params["d_infl"].index,
            "coef": res.params["d_infl"].values.round(5),
            "std_err": res.bse["d_infl"].values.round(5),
            "t_stat": res.tvalues["d_infl"].values.round(4),
            "p_value": res.pvalues["d_infl"].values.round(5),
        }
    )
    infl_eq.to_csv(TAB_DIR / "stage3_var_inflation_equation.csv", index=False)

    # Orthogonalised IRFs (12 months) with asymptotic 95% CIs
    irf = res.irf(12)
    orth_irf = irf.orth_irfs       # shape (13, 3, 3): [step, response, impulse]
    cum_irf = irf.orth_cum_effects  # cumulative response in percentage points of inflation!
    stderr = irf.stderr(orth=True)

    # Extract responses of d_infl (idx=2) to FX (idx=0), PMS (idx=1), and own Inflation (idx=2)
    irf_rows = []
    for h in range(13):
        irf_rows.append(
            {
                "horizon": h,
                "resp_infl_to_fx": round(float(orth_irf[h, 2, 0]), 5),
                "se_fx": round(float(stderr[h, 2, 0]), 5),
                "cum_resp_infl_to_fx": round(float(cum_irf[h, 2, 0]), 5),
                "resp_infl_to_pms": round(float(orth_irf[h, 2, 1]), 5),
                "se_pms": round(float(stderr[h, 2, 1]), 5),
                "cum_resp_infl_to_pms": round(float(cum_irf[h, 2, 1]), 5),
                "resp_infl_to_own": round(float(orth_irf[h, 2, 2]), 5),
                "se_own": round(float(stderr[h, 2, 2]), 5),
            }
        )
    irf_df = pd.DataFrame(irf_rows)
    irf_df.to_csv(TAB_DIR / "stage3_var_irf.csv", index=False)

    # FEVD of d_infl (idx=2) over 12 months + reverse ordering robustness check
    fevd = res.fevd(12)
    fevd_infl = fevd.decomp[2] * 100.0  # shape (12, 3): columns [FX, PMS, Own Inflation]
    fevd_df = pd.DataFrame(
        {
            "horizon": np.arange(1, 13),
            "share_fx_pct": fevd_infl[:, 0].round(2),
            "share_pms_pct": fevd_infl[:, 1].round(2),
            "share_own_infl_pct": fevd_infl[:, 2].round(2),
            "combined_fx_pms_pct": (fevd_infl[:, 0] + fevd_infl[:, 1]).round(2),
        }
    )
    fevd_df.to_csv(TAB_DIR / "stage3_var_fevd.csv", index=False)

    # Reverse ordering check: [PMS, FX, Inflation]
    res_rev = VAR(z_a[["d_ln_pms_pct", "d_ln_fx_pct", "d_infl"]]).fit(p)
    fevd_rev = res_rev.fevd(12).decomp[2] * 100.0
    fevd_rev_h12 = {
        "share_pms_pct": round(float(fevd_rev[-1, 0]), 2),
        "share_fx_pct": round(float(fevd_rev[-1, 1]), 2),
        "share_own_infl_pct": round(float(fevd_rev[-1, 2]), 2),
        "combined_fx_pms_pct": round(float(fevd_rev[-1, 0] + fevd_rev[-1, 1]), 2),
    }

    # Plot fig06_var_irf_and_fevd.png
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2))
    h_ax = np.arange(13)

    # Panel A: Orthogonalised IRF — FX shock -> Delta Inflation
    y_fx = orth_irf[:, 2, 0]
    s_fx = 1.96 * stderr[:, 2, 0]
    axes[0, 0].axhline(0, color="black", linewidth=0.8)
    axes[0, 0].fill_between(h_ax, y_fx - s_fx, y_fx + s_fx, color="#117A65", alpha=0.18)
    axes[0, 0].plot(h_ax, y_fx, color="#117A65", marker="o", markersize=4, linewidth=2.0, label="Impulse Response (pp)")
    axes[0, 0].set_title(f"A. Response of Δ Inflation to 1-SD FX Shock (VAR({p}))", loc="left")
    axes[0, 0].set_xlabel("Horizon (Months)")
    axes[0, 0].set_ylabel("pp Change in Inflation")
    axes[0, 0].set_xticks(range(0, 13, 2))

    # Panel B: Orthogonalised IRF — PMS shock -> Delta Inflation
    y_pms = orth_irf[:, 2, 1]
    s_pms = 1.96 * stderr[:, 2, 1]
    axes[0, 1].axhline(0, color="black", linewidth=0.8)
    axes[0, 1].fill_between(h_ax, y_pms - s_pms, y_pms + s_pms, color="#B03A2E", alpha=0.18)
    axes[0, 1].plot(h_ax, y_pms, color="#B03A2E", marker="o", markersize=4, linewidth=2.0, label="Impulse Response (pp)")
    axes[0, 1].set_title(f"B. Response of Δ Inflation to 1-SD Petrol (PMS) Shock (VAR({p}))", loc="left")
    axes[0, 1].set_xlabel("Horizon (Months)")
    axes[0, 1].set_ylabel("pp Change in Inflation")
    axes[0, 1].set_xticks(range(0, 13, 2))

    # Panel C: Cumulative Pass-Through of 1-SD FX & PMS Shocks on Inflation Level
    axes[1, 0].axhline(0, color="black", linewidth=0.8)
    axes[1, 0].plot(h_ax, cum_irf[:, 2, 0], color="#117A65", marker="s", markersize=4, linewidth=2.0, label="Cumulative FX Shock Effect")
    axes[1, 0].plot(h_ax, cum_irf[:, 2, 1], color="#B03A2E", marker="^", markersize=4.5, linewidth=2.0, label="Cumulative PMS Shock Effect")
    axes[1, 0].set_title("C. Cumulative Level Response of Headline Inflation (pp)", loc="left")
    axes[1, 0].set_xlabel("Horizon (Months)")
    axes[1, 0].set_ylabel("Cumulative Effect (pp)")
    axes[1, 0].set_xticks(range(0, 13, 2))
    axes[1, 0].legend(loc="lower right", frameon=True, facecolor="white")

    # Panel D: Forecast Error Variance Decomposition (Stacked Bar)
    h_fevd = np.arange(1, 13)
    axes[1, 1].bar(h_fevd, fevd_infl[:, 2], color="#1B4F72", alpha=0.85, label="Own Inflation Shocks")
    axes[1, 1].bar(h_fevd, fevd_infl[:, 0], bottom=fevd_infl[:, 2], color="#117A65", alpha=0.88, label="Exchange Rate Shocks")
    axes[1, 1].bar(
        h_fevd,
        fevd_infl[:, 1],
        bottom=fevd_infl[:, 2] + fevd_infl[:, 0],
        color="#B03A2E",
        alpha=0.88,
        label="Petrol (PMS) Shocks",
    )
    axes[1, 1].set_ylim(0, 105)
    axes[1, 1].set_xticks(h_fevd)
    axes[1, 1].set_xlabel("Forecast Horizon (Months)")
    axes[1, 1].set_ylabel("Variance Share (%)")
    axes[1, 1].set_title("D. Forecast Error Variance Decomposition (FEVD) of Δ Inflation", loc="left")
    axes[1, 1].legend(loc="lower left", frameon=True, facecolor="white", fontsize=8.2)

    fig.suptitle(
        f"VAR({p}) Dynamic Transmission Diagnostics: Impulse Responses and Variance Decomposition (Track A: 2016–2024)",
        fontsize=12.2,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    fig.savefig(FIG_DIR / "fig06_var_irf_and_fevd.png")
    plt.close(fig)

    diag = {
        "var_lag_p": p,
        "is_stable": is_stable,
        "max_eigenvalue_modulus": round(max_eig_mod, 4),
        "whiteness_portmanteau_p": round(float(whiteness.pvalue), 4),
        "normality_jb_p": round(float(normality.pvalue), 6),
        "fevd_h12_fx_first": fevd_df.iloc[-1].to_dict(),
        "fevd_h12_pms_first_robustness": fevd_rev_h12,
        "cum_irf_h12_fx_pp": round(float(cum_irf[-1, 2, 0]), 4),
        "cum_irf_h12_pms_pp": round(float(cum_irf[-1, 2, 1]), 4),
    }
    (TAB_DIR / "stage3_var_diagnostics.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")
    return diag


def recursive_var_and_vecm_forecasts(
    df: pd.DataFrame,
    var_p: int,
    start_test_date: str = "2023-01-01",
    end_test_date: str = "2024-12-01",
    horizons: tuple[int, ...] = (1, 3, 6),
    include_rebase_exog: bool = False,
) -> pd.DataFrame:
    """
    Expanding-window strictly endogenous recursive forecasts for:
    - VAR(p) on [d_ln_fx_pct, d_ln_pms_pct, d_infl], cumulated to level pi_{t+h}.
    - VECM(r=1, k_ar_diff=2, deterministic='ci') on levels [ln_fx, ln_pms, inflation_yoy].
    Zero future exogenous leakage!
    """
    diff_cols = ["d_ln_fx_pct", "d_ln_pms_pct", "d_infl"]
    lvl_cols = ["ln_fx", "ln_pms", "inflation_yoy"]
    dates = df["date"].values
    test_mask = (df["date"] >= pd.Timestamp(start_test_date)) & (df["date"] <= pd.Timestamp(end_test_date))
    target_indices = np.where(test_mask)[0]

    rows = []
    for h in horizons:
        for t_idx in target_indices:
            orig_idx = t_idx - h
            base_infl = float(df.loc[orig_idx, "inflation_yoy"])
            actual = float(df.loc[t_idx, "inflation_yoy"])

            # 1. Stationary VAR(p) in first differences
            hist_diff = df.iloc[1 : orig_idx + 1][diff_cols].values
            try:
                if include_rebase_exog and df.iloc[1 : orig_idx + 1]["d_rebase_2025"].sum() >= 2:
                    ex_tr = df.iloc[1 : orig_idx + 1][["d_rebase_2025"]].values
                    ex_fu = df.iloc[orig_idx + 1 : t_idx + 1][["d_rebase_2025"]].values
                    v_res = VAR(hist_diff, exog=ex_tr).fit(var_p)
                    fc_diff = v_res.forecast(y=hist_diff[-var_p:], steps=h, exog_future=ex_fu)
                else:
                    v_res = VAR(hist_diff).fit(var_p)
                    fc_diff = v_res.forecast(y=hist_diff[-var_p:], steps=h)
                pred_var = base_infl + float(np.sum(fc_diff[:, 2]))
            except Exception:
                pred_var = base_infl

            # 2. VECM(r=1, k_ar_diff=2) robustness check on levels
            hist_lvl = df.iloc[: orig_idx + 1][lvl_cols].values
            try:
                vecm_res = VECM(hist_lvl, k_ar_diff=2, coint_rank=1, deterministic="ci").fit()
                fc_lvl = vecm_res.predict(steps=h)
                pred_vecm = float(fc_lvl[-1, 2])
            except Exception:
                pred_vecm = base_infl

            rows.append(
                {
                    "origin_date": pd.Timestamp(dates[orig_idx]).strftime("%Y-%m-%d"),
                    "target_date": pd.Timestamp(dates[t_idx]).strftime("%Y-%m-%d"),
                    "horizon": h,
                    "actual": actual,
                    "pred_var": pred_var,
                    "pred_vecm": pred_vecm,
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    df = load_system_data()
    print("[1/4] Selecting VAR lag order via AIC/BIC/HQIC/FPE...")
    var_p, lag_sum = select_var_lag_order(df)
    print(f"      Lag selection summary: {lag_sum}")
    print(f"      Selected stationary VAR order: VAR({var_p})")

    print(f"[2/4] Analyzing VAR({var_p}) stability, Granger block exogeneity, IRFs, & FEVD...")
    diag = analyze_var_system(df, var_p)
    print(f"      Stable: {diag['is_stable']} (max eigenvalue modulus = {diag['max_eigenvalue_modulus']})")
    print(f"      Portmanteau whiteness p = {diag['whiteness_portmanteau_p']}")
    print(f"      12-mo Cumulative IRF: FX = +{diag['cum_irf_h12_fx_pp']:.3f} pp | PMS = +{diag['cum_irf_h12_pms_pp']:.3f} pp")
    print(f"      12-mo FEVD (FX->PMS->Infl): {diag['fevd_h12_fx_first']}")
    print(f"      12-mo FEVD (PMS->FX->Infl): {diag['fevd_h12_pms_first_robustness']}")

    print("[3/4] Generating recursive VAR & VECM forecasts — Track A (2023-01 to 2024-12, h=1,3,6)...")
    fc_a = recursive_var_and_vecm_forecasts(
        df, var_p, start_test_date="2023-01-01", end_test_date="2024-12-01", horizons=(1, 3, 6)
    )
    fc_a.to_csv(TAB_DIR / "stage3_forecasts_var_vecm_track_a.csv", index=False)

    print("[4/4] Generating recursive VAR & VECM forecasts — Track B (2023-01 to 2026-05, h=1)...")
    fc_b = recursive_var_and_vecm_forecasts(
        df, var_p, start_test_date="2023-01-01", end_test_date="2026-05-01", horizons=(1,), include_rebase_exog=False
    )
    fc_b_brk = recursive_var_and_vecm_forecasts(
        df, var_p, start_test_date="2023-01-01", end_test_date="2026-05-01", horizons=(1,), include_rebase_exog=True
    )
    fc_b["pred_varx_break"] = fc_b_brk["pred_var"]
    fc_b.to_csv(TAB_DIR / "stage3_forecasts_var_vecm_track_b.csv", index=False)

    for label, sub in [
        ("Track A h=1", fc_a[fc_a["horizon"] == 1]),
        ("Track A h=3", fc_a[fc_a["horizon"] == 3]),
        ("Track A h=6", fc_a[fc_a["horizon"] == 6]),
        ("Track B h=1", fc_b),
    ]:
        e_v = sub["actual"] - sub["pred_var"]
        e_m = sub["actual"] - sub["pred_vecm"]
        print(
            f"      {label:12s} | VAR MAE={np.mean(np.abs(e_v)):.4f}, RMSE={np.sqrt(np.mean(e_v**2)):.4f}"
            f" | VECM MAE={np.mean(np.abs(e_m)):.4f}, RMSE={np.sqrt(np.mean(e_m**2)):.4f}"
        )
    print("Stage 3B (VAR & VECM) complete.")


if __name__ == "__main__":
    main()
