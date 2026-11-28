"""Least squares manual; NumPy hanya memverifikasi hasil."""
from dataclasses import dataclass, asdict
from math import fsum, isfinite, isclose
from numbers import Real
import numpy as np


@dataclass
class LinearModel:
    slope: float
    intercept: float
    sample_count: int
    x_min: float
    x_max: float
    sums: dict
    numpy_slope: float
    numpy_intercept: float

    def predict(self, x):
        values = np.asarray(x, dtype=float)
        return self.slope * values + self.intercept

    def to_dict(self):
        return asdict(self)


def fit_linear(x, y) -> LinearModel:
    """Fit y=a*x+b dengan penjumlahan manual terpusat yang stabil."""
    x, y = [float(v) for v in x], [float(v) for v in y]
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("Regresi memerlukan minimal dua pasangan sampel.")
    if not all(isfinite(v) for v in x + y):
        raise ValueError("Data regresi mengandung nilai kosong atau tidak hingga.")
    n = len(x)
    sx, sy = fsum(x), fsum(y)
    mx, my = sx / n, sy / n
    sxx = fsum((v - mx) ** 2 for v in x)
    if sxx <= 1e-20:
        raise ValueError("Throttle harus memiliki sedikitnya dua nilai berbeda.")
    sxy = fsum((u - mx) * (v - my) for u, v in zip(x, y))
    a = sxy / sxx
    b = my - a * mx
    # Verifikasi library secara independen; bukan algoritma utama.
    library = np.linalg.lstsq(np.column_stack([x, np.ones(n)]), y, rcond=None)[0]
    return LinearModel(a, b, n, min(x), max(x), {
        "n": n, "sum_x": sx, "sum_y": sy,
        "sum_x2": fsum(v*v for v in x),
        "sum_xy": fsum(u*v for u, v in zip(x, y)),
        "mean_x": mx, "mean_y": my, "sxx": sxx, "sxy": sxy,
    }, float(library[0]), float(library[1]))


def model_from_dict(payload) -> LinearModel:
    """Load the inner ``model`` object from an exported calibration JSON.

    Numerical consistency does not establish provenance: callers must display
    imported metadata and its simulation label separately. This loader never
    evaluates code and deliberately requires the complete exported schema.
    """
    if not isinstance(payload, dict):
        raise ValueError("Model JSON harus berupa objek dengan skema LinearModel.")
    required = {"slope", "intercept", "sample_count", "x_min", "x_max", "sums", "numpy_slope", "numpy_intercept"}
    missing = required-set(payload)
    if missing:
        raise ValueError("Model JSON kehilangan field: " + ", ".join(sorted(missing)))

    def finite_number(value, field):
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError(f"Field {field} harus berupa angka JSON, bukan boolean atau teks.")
        try:
            result = float(value)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError(f"Field {field} tidak memiliki nilai numerik hingga.") from exc
        if not isfinite(result):
            raise ValueError(f"Field {field} harus hingga; NaN/Infinity ditolak.")
        return result

    count = payload["sample_count"]
    if isinstance(count, bool) or not isinstance(count, int) or count < 2:
        raise ValueError("sample_count harus berupa bilangan bulat minimal dua dan bukan boolean.")
    finite_number(count, "sample_count")
    values = {name: finite_number(payload[name], name)
              for name in ("slope", "intercept", "x_min", "x_max", "numpy_slope", "numpy_intercept")}
    lower, upper = values["x_min"], values["x_max"]
    if not 0 <= lower < upper <= 100:
        raise ValueError("Rentang kalibrasi harus memenuhi 0 ≤ x_min < x_max ≤ 100 persen.")
    raw_sums = payload["sums"]
    sum_fields = {"n", "sum_x", "sum_y", "sum_x2", "sum_xy", "mean_x", "mean_y", "sxx", "sxy"}
    if not isinstance(raw_sums, dict) or not sum_fields.issubset(raw_sums):
        raise ValueError("Field sums harus memuat seluruh statistik least squares hasil ekspor.")
    sums = {name: finite_number(value, f"sums.{name}") for name, value in raw_sums.items()}
    if sums["n"] != count:
        raise ValueError("sample_count tidak konsisten dengan sums.n.")
    if not lower <= sums["mean_x"] <= upper or sums["sxx"] <= 0:
        raise ValueError("Statistik throttle tidak konsisten dengan rentang kalibrasi atau varians nol.")

    def consistent(actual, expected, description, scale=None):
        if not isfinite(expected):
            raise ValueError(f"Statistik {description} melampaui rentang numerik yang didukung.")
        tolerance = 1e-8 * max(1., abs(actual), abs(expected), abs(scale or 0.))
        if not isclose(actual, expected, rel_tol=1e-8, abs_tol=tolerance):
            raise ValueError(f"Statistik model tidak konsisten: {description}.")

    consistent(sums["sum_x"], sums["mean_x"]*count, "sum_x / mean_x")
    consistent(sums["sum_y"], sums["mean_y"]*count, "sum_y / mean_y")
    consistent(sums["sxx"], sums["sum_x2"]-sums["sum_x"]*sums["mean_x"], "sxx", sums["sum_x2"])
    consistent(sums["sxy"], sums["sum_xy"]-sums["sum_x"]*sums["mean_y"], "sxy", sums["sum_xy"])
    consistent(values["slope"], sums["sxy"]/sums["sxx"], "slope")
    consistent(values["intercept"], sums["mean_y"]-values["slope"]*sums["mean_x"], "intercept")
    consistent(values["slope"], values["numpy_slope"], "koefisien NumPy slope")
    consistent(values["intercept"], values["numpy_intercept"], "koefisien NumPy intercept")
    # The variance of values within [min,max] cannot exceed range²/4.
    variance_bound = count*(upper-lower)**2/4
    if sums["sxx"] > variance_bound + 1e-8*max(1., variance_bound):
        raise ValueError("Varians throttle tidak konsisten dengan x_min/x_max.")
    sums["n"] = count
    return LinearModel(values["slope"], values["intercept"], count, lower, upper,
                       sums, values["numpy_slope"], values["numpy_intercept"])
