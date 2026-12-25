"""
Stage 3C: Machine Learning Forecasting — XGBoost (Primary), Univariate XGBoost Ablation,
          and Random Forest Robustness Check
========================================================================================
Covers Section 4E of the research protocol:
1. Leakage-free direct h-step difference-target formulation:
   - Target y_{t+h} = pi_{t+h} - pi_t (reconstructed back to level pi_hat_{t+h} = pi_t + y_hat).
   - Solving tree extrapolation ceiling truncation across the 2023-2024 inflation surge (22% -> 35%).
2. Domain- and Stage-2-CCF-motivated features strictly available at origin t:
   - Lagged inflation momentum (Delta pi lags 0..3, 5, 11 relative to origin t)
   - Rolling inflation trend & volatility (3m, 6m, 12m strictly backward windows)
   - Lagged FX & PMS log-changes (lags 0..3 relative to origin t), 3m/6m cumulative shocks,
     6m rolling volatilities, and nonlinear FX x PMS cumulative shock interaction
   - Cyclical seasonal indicators for target month t + h: sin/cos(2*pi*m/12)
3. Strictly chronological TimeSeriesSplit (5 folds) hyperparameter optimisation inside the
   initial training window ONLY (zero test-set peeking!).
4. Expanding-window (recursive) out-of-sample forecasting:
   - Track A (2023-01 to 2024-12, 24 mos) at h = 1, 3, 6
   - Track B (2023-01 to 2026-05, 41 mos) at h = 1 (unadjusted + break-aware with D_rebase_2025)
5. Ablation & ML Robustness:
   - XGBoost-Multivariate (Primary: Inflation + FX + PMS features)
   - XGBoost-Univariate (Ablation: Inflation + Seasonality ONLY — isolates FX/PMS ML gain)
   - Random Forest-Multivariate (Secondary ML robustness check per Medeiros et al., 2021)
6. Feature Importance: XGBoost Gain importance + Out-of-sample Permutation Importance.

Reproducibility: RANDOM_SEED = 42 throughout.
"""

from __future__ import annotations

import itertools
import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import root_mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")

RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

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


def build_origin_feature_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    """
    Build strictly causal features indexed at forecast ORIGIN month t.
    Every value in row t uses ONLY observations at time <= t (zero look-ahead leakage).
    """
    f = df[["date", "inflation_yoy", "fx_usd_central_mean", "pms_price_ngn"]].copy()
    f["ln_fx"] = np.log(f["fx_usd_central_mean"])
    f["ln_pms"] = np.log(f["pms_price_ngn"])
    f["d_infl"] = f["inflation_yoy"].diff()
    f["d_ln_fx"] = f["ln_fx"].diff() * 100.0
    f["d_ln_pms"] = f["ln_pms"].diff() * 100.0
    f["d_rebase_2025"] = (f["date"] >= "2025-01-01").astype(float)

    # --- Univariate inflation features (strictly <= origin t) ---
    f["d_infl_t0"] = f["d_infl"]            # pi_t - pi_{t-1}
    f["d_infl_t1"] = f["d_infl"].shift(1)   # pi_{t-1} - pi_{t-2}
    f["d_infl_t2"] = f["d_infl"].shift(2)
    f["d_infl_t3"] = f["d_infl"].shift(3)
    f["d_infl_t5"] = f["d_infl"].shift(5)
    f["d_infl_t11"] = f["d_infl"].shift(11)
    f["infl_roll3_mean"] = f["d_infl"].rolling(3).mean()
    f["infl_roll6_mean"] = f["d_infl"].rolling(6).mean()
    f["infl_roll6_std"] = f["d_infl"].rolling(6).std()
    f["infl_12m_change"] = f["inflation_yoy"] - f["inflation_yoy"].shift(12)

    # --- Exogenous FX & PMS features (strictly <= origin t) ---
    f["d_fx_t0"] = f["d_ln_fx"]
    f["d_fx_t1"] = f["d_ln_fx"].shift(1)
    f["d_fx_t2"] = f["d_ln_fx"].shift(2)
    f["d_fx_t3"] = f["d_ln_fx"].shift(3)
    f["fx_cum3m"] = (f["ln_fx"] - f["ln_fx"].shift(3)) * 100.0
    f["fx_cum6m"] = (f["ln_fx"] - f["ln_fx"].shift(6)) * 100.0
    f["fx_roll6_std"] = f["d_ln_fx"].rolling(6).std()

    f["d_pms_t0"] = f["d_ln_pms"]
    f["d_pms_t1"] = f["d_ln_pms"].shift(1)
    f["d_pms_t2"] = f["d_ln_pms"].shift(2)
    f["d_pms_t3"] = f["d_ln_pms"].shift(3)
    f["pms_cum3m"] = (f["ln_pms"] - f["ln_pms"].shift(3)) * 100.0
    f["pms_cum6m"] = (f["ln_pms"] - f["ln_pms"].shift(6)) * 100.0
    f["pms_roll6_std"] = f["d_ln_pms"].rolling(6).std()

    # Nonlinear cost-push synergy interaction
    f["fx_pms_cum3m_interact"] = (f["fx_cum3m"] * f["pms_cum3m"]) / 100.0

    uni_cols = [
        "d_infl_t0", "d_infl_t1", "d_infl_t2", "d_infl_t3", "d_infl_t5", "d_infl_t11",
        "infl_roll3_mean", "infl_roll6_mean", "infl_roll6_std", "infl_12m_change",
        "target_month_sin", "target_month_cos",
    ]
    exog_cols = [
        "d_fx_t0", "d_fx_t1", "d_fx_t2", "d_fx_t3", "fx_cum3m", "fx_cum6m", "fx_roll6_std",
        "d_pms_t0", "d_pms_t1", "d_pms_t2", "d_pms_t3", "pms_cum3m", "pms_cum6m", "pms_roll6_std",
        "fx_pms_cum3m_interact",
    ]
    multi_cols = uni_cols + exog_cols
    return f, uni_cols, multi_cols


def make_direct_horizon_dataset(feat_df: pd.DataFrame, h: int) -> pd.DataFrame:
    """
    Create supervised pairs (X_t, y_{t+h}) where:
    - origin_date = date_t
    - target_date = date_{t+h}
    - target_change = pi_{t+h} - pi_t
    - target_month_sin/cos are deterministic calendar encodings of target_date (known in advance).
    """
    d = feat_df.copy()
    d["origin_date"] = d["date"]
    d["target_date"] = d["date"].shift(-h)
    d["base_infl"] = d["inflation_yoy"]
    d["actual_target_infl"] = d["inflation_yoy"].shift(-h)
    d["target_change"] = d["actual_target_infl"] - d["base_infl"]
    d["target_rebase_2025"] = d["d_rebase_2025"].shift(-h)
    target_month = d["target_date"].dt.month
    d["target_month_sin"] = np.sin(2.0 * np.pi * target_month / 12.0)
    d["target_month_cos"] = np.cos(2.0 * np.pi * target_month / 12.0)
    return d


def tune_xgboost_chronological(
    X_train: np.ndarray,
    y_train: np.ndarray,
) -> tuple[dict, float]:
    """
    Chronological 5-fold TimeSeriesSplit grid search strictly inside the training set.
    Uses conservative regularisation appropriate for moderate monthly macro samples (N ~ 70-100).
    """
    tscv = TimeSeriesSplit(n_splits=5)
    grid = {
        "max_depth": [2, 3],
        "learning_rate": [0.03, 0.06],
        "n_estimators": [60, 120],
        "subsample": [0.8],
        "colsample_bytree": [0.8],
        "min_child_weight": [3, 5],
        "reg_alpha": [0.1, 1.0],
        "reg_lambda": [2.0, 5.0],
    }
    keys = list(grid.keys())
    best_rmse = np.inf
    best_params: dict = {}

    for combo in itertools.product(*(grid[k] for k in keys)):
        params = dict(zip(keys, combo))
        fold_rmses = []
        for tr_idx, va_idx in tscv.split(X_train):
            model = XGBRegressor(
                objective="reg:squarederror",
                tree_method="exact",
                random_state=RANDOM_SEED,
                n_jobs=1,
                verbosity=0,
                **params,
            )
            model.fit(X_train[tr_idx], y_train[tr_idx])
            pred = model.predict(X_train[va_idx])
            fold_rmses.append(root_mean_squared_error(y_train[va_idx], pred))
        mean_rmse = float(np.mean(fold_rmses))
        if mean_rmse < best_rmse:
            best_rmse = mean_rmse
            best_params = params

    return best_params, best_rmse


def recursive_ml_forecasts(
    feat_df: pd.DataFrame,
    multi_cols: list[str],
    uni_cols: list[str],
    horizons: tuple[int, ...] = (1, 3, 6),
    start_test_date: str = "2023-01-01",
    end_test_date: str = "2024-12-01",
    include_rebase_feature: bool = False,
    pre_tuned: dict | None = None,
) -> tuple[pd.DataFrame, dict]:
    """
    Strictly chronological expanding-window direct h-step ML forecasting:
    At target_date T, training rows ONLY include historical pairs whose target_date <= origin_date (= T - h).
    Hyperparameters are tuned ONCE strictly inside initial training window (target_date <= 2022-12-01).
    """
    all_rows = []
    tuned_info: dict = {}

    for h in horizons:
        sup = make_direct_horizon_dataset(feat_df, h)
        m_cols = multi_cols + (["target_rebase_2025"] if include_rebase_feature else [])
        u_cols = uni_cols + (["target_rebase_2025"] if include_rebase_feature else [])

        # Drop rows with NaN features or missing target
        valid = sup.dropna(subset=m_cols + ["target_change", "target_date"]).reset_index(drop=True)

        # Tune hyperparameters strictly inside initial training window (target_date <= 2022-12-01)
        init_train = valid[valid["target_date"] <= pd.Timestamp("2022-12-01")]
        if pre_tuned is not None and f"h{h}_std" in pre_tuned:
            best_multi_params = pre_tuned[f"h{h}_std"]["xgb_multi_params"]
            cv_multi_rmse = pre_tuned[f"h{h}_std"]["xgb_multi_cv_rmse"]
            best_uni_params = pre_tuned[f"h{h}_std"]["xgb_uni_params"]
            cv_uni_rmse = pre_tuned[f"h{h}_std"]["xgb_uni_cv_rmse"]
        else:
            best_multi_params, cv_multi_rmse = tune_xgboost_chronological(
                init_train[m_cols].values, init_train["target_change"].values
            )
            best_uni_params, cv_uni_rmse = tune_xgboost_chronological(
                init_train[u_cols].values, init_train["target_change"].values
            )
        tuned_info[f"h{h}_{'break' if include_rebase_feature else 'std'}"] = {
            "init_train_rows": int(len(init_train)),
            "xgb_multi_params": best_multi_params,
            "xgb_multi_cv_rmse": round(cv_multi_rmse, 4),
            "xgb_uni_params": best_uni_params,
            "xgb_uni_cv_rmse": round(cv_uni_rmse, 4),
        }

        test_rows = valid[
            (valid["target_date"] >= pd.Timestamp(start_test_date))
            & (valid["target_date"] <= pd.Timestamp(end_test_date))
        ]

        for _, row in test_rows.iterrows():
            orig_dt = row["origin_date"]
            # CRITICAL LEAKAGE GUARD: training pairs must have target_date <= orig_dt
            tr_mask = valid["target_date"] <= orig_dt
            tr_df = valid[tr_mask]

            # 1. XGBoost Multivariate
            xgb_m = XGBRegressor(
                objective="reg:squarederror",
                tree_method="exact",
                random_state=RANDOM_SEED,
                n_jobs=1,
                verbosity=0,
                **best_multi_params,
            )
            xgb_m.fit(tr_df[m_cols].values, tr_df["target_change"].values)
            d_hat_m = float(xgb_m.predict(row[m_cols].values.reshape(1, -1))[0])
            pred_xgb_m = float(row["base_infl"]) + d_hat_m

            # 2. XGBoost Univariate (Ablation)
            xgb_u = XGBRegressor(
                objective="reg:squarederror",
                tree_method="exact",
                random_state=RANDOM_SEED,
                n_jobs=1,
                verbosity=0,
                **best_uni_params,
            )
            xgb_u.fit(tr_df[u_cols].values, tr_df["target_change"].values)
            d_hat_u = float(xgb_u.predict(row[u_cols].values.reshape(1, -1))[0])
            pred_xgb_u = float(row["base_infl"]) + d_hat_u

            # 3. Random Forest Multivariate (Secondary ML robustness check)
            rf_m = RandomForestRegressor(
                n_estimators=250,
                max_depth=4,
                min_samples_leaf=3,
                max_features=0.7,
                random_state=RANDOM_SEED,
                n_jobs=1,
            )
            rf_m.fit(tr_df[m_cols].values, tr_df["target_change"].values)
            d_hat_rf = float(rf_m.predict(row[m_cols].values.reshape(1, -1))[0])
            pred_rf_m = float(row["base_infl"]) + d_hat_rf

            all_rows.append(
                {
                    "origin_date": orig_dt.strftime("%Y-%m-%d"),
                    "target_date": row["target_date"].strftime("%Y-%m-%d"),
                    "horizon": h,
                    "actual": float(row["actual_target_infl"]),
                    "pred_xgb_multi": pred_xgb_m,
                    "pred_xgb_uni": pred_xgb_u,
                    "pred_rf_multi": pred_rf_m,
                }
            )
    return pd.DataFrame(all_rows), tuned_info


def compute_and_plot_feature_importance(
    feat_df: pd.DataFrame,
    multi_cols: list[str],
    best_h1_params: dict,
) -> pd.DataFrame:
    """
    Compute XGBoost Gain importance (trained on 2016-2022) AND out-of-sample Permutation
    Importance evaluated on Track A test window (2023-01 to 2024-12) for h = 1.
    """
    sup = make_direct_horizon_dataset(feat_df, h=1)
    valid = sup.dropna(subset=multi_cols + ["target_change", "target_date"]).reset_index(drop=True)
    tr = valid[valid["target_date"] <= pd.Timestamp("2022-12-01")]
    te = valid[(valid["target_date"] >= pd.Timestamp("2023-01-01")) & (valid["target_date"] <= pd.Timestamp("2024-12-01"))]

    model = XGBRegressor(
        objective="reg:squarederror",
        tree_method="exact",
        random_state=RANDOM_SEED,
        n_jobs=1,
        verbosity=0,
        **best_h1_params,
    )
    model.fit(tr[multi_cols].values, tr["target_change"].values)

    # Gain importance from booster
    booster_gain = model.get_booster().get_score(importance_type="gain")
    gains = [float(booster_gain.get(f"f{i}", 0.0)) for i in range(len(multi_cols))]
    gain_sum = sum(gains) if sum(gains) > 0 else 1.0
    gain_pct = [100.0 * g / gain_sum for g in gains]

    # Out-of-sample permutation importance (increase in RMSE when feature is permuted)
    perm = permutation_importance(
        model,
        te[multi_cols].values,
        te["target_change"].values,
        scoring="neg_root_mean_squared_error",
        n_repeats=50,
        random_state=RANDOM_SEED,
    )

    label_map = {
        "d_infl_t0": "Δ Inflation (Lag 1)",
        "d_infl_t1": "Δ Inflation (Lag 2)",
        "d_infl_t2": "Δ Inflation (Lag 3)",
        "d_infl_t3": "Δ Inflation (Lag 4)",
        "d_infl_t5": "Δ Inflation (Lag 6)",
        "d_infl_t11": "Δ Inflation (Lag 12)",
        "infl_roll3_mean": "Inflation 3m Rolling Mean",
        "infl_roll6_mean": "Inflation 6m Rolling Mean",
        "infl_roll6_std": "Inflation 6m Rolling SD",
        "infl_12m_change": "Inflation 12m Cumulative Δ",
        "target_month_sin": "Seasonality: sin(Month)",
        "target_month_cos": "Seasonality: cos(Month)",
        "d_fx_t0": "Δ ln(FX) (Lag 1)",
        "d_fx_t1": "Δ ln(FX) (Lag 2)",
        "d_fx_t2": "Δ ln(FX) (Lag 3)",
        "d_fx_t3": "Δ ln(FX) (Lag 4)",
        "fx_cum3m": "FX 3m Cumulative Depreciation",
        "fx_cum6m": "FX 6m Cumulative Depreciation",
        "fx_roll6_std": "FX 6m Rolling Volatility",
        "d_pms_t0": "Δ ln(PMS) (Lag 1)",
        "d_pms_t1": "Δ ln(PMS) (Lag 2)",
        "d_pms_t2": "Δ ln(PMS) (Lag 3)",
        "d_pms_t3": "Δ ln(PMS) (Lag 4)",
        "pms_cum3m": "PMS 3m Cumulative Growth",
        "pms_cum6m": "PMS 6m Cumulative Growth",
        "pms_roll6_std": "PMS 6m Rolling Volatility",
        "fx_pms_cum3m_interact": "FX × PMS 3m Shock Interaction",
    }

    def group_of(col: str) -> str:
        if "fx" in col and "pms" in col:
            return "FX × PMS Interaction"
        if "fx" in col:
            return "Exchange Rate (FX)"
        if "pms" in col:
            return "Petrol Price (PMS)"
        if "month" in col:
            return "Seasonality"
        return "Inflation History"

    imp_df = pd.DataFrame(
        {
            "feature": multi_cols,
            "label": [label_map.get(c, c) for c in multi_cols],
            "group": [group_of(c) for c in multi_cols],
            "gain_pct": np.round(gain_pct, 3),
            "perm_rmse_impact": np.round(perm.importances_mean, 5),
            "perm_std": np.round(perm.importances_std, 5),
        }
    ).sort_values("gain_pct", ascending=False).reset_index(drop=True)
    imp_df.to_csv(TAB_DIR / "stage3_xgboost_feature_importance.csv", index=False)

    # Group share summary
    grp_share = imp_df.groupby("group")["gain_pct"].sum().round(2).to_dict()

    # Plot fig07_xgboost_feature_importance.png
    palette = {
        "Inflation History": "#1B4F72",
        "Exchange Rate (FX)": "#117A65",
        "Petrol Price (PMS)": "#B03A2E",
        "FX × PMS Interaction": "#D35400",
        "Seasonality": "#7D3C98",
    }
    top_gain = imp_df.head(14).iloc[::-1]
    top_perm = imp_df.sort_values("perm_rmse_impact", ascending=False).head(14).iloc[::-1]

    fig, axes = plt.subplots(1, 2, figsize=(13.0, 6.4))

    axes[0].barh(top_gain["label"], top_gain["gain_pct"], color=[palette[g] for g in top_gain["group"]], alpha=0.9)
    axes[0].set_xlabel("Share of Total XGBoost Gain (%)")
    axes[0].set_title("A. In-Sample Tree Split Gain Importance (Top 14)", loc="left")

    axes[1].barh(
        top_perm["label"],
        top_perm["perm_rmse_impact"],
        xerr=top_perm["perm_std"],
        color=[palette[g] for g in top_perm["group"]],
        alpha=0.9,
        ecolor="#566573",
        capsize=2.5,
    )
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_xlabel("Out-of-Sample RMSE Increase When Permuted (pp)")
    axes[1].set_title("B. Permutation Importance (2023–2024)", loc="left")

    # Shared legend at bottom
    handles = [plt.Rectangle((0, 0), 1, 1, color=col, label=f"{grp} ({grp_share.get(grp, 0):.1f}% Gain)") for grp, col in palette.items()]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=True, facecolor="white", fontsize=8.4, bbox_to_anchor=(0.5, 0.01))

    fig.suptitle(
        "XGBoost-Multivariate Feature Importance Analysis (1-Step-Ahead Inflation Forecasting)",
        fontsize=12.5,
        fontweight="bold",
        y=0.975,
    )
    fig.tight_layout(rect=[0, 0.07, 1, 0.94])
    fig.savefig(FIG_DIR / "fig07_xgboost_feature_importance.png")
    plt.close(fig)
    return imp_df


def main() -> None:
    df = pd.read_csv(DATA_PATH, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    feat_df, uni_cols, multi_cols = build_origin_feature_frame(df)

    print("[1/4] Tuning & running expanding-window ML forecasts — Track A (2023-01 to 2024-12, h=1,3,6)...")
    fc_a, tuned_a = recursive_ml_forecasts(
        feat_df, multi_cols, uni_cols, horizons=(1, 3, 6), start_test_date="2023-01-01", end_test_date="2024-12-01", include_rebase_feature=False
    )
    fc_a.to_csv(TAB_DIR / "stage3_forecasts_ml_track_a.csv", index=False)

    print("[2/4] Running expanding-window ML forecasts — Track B (2023-01 to 2026-05, h=1)...")
    fc_b_std, tuned_b_std = recursive_ml_forecasts(
        feat_df, multi_cols, uni_cols, horizons=(1,), start_test_date="2023-01-01", end_test_date="2026-05-01", include_rebase_feature=False, pre_tuned=tuned_a
    )
    fc_b_brk, tuned_b_brk = recursive_ml_forecasts(
        feat_df, multi_cols, uni_cols, horizons=(1,), start_test_date="2023-01-01", end_test_date="2026-05-01", include_rebase_feature=True, pre_tuned=tuned_a
    )
    fc_b = fc_b_std.merge(
        fc_b_brk[["target_date", "pred_xgb_multi"]].rename(columns={"pred_xgb_multi": "pred_xgb_multi_break"}),
        on="target_date",
        how="left",
    )
    fc_b.to_csv(TAB_DIR / "stage3_forecasts_ml_track_b.csv", index=False)

    print("[3/4] Saving tuned hyperparameters & computing feature importance (Gain + Permutation)...")
    all_tuned = {**tuned_a, **tuned_b_brk}
    (TAB_DIR / "stage3_xgboost_hyperparameters.json").write_text(json.dumps(all_tuned, indent=2), encoding="utf-8")
    imp_df = compute_and_plot_feature_importance(feat_df, multi_cols, tuned_a["h1_std"]["xgb_multi_params"])

    print("[4/4] Quick preview metrics (Track A & Track B):")
    for label, sub in [
        ("Track A h=1", fc_a[fc_a["horizon"] == 1]),
        ("Track A h=3", fc_a[fc_a["horizon"] == 3]),
        ("Track A h=6", fc_a[fc_a["horizon"] == 6]),
        ("Track B h=1", fc_b),
    ]:
        for col, name in [("pred_xgb_multi", "XGB-Multi"), ("pred_xgb_uni", "XGB-Uni"), ("pred_rf_multi", "RF-Multi")]:
            err = sub["actual"] - sub[col]
            print(f"      {label:12s} | {name:9s} MAE={np.mean(np.abs(err)):.4f}, RMSE={np.sqrt(np.mean(err**2)):.4f}")
    print("\nTop 8 XGBoost features by Gain:")
    print(imp_df.head(8)[["label", "group", "gain_pct", "perm_rmse_impact"]].to_string(index=False))
    print("Stage 3C (XGBoost & RF) complete.")


if __name__ == "__main__":
    main()
