import math

from datamodel import Order

# Published ETF weights (docs/rounds/round-3.md), never fitted.
WEIGHTS = {
    "ETF_AI_TRIO": {"ANT": 1, "GOOG": 1, "NVDA": 1},
    "ETF_NVDA_PLUS": {"ANT": 1, "GOOG": 1, "NVDA": 2},
}
# Variant switches (strategy ticket 05), judged in order in-sample by the keep rule; choices in the Round 3 notes.
OFFSET = {}  # Quote distance from the Mid per product, 1 if unlisted (Round 3 notes, strategy brief)
# Take Fair = NAV + lambda * Premium on Open ticks: F-06's in-sample choice, kept by ticket 05 (Round 3 notes)
LAMBDA = {"ETF_AI_TRIO": -0.3, "ETF_NVDA_PLUS": -0.1}
LAMBDA_CLOSED = False  # lambda also while a Stock is Closed
LAMBDA_QUOTES = False  # lambda also on the Quotes' Fair
CLAMP = False  # a Quote with no Edge moves to one tick through Fair (bid ceil(Fair) - 1) instead of being dropped


def is_closed(book):
    """Closed: the book is missing or empty, or every level on both sides has volume 0 (never tick ranges).

    The CSV shows a dead feed as zero-volume levels; the live engine may send no depth at all. An unreadable book
    is Closed too: it can't be traded or priced."""
    try:
        return not book or all(v == 0 for side in ("BUY", "SELL") for v in book.get(side, {}).values())
    except Exception:
        return True


def mid(book):
    return (max(book["BUY"]) + min(book["SELL"])) / 2


def mids(orderbook):
    """Mid per product with a price on both sides; a missing, one-sided or malformed book has none."""
    out = {}
    for p, b in orderbook.items():
        try:
            if b.get("BUY") and b.get("SELL"):
                out[p] = mid(b)
        except Exception:  # one bad book must not cost the others their Mid
            continue
    return out


def stock_fairs(orderbook, mid_of):
    """An Open Stock at its Mid."""
    return {s: mid_of[s] for s in STOCKS if s in mid_of and not is_closed(orderbook.get(s))}


STOCKS = ("ANT", "GOOG", "NVDA")
ETFS = tuple(WEIGHTS)
# Filtered price model, fitted on in-sample Open ticks only and frozen (Round 3 notes, filtered-price ticket 02):
# per ETF the Premium's AR(1) phi, mean and innovation sd; the innovations' correlation; per Stock its Mid step sd.
PHI = {"ETF_AI_TRIO": -0.7981081882768742, "ETF_NVDA_PLUS": -0.8282541060222648}
MU = {"ETF_AI_TRIO": -0.1754681236503638, "ETF_NVDA_PLUS": 0.011156033068597538}
SD = {"ETF_AI_TRIO": 7.659586426407227, "ETF_NVDA_PLUS": 4.53251357110122}
CORR = 0.21816478789768617
STEP = {"ANT": 2.063111770121089, "GOOG": 2.030406335924975, "NVDA": 1.9944482194223092}
CARRY = False  # restart keeps each still-Closed group's variance (diagonal only); off: cov 0 (strategy ticket 04)


def _restart(closed, value, old=None):
    """A filter on the Closed set from last tick's values (Open Mids, or estimates for Stocks Closed then), cov 0,
    or with CARRY each still-Closed Stock's variance from the old filter on the diagonal.

    State: one random walk per Closed group (ANT + GOOG summed when both Closed: they enter both ETFs only summed),
    then the two Premiums, solved from last tick's ETF Mids so last tick is matched exactly."""
    groups = [("ANT", "GOOG")] if {"ANT", "GOOG"} <= set(closed) else []
    groups += [(s,) for s in closed if not any(s in g for g in groups)]
    x = [sum(value[s] for s in g) for g in groups]
    x += [value[e] - sum(w * value[s] for s, w in WEIGHTS[e].items()) for e in ETFS]
    n = len(x)
    base = {s: value[s] for g in groups for s in g}  # splits a summed group back into Stocks
    p = [[0.0] * n for _ in range(n)]
    if CARRY and old:
        # shortcut: a summed group's variance is split per Stock by step variance, as its mean is (drops the
        # within-sum spread); exact for single Stocks. Upgrade only if ANT + GOOG changes matter
        var = {}
        for i, g in enumerate(old["groups"]):
            for s in g:
                var[s] = old["P"][i][i] * STEP[s] ** 2 / sum(STEP[t] ** 2 for t in g)
        for i, g in enumerate(groups):
            p[i][i] = sum(var.get(s, 0.0) for s in g)
    return {"closed": closed, "groups": groups, "x": x, "P": p, "base": base}


def _kalman(f, y):
    """One predict + update of the filter f in place, observing y[e] = ETF Mid - Open Stocks at weights, no noise."""
    groups, x, p = f["groups"], f["x"], f["P"]
    m, n = len(groups), len(f["x"])
    a = [1.0] * m + [PHI[e] for e in ETFS]
    c = [0.0] * m + [(1 - PHI[e]) * MU[e] for e in ETFS]
    q = [[0.0] * n for _ in range(n)]
    for i, g in enumerate(groups):
        q[i][i] = sum(STEP[s] ** 2 for s in g)
    for i, e in enumerate(ETFS):
        for j, d in enumerate(ETFS):
            q[m + i][m + j] = SD[e] * SD[d] * (1.0 if i == j else CORR)
    x = [a[i] * x[i] + c[i] for i in range(n)]
    p = [[a[i] * a[j] * p[i][j] + q[i][j] for j in range(n)] for i in range(n)]
    h = [[WEIGHTS[e][g[0]] for g in groups] + [float(e == d) for d in ETFS] for e in ETFS]
    ph = [[sum(p[i][k] * h[r][k] for k in range(n)) for r in range(2)] for i in range(n)]  # P H', n x 2
    s = [[sum(h[r][k] * ph[k][t] for k in range(n)) for t in range(2)] for r in range(2)]  # H P H', 2 x 2
    det = s[0][0] * s[1][1] - s[0][1] * s[1][0]
    inv = [[s[1][1] / det, -s[0][1] / det], [-s[1][0] / det, s[0][0] / det]]
    gain = [[sum(ph[i][k] * inv[k][t] for k in range(2)) for t in range(2)] for i in range(n)]
    v = [y[e] - sum(h[r][k] * x[k] for k in range(n)) for r, e in enumerate(ETFS)]
    f["x"] = [x[i] + gain[i][0] * v[0] + gain[i][1] * v[1] for i in range(n)]
    p = [[p[i][j] - gain[i][0] * ph[j][0] - gain[i][1] * ph[j][1] for j in range(n)] for i in range(n)]
    # kept symmetric: unchecked, rounding asymmetry grows ~100x per 100 ticks (blew up inside ANT's 1,250-tick window)
    f["P"] = [[(p[i][j] + p[j][i]) / 2 for j in range(n)] for i in range(n)]


def fair_step(orderbook, carry=None):
    """One tick's books and last tick's carry -> (Fair value per product, {Closed group: (Filtered price, sd)}, carry).

    An Open Stock at its Mid; an ETF at NAV, each Closed Stock at its Filtered price. The filter restarts whenever
    the Closed set changes and is dropped when every Stock is Open. carry is None on the first tick.
    """
    mid_of = mids(orderbook)
    closed = tuple(s for s in STOCKS if is_closed(orderbook.get(s)))
    fair = stock_fairs(orderbook, mid_of)
    if len(fair) + len(closed) < len(STOCKS):  # an Open Stock with a one-sided book: no NAV this tick, carry kept
        return fair, {}, carry
    # last known value per product: this tick's Mid where there is one (all of them in the CSV)
    value = {**(carry["value"] if carry else {}), **mid_of}
    filtered = {}
    f = carry and carry["filter"]
    if closed:
        # shortcut: the filter observes both ETFs; one missing stands both down this tick, carry kept. Upgrade to a
        # one-row update if the live feed drops one ETF for long
        if any(e not in mid_of for e in ETFS):
            return fair, {}, carry
        fresh = False
        if not f or f["closed"] != closed:
            # first tick ever: start from this tick, a Closed Stock at its frozen book's Mid if it has one
            start = carry["value"] if carry else value
            if any(p not in start for p in (*STOCKS, *ETFS)):  # never priced: no Filtered price, ETFs stand down
                return fair, {}, {"filter": None, "value": value}
            f = _restart(closed, start, f)
            fresh = carry is None
        if not fresh:
            y = {e: mid_of[e] - sum(w * mid_of[s] for s, w in WEIGHTS[e].items() if s not in closed) for e in ETFS}
            _kalman(f, y)
        for i, g in enumerate(f["groups"]):
            filtered["+".join(g)] = (f["x"][i], math.sqrt(max(f["P"][i][i], 0.0)))
            total = sum(STEP[s] ** 2 for s in g)
            move = f["x"][i] - sum(f["base"][s] for s in g)
            for s in g:  # a summed group split by step variance: each Stock's mean given the sum
                value[s] = f["base"][s] + STEP[s] ** 2 / total * move
    else:
        f = None
    for e in ETFS:
        if orderbook.get(e):  # a missing ETF gets no Fair value
            fair[e] = sum(w * value[s] for s, w in WEIGHTS[e].items())
    return fair, filtered, {"filter": f, "value": value}


class Trader:
    def __init__(self):
        self.carry = None  # the filter state, the Closed set and last tick's values; nothing else is kept

    def run(self, state):
        try:
            fair, _, self.carry = fair_step(state.orderbook, self.carry)
        except Exception:  # a filter fault costs the ETFs this tick, never the Stocks; the filter starts afresh
            fair, self.carry = stock_fairs(state.orderbook, mids(state.orderbook)), None
        closed = any(is_closed(state.orderbook.get(s)) for s in STOCKS)
        takes, quotes = [], []  # every Take goes before every Quote
        for product in state.products:
            try:
                self.orders(state, product, fair, closed, takes, quotes)
            except Exception:  # a fault on one product never stops the others
                continue
        return takes + quotes

    @staticmethod
    def orders(state, product, fair, closed, takes, quotes):
        """Takes (ETFs only) then Quotes for one product, appended to takes and quotes; closed: a Stock is Closed."""
        book = state.orderbook.get(product)
        if product not in fair or not book or not book.get("BUY") or not book.get("SELL"):
            return
        position = int(state.positions.get(product, 0))
        limit = state.pos_limit[product]
        room_buy, room_sell = max(0, limit - position), max(0, limit + position)
        m = mid(book)
        lam = LAMBDA.get(product, 0.0) if LAMBDA_CLOSED or not closed else 0.0
        take_fair = fair[product] + lam * (m - fair[product])
        quote_fair = take_fair if LAMBDA_QUOTES else fair[product]
        if product in WEIGHTS:  # Takes on ETFs only: every level with Edge > 0, best first, clipped to the room
            for price in sorted(book["SELL"]):
                size = min(int(book["SELL"][price]), room_buy)
                if price < take_fair and size > 0:
                    takes.append(Order(product, price, size))
                    room_buy -= size
            for price in sorted(book["BUY"], reverse=True):
                size = min(int(book["BUY"][price]), room_sell)
                if price > take_fair and size > 0:
                    takes.append(Order(product, price, -size))
                    room_sell -= size
        offset = OFFSET.get(product, 1)
        bid, ask = math.floor(m - offset), math.ceil(m + offset)
        if CLAMP:
            bid, ask = min(bid, math.ceil(quote_fair) - 1), max(ask, math.floor(quote_fair) + 1)
        if bid < quote_fair and room_buy > 0:
            quotes.append(Order(product, bid, room_buy))
        if ask > quote_fair and room_sell > 0:
            quotes.append(Order(product, ask, -room_sell))
