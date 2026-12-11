# 02: Bot order table, with zero-volume handling

**What to build:** The analysis shows where Bots trade and how much: a table of Bot orders by price relative to the Mid and by size, per side, product and Half. WALK Bot sides with volume 0 are treated as "no Bot trade on that side": they get their own count and are left out of size statistics. Spec stories 7–8.

**Blocked by:** 01

**Status:** resolved

- [x] A table of Bot orders by price relative to the Mid and by size, per side, product and Half, printed and written to the notes
- [x] Zero-volume Bot sides are counted separately and left out of size statistics
- [x] The zero-volume rule lives in a shared helper that ticket 04's runs test can reuse, tested on a literal Bot table
- [x] Re-checks the preliminary claims (ANCHOR Bots at 9999/10001, WALK Bots at Mid ±3) under the blind split, and records the result whether or not they hold
- [x] `just check` passes

## Comments

Done. Helper `trading/common/bots.py::bot_sides` (zero-volume side -> NaN price/volume; ticket 04: `fillna(0)` for signed volume, drop NaN for the runs test). Claims re-checked blind: ANCHOR Bots buy 10001 / sell 9999 and WALK Bots at Mid ±3 hold in 100% of Bot orders in both Halves. WALK zero-volume sides: in-sample 219 buy / 224 sell, held-out 185 / 212.
