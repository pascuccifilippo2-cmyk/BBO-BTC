# api/mock_bybit.py

import random
from typing import List, Tuple

from api.interfaces import ExchangeAPI
from orderbook import generate_spot_orderbook, generate_perp_orderbook_from_spot


class MockBybit(ExchangeAPI):
    """
    Simulated Bybit-like exchange using your internal orderbook generator.
    """

    def __init__(self, mood_generator=None, spot_levels=3, perp_levels=3):
        self.spot_levels = spot_levels
        self.perp_levels = perp_levels
        self.mood_generator = mood_generator or (lambda: random.choice(["optimistic", "pessimistic"]))

    def get_orderbook(self, symbol: str, levels: int):
        """
        For 'BTC-SPOT' → return synthetic spot book
        For 'BTC-PERP' → return synthetic perp book
        """

        if symbol == "BTC-SPOT":
            base_price = random.randint(39500, 40500)
            bids, asks = generate_spot_orderbook(base_price)
            return bids[:levels], asks[:levels]

        elif symbol == "BTC-PERP":
            # Generate spot first to anchor perp market
            base_price = random.randint(39500, 40500)
            spot_bids, spot_asks = generate_spot_orderbook(base_price)

            mood = self.mood_generator()
            perp_bids, perp_asks = generate_perp_orderbook_from_spot(
                spot_bids, spot_asks, mood
            )
            return perp_bids[:levels], perp_asks[:levels]

        else:
            raise ValueError(f"Unknown symbol: {symbol}")

    def place_order(self, symbol: str, side: str, qty: float, price: float):
        """
        Returns a fake order dictionary similar to Bybit REST API.
        """

        return {
            "symbol": symbol,
            "side": side,
            "qty": qty,
            "price": price,
            "order_id": f"mock-{random.randint(10000, 99999)}",
            "status": "filled"
        }
