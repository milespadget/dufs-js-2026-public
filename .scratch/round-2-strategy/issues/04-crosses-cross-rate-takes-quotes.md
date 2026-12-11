# 04: Crosses: Cross rate Fair value, Takes and Quotes

**What to build:** The Trader trades EUR_GBP and EUR_JPY. Fair value is the Cross rate from the same tick's USD-Pair Mids (EUR_USD ÷ GBP_USD, EUR_USD × USD_JPY, at the price scale). Every book level strictly better than the Cross rate is Taken at full size. Quotes sit one tick inside the book, never at or through the Cross rate (bid < Cross rate < ask). A cross is skipped when a USD Pair it needs has an empty side. Order of the returned list: Takes first, starting with those that use no JPY room (Pairs without JPY, and sides that bring |JPY Balance| toward zero), then the rest by USD Edge against Fair value per unit of JPY room they use, highest first; Quotes last. No triangle code: cross Takes are the triangle capture. Spec stories 16-17, 19, 24-26, 28.

**Blocked by:** 03 (Trader tracer: EUR_USD, GBP_USD and USD_JPY Quotes).

**Status:** resolved

- [x] Hand-worked tests: Cross rate on a book with stated Mids; Takes only strictly better than the Cross rate; Quotes never at or through it; a cross skipped when its USD Pair is empty
- [x] Fair value, Takes, Quote prices and the Take ordering are plain module-level functions in the Trader file, moved out of `run`, so tests call them directly; Ticket 03's tests still pass
- [x] Ordering test on a book where sorting per Lot and per unit of JPY room give different orders (one GBP_JPY level against one USD_JPY level, by calling the sort directly), plus room-free Takes ordered first
- [x] Bench per Half: USD PnL, max |Balance| and 0 breaches per currency recorded in the Round 2 notes
- [x] `just check` passes
