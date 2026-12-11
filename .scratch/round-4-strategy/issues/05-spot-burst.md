# 05: Spot Burst detection and directional trade

**What to build:** Spot keeps Pennying. When the Spot Position changes by more than 22 in one tick, net of our own Takes, the Trader reads a Burst (drop = Bot BUY Burst, rise = Bot SELL Burst). It pulls the hit side's Quote and Takes Spot to the limit on the Burst's side through the levels. After the jump (a Mid change in the Burst's direction above a threshold) it rests an exit at a3 − 1 (b3 + 1 for a sell Burst) into the continuing Burst. At a hold cap counted from detection it Takes flat and returns to Penny. Jump threshold and hold cap tuned in-sample; there are only two Bursts a Half, so expect little held-out signal.

**Blocked by:** 01

**Status:** done

- [x] Hand-built run: a Bot BUY of 150 is detected on the next tick, the sell Quote is pulled, Spot goes to +L, the exit rests at a3 − 1 after the jump, Spot is flat at the cap and Penny resumes
- [x] A calm Bot order of 22 never triggers; the sell-Burst mirror works
- [x] Before judging capture, reconcile the two Ceilings: 118k / 117k (window Burst + 10 ticks) against ~142k / 157k (30-tick window, ticket 08's per-Burst column) and the council's ~146k a Half; report capture against both
- [x] Bench at 80 and 40: Spot Penny and the directional trade reported separately (variant with the Burst trade off), and the Burst-window Inventory PnL before and after
- [x] Results in the Round 4 notes
