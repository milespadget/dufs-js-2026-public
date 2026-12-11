# 09: Held-out check and organiser-runner check

**What to build:** The final Trader's numbers and a proof it runs the way the organiser will run it. Final in-sample and held-out USD PnL, max |Balance| and breaches per currency, capture % per tactic and the parameter budget table are written up in the Round 2 notes. The final `trader.py` is run once through the organiser's own runner (`main.py --round Data/Round_2.csv --algo <file> --fx` from the simulator folder, Python 3.11, charts switched off from outside the simulator folder), and its printed USD PnL is checked against bench on the same first 1,500 timestamps. Zipping and emailing are left to the user, who may edit further first. Spec stories 40, 45.

**Blocked by:** 06 (USD_JPY Offset 1 vs 2 under the real limit); also 07 and 08 if they run; and `.scratch/round-2-shade/` (Shade 1 tick per 100 Lots built into `trader.py`).

**Status:** resolved

- [x] Final numbers for both Halves with 0 breaches per currency in the Round 2 notes
- [x] Organiser-runner PnL matches bench on the first 1,500 timestamps, recorded in the notes
- [x] No zip made and nothing written to `submissions/`
- [x] `just check` passes
