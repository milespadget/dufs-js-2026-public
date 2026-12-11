# 07: Perturbed-Bot bench

**What to build:** run any Round 4 Trader file against Bot files changed by the analysis's perturbation (Bot at the opposite L1, L2, random L1-L3; book unchanged), beside the Penny baseline, at 80 and 40. It shows whether the Reach gate keeps the Trader at or above Penny when the Reach changes. Run it now on the Trader after ticket 04; ticket 09 reruns it on the submitted file.

**Blocked by:** 02, 04

**Status:** done

- [x] One command or report covers L1, L2, random L1-L3 and Base, at 80 and 40, in-sample and held-out, Trader beside Penny
- [x] Reuses the analysis perturbation rather than a second copy of it
- [x] Table in the Round 4 notes; any row where the Trader falls below Penny named and explained
