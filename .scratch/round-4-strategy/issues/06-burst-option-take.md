# 06: Live Option Take on a Burst

**What to build:** on the same Spot Burst detection, the Trader Takes the Live Option through its levels to the limit in the Burst's direction (buy on a Bot BUY Burst, sell on a Bot SELL Burst) and holds it to Settlement. That Option gets no Level choice, Probes or Quotes until Expiry.

**Blocked by:** 05

**Status:** done

- [x] Hand-built run: on detection the Live Option is bought through its levels to +L, from whatever Position market making left; no further orders on it until Expiry
- [x] The next Option, once it lists, trades normally
- [x] Bench at 80 and 40 against +6.5k / +17.3k at 80 (+3.4k / +9.0k at 40); contribution by variant with it off
- [x] Results in the Round 4 notes

Outcome: built behind `BURST_OPTION`, **off**: it loses to market making at both limits (-38k / -25k at 80, -34k / -13k at 40; a no-hold Take loses -2k / -6k), so held-out falls. See the Round 4 notes.
