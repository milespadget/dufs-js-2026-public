<!-- analysis:start -->
## Analysis (generated)

| product | Half | ticks | mean spread | share no Mid change |
|---|---|---|---|---|
| ANCHOR | in_sample | 2500 | 3.262 | 0.534 |
| ANCHOR | held_out | 2500 | 3.269 | 0.517 |
| WALK | in_sample | 2500 | 8.000 | 0.436 |
| WALK | held_out | 2500 | 8.000 | 0.455 |

Figures: `figures/<product>.png`.

### Bot orders

Bots cross the Mid: a Bot buy is priced above it, a Bot sell below.
Zero-volume sides are no Bot order and are left out of sizes.
Claim checks are exact descriptive counts (holds = every Bot order), not in the test count.

in_sample:

| product | side | Bot orders | zero-volume | mean size | size range | price - Mid: share (mean size) |
|---|---|---|---|---|---|---|
| ANCHOR | buy | 2500 | 0 | 7.98 | 1-14 | -0.5: 0.073 (size 8.3), +0: 0.075 (size 8.0), +1: 0.707 (size 8.0), +2: 0.066 (size 7.8), +2.5: 0.078 (size 8.0) |
| ANCHOR | sell | 2500 | 0 | 7.99 | 1-16 | -2.5: 0.073 (size 7.7), -2: 0.075 (size 8.1), -1: 0.707 (size 8.0), +0: 0.066 (size 7.9), +0.5: 0.078 (size 8.1) |
| WALK | buy | 2281 | 219 | 6.59 | 1-19 | +3: 1.000 (size 6.6) |
| WALK | sell | 2276 | 224 | 6.57 | 1-18 | -3: 1.000 (size 6.6) |

- ANCHOR Bot buy at price 10001: 1.000 of 2500 Bot orders, holds
- ANCHOR Bot sell at price 9999: 1.000 of 2500 Bot orders, holds
- WALK Bot buy at Mid +3: 1.000 of 2281 Bot orders, holds
- WALK Bot sell at Mid -3: 1.000 of 2276 Bot orders, holds

held_out:

| product | side | Bot orders | zero-volume | mean size | size range | price - Mid: share (mean size) |
|---|---|---|---|---|---|---|
| ANCHOR | buy | 2500 | 0 | 7.99 | 1-14 | -0.5: 0.070 (size 8.0), +0: 0.073 (size 8.0), +1: 0.706 (size 8.0), +2: 0.078 (size 7.9), +2.5: 0.072 (size 7.8) |
| ANCHOR | sell | 2500 | 0 | 8.03 | 1-15 | -2.5: 0.070 (size 8.2), -2: 0.073 (size 8.0), -1: 0.706 (size 8.0), +0: 0.078 (size 8.1), +0.5: 0.072 (size 8.1) |
| WALK | buy | 2315 | 185 | 6.69 | 1-18 | +3: 1.000 (size 6.7) |
| WALK | sell | 2288 | 212 | 6.67 | 1-20 | -3: 1.000 (size 6.7) |

- ANCHOR Bot buy at price 10001: 1.000 of 2500 Bot orders, holds
- ANCHOR Bot sell at price 9999: 1.000 of 2500 Bot orders, holds
- WALK Bot buy at Mid +3: 1.000 of 2315 Bot orders, holds
- WALK Bot sell at Mid -3: 1.000 of 2288 Bot orders, holds

### Price dynamics

| product | Half | mean Mid | sd Mid | VR(2,5,10,20) | z* | ADF coef | ADF t | ADF p | Hurst |
|---|---|---|---|---|---|---|---|---|---|
| ANCHOR | in_sample | 10000.00 | 0.69 | 0.505, 0.206, 0.101, 0.050 | -18.4, -15.3, -12.1, -9.1 | -0.9901 | -49.48 | 0 | -0.007 |
| ANCHOR | held_out | 9999.99 | 0.69 | 0.490, 0.200, 0.097, 0.053 | -18.9, -15.1, -11.9, -8.9 | -0.9342 | -23.35 | 0 | 0.004 |
| WALK | in_sample | 1011.37 | 11.24 | 0.872, 0.840, 0.835, 0.802 | -6.3, -3.6, -2.4, -2.0 | -0.0028 | -1.76 | 0.398 | 0.484 |
| WALK | held_out | 985.42 | 11.08 | 0.893, 0.866, 0.874, 0.863 | -5.3, -3.1, -1.9, -1.4 | -0.0019 | -1.16 | 0.689 | 0.494 |

Step sizes (up/down counts):

- ANCHOR in_sample: 0.5: 20/30, 1: 236/251, 1.5: 258/255, 2: 15/15, 2.5: 28/23, 3: 17/16
- ANCHOR held_out: 0.5: 26/27, 1: 273/279, 1.5: 248/248, 2: 10/10, 2.5: 32/27, 3: 13/15
- WALK in_sample: 1: 604/597, 2: 100/103, 3: 2/4
- WALK held_out: 1: 595/584, 2: 78/98, 3: 3/5

Preliminary claims, re-checked blind:

- ANCHOR mean-reverts to 10000: holds. Half mean Mid 10000.00 / 9999.99, ADF t -49.5 / -23.4, t of (mean - 10000) 0.07 / -0.57, VR(20) 0.050 / 0.053, Hurst -0.007 / 0.004.
- WALK lag-1 autocorrelation about -0.12: holds. -0.129 / -0.108 (t vs -0.12: -0.43 / 0.62); ADF does not reject a unit root (p 0.40 / 0.69), Hurst 0.484 / 0.494.

Figure: `figures/dynamics.png` (bands are +-1.96/sqrt(n)).
Hurst has no valid t (its lagged differences overlap), so it is shown but not counted as a test.

### Bot flow

Signed volume = Bot buy volume - Bot sell volume at t (absent side = 0). OLS target: Mid change t -> t+1,
dropped on the Half's last tick. Runs test on the sign of signed volume, ticks with sign 0 left out;
runs effect = runs / expected - 1 (< 0: buying and selling cluster).

| product | Half | OLS coef | t | R^2 | runs | expected runs | z |
|---|---|---|---|---|---|---|---|
| ANCHOR | in_sample | -0.00524 | -0.78 | 0.0002 | 1055 | 1075.5 | -0.88 |
| ANCHOR | held_out | -0.009881 | -1.44 | 0.0008 | 1059 | 1076.8 | -0.77 |
| WALK | in_sample | 0.006189 | 1.83 | 0.0013 | 1196 | 1170.0 | 1.08 |
| WALK | held_out | -0.007324 | -2.12 | 0.0018 | 1208 | 1162.9 | 1.87 |

- ANCHOR: Bot flow predicts the next Mid change: does not hold.
- ANCHOR: Bot direction clusters or alternates: does not hold.
- WALK: Bot flow predicts the next Mid change: does not hold.
- WALK: Bot direction clusters or alternates: does not hold.

### Quote Fills at Offsets 1-5

Bid floor(Mid - k), ask ceil(Mid + k), size above any Bot, no position limit, matched by vendor process_tick.
Fill prob = share of the Half's ticks with a Fill on that side; Edge = per unit filled, against the Mid.

| product | side | Offset | in-sample fill prob | size | Edge | held-out fill prob | size | Edge |
|---|---|---|---|---|---|---|---|---|
| ANCHOR | buy | 1 | 0.854 | 7.64 | 1.03 | 0.849 | 7.67 | 1.03 |
| ANCHOR | buy | 2 | 0.148 | 5.89 | 2.23 | 0.143 | 6.05 | 2.25 |
| ANCHOR | buy | 3 | 0.000 | nan | nan | 0.000 | nan | nan |
| ANCHOR | buy | 4 | 0.000 | nan | nan | 0.000 | nan | nan |
| ANCHOR | buy | 5 | 0.000 | nan | nan | 0.000 | nan | nan |
| ANCHOR | sell | 1 | 0.850 | 7.61 | 1.04 | 0.856 | 7.64 | 1.03 |
| ANCHOR | sell | 2 | 0.143 | 5.88 | 2.27 | 0.150 | 5.86 | 2.24 |
| ANCHOR | sell | 3 | 0.000 | nan | nan | 0.000 | nan | nan |
| ANCHOR | sell | 4 | 0.000 | nan | nan | 0.000 | nan | nan |
| ANCHOR | sell | 5 | 0.000 | nan | nan | 0.000 | nan | nan |
| WALK | buy | 1 | 0.910 | 6.57 | 1.00 | 0.915 | 6.67 | 1.00 |
| WALK | buy | 2 | 0.910 | 6.57 | 2.00 | 0.915 | 6.67 | 2.00 |
| WALK | buy | 3 | 0.910 | 6.57 | 3.00 | 0.915 | 6.67 | 3.00 |
| WALK | buy | 4 | 0.000 | nan | nan | 0.000 | nan | nan |
| WALK | buy | 5 | 0.000 | nan | nan | 0.000 | nan | nan |
| WALK | sell | 1 | 0.912 | 6.59 | 1.00 | 0.926 | 6.69 | 1.00 |
| WALK | sell | 2 | 0.912 | 6.59 | 2.00 | 0.926 | 6.69 | 2.00 |
| WALK | sell | 3 | 0.912 | 6.59 | 3.00 | 0.926 | 6.69 | 3.00 |
| WALK | sell | 4 | 0.000 | nan | nan | 0.000 | nan | nan |
| WALK | sell | 5 | 0.000 | nan | nan | 0.000 | nan | nan |

### Markouts

Markout_h = side * (reference - Mid at t+h), h in (1, 5, 10): positive = the Mid moved against us.
Edge and Markout are per unit filled, weighted by size. Edge - Markout = side * (Mid at t+h - price), the
same whatever the reference; only the split changes. Keep = Edge - Markout(10). Markouts whose
t+h is past the Half's last tick are dropped. t is divided by sqrt(h) for overlapping windows.

| product | reference | side | Offset | Half | Fills | Edge | M1 (t) | M5 (t) | M10 (t) | keep (t) |
|---|---|---|---|---|---|---|---|---|---|---|
| ANCHOR | Half mean Mid | buy | 1 | held_out | 2122 | 0.86 | -0.00 (-0.2) | 0.00 (0.0) | -0.01 (-0.2) | 0.87 (16.1) |
| ANCHOR | Half mean Mid | buy | 1 | in_sample | 2136 | 0.87 | -0.00 (-0.0) | -0.01 (-0.2) | -0.00 (-0.0) | 0.87 (16.2) |
| ANCHOR | Half mean Mid | buy | 2 | held_out | 357 | 0.99 | 0.01 (0.2) | -0.02 (-0.2) | -0.04 (-0.3) | 1.04 (8.0) |
| ANCHOR | Half mean Mid | buy | 2 | in_sample | 369 | 1.00 | -0.03 (-0.9) | 0.07 (0.8) | -0.03 (-0.2) | 1.03 (8.0) |
| ANCHOR | Half mean Mid | sell | 1 | held_out | 2140 | 0.87 | -0.00 (-0.2) | 0.01 (0.2) | -0.01 (-0.1) | 0.88 (16.8) |
| ANCHOR | Half mean Mid | sell | 1 | in_sample | 2124 | 0.87 | 0.01 (0.3) | 0.01 (0.3) | -0.01 (-0.1) | 0.88 (16.2) |
| ANCHOR | Half mean Mid | sell | 2 | held_out | 375 | 1.01 | 0.03 (0.8) | 0.01 (0.2) | -0.06 (-0.5) | 1.07 (9.1) |
| ANCHOR | Half mean Mid | sell | 2 | in_sample | 357 | 1.00 | 0.00 (0.1) | 0.01 (0.1) | 0.01 (0.1) | 0.99 (7.5) |
| ANCHOR | Mid | buy | 1 | held_out | 2122 | 1.03 | 0.17 (9.4) | 0.17 (4.3) | 0.16 (2.9) | 0.87 (16.1) |
| ANCHOR | Mid | buy | 1 | in_sample | 2136 | 1.03 | 0.16 (9.3) | 0.16 (3.9) | 0.16 (2.9) | 0.87 (16.2) |
| ANCHOR | Mid | buy | 2 | held_out | 357 | 2.25 | 1.27 (31.7) | 1.24 (12.2) | 1.21 (8.9) | 1.04 (8.0) |
| ANCHOR | Mid | buy | 2 | in_sample | 369 | 2.23 | 1.20 (30.3) | 1.30 (14.6) | 1.21 (9.0) | 1.03 (8.0) |
| ANCHOR | Mid | sell | 1 | held_out | 2140 | 1.03 | 0.16 (8.7) | 0.17 (4.2) | 0.15 (2.8) | 0.88 (16.8) |
| ANCHOR | Mid | sell | 1 | in_sample | 2124 | 1.04 | 0.17 (9.6) | 0.18 (4.3) | 0.16 (2.8) | 0.88 (16.2) |
| ANCHOR | Mid | sell | 2 | held_out | 375 | 2.24 | 1.26 (31.6) | 1.24 (15.1) | 1.17 (9.1) | 1.07 (9.1) |
| ANCHOR | Mid | sell | 2 | in_sample | 357 | 2.27 | 1.28 (29.0) | 1.29 (14.4) | 1.28 (9.1) | 0.99 (7.5) |
| WALK | Mid | buy | 1 | held_out | 2288 | 1.00 | -0.01 (-0.4) | 0.06 (0.6) | 0.14 (0.7) | 0.86 (4.3) |
| WALK | Mid | buy | 1 | in_sample | 2276 | 1.00 | 0.02 (0.8) | 0.01 (0.1) | 0.02 (0.1) | 0.98 (5.1) |
| WALK | Mid | buy | 2 | held_out | 2288 | 2.00 | -0.01 (-0.4) | 0.06 (0.6) | 0.14 (0.7) | 1.86 (9.4) |
| WALK | Mid | buy | 2 | in_sample | 2276 | 2.00 | 0.02 (0.8) | 0.01 (0.1) | 0.02 (0.1) | 1.98 (10.2) |
| WALK | Mid | buy | 3 | held_out | 2288 | 3.00 | -0.01 (-0.4) | 0.06 (0.6) | 0.14 (0.7) | 2.86 (14.4) |
| WALK | Mid | buy | 3 | in_sample | 2276 | 3.00 | 0.02 (0.8) | 0.01 (0.1) | 0.02 (0.1) | 2.98 (15.4) |
| WALK | Mid | sell | 1 | held_out | 2315 | 1.00 | -0.02 (-1.1) | -0.07 (-0.7) | -0.13 (-0.7) | 1.13 (6.0) |
| WALK | Mid | sell | 1 | in_sample | 2281 | 1.00 | 0.01 (0.5) | 0.02 (0.2) | 0.00 (0.0) | 1.00 (4.9) |
| WALK | Mid | sell | 2 | held_out | 2315 | 2.00 | -0.02 (-1.1) | -0.07 (-0.7) | -0.13 (-0.7) | 2.13 (11.2) |
| WALK | Mid | sell | 2 | in_sample | 2281 | 2.00 | 0.01 (0.5) | 0.02 (0.2) | 0.00 (0.0) | 2.00 (9.9) |
| WALK | Mid | sell | 3 | held_out | 2315 | 3.00 | -0.02 (-1.1) | -0.07 (-0.7) | -0.13 (-0.7) | 3.13 (16.5) |
| WALK | Mid | sell | 3 | in_sample | 2281 | 3.00 | 0.01 (0.5) | 0.02 (0.2) | 0.00 (0.0) | 3.00 (14.8) |

- Negative Markouts (in our favour) that hold: none.
- Preliminary claim of no adverse selection: does not hold (positive, holding: ANCHOR buy Offset 1 h=1 (0.16 / 0.17); ANCHOR buy Offset 1 h=5 (0.16 / 0.17); ANCHOR buy Offset 1 h=10 (0.16 / 0.16); ANCHOR buy Offset 2 h=1 (1.20 / 1.27); ANCHOR buy Offset 2 h=5 (1.30 / 1.24); ANCHOR buy Offset 2 h=10 (1.21 / 1.21); ANCHOR sell Offset 1 h=1 (0.17 / 0.16); ANCHOR sell Offset 1 h=5 (0.18 / 0.17); ANCHOR sell Offset 1 h=10 (0.16 / 0.15); ANCHOR sell Offset 2 h=1 (1.28 / 1.26); ANCHOR sell Offset 2 h=5 (1.29 / 1.24); ANCHOR sell Offset 2 h=10 (1.28 / 1.17)).
- ANCHOR against the Half mean Mid: largest |t| of any Markout is 0.9, so its positive Markouts against the Mid are the Mid reverting to the centre, not adverse selection.
- Keep that holds in both Halves: ANCHOR buy Offset 1 (0.87 / 0.87); ANCHOR buy Offset 2 (1.03 / 1.04); ANCHOR sell Offset 1 (0.88 / 0.88); ANCHOR sell Offset 2 (0.99 / 1.07); WALK buy Offset 1 (0.98 / 0.86); WALK buy Offset 2 (1.98 / 1.86); WALK buy Offset 3 (2.98 / 2.86); WALK sell Offset 1 (1.00 / 1.13); WALK sell Offset 2 (2.00 / 2.13); WALK sell Offset 3 (3.00 / 3.13).

Figure: `figures/markouts.png` (against the Mid; solid in-sample, dashed held-out).

### Baseline Trader per Half

Bench run_section on each Half alone. Spread capture = sum over ticks of Mid * dposition + dcash
(each Fill's qty * (Mid - price)); Inventory PnL = total - Spread capture (position held as the Mid moves).

| product | Half | total PnL | Spread capture | Inventory PnL | share of ticks at +40 | at -40 |
|---|---|---|---|---|---|---|
| ANCHOR | in_sample | 1776 | -888 | 2664 | 0.140 | 0.005 |
| WALK | in_sample | -325 | -160 | -165 | 0.997 | 0.000 |
| ANCHOR | held_out | 1749 | -874 | 2624 | 0.034 | 0.002 |
| WALK | held_out | -1560 | -160 | -1400 | 0.997 | 0.000 |

- in_sample: bench total_pnl 1451, breaches 0
- held_out: bench total_pnl 189, breaches 0

Figure: `figures/baseline.png`.

Tests run: 116, holding: 31

| test | in-sample effect | in-sample t | held-out effect | held-out t | verdict |
|---|---|---|---|---|---|
| ANCHOR drift (mean Mid change per tick) | 0 | 0.00 | 0 | 0.00 | does not hold |
| WALK drift (mean Mid change per tick) | -0.002001 | -0.11 | -0.01401 | -0.79 | does not hold |
| ANCHOR autocorrelation lag 1 | -0.4947 | -24.73 | -0.5098 | -25.48 | holds |
| ANCHOR autocorrelation lag 2 | 0.01194 | 0.60 | 0.01629 | 0.81 | does not hold |
| ANCHOR autocorrelation lag 3 | -0.02264 | -1.13 | -0.03985 | -1.99 | does not hold |
| ANCHOR autocorrelation lag 4 | 0.002306 | 0.12 | 0.06854 | 3.43 | does not hold |
| ANCHOR autocorrelation lag 5 | -0.007864 | -0.39 | -0.05352 | -2.68 | does not hold |
| ANCHOR autocorrelation lag 6 | 0.005561 | 0.28 | 0.03694 | 1.85 | does not hold |
| ANCHOR autocorrelation lag 7 | 0.004724 | 0.24 | -0.01415 | -0.71 | does not hold |
| ANCHOR autocorrelation lag 8 | -0.006722 | -0.34 | -0.006654 | -0.33 | does not hold |
| ANCHOR autocorrelation lag 9 | 0.01725 | 0.86 | -0.017 | -0.85 | does not hold |
| ANCHOR autocorrelation lag 10 | 0.003471 | 0.17 | 0.0376 | 1.88 | does not hold |
| ANCHOR autocorrelation lag 11 | -0.02304 | -1.15 | -0.04077 | -2.04 | does not hold |
| ANCHOR autocorrelation lag 12 | 0.004523 | 0.23 | 0.04721 | 2.36 | does not hold |
| ANCHOR autocorrelation lag 13 | 0.01631 | 0.82 | -0.04499 | -2.25 | does not hold |
| ANCHOR autocorrelation lag 14 | -0.02907 | -1.45 | 0.01437 | 0.72 | does not hold |
| ANCHOR autocorrelation lag 15 | 0.02487 | 1.24 | 0.01236 | 0.62 | does not hold |
| ANCHOR autocorrelation lag 16 | -0.02234 | -1.12 | 0.01395 | 0.70 | does not hold |
| ANCHOR autocorrelation lag 17 | 0.04568 | 2.28 | -0.04788 | -2.39 | does not hold |
| ANCHOR autocorrelation lag 18 | -0.05657 | -2.83 | 0.03913 | 1.96 | does not hold |
| ANCHOR autocorrelation lag 19 | 0.03406 | 1.70 | 0.01863 | 0.93 | does not hold |
| ANCHOR autocorrelation lag 20 | -0.007934 | -0.40 | -0.06238 | -3.12 | does not hold |
| ANCHOR VR(2) - 1 | -0.4945 | -18.45 | -0.5096 | -18.92 | holds |
| ANCHOR VR(5) - 1 | -0.7938 | -15.25 | -0.8002 | -15.10 | holds |
| ANCHOR VR(10) - 1 | -0.8994 | -12.14 | -0.9031 | -11.87 | holds |
| ANCHOR VR(20) - 1 | -0.9498 | -9.12 | -0.9473 | -8.89 | holds |
| ANCHOR ADF level coefficient (t = ADF stat) | -0.9901 | -49.48 | -0.9342 | -23.35 | holds |
| ANCHOR step 0.5 up/down symmetry | -0.2 | -1.41 | -0.01887 | -0.14 | does not hold |
| ANCHOR step 1 up/down symmetry | -0.0308 | -0.68 | -0.01087 | -0.26 | does not hold |
| ANCHOR step 1.5 up/down symmetry | 0.005848 | 0.13 | 0 | 0.00 | does not hold |
| ANCHOR step 2 up/down symmetry | 0 | 0.00 | 0 | 0.00 | does not hold |
| ANCHOR step 2.5 up/down symmetry | 0.09804 | 0.70 | 0.08475 | 0.65 | does not hold |
| ANCHOR step 3 up/down symmetry | 0.0303 | 0.17 | -0.07143 | -0.38 | does not hold |
| WALK autocorrelation lag 1 | -0.1287 | -6.43 | -0.1077 | -5.38 | holds |
| WALK autocorrelation lag 2 | 0.03969 | 1.98 | 0.02584 | 1.29 | does not hold |
| WALK autocorrelation lag 3 | -0.02711 | -1.36 | -0.003877 | -0.19 | does not hold |
| WALK autocorrelation lag 4 | 0.04503 | 2.25 | 0.02641 | 1.32 | does not hold |
| WALK autocorrelation lag 5 | -0.02519 | -1.26 | 0.01821 | 0.91 | does not hold |
| WALK autocorrelation lag 6 | 0.03053 | 1.53 | -0.02031 | -1.02 | does not hold |
| WALK autocorrelation lag 7 | -0.03297 | -1.65 | -0.009518 | -0.48 | does not hold |
| WALK autocorrelation lag 8 | 0.005814 | 0.29 | 0.02031 | 1.02 | does not hold |
| WALK autocorrelation lag 9 | -0.0004881 | -0.02 | -0.01465 | -0.73 | does not hold |
| WALK autocorrelation lag 10 | -0.00728 | -0.36 | 0.02083 | 1.04 | does not hold |
| WALK autocorrelation lag 11 | -0.004857 | -0.24 | -0.03524 | -1.76 | does not hold |
| WALK autocorrelation lag 12 | 0.001937 | 0.10 | 0.0002709 | 0.01 | does not hold |
| WALK autocorrelation lag 13 | -0.009715 | -0.49 | -0.007449 | -0.37 | does not hold |
| WALK autocorrelation lag 14 | -0.02622 | -1.31 | -0.00643 | -0.32 | does not hold |
| WALK autocorrelation lag 15 | 0.0004819 | 0.02 | 0.006434 | 0.32 | does not hold |
| WALK autocorrelation lag 16 | -3.915e-06 | -0.00 | -0.004889 | -0.24 | does not hold |
| WALK autocorrelation lag 17 | 0.004858 | 0.24 | 0.009556 | 0.48 | does not hold |
| WALK autocorrelation lag 18 | -0.0004893 | -0.02 | 0.002325 | 0.12 | does not hold |
| WALK autocorrelation lag 19 | 0.002434 | 0.12 | 0.006962 | 0.35 | does not hold |
| WALK autocorrelation lag 20 | -0.01364 | -0.68 | -0.008006 | -0.40 | does not hold |
| WALK VR(2) - 1 | -0.128 | -6.28 | -0.107 | -5.28 | holds |
| WALK VR(5) - 1 | -0.1604 | -3.64 | -0.1344 | -3.06 | holds |
| WALK VR(10) - 1 | -0.1653 | -2.43 | -0.1261 | -1.86 | does not hold |
| WALK VR(20) - 1 | -0.1982 | -1.98 | -0.1367 | -1.37 | does not hold |
| WALK ADF level coefficient (t = ADF stat) | -0.002843 | -1.76 | -0.001852 | -1.16 | does not hold |
| WALK step 1 up/down symmetry | 0.005828 | 0.20 | 0.00933 | 0.32 | does not hold |
| WALK step 2 up/down symmetry | -0.01478 | -0.21 | -0.1136 | -1.51 | does not hold |
| WALK step 3 up/down symmetry | -0.3333 | -0.82 | -0.25 | -0.71 | does not hold |
| ANCHOR/WALK cross-correlation lag -5 | 0.0124 | 0.62 | -0.02864 | -1.43 | does not hold |
| ANCHOR/WALK cross-correlation lag -4 | -0.01555 | -0.78 | 0.01372 | 0.69 | does not hold |
| ANCHOR/WALK cross-correlation lag -3 | -7.22e-07 | -0.00 | 0.02534 | 1.27 | does not hold |
| ANCHOR/WALK cross-correlation lag -2 | -0.0004494 | -0.02 | -0.01276 | -0.64 | does not hold |
| ANCHOR/WALK cross-correlation lag -1 | 0.01507 | 0.75 | 0.01112 | 0.56 | does not hold |
| ANCHOR/WALK cross-correlation lag +0 | -0.006974 | -0.35 | 0.01182 | 0.59 | does not hold |
| ANCHOR/WALK cross-correlation lag +1 | 0.01238 | 0.62 | 0.002549 | 0.13 | does not hold |
| ANCHOR/WALK cross-correlation lag +2 | -0.01599 | -0.80 | -0.02665 | -1.33 | does not hold |
| ANCHOR/WALK cross-correlation lag +3 | 0.00473 | 0.24 | 0.01438 | 0.72 | does not hold |
| ANCHOR/WALK cross-correlation lag +4 | -0.007208 | -0.36 | -0.01881 | -0.94 | does not hold |
| ANCHOR/WALK cross-correlation lag +5 | 0.02862 | 1.43 | 0.02113 | 1.06 | does not hold |
| ANCHOR Bot signed volume -> next Mid change (OLS coef) | -0.00524 | -0.78 | -0.009881 | -1.44 | does not hold |
| ANCHOR Bot signed-volume sign runs (runs/expected - 1) | -0.01903 | -0.88 | -0.01657 | -0.77 | does not hold |
| WALK Bot signed volume -> next Mid change (OLS coef) | 0.006189 | 1.83 | -0.007324 | -2.12 | does not hold |
| WALK Bot signed-volume sign runs (runs/expected - 1) | 0.02223 | 1.08 | 0.03874 | 1.87 | does not hold |
| ANCHOR buy Offset 1 Markout(1) vs Mid | 0.163 | 9.28 | 0.1707 | 9.45 | holds |
| ANCHOR buy Offset 1 Markout(5) vs Mid | 0.1565 | 3.86 | 0.1746 | 4.33 | holds |
| ANCHOR buy Offset 1 Markout(10) vs Mid | 0.1621 | 2.89 | 0.1645 | 2.89 | holds |
| ANCHOR buy Offset 1 Edge - Markout(10) | 0.8687 | 16.18 | 0.8688 | 16.07 | holds |
| ANCHOR buy Offset 2 Markout(1) vs Mid | 1.2 | 30.33 | 1.267 | 31.72 | holds |
| ANCHOR buy Offset 2 Markout(5) vs Mid | 1.299 | 14.64 | 1.237 | 12.17 | holds |
| ANCHOR buy Offset 2 Markout(10) vs Mid | 1.205 | 9.00 | 1.215 | 8.92 | holds |
| ANCHOR buy Offset 2 Edge - Markout(10) | 1.028 | 8.03 | 1.037 | 7.95 | holds |
| ANCHOR sell Offset 1 Markout(1) vs Mid | 0.1714 | 9.58 | 0.1555 | 8.67 | holds |
| ANCHOR sell Offset 1 Markout(5) vs Mid | 0.1759 | 4.32 | 0.1651 | 4.16 | holds |
| ANCHOR sell Offset 1 Markout(10) vs Mid | 0.1589 | 2.78 | 0.1521 | 2.76 | holds |
| ANCHOR sell Offset 1 Edge - Markout(10) | 0.8767 | 16.22 | 0.88 | 16.79 | holds |
| ANCHOR sell Offset 2 Markout(1) vs Mid | 1.277 | 29.02 | 1.261 | 31.60 | holds |
| ANCHOR sell Offset 2 Markout(5) vs Mid | 1.286 | 14.35 | 1.244 | 15.06 | holds |
| ANCHOR sell Offset 2 Markout(10) vs Mid | 1.283 | 9.08 | 1.169 | 9.14 | holds |
| ANCHOR sell Offset 2 Edge - Markout(10) | 0.9914 | 7.51 | 1.07 | 9.11 | holds |
| WALK buy Offset 1 Markout(1) vs Mid | 0.01794 | 0.84 | -0.008713 | -0.42 | does not hold |
| WALK buy Offset 1 Markout(5) vs Mid | 0.01193 | 0.12 | 0.05804 | 0.59 | does not hold |
| WALK buy Offset 1 Markout(10) vs Mid | 0.01605 | 0.08 | 0.1432 | 0.72 | does not hold |
| WALK buy Offset 1 Edge - Markout(10) | 0.984 | 5.08 | 0.8568 | 4.31 | holds |
| WALK buy Offset 2 Markout(1) vs Mid | 0.01794 | 0.84 | -0.008713 | -0.42 | does not hold |
| WALK buy Offset 2 Markout(5) vs Mid | 0.01193 | 0.12 | 0.05804 | 0.59 | does not hold |
| WALK buy Offset 2 Markout(10) vs Mid | 0.01605 | 0.08 | 0.1432 | 0.72 | does not hold |
| WALK buy Offset 2 Edge - Markout(10) | 1.984 | 10.24 | 1.857 | 9.35 | holds |
| WALK buy Offset 3 Markout(1) vs Mid | 0.01794 | 0.84 | -0.008713 | -0.42 | does not hold |
| WALK buy Offset 3 Markout(5) vs Mid | 0.01193 | 0.12 | 0.05804 | 0.59 | does not hold |
| WALK buy Offset 3 Markout(10) vs Mid | 0.01605 | 0.08 | 0.1432 | 0.72 | does not hold |
| WALK buy Offset 3 Edge - Markout(10) | 2.984 | 15.41 | 2.857 | 14.39 | holds |
| WALK sell Offset 1 Markout(1) vs Mid | 0.01184 | 0.54 | -0.02254 | -1.10 | does not hold |
| WALK sell Offset 1 Markout(5) vs Mid | 0.0218 | 0.22 | -0.06815 | -0.71 | does not hold |
| WALK sell Offset 1 Markout(10) vs Mid | 0.001402 | 0.01 | -0.1338 | -0.70 | does not hold |
| WALK sell Offset 1 Edge - Markout(10) | 0.9986 | 4.94 | 1.134 | 5.97 | holds |
| WALK sell Offset 2 Markout(1) vs Mid | 0.01184 | 0.54 | -0.02254 | -1.10 | does not hold |
| WALK sell Offset 2 Markout(5) vs Mid | 0.0218 | 0.22 | -0.06815 | -0.71 | does not hold |
| WALK sell Offset 2 Markout(10) vs Mid | 0.001402 | 0.01 | -0.1338 | -0.70 | does not hold |
| WALK sell Offset 2 Edge - Markout(10) | 1.999 | 9.89 | 2.134 | 11.24 | holds |
| WALK sell Offset 3 Markout(1) vs Mid | 0.01184 | 0.54 | -0.02254 | -1.10 | does not hold |
| WALK sell Offset 3 Markout(5) vs Mid | 0.0218 | 0.22 | -0.06815 | -0.71 | does not hold |
| WALK sell Offset 3 Markout(10) vs Mid | 0.001402 | 0.01 | -0.1338 | -0.70 | does not hold |
| WALK sell Offset 3 Edge - Markout(10) | 2.999 | 14.83 | 3.134 | 16.50 | holds |
<!-- analysis:end -->

## Market-maker Trader

### 01: Wall mid quoter (2026-12-03)

Fair value = Wall mid (third bid + third ask) / 2 when both sides show three levels, else the Mid; a product with an
empty side is skipped. Bid = floor(Fair value - k), ask = ceil(Fair value + k). Sizes: full room (40 - Position bid,
40 + Position ask), no Takes, no Skew yet (g = 0).

k per product, from the Bot orders table above (both Halves):

- ANCHOR k = 1: Bot buys at 10001 and sells at 9999 on every tick, and ANCHOR's Wall mid is 10000 on every tick.
- WALK k = 3: Bot buys at Mid +3 and sells at Mid -3 on every Bot order, and WALK's Wall mid equals its Mid.

In-sample bench (ticks 1-2500, no held-out run):

| Trader | total PnL | breaches | max abs Position ANCHOR | max abs Position WALK |
|---|---|---|---|---|
| baseline | 1451 | 0 | (at +40 on 14% of ticks) | (at +40 on 99.7% of ticks) |
| Wall mid quoter | 125224 | 0 | 38 | 40 |

PnL split, Wall mid quoter in-sample: ANCHOR 39569 (Spread capture 37516.5, Inventory 2052.5); WALK 85655 (Spread
capture 87105, Inventory -1450).

Shift tests (`trading/tests/test_round_1_trader.py`, in-sample ticks, 0 breaches in each): ANCHOR +50 and WALK +500
give PnL and per-tick Position equal to the unshifted run; WALK mirrored about 1000 gives equal WALK PnL and negated
Position. ANCHOR +50 from tick 1250: quote centre 10050 on the jump tick, run PnL 124674 (99.6% of unshifted), ANCHOR
PnL over ticks 1250-1269 -188.5.

### 02: ANCHOR Takes (2026-12-03)

ANCHOR only: Take every book ask strictly below Fair value and every book bid strictly above it, best level first,
each sized min(volume shown, room left). WALK never Takes. Each side's Quote then gets only the room its own Takes
left (bid = 40 - Position - bought, ask = 40 + Position - sold), so every order filling still stays within ±40. This
is stricter than sizing the opposite side from the post-Take Position, which could pass -40 if a Take missed.

In-sample bench (ticks 1-2500, no held-out run):

| Trader | total PnL | breaches | max abs Position ANCHOR | max abs Position WALK |
|---|---|---|---|---|
| Wall mid quoter + ANCHOR Takes | 125224 | 0 | 38 | 40 |

No change from 01. The ANCHOR book does show a level strictly better than Fair value on 379 in-sample ticks (196 asks,
183 bids), but with k = 1 on an integer grid an ask below 10000 is at most 9999, the bid Quote's own price, so the 01
Quote already swept those levels at the book price. The Takes make this explicit and keep it if k or Skew later cut
the Quote size or move it.

### 03: Skew, tuned in-sample (2026-12-03)

Quote sizes are Skewed by Position: bid = clip(round(S - g·Position), 0, room), ask = clip(round(S + g·Position), 0,
room), where Position is the one the Takes leave if they fill and room is what each side's Takes left under ±40
(Python's `round`, half to even, which is symmetric in Position). A side of size 0 is not sent.

Grid on in-sample ticks only (1-2500), one run per (S, g) with both products set to it; each product's PnL and
Position depend only on its own S and g. 0 breaches in every run.

| product | S | g | in-sample PnL | mean abs Position | max abs Position |
|---|---|---|---|---|---|
| ANCHOR | 10 | 0.25 | 38509 | 5.22 | 19 |
| ANCHOR | 10 | 0.50 | 37935 | 3.43 | 13 |
| ANCHOR | 10 | 0.75 | 37404 | 2.66 | 11 |
| ANCHOR | 20 | 0.50 | **39447** | **14.01** | **33** |
| ANCHOR | 20 | 1.00 | 39029 | 7.43 | 19 |
| ANCHOR | 20 | 1.50 | 38620 | 4.89 | 16 |
| ANCHOR | 30 | 0.75 | 39537 | 16.97 | 36 |
| ANCHOR | 30 | 1.50 | 39147 | 8.59 | 22 |
| ANCHOR | 30 | 2.25 | 38755 | 5.59 | 18 |
| ANCHOR | 40 | 1.00 | 39569 | 18.27 | 38 |
| ANCHOR | 40 | 2.00 | 39173 | 9.08 | 25 |
| ANCHOR | 40 | 3.00 | 38810 | 5.75 | 17 |
| WALK | 10 | 0.25 | 81873 | 8.43 | 32 |
| WALK | 10 | 0.50 | 79543 | 5.92 | 19 |
| WALK | 10 | 0.75 | 77228 | 4.74 | 13 |
| WALK | 20 | 0.50 | **85317** | **15.06** | **39** |
| WALK | 20 | 1.00 | 83271 | 8.93 | 20 |
| WALK | 20 | 1.50 | 80844 | 6.44 | 17 |
| WALK | 30 | 0.75 | 85529 | 17.73 | 40 |
| WALK | 30 | 1.50 | 83942 | 9.75 | 24 |
| WALK | 30 | 2.25 | 81489 | 7.00 | 22 |
| WALK | 40 | 1.00 | 85655 | 18.87 | 40 |
| WALK | 40 | 2.00 | 84167 | 10.08 | 26 |
| WALK | 40 | 3.00 | 81762 | 7.24 | 23 |

S = 40, g = 1 is the same as no Skew (both sizes equal the full room), so its row matches 02.

**Chosen: ANCHOR S = 20, g = 0.5; WALK S = 20, g = 0.5.** Rule: a near-tie is within 1% of the best in-sample PnL
for that product; among near-ties take the smallest mean abs Position. For ANCHOR the near-ties are (40, 1), (30,
0.75), (20, 0.5) (ANCHOR (40, 2) at 39173 is just under the 1% line of 39173.3); for WALK the same three. (20, 0.5)
has the smallest mean abs Position in both, giving up 0.3% (ANCHOR) and 0.4% (WALK) of in-sample PnL for about 25%
less mean Position. Harder Skew costs PnL steadily on both products in-sample: every Fill turned away is about 1
(ANCHOR) or 3 (WALK) of Edge lost, while WALK's Inventory PnL in-sample is only -1450 (02). Story 13's expectation
that WALK should Skew harder than ANCHOR is not borne out at this scale on in-sample data.

In-sample bench (ticks 1-2500, no held-out run):

| Trader | total PnL | breaches | max abs Position ANCHOR | max abs Position WALK |
|---|---|---|---|---|
| 02 + Skew (20, 0.5) both | 124764 | 0 | 33 | 39 |

PnL split in-sample: ANCHOR 39447 (Spread capture 37422.5, Inventory 2024.5); WALK 85317 (Spread capture 86505,
Inventory -1188).

Shift tests still pass with 0 breaches: ANCHOR +50 and WALK +500 equal; WALK mirrored gives equal WALK PnL and
negated Position on every tick (the Skew is symmetric). ANCHOR +50 from tick 1250: run PnL 123814 (99.2% of
unshifted), ANCHOR PnL over ticks 1250-1269 -591.5 (was -188.5 with full-room sizes).

### 04: Limit-blocked Fills and Take at Fair value (2026-12-03)

Definition (`bench.limit_blocked`): a tick is limit-blocked for a product when the room under the limit, from the
Position before the tick, is smaller than a Bot order on that side (a Bot sell needs buy room 40 - P, a Bot buy
needs sell room 40 + P). Our Quotes sit at the Bots' prices (k from the Bot price table), so every Bot order reaches
them. This is an upper bound: it also counts ticks where our Skew size, not the limit, was the smaller of the two.

In-sample (ticks 1-2500), tuned Trader (03), share of ticks limit-blocked: **ANCHOR 0.08% (2 ticks), WALK 2.0%
(50 ticks)**. The strict count (the size we showed was cut by the room) is **0 on both**: the Skew size
20 - 0.5|P| is at most the room 40 - |P| for every |P| <= 40, and Position never reached ±40 (max 33 / 39), so the
room never cut a Quote. Every limit-blocked tick above was a tick where the Skew had already shrunk the side.

**Decision: skip Take at Fair value; no held-out look spent.** The limit never cut what we showed. What turns Bot
volume away is the Skew, and a Take at Fair value would only act as a harder Skew (unload Position, grow the
adding side), which the 03 grid shows costs in-sample PnL on both products.

### Held-out looks (cap 3)

| # | date | configuration | in-sample PnL | held-out PnL | breaches (in / held-out) | max abs Position held-out ANCHOR / WALK |
|---|---|---|---|---|---|---|
| 1 | 2026-12-03 | 03: Wall mid, k 1 / 3, ANCHOR Takes, Skew S 20 g 0.5 both | 124764 | 129397 | 0 / 0 | 32 / 37 |
| 2 | 2026-12-03 | 02 (no Skew, S 40 g 1), accidental: run during the 06 gap analysis, not used for any choice | 125224 | 130721 | 0 / 0 | not recorded |
| 3 | 2026-12-05 | no Skew, S = max in-sample Bot order size (ANCHOR 16, WALK 19), g 0: asked for in the post-result retro (07), after submission, not used for any choice | 125224 | 130721 | 0 / 0 | 39 / 40 |

Look 1 ran the final configuration, so 05 spent no new look: 05 re-ran that same configuration (same numbers) to
split PnL per Half. Look 2 was accidental (06) and changed nothing: choosing on it would be tuning on held-out. Looks
used: 2 of 3 before submission; look 3 was spent after the result (07). Cap reached.

### 05: Final Trader (2026-12-03)

Final configuration = 03 (held-out look 1). Parameters and reasons:

| product | parameter | value | reason |
|---|---|---|---|
| ANCHOR | k | 1 | Bots buy at 10001 and sell at 9999 on every tick, Wall mid 10000: Quotes at Fair value ± 1 sit at the Bots' prices (01) |
| WALK | k | 3 | Bots trade at Mid ± 3 on every order and Wall mid = Mid: 3 per unit instead of 1 or 2 at the same fill probability (01) |
| ANCHOR | S, g | 20, 0.5 | in-sample grid near-tie (within 1% of best) with the smallest mean abs Position (03) |
| WALK | S, g | 20, 0.5 | same rule, same choice (03) |
| ANCHOR | Takes strictly better than Fair value | on | keeps the free Edge with no price level; same PnL as the Quotes in-sample, kept for robustness (02) |
| WALK | Takes | off | crossing its 8-wide spread loses money (spec) |
| both | Take at Fair value | off | strict limit-blocked share is 0 in-sample; it would only act as a harder Skew, which costs PnL (04) |

Final numbers against the baseline:

| Trader | in-sample PnL | held-out PnL | breaches (in / held-out) | max abs Position in-sample ANCHOR / WALK | max abs Position held-out ANCHOR / WALK |
|---|---|---|---|---|---|
| baseline | 1451 | 189 | 0 / 0 | 40 / 40 | 40 / 40 |
| final | 124764 | 129397 | 0 / 0 | 33 / 39 | 32 / 37 |

PnL split, final Trader:

| Half | product | total | Spread capture | Inventory PnL |
|---|---|---|---|---|
| in-sample | ANCHOR | 39447 | 37422.5 | 2024.5 |
| in-sample | WALK | 85317 | 86505 | -1188 |
| held-out | ANCHOR | 39514 | 37653.5 | 1860.5 |
| held-out | WALK | 89883 | 89091 | 792 |

Spread capture is 95-104% of each product's PnL in both Halves, so the profit is Edge, not a Position bet. ANCHOR's
small positive Inventory PnL in both Halves fits its reversion to centre; WALK's flips sign between Halves, as a
random walk's should.

### 06: Gap to the Ceiling (2026-12-03)

Ceiling (Glossary): Bot volume at the Bots' own prices plus book levels better than Fair value, against Fair value.
Book priority: the vendor (`bots_functions.add_bot_orders`) fills book orders before our Quote at the same price, so
Bot volume behind book levels at 10000-10001 (ANCHOR) cannot reach us at positive Edge.

| | ANCHOR in / held-out | WALK in / held-out |
|---|---|---|
| Ceiling | 40748 / 40753 | 89940 / 92286 |
| lost to book priority (structural, written off) | 366 / 382 | 0 / 0 |
| recoverable Ceiling | 40382 / 40371 | 89940 / 92286 |
| Bot volume turned away by Skew / limit | 935 / 857 | 3435 / 3195 |
| Inventory PnL against Fair value | 0 / 0 | -1188 / +792 |
| final Trader | 39447 / 39514 | 85317 / 89883 |
| final as % of recoverable Ceiling | 97.7% / 97.9% | 94.9% / 97.4% |

Both products: 124764 / 130322 = 95.7% in-sample, 129397 / 132657 = 97.5% held-out.

With no Skew ANCHOR still loses 813 in-sample to the ±40 limit (e.g. tick 13700 fills 10 of 11 with no book ahead).
WALK's turned-away volume is the price of keeping its Position small; its Inventory PnL flips sign between Halves.

**Decision: no change for Round 1.** Dropping ANCHOR's Skew (+122 in-sample) or Taking ANCHOR's book at exactly 10000
on the unwinding side (166 ask / 188 bid ticks in-sample, 349 / 368 units) are each worth at most ~0.7% of total PnL,
inside the gap between Halves. The second (no tunable number) is worth testing in later rounds on any product whose
Fair value is fixed.

### 07: Result and gap attribution (2026-12-05)

**Result:** 258,910, within 2% of the top score. The scoring data is unseen, so everything below is measured on our two Halves.

Method (`trading/rounds/round_1/gap.py`, `uv run python -m trading.rounds.round_1.gap [--no-skew] [trader.py]`).
The Trader runs like bench. On every tick, from the real Position before the tick, what-if orders are re-matched
through the vendor's own `match_order` + `add_bot_orders` on fresh book copies. Edge is measured against Fair value
(Wall mid: ANCHOR 10000, WALK = Mid):

- **A, Ceiling the rules allow:** Take every book level at or better than Fair value, Quote at each Bot's own price
  with unlimited size, no limit.
- **B1:** A without the Takes at exactly Fair value.
- **B:** our Trader's own prices with unlimited size, no limit.
- **C:** B under the ±40 limit.
- **D:** the real orders.

Gap = (A-B1) book priority + (B1-B) Quote price + (B-C) limit + (C-D) Skew size - Inventory PnL against Fair value -
end marking (final Position x (final Mid - Fair value)). The script asserts that D re-matched equals the real tick on
every tick and that the buckets sum to bench `total_pnl` exactly. A equals the Glossary Ceiling to the unit in every
Half: no book order ever sits at 10001 / 9999, so no Bot volume is lost to the book for good.

**Final Trader (submitted).** in-sample / held-out:

| | ANCHOR | WALK |
|---|---|---|
| Ceiling (A) | 40748 / 40753 | 89940 / 92286 |
| book priority: Bot volume behind book at 10000 (A-B1) | 713 / 773 | 0 / 0 |
| Quote price worse than the Bot's (B1-B) | 0 / 0 | 0 / 0 |
| limit (B-C) | 3 / 0 | 303 / 276 |
| Skew size (C-D) | 585 / 466 | 3132 / 2919 |
| Inventory PnL against Fair value | 0 / 0 | -1188 / +792 |
| end marking | 0 / 0 | 0 / 0 |
| PnL | 39447 / 39514 | 85317 / 89883 |
| % of Ceiling | 96.8 / 97.0 | 94.9 / 97.4 |

Totals: 124764 / 129397 against a Ceiling of 130688 / 133039 (95.5% / 97.3%). Full 5000-tick run: 254089 of 263727
(96.3%). Skew size 7139, book priority 1486, limit 585, Inventory -428.

**No Skew (S = max in-sample Bot order size, ANCHOR 16 / WALK 19, g = 0; held-out look 3).** bench `total_pnl`
125224 / 130721, 0 / 0 breaches, max abs Position 38 / 40 in-sample, 39 / 40 held-out. These are identical to S 40
g 1 (look 2): at 16 / 19 the size never binds before the room does.

| | ANCHOR | WALK |
|---|---|---|
| book priority (A-B1) | 713 / 773 | 0 / 0 |
| limit (B-C) | 222 / 118 | 1848 / 1797 |
| Skew size (C-D) | 244 / 229 | 987 / 651 |
| Inventory PnL | 0 / 0 | -1450 / +1250 |
| PnL | 39569 / 39633 | 85655 / 91088 |
| % of Ceiling | 97.1 / 97.3 | 95.2 / 98.7 |

Totals: 95.8% / 98.3% of the Ceiling; full run 255818 (97.0%). The buckets depend on the path. Removing the Skew
moves most of its loss into the limit bucket (WALK limit 303 -> 1848 in-sample) and nets +460 / +1324.

The Skew bucket is not zero even with no Skew. The Trader caps each Quote at the room before the tick (and after its
own Takes). The vendor matches the Bot buy (our ask) first and re-checks room on every Fill, so an ask Fill frees bid
room the Trader never offered.

**In-sample only, no held-out look:**

| variant | in-sample PnL | ANCHOR / WALK | breaches |
|---|---|---|---|
| final (Skew 20, 0.5) | 124764 | 39447 / 85317 | 0 |
| no Skew (16 / 19, 0) | 125224 | 39569 / 85655 | 0 |
| no Skew, Quote size uncapped (1000, no room clip) | 125371 | 39568 / 85803 | 0 |
| uncapped + Take at exactly Fair value (`>=` -> `>`) | 126065 | 40262 / 85803 | 0 |

The last row closes 1301 of the 5924 in-sample gap: 96.5% of the Ceiling. What remains is mostly WALK's limit and
Inventory PnL: at ±40 a Bot order on the adding side cannot fill. That swing (-1450 to +1250 a Half on WALK) is
larger than the gaps between top scores, so those gaps look like luck.

**Lessons for later rounds:**

1. **Judge a rule that cannot lose by its sign, not against noise between Halves.** 06 found the Take at Fair value
   and dropped it as "~0.7%, inside the gap between Halves". But it has no tunable number and only trades at zero
   Edge to gain one tick per unit; it is worth +694 in-sample. Noise between Halves is a reason to distrust a
   tuned number, not to skip a free one. 06 also wrongly wrote off 366 / 382 of book priority as structural: all of
   it is recoverable.
2. **Fills are clipped, not rejected: never clip your own size to the room.** The vendor enforces the limit Fill by
   Fill and in order. Capping a Quote at the room before the tick only gives up Fills.
3. **Skew paid for a risk the score does not charge for.** Inventory PnL against Fair value is exactly 0 on ANCHOR
   and changes sign on WALK, so smaller Positions bought nothing in expectation. The ranking is by final PnL, not
   risk-adjusted, so the 03 near-tie rule (within 1% of the best, pick the smallest mean abs Position) chose to give
   up PnL on purpose. Default to maximum Edge unless the Ceiling attribution shows Inventory PnL losing.
4. **Attribute the gap before tuning.** Put each loss in a bucket against the rules Ceiling first. The 03 grid only
   ranked Skews against each other and never showed that the Skew was the largest bucket (3717 of 5924 in-sample).
