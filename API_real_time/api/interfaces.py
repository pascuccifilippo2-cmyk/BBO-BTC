# api/interfaces.py

from typing import Protocol, List, Tuple, Dict, Any


class ExchangeAPI(Protocol):
    """
    Common interface for any exchange client (mock or real).
    The engine only depends on this protocol.
    """

    def get_orderbook(
        self,
        symbol: str,
        levels: int
    ) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
        """
        Return (bids, asks) for the given symbol.

        bids: list of (price, qty), sorted by price descending
        asks: list of (price, qty), sorted by price ascending
        """

    def place_order(
        self,
        symbol: str,
        side: str,
        qty: float,
        price: float
    ) -> Dict[str, Any]:
        """
        Placeholder for order placement. For now, engine does not use it.
        """
