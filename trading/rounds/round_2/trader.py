import math

from datamodel import Order

INSIDE_PAIRS = ("EUR_USD", "GBP_USD")  # quoted one tick inside the best bid and ask
OFFSET_PAIRS = ("USD_JPY",)  # quoted at OFFSET_PIPS from the Mid
CROSSES = ("EUR_GBP", "EUR_JPY")  # Fair value is the Cross rate; Taken and quoted around it


def fair_values(orderbook, scale):
    """Fair value in ticks per Pair with both book sides: the Mid, but the Cross rate on EUR_GBP and EUR_JPY.

    A cross has none when a USD Pair it needs has an empty side.
    """
    mid = {p: (max(b["BUY"]) + min(b["SELL"])) / 2 for p, b in orderbook.items() if b["BUY"] and b["SELL"]}
    fair = {p: m for p, m in mid.items() if p not in CROSSES}
    eur_usd, gbp_usd, usd_jpy = (mid.get(p) for p in ("EUR_USD", "GBP_USD", "USD_JPY"))
    if eur_usd and gbp_usd:
        fair["EUR_GBP"] = eur_usd / gbp_usd * scale
    if eur_usd and usd_jpy:
        fair["EUR_JPY"] = eur_usd * usd_jpy / scale
    return fair


def take_orders(pair, book, fair):
    """An order for every book level strictly better than fair, at that level's price and full size, best level first
    on each side (the simulator sweeps every level up to an order's price, so a worse level first would eat a better).
    """
    buys = [Order(pair, int(p), int(q)) for p, q in sorted(book["SELL"].items()) if p < fair]
    return buys + [Order(pair, int(p), -int(q)) for p, q in sorted(book["BUY"].items(), reverse=True) if p > fair]


def usd_quote_prices(pair, bid, ask, offset):
    """EUR_USD and GBP_USD one tick inside the book; USD_JPY offset ticks from the Mid, rounded away from it.

    None for both sides on a one-tick spread, where quoting inside would Take.
    """
    if pair in INSIDE_PAIRS:
        quote_bid, quote_ask = bid + 1, ask - 1
    else:
        mid = (bid + ask) / 2
        quote_bid, quote_ask = math.floor(mid - offset), math.ceil(mid + offset)
    return (None, None) if quote_bid > quote_ask else (quote_bid, quote_ask)


def cross_quote_prices(bid, ask, fair):
    """Quote prices one tick inside the book, strictly on our side of fair; None for a side that would Take."""
    quote_bid, quote_ask = min(bid + 1, math.ceil(fair) - 1), max(ask - 1, math.floor(fair) + 1)
    return (quote_bid if quote_bid < ask else None), (quote_ask if quote_ask > bid else None)


def sort_takes(takes, fair, jpy):
    """Takes using no JPY room first (no JPY in the Pair, or a side moving the JPY Balance jpy toward zero), in the
    order given; then the rest by Edge against fair per unit of JPY room, highest first.

    shortcut: a large Take on the reducing side can carry JPY past zero and use room after all; split it at zero if
    the JPY Balance ever sits near zero rather than at its limit.
    Every Take that uses JPY room has JPY as its quote currency, so Edge / price ranks it the same as USD Edge per JPY.
    """

    def key(order):
        buy = order.quantity > 0
        if "JPY" not in order.product or (jpy > 0 if buy else jpy < 0):
            return 0, 0.0
        edge = fair[order.product] - order.price if buy else order.price - fair[order.product]
        return 1, -edge / order.price

    return sorted(takes, key=key)


def max_lots(state, pair, price, span):
    """The most Lots any Balance limit allows on pair at price: span limits of the base, or of the quote at price."""
    base, quote = state.currency_pairs[pair]
    lot, limit = state.lot_size, state.pos_limit
    return min(span * limit[base] // lot, span * limit[quote] * state.price_scale // (price * lot))


def shade_ticks(balance, side, lot, lots_per_tick):
    """Ticks a Quote on side (1 bid, -1 ask) moves away from Fair value: floor(|Balance| / (lot * lots_per_tick)) of
    the Base currency when its Fill would grow |Balance|, else 0; lots_per_tick 0 is off.
    """
    b = float(balance)
    return int(abs(b) / lot / lots_per_tick) if lots_per_tick and b * side > 0 else 0


class Trader:
    OFFSET_PIPS = 1  # USD_JPY Offset; 2 failed the held-out gate (ticket 06, Round 2 notes)
    SHADE_LOTS = 100  # EUR_USD/GBP_USD Shade, Lots of Balance per tick, 0 off (ticket 10, parameter budget slot 1)
    LIMIT_SPAN = 2  # unlimited size: one Fill could take a Balance from -limit to +limit; the simulator clips

    def run(self, state):
        fair = fair_values(state.orderbook, state.price_scale)
        takes, quotes = [], []
        for pair in state.products:
            if pair not in fair:  # an empty book side, or a cross missing a USD Pair's Mid
                continue
            book = state.orderbook[pair]
            bid, ask = int(max(book["BUY"])), int(min(book["SELL"]))
            if pair in CROSSES:
                takes += take_orders(pair, book, fair[pair])
                prices = cross_quote_prices(bid, ask, fair[pair])
            elif pair in INSIDE_PAIRS or pair in OFFSET_PAIRS:
                offset = self.OFFSET_PIPS * state.price_scale // 100  # a JPY pip is 0.01
                prices = usd_quote_prices(pair, bid, ask, offset)
            else:
                continue
            for price, side in zip(prices, (1, -1), strict=True):
                if price is not None:
                    lots = max_lots(state, pair, price, self.LIMIT_SPAN)  # sized at the unshaded price, as ticket 10
                    if pair in INSIDE_PAIRS:
                        balance = state.positions[state.currency_pairs[pair][0]]
                        price -= side * shade_ticks(balance, side, state.lot_size, self.SHADE_LOTS)
                    quotes.append(Order(pair, price, side * lots))
        return sort_takes(takes, fair, state.positions["JPY"]) + quotes
