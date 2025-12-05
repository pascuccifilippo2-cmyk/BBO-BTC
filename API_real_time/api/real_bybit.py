# api/real_bybit.py

import json
import threading
from typing import List, Tuple

import websocket  # pip install websocket-client

from api.interfaces import ExchangeAPI


class RealBybitAPI(ExchangeAPI):
    """
    Real Bybit orderbook streamer for:
      - Spot:  BTCUSDT
      - Perp:  BTCUSDT (linear USDT perpetual)

    Uses two WebSocket connections:
      - wss://stream.bybit.com/v5/public/spot
      - wss://stream.bybit.com/v5/public/linear

    It stores the latest 50-level orderbook snapshots for both,
    and serves them via get_orderbook().
    """

    def __init__(
        self,
        spot_symbol: str = "BTCUSDT",
        perp_symbol: str = "BTCUSDT",
        depth: int = 50,
        testnet: bool = False,
    ):
        self.spot_symbol = spot_symbol
        self.perp_symbol = perp_symbol
        self.depth = depth

        # latest orderbooks
        self.spot_bids: List[Tuple[float, float]] = []
        self.spot_asks: List[Tuple[float, float]] = []
        self.perp_bids: List[Tuple[float, float]] = []
        self.perp_asks: List[Tuple[float, float]] = []

        # inferred sentiment: "optimistic" / "pessimistic" / "neutral"
        self.last_mood: str = "neutral"

        if testnet:
            self.spot_url = "wss://stream-testnet.bybit.com/v5/public/spot"
            self.linear_url = "wss://stream-testnet.bybit.com/v5/public/linear"
        else:
            self.spot_url = "wss://stream.bybit.com/v5/public/spot"
            self.linear_url = "wss://stream.bybit.com/v5/public/linear"

        # Locks to protect shared state
        self._spot_lock = threading.Lock()
        self._perp_lock = threading.Lock()

        # Start WebSocket threads
        self._start_spot_ws()
        self._start_perp_ws()

    # ------------------------------------------------------------------
    # Internal helpers: WebSocket for SPOT
    # ------------------------------------------------------------------
    def _start_spot_ws(self):
        def on_open(ws):
            sub = {
                "op": "subscribe",
                "args": [f"orderbook.{self.depth}.{self.spot_symbol}"],
            }
            ws.send(json.dumps(sub))
            print("[SPOT WS] Subscribed to", sub["args"][0])

        def on_message(ws, msg):
            try:
                data = json.loads(msg)
                if "topic" not in data or "data" not in data:
                    return
                topic = data["topic"]
                if not topic.startswith("orderbook"):
                    return

                ob = data["data"]
                bids = ob.get("b", [])
                asks = ob.get("a", [])

                with self._spot_lock:
                    self.spot_bids = [
                        (float(p), float(q)) for p, q in bids
                    ]
                    self.spot_asks = [
                        (float(p), float(q)) for p, q in asks
                    ]

                self._update_mood()

            except Exception as e:
                print(f"[SPOT WS] Error parsing message: {e}")

        def on_error(ws, err):
            print(f"[SPOT WS] Error: {err}")

        def on_close(ws, *args):
            print("[SPOT WS] Closed")

        def run():
            ws = websocket.WebSocketApp(
                self.spot_url,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close,
            )
            # For your SSL issue, we allow insecure here. You can tighten later.
            ws.run_forever(ping_interval=20, sslopt={"cert_reqs": 0})

        t = threading.Thread(target=run, daemon=True)
        t.start()

    # ------------------------------------------------------------------
    # Internal helpers: WebSocket for PERP (linear)
    # ------------------------------------------------------------------
    def _start_perp_ws(self):
        def on_open(ws):
            sub = {
                "op": "subscribe",
                "args": [f"orderbook.{self.depth}.{self.perp_symbol}"],
            }
            ws.send(json.dumps(sub))
            print("[PERP WS] Subscribed to", sub["args"][0])

        def on_message(ws, msg):
            try:
                data = json.loads(msg)
                if "topic" not in data or "data" not in data:
                    return
                topic = data["topic"]
                if not topic.startswith("orderbook"):
                    return

                ob = data["data"]
                bids = ob.get("b", [])
                asks = ob.get("a", [])

                with self._perp_lock:
                    self.perp_bids = [
                        (float(p), float(q)) for p, q in bids
                    ]
                    self.perp_asks = [
                        (float(p), float(q)) for p, q in asks
                    ]

                self._update_mood()

            except Exception as e:
                print(f"[PERP WS] Error parsing message: {e}")

        def on_error(ws, err):
            print(f"[PERP WS] Error: {err}")

        def on_close(ws, *args):
            print("[PERP WS] Closed")

        def run():
            ws = websocket.WebSocketApp(
                self.linear_url,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close,
            )
            ws.run_forever(ping_interval=20, sslopt={"cert_reqs": 0})

        t = threading.Thread(target=run, daemon=True)
        t.start()

    # ------------------------------------------------------------------
    # Mood estimation based on avg_perp vs avg_spot
    # ------------------------------------------------------------------
    def _update_mood(self):
        with self._spot_lock, self._perp_lock:
            if not self.spot_bids or not self.spot_asks:
                return
            if not self.perp_bids or not self.perp_asks:
                return

            avg_spot = (self.spot_bids[0][0] + self.spot_asks[0][0]) / 2
            avg_perp = (self.perp_bids[0][0] + self.perp_asks[0][0]) / 2

        if avg_perp > avg_spot:
            self.last_mood = "optimistic"
        elif avg_perp < avg_spot:
            self.last_mood = "pessimistic"
        else:
            self.last_mood = "neutral"

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------
    def get_orderbook(
        self,
        symbol: str,
        levels: int
    ) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:

        if symbol == "BTC-SPOT":
            with self._spot_lock:
                bids = self.spot_bids[:levels]
                asks = self.spot_asks[:levels]
            return bids, asks

        elif symbol == "BTC-PERP":
            with self._perp_lock:
                bids = self.perp_bids[:levels]
                asks = self.perp_asks[:levels]
            return bids, asks

        else:
            raise ValueError(f"Unsupported symbol: {symbol}")

    def place_order(self, symbol: str, side: str, qty: float, price: float):
        """
        Placeholder for future real trading. For now just return a mock object.
        """
        return {
            "symbol": symbol,
            "side": side,
            "qty": qty,
            "price": price,
            "status": "mock_not_placed",
        }
