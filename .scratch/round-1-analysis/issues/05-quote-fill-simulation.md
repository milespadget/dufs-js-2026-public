# 05: Quote fill simulation at Offsets 1–5, with Edge

**What to build:** The analysis shows what a Quote at each Offset would get filled at, matched by the simulator's own engine, so that a Fill here means exactly what the bench means by one. A shared fill module takes one Half's book and Bot data plus a quoting rule. It drives the simulator's own taking and Bot-matching functions tick by tick (with nothing edited under vendor/) and returns a per-tick Fill record (side, price, size, Mid at the Fill). Spec stories 14–17.

**Blocked by:** 01

**Status:** resolved

- [x] Offset k means a bid at floor(Mid − k) and an ask at ceil(Mid + k)
- [x] Quotes are sized above any Bot size, with no effective position limit
- [x] Fill probability per tick, average fill size and gross Edge per Fill, per Offset 1–5, side, product and Half, written to the notes
- [x] Tests use hand-built 2–3 tick books, following the existing bench test: a Quote better than the book fills ahead of it; a Quote at the book's price fills only after the book's own volume; a Quote outside the Bot price never fills; half-tick Mids round away from the Mid
- [x] `just check` passes
