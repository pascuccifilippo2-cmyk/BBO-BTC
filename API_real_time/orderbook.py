# orderbook.py

import random
from config import SPOT_BOOK_LEVELS, PERP_BOOK_LEVELS

def generate_spot_orderbook(base_price):
    best_bid = base_price - random.uniform(5, 20)

    # SPOT BIDS
    spot_bids = []
    cur = best_bid
    for _ in range(SPOT_BOOK_LEVELS):
        spot_bids.append((cur, random.uniform(0.01, 1.5)))
        cur -= random.uniform(1, 5)
    spot_bids.sort(key=lambda x: x[0], reverse=True)

    # SPOT ASKS
    best_ask = best_bid + random.uniform(5, 20)
    spot_asks = []
    cur = best_ask
    for _ in range(SPOT_BOOK_LEVELS):
        spot_asks.append((cur, random.uniform(0.01, 1.5)))
        cur += random.uniform(1, 5)
    spot_asks.sort(key=lambda x: x[0])

    return spot_bids, spot_asks


def generate_perp_orderbook_from_spot(spot_bids, spot_asks, mood):
    from config import PERP_BOOK_LEVELS

    highest_spot_bid = spot_bids[0][0]
    lowest_spot_ask = spot_asks[0][0]

    perp_bids, perp_asks = [], []

    if mood == "optimistic":
        highest_perp_bid = lowest_spot_ask + random.uniform(10, 30)

        # BIDS
        cur = highest_perp_bid
        for _ in range(PERP_BOOK_LEVELS):
            perp_bids.append((cur, random.uniform(0.01, 1.5)))
            cur -= random.uniform(1, 5)
        perp_bids.sort(key=lambda x: x[0], reverse=True)

        # ASKS
        best_ask = highest_perp_bid + random.uniform(5, 20)
        cur = best_ask
        for _ in range(PERP_BOOK_LEVELS):
            perp_asks.append((cur, random.uniform(0.01, 1.5)))
            cur += random.uniform(1, 5)
        perp_asks.sort(key=lambda x: x[0])

    else:
        lowest_perp_ask = highest_spot_bid - random.uniform(10, 30)

        # ASKS
        cur = lowest_perp_ask
        for _ in range(PERP_BOOK_LEVELS):
            perp_asks.append((cur, random.uniform(0.01, 1.5)))
            cur += random.uniform(1, 5)
        perp_asks.sort(key=lambda x: x[0])

        # BIDS
        highest_perp_bid = lowest_perp_ask - random.uniform(5, 20)
        cur = highest_perp_bid
        for _ in range(PERP_BOOK_LEVELS):
            perp_bids.append((cur, random.uniform(0.01, 1.5)))
            cur -= random.uniform(1, 5)
        perp_bids.sort(key=lambda x: x[0], reverse=True)

    return perp_bids, perp_asks

