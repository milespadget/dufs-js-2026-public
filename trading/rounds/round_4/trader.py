from collections import deque

from datamodel import Order

# Tactic switches (Round 4 strategy spec): each tactic added later gets its own.
PENNY = True  # Quote one tick inside L1 on both sides of the Live Option and of Spot
KILL_SWITCH = True  # oversized Quotes fall back to sizes within the room if they go unfilled
KILL_TICKS = 5  # Live ticks of oversized Quotes with no Fill, inside the limit, before the fallback
LEVEL_CHOICE = True  # on the Live Option, each tick the pair of Levels with the most expected Edge against Mid
BOT_Q = 68  # calm Bot quantity at the opposite L3: a spec constant from the analysis (both Halves), not tuned
# Level choices as (book level Quoted one tick inside, levels taken first): Penny, Skip-1, Skip-2, Clear-1, Clear-2
# (order matters: [:1] is Penny alone, [:3] everything without Takes)
CHOICES = ((0, 0), (1, 0), (2, 0), (1, 1), (2, 2))
REACH_GATE = True  # Skip-k and Clear-k only up to a level per Option and side, opened by Probe hits
PROBES = ((0, 1), (1, 1), (0, 2), (1, 2))  # first 4 Live ticks as (side, level); side 0 ask (Bot BUYs), 1 bid
REPROBE = 100  # Live ticks between re-probes, one side at a time, alternating
MISS_WINDOW = 10  # a side's last Skip/Clear ticks looked at
MISS_COUNT = 2  # Misses in the window that step the side down one level
SPOT_BURST = True  # Spot: a Burst read from our own Penny Fills is traded directionally to the limit
BURST_LOTS = 22  # Spot Position change net of our Takes beyond this is a Burst: calm max from the analysis, not tuned
SPOT_JUMP = 100  # Spot Mid change in the Burst's direction that marks the jump (tuned in-sample)
SPOT_HOLD = 30  # ticks from detection to the flattening Take (tuned in-sample)
# Risk control (ticket 08), Miles's choice (ticket 09): the Spot Shade alone; the others were deleted (in git
# history at ticket 08's commit). A _40 constant replaces its pair when the limit is under LIMIT_SPLIT.
SPOT_SHADE = 8  # the Spot inventory penalty: Spot Quote prices moved by round(SPOT_SHADE x Position / limit) ticks
LIMIT_SPLIT = 60  # between the two limits seen: 80 (simulator) and 40 (launch deck)
SPOT_SHADE_40 = 2  # SPOT_SHADE when the limit is under LIMIT_SPLIT


def is_live(book):
    """Live: volume somewhere on the book and more than one price. Pre-listing (all 0), expiry-tick (one price,
    volume 160) and settled (100/100 or 0/0, no volume) books are not."""
    volume = any(v > 0 for side in ("BUY", "SELL") for v in book[side].values())
    return volume and len({*book["BUY"], *book["SELL"]}) > 1


def clamp(product, price):
    """Option prices are whole numbers in [1, 99]; Spot's are left as they are."""
    price = int(price)
    return min(max(price, 1), 99) if product.startswith("option") else price


def side_choices(levels, s, mid, choices):
    """One side of our Quotes: levels are the book's (price, volume) on that side, best first (asks for our sell,
    s = 1; bids for our buy, s = -1). Per Level choice: (Lots taken, their Edge, the Take price, Quote price, Lots
    the Bot of BOT_Q at the side's L3 leaves after the book's untaken volume at our price or better, Edge a Lot,
    the level Quoted))."""
    bot = levels[min(2, len(levels) - 1)][0]  # shortcut: the Bot at L3 as on this seed; ticket 04 gates the Reach
    out = []
    for at, taken in choices:
        if at >= len(levels):
            continue
        price = levels[at][0] - s
        ahead = sum(v for px, v in levels[taken:] if s * (px - price) <= 0)
        out.append((
            sum(v for _, v in levels[:taken]),
            sum(v * s * (mid - px) for px, v in levels[:taken]),
            levels[taken - 1][0] if taken else None,
            price,
            max(BOT_Q - ahead, 0) if s * (price - bot) <= 0 else 0,
            s * (price - mid),
            at,
        ))  # fmt: skip
    return out


def level_choice(book, q, lim, sell_choices, buy_choices):
    """The pair (sell side, buy side) with the most expected Edge against Mid, scored in the engine's order: our Takes
    (the side reducing the Position first; a Clear only if its Takes fit whole), then the Bot BUY on our sell, then
    the Bot SELL on our buy, each capped by the room left. Returns (Take orders as (price, signed Lots) in listing
    order, buy Quote price, sell Quote price, Position after the Takes, and per side (sell, buy) the Lots the score
    expects a Skip/Clear Quote to fill, 0 at Penny; both 0 when the expected sell and buy Fills are equal, as at +L
    where the buy refills the sell, since a zero Position change then can't tell a Miss from two Fills)."""
    asks, bids = sorted(book["SELL"].items()), sorted(book["BUY"].items(), reverse=True)
    mid = (asks[0][0] + bids[0][0]) / 2
    best, sells_first = None, q > 0  # Takes on the reducing side first (at 0, buys first)
    for tb, eb0, tpb, ps, xs, es, at_s in side_choices(asks, 1, mid, sell_choices):  # sell side: Takes are buys
        for ts, es0, tps, pb, yb, eb, at_b in side_choices(bids, -1, mid, buy_choices):  # buy side: Takes are sells
            p1 = q + tb - ts
            if abs(q - ts if sells_first else q + tb) > lim or abs(p1) > lim:
                continue
            x = min(xs, lim + p1)
            y = min(yb, lim - p1 + x)
            edge = eb0 + es0 + x * es + y * eb
            if best is None or edge > best[0]:
                takes = [(tps, -ts), (tpb, tb)] if sells_first else [(tpb, tb), (tps, -ts)]
                expect = (x if at_s else 0, y if at_b else 0) if x != y else (0, 0)
                best = (edge, [t for t in takes if t[1]], pb, ps, p1, *expect)
    assert best is not None  # Penny on both sides has no Takes, so it fits whenever the Position is inside the limit
    return best[1:]


class Trader:
    def __init__(self):
        self.live = {}  # Live ticks per product since its listing
        self.oversized_from = {}  # Position at the start of last tick, where that tick sent an oversized buy
        self.unfilled = {}  # per product, consecutive such ticks with no Fill
        self.tripped = set()  # products whose kill switch fired: sizes within the room from now on
        self.gate = {}  # per Option [ask level, bid level], 0-2
        self.misses = {}  # per Option, per side, Miss (True) or not over its last MISS_WINDOW Skip/Clear ticks
        self.pending = {}  # per Option, what last tick sent: (Position expected, Probe (side, level) or None, sides)
        self.probes = {}  # per Option, Probes waiting to go out as (side, level), level None: the open level + 1
        self.spot = {}  # per Spot product: (Position expected after last tick's Takes, last Mid)
        self.burst = {}  # per Spot product in a Burst: [side (1 Bot BUY: we go long), ticks since detection, jumped]

    def run(self, state):
        orders = []
        for p in state.products:
            try:
                orders += self.product_orders(state, p)
            except Exception:  # one product's fault must not cost the tick's other orders
                continue
        return orders

    def product_orders(self, state, p):
        book, q, lim = state.orderbook[p], int(state.positions.get(p, 0)), int(state.pos_limit[p])
        if p in self.oversized_from:
            self.unfilled[p] = self.unfilled.get(p, 0) + 1 if q == self.oversized_from.pop(p) else 0
            if KILL_SWITCH and self.unfilled[p] >= KILL_TICKS:
                self.tripped.add(p)
        if p in self.pending:
            self.read_reach(p, q)
        if not PENNY or not is_live(book):
            return []
        n = self.live[p] = self.live.get(p, 0) + 1
        waiting = self.probes.setdefault(p, list(PROBES))
        side = (n // REPROBE - 1) % 2
        if n % REPROBE == 0 and (side, None) not in waiting:  # queued even on a narrow tick; one waiting a side
            waiting.append((side, None))
        bid, ask = max(book["BUY"]), min(book["SELL"])
        is_opt = p.startswith("option")
        if not is_opt and SPOT_BURST:
            burst = self.spot_burst(book, p, q, lim, (bid + ask) / 2)
            if burst is not None:
                return burst
        if ask - bid <= 2:
            return []
        option = LEVEL_CHOICE and is_opt
        gate = self.gate.setdefault(p, [0, 0] if REACH_GATE else [2, 2])
        if option and REACH_GATE:
            probe = self.probe(book, p, q, lim, gate)
            if probe:
                return [probe]
        # oversized: the Bot BUY is matched first, so after our sells the buy room is up to 2L (engine clips)
        # a rejecting scorer rejects on every product at once: two products tripping caps them all, one only itself
        capped = p in self.tripped or len(self.tripped) >= 2
        # shortcut: capped sizes leave no room for Takes, so a capped Option has no Clear; fine while capping is rare
        choices = CHOICES[: 3 if capped else 5] if option else CHOICES[:1]
        sell_choices, buy_choices = ([c for c in choices if c[0] <= g] for g in gate)
        # q from here: the Position after our Takes
        takes, bid_px, ask_px, q, *expect = level_choice(book, q, lim, sell_choices, buy_choices)
        buy = lim - q if capped else 2 * lim
        sell = lim + q
        # shortcut: tuned at 80 and 40 only; another limit gets the nearer one's value
        shade = 0 if is_opt else SPOT_SHADE_40 if lim < LIMIT_SPLIT else SPOT_SHADE
        if shade:  # kept off the opposite L1 so a Quote never Takes
            sh = round(shade * q / lim)
            bid_px, ask_px = min(bid_px - sh, ask - 1), max(ask_px - sh, bid + 1)
        if option and REACH_GATE:  # a Skip/Clear side sent and expected to fill a Lot (so it had room) can Miss
            self.pending[p] = (q, None, [i for i, lots in enumerate(expect) if lots > 0 and (sell, buy)[i] > 0])
        # at +L both sides fill and can leave q unchanged, so it can't count. A scorer rejecting only oversized orders
        # still fills the sells and, at -L, the buy (2L is the room there), so only whole-tick rejection zeroes us.
        # shortcut: equal Fills both sides inside the limit also read as no Fill; 5 in a row is rare on this seed
        if buy > lim - q and abs(q) < lim:
            self.oversized_from[p] = q
        out = [Order(p, clamp(p, px), n) for px, n in takes]
        if buy > 0:
            out.append(Order(p, clamp(p, bid_px), buy))
        if sell > 0:
            out.append(Order(p, clamp(p, ask_px), -sell))
        return out

    def spot_burst(self, book, p, q, lim, mid):
        """Spot's Burst trade this tick, or None to Penny. A Position change net of last tick's Takes beyond
        BURST_LOTS is a Burst (a drop: Bot BUY). On it Spot gets no Quotes and is Taken to the limit on the Burst's
        side through the levels. After the jump (a one-tick Mid change beyond SPOT_JUMP) an exit rests at a3 - 1
        (b3 + 1) into the continuing Burst. From SPOT_HOLD ticks after detection the rest is Taken flat, and Penny
        resumes on the first flat tick after the cap."""
        expected, last_mid = self.spot.get(p, (q, mid))
        self.spot[p] = (q, mid)  # Penny's: no Takes
        if p not in self.burst:
            if abs(q - expected) <= BURST_LOTS:
                return None
            self.burst[p] = [1 if q < expected else -1, -1, False]  # a drop is a Bot BUY Burst: we go long
        held = self.burst[p]
        held[1] += 1
        s, age = held[0], held[1]
        held[2] = held[2] or (age > 0 and s * (mid - last_mid) > SPOT_JUMP)
        far = sorted(book["SELL"])[:3][-1] if s == 1 else sorted(book["BUY"], reverse=True)[:3][-1]  # a3 / b3
        near = sorted(book["BUY"], reverse=True)[:3][-1] if s == 1 else sorted(book["SELL"])[:3][-1]  # b3 / a3
        if age >= SPOT_HOLD:  # held until flat, so a partly filled flattening Take can't read as a new Burst
            if q or age == SPOT_HOLD:
                return [Order(p, near, -q)] if q else []
            del self.burst[p]
            return None
        if held[2]:
            return [Order(p, far - s, -q)] if s * q > 0 else []
        self.spot[p] = (s * lim, mid)
        return [Order(p, far, s * lim - q)] if q != s * lim else []

    def probe(self, book, p, q, lim, gate):
        """This tick's Probe on the Option, the only Quote on it: Skip-k on one side, sized to the room. The 4 at
        listing, then one every REPROBE Live ticks, wait for a tick with room for a Lot and a Skip-k price strictly
        past level k - 1 (one tick past L1 only shows an L1 Bot); a level-2 Probe also waits for level 1 to open. The
        first in line that can go out goes. None on any other tick (a normal one)."""
        waiting = self.probes[p]
        for i, (side, level) in enumerate(waiting):
            level = level or min(gate[side] + 1, 2)
            s = 1 if side == 0 else -1
            levels = sorted(book["SELL"]) if s == 1 else sorted(book["BUY"], reverse=True)
            room = lim + s * q
            past = level < len(levels) and s * (levels[level] - s - levels[level - 1]) > 0
            if room >= 1 and gate[side] >= level - 1 and past:
                del waiting[i]
                self.pending[p] = (q, (side, level), [])
                return Order(p, clamp(p, levels[level] - s), -s * room)
        return None

    def read_reach(self, p, q):
        """Last tick's Fills on the Option, read from its Position: a Probe hit opens its level (level 2 only above
        an open level 1); on a normal tick a Position change net of our Takes is a hit for the side it points to, and
        none is a Miss for each Skip/Clear side that had room. MISS_COUNT Misses in a side's window step it down."""
        q_sent, probe, sides = self.pending.pop(p)
        gate, misses = self.gate[p], self.misses.setdefault(p, (deque(maxlen=MISS_WINDOW), deque(maxlen=MISS_WINDOW)))
        if probe:
            side, level = probe
            if (q < q_sent if side == 0 else q > q_sent) and (level == 1 or gate[side] >= 1):
                gate[side] = max(gate[side], level)
                misses[side].clear()
            return
        for side in sides:
            misses[side].append(q == q_sent)
            if sum(misses[side]) >= MISS_COUNT:
                gate[side] -= 1
                misses[side].clear()
