# 09: Submission

**What to build:** the file that gets emailed. Miles's chosen controls switched on, then the final checks on that exact file: bench at 80 and 40, the perturbed-Bot bench rerun (Trader beside Penny at L1, L2, random L1-L3, at 80 and 40), and one run through the simulator's own `main.py` on the Round 4 data so it is proven to load and trade under the competition's runner. The zip is built and committed as sent.

**Blocked by:** 07, 08

**Status:** done

- [x] Chosen controls on, every other constant as decided; `just check` passes
- [x] Final bench at 80 and 40: in-sample and held-out `total_pnl`, breaches 0, capture per Option / pooled / book side
- [x] Perturbed-Bot bench on the submitted file; any row below Penny explained
- [x] Runs to completion through the vendor `main.py` (headless plotting; its limit is fixed at 80, so 40 is covered by bench only), PnL close to bench's at 80
- [x] Round 4 notes updated with the final numbers and decisions
- [x] Zip committed under submissions; emailing is Miles's
