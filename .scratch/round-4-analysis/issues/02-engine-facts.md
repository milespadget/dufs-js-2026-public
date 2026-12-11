# 02: Engine facts on hand-built books

**What to build:** Every engine claim in council §2 is confirmed or contradicted on a hand-built Round 4 book run through the vendor engine via bench (Seam 1): Bot BUY before Bot SELL; market volume filling before ours at each price; Fills at our price; the limit checked Fill by Fill; the book reloaded each tick; the mark from CSV L1 unaffected by our Takes; the expiry-tick book with one level; an unknown product raising. Also the §2.1 limit arithmetic at 40 and 80, the self-cross at spread 2 and the inside Quote at spread 1, and for each rule-risk input (non-integer, zero, negative prices; fractional quantities; oversized orders; self-trade) whether the engine accepts it. Spec stories 9-12.

**Blocked by:** 01

**Status:** resolved

- [x] One test per claim, expected cash, Positions and PnL worked by hand in comments
- [x] Each claim's result written into the Round 4 notes as Confirmed / Contradicted
- [x] Rule-risk inputs listed as accepted or rejected
- [x] `just check` passes
