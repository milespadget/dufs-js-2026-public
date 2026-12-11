"""Price-dynamics statistics over one Half's series. Callers drop NaNs first; nothing here sees the other Half."""

from typing import Any

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a, b)[0, 1])


def autocorr(x: np.ndarray, lags: int) -> tuple[np.ndarray, float]:
    """Pearson corr of x(t) with x(t+k) for k = 1..lags, and the +-1.96/sqrt(n) band; z for lag k is r*sqrt(n)."""
    return np.array([_corr(x[:-k], x[k:]) for k in range(1, lags + 1)]), 1.96 / np.sqrt(len(x))


def crosscorr(x: np.ndarray, y: np.ndarray, lags: int) -> tuple[np.ndarray, float]:
    """Correlation of x(t) with y(t+k) for k = -lags..lags; a peak at k > 0 means x leads y. Plus the band."""
    n = len(x)
    xc = [_corr(x[: n - k], y[k:]) if k >= 0 else _corr(x[-k:], y[: n + k]) for k in range(-lags, lags + 1)]
    return np.array(xc), 1.96 / np.sqrt(n)


def variance_ratio(d: np.ndarray, horizons: list[int]) -> tuple[np.ndarray, np.ndarray]:
    """Lo-MacKinlay (1988) VR(q) of a change series and its heteroskedasticity-robust z*. 1 is a random walk."""
    n = len(d)
    e = d - d.mean()
    var1 = e @ e / (n - 1)
    ss2 = (e @ e) ** 2
    vrs, zs = [], []
    for q in horizons:
        sums = np.convolve(e, np.ones(q), "valid")  # overlapping q-step changes, demeaned
        m = q * (n - q + 1) * (1 - q / n)
        vr = (sums @ sums / m) / var1
        delta = np.array([n * (e[j:] ** 2 @ e[:-j] ** 2) / ss2 for j in range(1, q)])
        theta = np.sum((2 * (q - np.arange(1, q)) / q) ** 2 * delta)
        vrs.append(vr)
        zs.append(np.sqrt(n) * (vr - 1) / np.sqrt(theta))
    return np.array(vrs), np.array(zs)


def adf(level: np.ndarray) -> tuple[float, float, float]:
    """ADF with a constant: (coefficient on the lagged level, ADF t-stat, p-value). Coefficient < 0 pulls to a level."""
    r: Any = adfuller(  # stubs don't narrow the return type on result_object
        level, regression="c", autolag="AIC", store=True, regresults=True, result_object=True
    )
    return float(r.resstore.resols.params[0]), float(r.statistic), float(r.pvalue)


def hurst(level: np.ndarray) -> float:
    """Slope of log std(x(t+tau) - x(t)) on log tau, tau 2-20. 0.5 random walk, < 0.5 mean-reverting, > 0.5 trending."""
    tau = np.arange(2, 21)
    sd = [np.std(level[k:] - level[:-k]) for k in tau]
    return float(np.polyfit(np.log(tau), np.log(sd), 1)[0])


def step_counts(d: np.ndarray) -> pd.DataFrame:
    """Up/down counts per absolute step size; effect (up-down)/(up+down), sign-test z (up-down)/sqrt(up+down)."""
    up, down = pd.Series(d[d > 0]).value_counts(), pd.Series(-d[d < 0]).value_counts()
    t = pd.DataFrame({"up": up, "down": down}).fillna(0).astype(int)
    t = t.sort_index().rename_axis("size").reset_index()
    n = t["up"] + t["down"]
    return t.assign(effect=(t["up"] - t["down"]) / n, z=(t["up"] - t["down"]) / np.sqrt(n))


def ols(y: np.ndarray, x: np.ndarray) -> tuple[float, float, float]:
    """OLS of y on x with an intercept: (slope, its t-stat, R^2)."""
    xc, yc = x - x.mean(), y - y.mean()
    sxx = xc @ xc
    b = xc @ yc / sxx
    e = yc - b * xc
    t = b / np.sqrt(e @ e / (len(y) - 2) / sxx)
    return float(b), float(t), float(1 - e @ e / (yc @ yc))


def runs_test(s: np.ndarray) -> tuple[int, float, float]:
    """Wald-Wolfowitz runs test on a +-1 sign series: (runs, expected runs, z). z < 0 means signs cluster."""
    n1, n2 = int(np.sum(s > 0)), int(np.sum(s < 0))
    n = n1 + n2
    runs = 1 + int(np.sum(s[1:] != s[:-1]))
    expected = 2 * n1 * n2 / n + 1
    var = 2 * n1 * n2 * (2 * n1 * n2 - n) / (n**2 * (n - 1))
    return runs, expected, float((runs - expected) / np.sqrt(var))


def fisher_g(x: np.ndarray) -> tuple[float, float, float]:
    """Fisher's g test for one hidden period: (period in ticks of the largest periodogram peak, g, p-value).

    g = largest / sum of periodogram ordinates over frequencies 1..m, the zero frequency and Nyquist dropped.
    shortcut: p is the first term of Fisher's series, m (1 - g)^(m - 1), an upper bound that is close once p is
    small; sum the full series if a verdict sits near p = 0.05.
    """
    n = len(x)
    power = np.abs(np.fft.rfft(x - x.mean())[1 : (n - 1) // 2 + 1]) ** 2
    k = int(np.argmax(power))
    g = float(power[k] / power.sum())
    m = len(power)
    return n / (k + 1), g, float(min(1.0, m * (1 - g) ** (m - 1)))
