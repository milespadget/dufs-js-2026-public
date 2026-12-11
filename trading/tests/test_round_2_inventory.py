import numpy as np

from trading.rounds.round_2.inventory import inventory_split


def test_inventory_split_hand_worked():
    # held 2, -1, 1 into rate moves +1, -2, +3: PnL 2 + 2 + 3 = 7; mean held 2/3 x total move 2 = 4/3 drift.
    # moves have mean 2/3, sample variance (1/9 + 64/9 + 49/9) / 2 = 57/9; sum held^2 = 6, so noise sd sqrt(57 * 6) / 3
    s = inventory_split(np.array([2.0, -1.0, 1.0]), np.array([1.0, -2.0, 3.0]))
    np.testing.assert_allclose(s["total"], 7.0, rtol=1e-12)
    np.testing.assert_allclose(s["drift"], 4 / 3, rtol=1e-12)
    np.testing.assert_allclose(s["timing"], 17 / 3, rtol=1e-12)
    np.testing.assert_allclose(s["noise_sd"], np.sqrt(342) / 3, rtol=1e-12)
    np.testing.assert_allclose(s["rate_t"], (2 / 3) / (np.sqrt(57) / 3 / np.sqrt(3)), rtol=1e-12)
