import numpy as np

from trading.common.stats import (
    adf,
    autocorr,
    crosscorr,
    fisher_g,
    hurst,
    ols,
    runs_test,
    step_counts,
    variance_ratio,
)

RNG = np.random.default_rng(7)
N = 10_000
NOISE = RNG.standard_normal(N)
SE = 1 / np.sqrt(N)  # std error of a correlation under the null


def test_alternating_series_has_lag1_autocorrelation_minus_one():
    acf, band = autocorr(np.tile([1.0, -1.0], 50), lags=1)
    np.testing.assert_allclose(acf, [-1.0], atol=1e-12)
    np.testing.assert_allclose(band, 0.196, rtol=1e-12)


def test_autocorrelation_of_hand_worked_series():
    # pairs (1,2),(2,3),(3,4),(4,6): cross-deviation sum 6.5, sums of squares 5 and 8.75
    acf, _ = autocorr(np.array([1.0, 2, 3, 4, 6]), lags=1)
    np.testing.assert_allclose(acf, [6.5 / np.sqrt(5 * 8.75)], rtol=1e-12)


def test_white_noise_autocorrelation_is_zero_within_four_standard_errors():
    acf, _ = autocorr(NOISE, lags=20)
    np.testing.assert_allclose(acf, 0.0, atol=4 * SE)


def test_cross_correlation_finds_the_lead():
    x = np.array([1.0, 0, 0, 1, 0, 0, 0, 1, 0])
    y = np.roll(x, 1)  # y copies x one tick later, so x leads y by 1
    xc, _ = crosscorr(x, y, lags=1)
    np.testing.assert_allclose(xc[2], 1.0, atol=1e-12)  # index 2 is lag +1


def test_white_noise_variance_ratio_is_one():
    # Lo-MacKinlay std error of VR(q) is sqrt(2(2q-1)(q-1)/(3qN)): about 0.05 at q=20, so 4 SE is 0.2
    vr, z = variance_ratio(NOISE, [2, 5, 10, 20])
    np.testing.assert_allclose(vr, 1.0, atol=0.2)
    np.testing.assert_allclose(z, 0.0, atol=3)  # z* is standard normal under the null


def test_alternating_changes_have_variance_ratio_zero():
    vr, z = variance_ratio(np.tile([1.0, -1.0], 500), [2])
    np.testing.assert_allclose(vr, [0.0], atol=1e-12)
    # Lo-MacKinlay (1988) eq. 19-20 with q=2: theta = delta_1 = n * (n-1) / n^2, z* = sqrt(n) * (0 - 1) / sqrt(theta)
    np.testing.assert_allclose(z, [-np.sqrt(1000) / np.sqrt(999 / 1000)], rtol=1e-12)


def test_hurst_of_random_walk_is_one_half():
    # the slope over lags 2-20 on 10k points has spread around 0.01-0.02; 0.05 allows a few of those
    np.testing.assert_allclose(hurst(np.cumsum(NOISE)), 0.5, atol=0.05)


def test_adf_rejects_ar1_and_not_random_walk():
    e = RNG.standard_normal(1000)
    ar = np.zeros(1000)
    for t in range(1, 1000):
        ar[t] = 0.5 * ar[t - 1] + e[t]
    gamma, _, p = adf(ar)
    assert p < 0.01
    np.testing.assert_allclose(gamma, -0.5, atol=0.1)  # level coefficient is phi - 1
    assert adf(np.cumsum(e))[2] > 0.05


def test_step_counts_on_literal_sequence():
    t = step_counts(np.array([1.0, -1, 1, 0, 2, -2, -2, 1]))
    assert t["size"].tolist() == [1, 2]
    assert t["up"].tolist() == [3, 1]
    assert t["down"].tolist() == [1, 2]
    np.testing.assert_allclose(t["effect"], [0.5, -1 / 3], rtol=1e-12)  # (up - down) / (up + down)
    np.testing.assert_allclose(t["z"], [1.0, -1 / np.sqrt(3)], rtol=1e-12)  # (up - down) / sqrt(up + down)


def test_ols_of_hand_worked_series():
    # x 1..5, y 2,4,5,4,5: Sxx 10, Sxy 6 -> slope 0.6; residuals -0.8,0.6,1,-0.6,-0.2 -> SSE 2.4, SST 6
    # R^2 = 1 - 2.4/6 = 0.6; se = sqrt((2.4/3)/10) = sqrt(0.08); t = 0.6/sqrt(0.08) = 2.1213
    coef, t, r2 = ols(np.array([2.0, 4, 5, 4, 5]), np.array([1.0, 2, 3, 4, 5]))
    np.testing.assert_allclose([coef, t, r2], [0.6, 2.121320343559643, 0.6], rtol=1e-12)


def test_runs_test_of_hand_worked_sequence():
    # ++ -- + - +++ -: 6 runs, n+ = 6, n- = 4. Wald-Wolfowitz: E = 2*6*4/10 + 1 = 5.8,
    # Var = 2*24*(48 - 10)/(10^2 * 9) = 1824/900, z = 0.2/sqrt(1824/900) = 0.1404878717;
    # statsmodels runstest_1samp(correction=False) gives the same z
    runs, expected, z = runs_test(np.array([1, 1, -1, -1, 1, -1, 1, 1, 1, -1]))
    np.testing.assert_allclose([runs, expected, z], [6, 5.8, 0.1404878717], rtol=1e-9)


def test_fisher_g_finds_a_pure_cycle():
    # 1, 0, -1, 0 repeated over 8 ticks: all power at Fourier frequency 2 of 8, so period 8 / 2 = 4 and g = 1;
    # Fisher's p = m (1 - g)^(m - 1) with m = 3 frequencies (k = 1, 2, 3; 0 and Nyquist dropped) = 0
    period, g, p = fisher_g(np.array([1.0, 0, -1, 0, 1, 0, -1, 0]))
    np.testing.assert_allclose([period, g, p], [4, 1, 0], atol=1e-12)


def test_fisher_g_of_white_noise_is_not_significant():
    # largest of m periodogram ordinates of white noise: p is uniform, so p < 0.001 has chance 0.001
    _, _, p = fisher_g(np.random.default_rng(0).standard_normal(2500))
    assert p > 0.001


def test_fisher_g_splits_power_between_two_cycles():
    # 2 cos(2 pi t / 8) + cos(2 pi 2t / 8) over 8 ticks: power 4 : 1 at k = 1 and k = 2, none at k = 3, so g = 0.8;
    # Fisher's first term p = m (1 - g)^(m - 1) = 3 x 0.2^2 = 0.12; the peak k = 1 is period 8
    t = np.arange(8)
    period, g, p = fisher_g(2 * np.cos(2 * np.pi * t / 8) + np.cos(2 * np.pi * 2 * t / 8))
    np.testing.assert_allclose([period, g, p], [8, 0.8, 0.12], atol=1e-12)
