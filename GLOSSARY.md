# DUFS Trading Competition

Language for building and judging market-making strategies on the DUFS simulator.

## Market

**Mid**:
Halfway between the best bid and best ask in the book on a tick.
_Avoid_: price, fair price

**Bot**:
A scripted taker whose one buy and one sell per product per tick come from the round's bot file; the Trader cannot see it.
_Avoid_: market order, counterparty

**Fill**:
A trade of one of our orders, either taking from the book or a Quote matched by a Bot.
_Avoid_: execution, trade

**Quote**:
Our resting order for the current tick, which only a Bot can fill.
_Avoid_: limit order, passive order

**Take**:
Our order trading immediately against the book.
_Avoid_: cross, lift, hit

**Offset**:
The distance of a Quote from the Mid in ticks, rounded away from the Mid.
_Avoid_: width, distance

**Fair value**:
Our estimate of what a product is worth on a tick, which Quotes are placed around; it need not equal the Mid.
_Avoid_: fair price, true price

**Wall mid**:
Halfway between the deepest bid and deepest ask shown in the book on a tick.
_Avoid_: deep mid, level-3 mid

**Position**:
The signed number of units of a product we hold.
_Avoid_: inventory, holdings

**Pair**:
An FX product quoting one currency in another, named BASE_QUOTE; buying it receives the Base currency and pays the Quote currency.
_Avoid_: cross, symbol

**Base currency**:
The first currency of a Pair, the one a Pair's quantity is counted in.

**Quote currency**:
The second currency of a Pair, the one its price is paid in.

**Balance**:
The signed amount of one currency we hold, summed over every Pair that trades it; FX limits apply to Balances, not to Pairs.
_Avoid_: position (in FX), exposure

**Lot**:
The whole-number unit of FX order size: 100,000 of the Pair's Base currency.
_Avoid_: contract, unit

**Cross rate**:
A Pair's price implied by the other two Pairs of a triangle of currencies, such as EUR_USD ÷ GBP_USD for EUR_GBP.
_Avoid_: synthetic price, implied price

**Stock**:
A single company product (ANT, GOOG, NVDA) that ETFs hold.
_Avoid_: underlying, component, leg

**ETF**:
A product whose worth is a fixed, published weighted sum of Stocks: ETF_AI_TRIO holds one of each Stock, ETF_NVDA_PLUS one GOOG, two NVDA and one ANT.
_Avoid_: basket, index, fund

**NAV**:
The weighted sum of an ETF's Stocks at their Fair values on a tick.
_Avoid_: basket value, implied price, synthetic

**Premium**:
An ETF's Mid minus its NAV on a tick; negative when the ETF trades below NAV.
_Avoid_: residual, deviation, spread, mispricing

**Closed**:
A Stock whose book shows zero volume at every level on both sides on a tick; its quoted prices then carry no information.
_Avoid_: ghost book, dead feed, halted, stale

**Filtered price**:
A Closed Stock's Fair value, estimated from the ETF Mids since it closed.
_Avoid_: hidden price, hidden NAV, implied value (one tick's ETF Mid less the open Stocks)

**Spot**:
BTC_SPOT, the product whose Mid decides every Option's Settlement.
_Avoid_: underlying, BTC

**Option**:
A digital call on Spot that pays 100 if Spot's Mid is strictly above its Strike at Expiry, else 0.
_Avoid_: binary, contract, derivative

**Strike**:
The Spot level an Option's payoff is decided against.

**Expiry**:
The tick on which an Option's payoff is decided; from then on its book shows its Settlement.
_Avoid_: maturity

**Live**:
An Option between its listing and its Expiry, when its book shows real prices and Bots trade it.
_Avoid_: active, open (Closed is a Stock term)

**Settlement**:
The 100 or 0 an Option is worth from its Expiry on.
_Avoid_: payout, exercise

**Burst**:
A run of ticks where Bot volume on one side of a product is far above its usual level.
_Avoid_: sweep, spike

**Penny**:
A Quote one tick inside the best price on its side.
_Avoid_: inside quote, improve

**Skip-k**:
A Quote one tick inside book level k+1, so the market's levels 1..k fill against a Bot before it.
_Avoid_: deep quote

**Clear-k**:
Taking book levels 1..k on one side, then Quoting one tick inside level k+1.
_Avoid_: sweep, clearing the book

**Level choice**:
The per-tick, per-side choice among Penny, Skip-k and Clear-k.
_Avoid_: depth choice, quote level

**Reach**:
The deepest opposite book level a Bot's price gets to on a tick; Penny fills whatever the Reach, every Skip-k and Clear-k needs Reach beyond level k.
_Avoid_: depth, bot level

**Probe**:
A tick on which the Trader rests a single Skip-k Quote on a product and nothing else there, so the change in Position shows whether a Bot reached it.
_Avoid_: test quote, ping

**Reach gate**:
Per Option and Bot side, the deepest k for which Skip-k and Clear-k are allowed (0 means Penny only); it opens on Probe hits and steps down on Misses.
_Avoid_: deep mode, depth gate

**Miss**:
A Skip-k or Clear-k Quote that rested with room to fill and did not fill.
_Avoid_: dud, no-fill

**Skew**:
Making a Quote's bid and ask sizes unequal according to our Position, so Fills tend to bring it back toward zero.
_Avoid_: weighting, lean

**Shade**:
Moving a Quote's prices away from Fair value according to our Position or a Balance, so Fills tend to bring it back toward zero.
_Avoid_: skew (sizes only), lean, shifting the market

**Hedge**:
A Take on one product made to reduce the risk of a Position or Balance built by Fills on another.
_Avoid_: unwind, flatten, cover

**Feasible Ceiling**:
The most Edge against Fair value a Trader could earn in a Half across all tactics combined, counting only displayed and Bot volume it could fill, within the Position limit shared by every tactic on a product, with Fair value known only from the books up to and including that tick; it may know which opportunities come later, but not where prices go.
_Avoid_: max PnL, achievable Ceiling (one fixed Quote level), theoretical max

**Limit-blocked Edge**:
Edge on Bot volume our Quotes would have filled but the simulator clipped because a Balance or Position was at its limit.
_Avoid_: lost fills, blocked volume

## Measurement

**Half**:
The in-sample first half or held-out second half of a round's ticks, each analysed without seeing the other.
_Avoid_: split, fold, section

**Edge**:
How much better a Fill's price is than the reference price at the time of the Fill.
_Avoid_: profit, alpha

**Markout**:
The Mid move h ticks after a Fill, signed so it is positive when the market moves against us; Edge minus Markout is what we keep.
_Avoid_: slippage, drift

**Spread capture**:
The part of PnL from Edge on Fills, measured against the Mid at Fill time.
_Avoid_: spread PnL

**Inventory PnL**:
The part of PnL from holding a position while the Mid moves: total PnL minus Spread capture. In FX rounds, per currency: each Balance held into a tick times that tick's change in the currency's USD value.
_Avoid_: position PnL, mark-to-market PnL

**Mark rate**:
The rate at which the FX score values a Pair: the ratio of its two currencies' USD values at the USD-Pair Mids, so the Mid on a USD Pair and the Cross rate on a cross.

**Mark term**:
The part of a Fill's USD value from Fair value differing from the Mark rate: (Mark rate − Fair value) × signed Lots, in USD. Zero wherever Fair value is the Mark rate; in Round 2 only GBP_JPY, whose Fair value is its own Mid.

**Ceiling**:
The most PnL a Half allows: every Bot order filled at its own price plus every book order better than Fair value, measured against Fair value.
_Avoid_: max PnL, theoretical PnL
