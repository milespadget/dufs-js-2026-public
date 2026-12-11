"""Verdict rule: a result holds only if both Halves agree in sign, |t| >= 2 in each, and effects are within 2x."""

import pytest

from trading.common.findings import Findings, holds


@pytest.mark.parametrize(
    ("in_sample", "held_out", "expected"),
    [
        ((0.5, 3.0), (0.4, 2.5), True),  # clear pass
        ((-0.5, -3.0), (-0.4, -2.5), True),  # negative effects pass too
        ((0.5, 3.0), (-0.4, -2.5), False),  # signs disagree
        ((0.5, 2.0), (0.4, 2.0), True),  # |t| exactly 2 passes
        ((0.5, 1.99), (0.4, 3.0), False),  # in-sample |t| just under 2
        ((0.5, 3.0), (0.4, -1.99), False),  # held-out |t| just under 2
        ((1.0, 3.0), (0.5, 3.0), True),  # effects exactly 2x apart pass
        ((1.01, 3.0), (0.5, 3.0), False),  # just over 2x
        ((0.5, 3.0), (1.01, 3.0), False),  # just over 2x, larger in held-out
        ((0.0, 3.0), (0.0, 3.0), False),  # zero effect has no sign
    ],
)
def test_holds(in_sample, held_out, expected):
    assert holds(in_sample, held_out) is expected


def test_rerun_replaces_generated_block_and_keeps_hand_notes(tmp_path):
    notes = tmp_path / "notes.md"
    notes.write_text("# Round 1\n\nhand-written\n")
    for _ in range(2):
        f = Findings()
        f.record("drift", (0.5, 3.0), (0.4, 2.5))
        f.write(notes)
    text = notes.read_text()
    assert text.startswith("# Round 1\n\nhand-written\n")
    assert text.count("<!-- analysis:start -->") == 1
    assert "Tests run: 1, holding: 1" in text
    assert "| drift | 0.5 | 3.00 | 0.4 | 2.50 | holds |" in text
