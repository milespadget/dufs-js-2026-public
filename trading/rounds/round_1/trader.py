import math

from datamodel import Order

# Distance from Fair value to each Quote: the Bots' price offsets (round notes, Bot orders).
K = {"ANCHOR": 1, "WALK": 3}
WALL_LEVELS = 3
TAKES = {"ANCHOR"}  # WALK's spread is wider than any Edge a Take could find
# Skew (S, g): bid size S - g*Position, ask size S + g*Position, each clipped to the room left (round notes, 03).
SKEW = {"ANCHOR": (20, 0.5), "WALK": (20, 0.5)}


class Trader:
    def run(self, state):
        orders = []
        for product in state.products:
            book = state.orderbook[product]
            bids, asks = list(book["BUY"]), list(book["SELL"])  # level order: best first
            if not bids or not asks:
                continue
            if len(bids) >= WALL_LEVELS and len(asks) >= WALL_LEVELS:
                fair = (bids[WALL_LEVELS - 1] + asks[WALL_LEVELS - 1]) / 2  # Wall mid
            else:
                fair = (bids[0] + asks[0]) / 2  # Mid
            k = K.get(product, 1)
            position = int(state.positions.get(product, 0))
            limit = state.pos_limit[product]
            room_buy, room_sell = max(0, limit - position), max(0, limit + position)
            after = position  # Position once the Takes fill
            if product in TAKES:
                for price in asks:
                    take = min(int(book["SELL"][price]), room_buy)
                    if price >= fair or not take:
                        break
                    orders.append(Order(product, price, take))
                    room_buy -= take
                    after += take
                for price in bids:
                    take = min(int(book["BUY"][price]), room_sell)
                    if price <= fair or not take:
                        break
                    orders.append(Order(product, price, -take))
                    room_sell -= take
                    after -= take
            # Skew from the Position the Takes leave if they fill; each side is capped by the room its Takes left,
            # so everything filling stays within the limit.
            size, g = SKEW.get(product, (0, 0))
            bid_size = min(max(round(size - g * after), 0), room_buy)
            ask_size = min(max(round(size + g * after), 0), room_sell)
            if bid_size:
                orders.append(Order(product, math.floor(fair - k), bid_size))
            if ask_size:
                orders.append(Order(product, math.ceil(fair + k), -ask_size))
        return orders
