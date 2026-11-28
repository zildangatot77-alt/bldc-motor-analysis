"""Metrik evaluasi dengan definisi yang eksplisit."""
from math import fsum, sqrt
import numpy as np


def regression_metrics(y, predicted):
    actual, predicted = np.asarray(y, dtype=float), np.asarray(predicted, dtype=float)
    if actual.shape != predicted.shape or actual.ndim != 1 or actual.size == 0:
        raise ValueError("Metrik memerlukan pasangan aktual-prediksi yang tidak kosong.")
    if not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError("Metrik tidak menerima NaN atau nilai tidak hingga.")
    residual = actual - predicted
    n = len(actual)
    sse = fsum(float(v)**2 for v in residual)
    mean = fsum(float(v) for v in actual) / n
    sst = fsum((float(v)-mean)**2 for v in actual)
    nonzero = np.abs(actual) > 1e-12
    return {"rmse": sqrt(sse/n), "mae": fsum(abs(float(v)) for v in residual)/n,
            "r_squared": 1-sse/sst if sst > 1e-20 else None,
            "r2": 1-sse/sst if sst > 1e-20 else None,
            "residuals": residual, "sample_count": n,
            "mape_pct": float(np.mean(np.abs(residual[nonzero]/actual[nonzero]))*100) if nonzero.any() else None}


def integration_comparison(manual, reference):
    difference = abs(float(manual)-float(reference))
    return {"absolute_difference_j": difference,
            "relative_difference_pct": difference/abs(reference)*100 if reference else (0. if difference == 0 else None)}
