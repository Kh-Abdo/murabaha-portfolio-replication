"""Additional analyses: raw materials excluded, stationarity
tests and stress tests. The baseline model and the data are unchanged; drawdown and the real-estate-only benchmark
are computed in robustness.py, next to the other out-of-sample results.

Reads: data/data_corrected.xlsx and the balance-sheet workbook (through robustness.py)
Writes: outputs/ap8_results.json, outputs/ap8_report.txt

Usage (from this folder):  python -P extra_analyses.py
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.stattools import adfuller, kpss

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -P drops the script folder
import pipeline as P  # noqa: E402
import robustness as RB  # noqa: E402

A = RB.ASSETS
RECLASS_MONTH = pd.Timestamp("2024-09-01")  # raw materials carved out of the equipment line


def solve(mu, cov):
    w = RB.max_sharpe(mu, cov, RB.RF_BASE)
    return RB.perf(w, mu, cov) | {"binding": RB.binding(w, RB.LO_BASE, RB.HI_BASE)}


def raw_materials_excluded():
    """Real estate, automobile and the equipment line as reported, i.e. without the raw-materials line.

    The September 2024 change is dropped from all three series: the equipment line falls that month only because
    raw materials was moved out of it. Before that month the reported equipment line still includes raw materials.
    """
    m = P.load_murabaha_data(RB.DATA_CORR)
    r = np.log(m[A] / m[A].shift(1)).iloc[1:]
    dropped = r.loc[RECLASS_MONTH].to_dict()
    r = r.drop(RECLASS_MONTH)
    clipped = r.clip(-P.RETURN_CAP, P.RETURN_CAP)
    mu, cov = RB.annual(clipped)
    return solve(mu, cov) | {"n_obs": len(r), "mu": dict(zip(A, map(float, mu))),
                             "vol": dict(zip(A, np.sqrt(np.diag(cov)).tolist())),
                             "dropped_month": str(RECLASS_MONTH.date()), "dropped_log_growth": dropped,
                             "n_after_reclassification": int((r.index > RECLASS_MONTH).sum())}


def stationarity(series):
    """ADF (H0: unit root; lag by AIC) and KPSS (H0: level stationarity; automatic bandwidth), constant only."""
    adf_stat, adf_p, adf_lag, n, *_ = adfuller(series, regression="c", autolag="AIC", result_object=False)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InterpolationWarning)  # p-value outside the table: capped at 0.01 or 0.10
        k_stat, k_p, k_lag, _ = kpss(series, regression="c", nlags="auto", result_object=False)
    return {"adf_stat": float(adf_stat), "adf_p": float(adf_p), "adf_lags": int(adf_lag), "kpss_stat": float(k_stat),
            "kpss_p": float(k_p), "kpss_lags": int(k_lag), "adf_rejects_unit_root_5pct": bool(adf_p < 0.05),
            "kpss_rejects_stationarity_5pct": bool(k_p < 0.05)}


def stress(mu, cov, base_w):
    vol = np.sqrt(np.diag(cov))
    c08 = np.full((3, 3), 0.8)
    np.fill_diagonal(c08, 1.0)
    scen = {
        "baseline": (mu, cov),
        "equipment growth -25%": (mu * [1, 1, 0.75], cov),
        "equipment growth -50%": (mu * [1, 1, 0.50], cov),
        "all volatilities x1.5": (mu, cov * 1.5 ** 2),
        "all correlations 0.8": (mu, c08 * np.outer(vol, vol)),
        "real-estate growth -25%": (mu * [0.75, 1, 1], cov),
    }
    return {k: solve(m, c) | {"ratio_baseline_weights": RB.perf(base_w, m, c)["sharpe"],
                              "min_eigenvalue": float(np.linalg.eigvalsh(c).min())} for k, (m, c) in scen.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    _, R, U = RB.build()
    Rr, Ur = R.iloc[1:], U.iloc[1:]
    mu, cov = RB.annual(Rr)
    base = solve(mu, cov)
    out = {"baseline": base,
           "raw_materials_excluded": raw_materials_excluded(),
           "stationarity": {lab: {a: stationarity(x[a].values) for a in A}
                            for lab, x in [("clipped", Rr), ("unclipped", Ur)]},
           "stress": stress(mu, cov, np.array([base["weights"][a] for a in A]))}
    text = json.dumps(out, indent=2, ensure_ascii=False)
    for name in ["ap8_results.json", "ap8_report.txt"]:
        (P.OUTPUT_DIR / name).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
