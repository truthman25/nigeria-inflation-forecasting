"""
One-command reproducible execution runner for the full 6-stage study:
1. Primary data acquisition & forensic audit (CBN + NBS)
2. Exploratory data analysis & preliminary statistical tests
3. SARIMA univariate benchmark
4. VAR(1) & VECM(r=1) multivariate econometrics
5. XGBoost (Multivariate & Univariate ablation) + Random Forest ML models
6. Unified out-of-sample evaluation, HLN Diebold-Mariano tests, & comparative figures
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "src/01_acquire_data.py",
    "src/02_eda_and_stat_tests.py",
    "src/03_sarima_model.py",
    "src/04_var_vecm_models.py",
    "src/05_xgboost_model.py",
    "src/06_evaluation_and_plots.py",
]

ROOT = Path(__file__).resolve().parent


def main() -> None:
    for script in SCRIPTS:
        print(f"\n{'=' * 72}\nRUNNING: {script}\n{'=' * 72}")
        subprocess.run([sys.executable, str(ROOT / script)], check=True)
    print("\nALL 6 PIPELINE STAGES COMPLETED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
