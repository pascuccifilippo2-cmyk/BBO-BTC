Spot & Perpetual BTC Market Simulator 

This repository contains a modular Python code that simulates or streams a Spot BTC market and a Perpetual BTC Futures market, and executes an arbitrage-inspired trading strategy over them.

The system can operate in two modes:

        i) Mock Mode → synthetic market data is generated (no exchange connection required)
        ii) Real-Time Mode → orderbooks are streamed directly from Bybit WebSocket APIs via RealBybitAPI

The trading engine processes multi-level orderbooks, manages spot and perp inventory, applies funding mechanisms, enforces inventory caps, and logs all trading actions.

1. Market Data Architecture

Market data comes from interchangeable backends, defined in api/interfaces.py:

A. Mock Market (Synthetic Simulation) — mock_bybit.py

        i) Spot orderbooks are generated with SPOT_BOOK_LEVELS levels.
        ii) Each level contains (price, quantity).
        iii) Bids are sorted descending, asks ascending.

Spot mid-price: avg_spot = (best_spot_bid + best_spot_ask) / 2.
Perp orderbooks are generated relative to spot based on market mood:

        i) optimistic: perp shifted upward
        ii) pessimistic: perp shifted downward

This enforces realistic structural conditions:

        i) optimistic → highest_perp_bid > lowest_spot_ask
        ii) pessimistic → lowest_perp_ask < highest_spot_bid

B. Real-Time Market (Live Bybit Orderbook Stream) — real_bybit.py

Using Bybit’s WebSocket feeds.
Spot orderbooks come from:

        wss://stream.bybit.com/v5/public/spot

Perp (USDT linear futures) orderbooks come from:

        wss://stream.bybit.com/v5/public/linear

Both orderbooks are streamed asynchronously and stored in memory.
A simple mood estimator compares:

        i) avg_spot = (best_spot_bid + best_spot_ask)/2
        ii) avg_perp = (best_perp_bid + best_perp_ask)/2


If:

        i) avg_perp > avg_spot → optimistic
        ii) avg_perp < avg_spot → pessimistic

The engine consumes orderbooks continuously from either Mock or Real API through the same interface.

2. Main Features of the Trading Engine (engine.py)

The engine runs in continuous time. Every update iteration performs:

1. Global BBO aggregation

Across both Spot and Perp:

        i) best bid  = max(spot_bid, perp_bid)
        ii) best ask  = min(spot_ask, perp_ask)
        iii) spread    = best_bid_price - best_ask_price

2. Spread-Based Arbitrage Logic
If spread > threshold:

        i) Optimistic market: Buy spot at best spot ask and Short perp at best perp bid
        ii) Pessimistic market: Sell spot if profitable vs historical entry and Long perp at best perp ask

Spot trades update btc_spot, which stores: {"qty": float, "entry_price": float}.
Perp exposure updates btc_perp: {"qty": float, "side": "long"|"short"}. 

3. Spot Inventory Cap

If total spot quantity exceeds btc_capqty: multi-level liquidation using up to CAP_SELL_LEVELS bid levels trying to sell profitable from the lowest price stored in btc_spot.

4. Funding Mechanism (Real-Time Interval)

Every FUNDING_INTERVAL_SECONDS insert extra perp positions (PERP_LEVEL) based on mood.
Compute net perp exposure: net_perp = sum(long_qty) - sum(short_qty).
Compute funding PnL based on:

        i) mood
        ii) net_perp
        iii) avg_perp        
        iv) perp orderbook quantities

Funding PnL is added to realized_perp_funding_pnl, then perp exposure resets.

5. PnL Tracking

        i) Spot PnL ← realized from profitable sales
        ii) Perp Funding PnL ← realized on funding events

Stored at each orderbook update for plotting and logged in real time

3. Strategy Overview

The engine performs:

        i) Read Spot + Perp orderbooks (mock or live)
        ii) Compute global BBO and spread
        iii) If spread > threshold: Act according to mood (buy/sell spot, long/short perp)
        iv) If inventory > cap: Forced multi-level spot liquidation
        v) Every funding interval: Add extra perp entries, Compute funding PnL and Reset perp exposure


4. Logging & Console Output
 
Console Output (clean, no timestamps) captures:

        i) Market mood
        ii) Best bid/ask
        iii) Spread
        iv) Arbitrage actions
        v) Spot sells / Perp entries
        vi) Funding events
        vii) Running PnL

Trading_sim.log (full detail with timestamps):

        i) Complete Spot & Perp orderbooks
        ii) Mood transitions
        iii) BBO breakdown
        iv) Spread analysis
        v) Spot/perp inventory snapshots
        vi) Multi-level cap selling
        vii) Funding formulas
        viii) Complete PnL history


5. Plots Produced

Created by plots.py:

        i) Panel 1 — Average Spot vs Perp Prices: Shows divergence and convergence across time.
        ii) anel 2 — Spot PnL Per Cycle: Shows realized profit from spot trades.
        iii) Panel 3 — Perp Funding PnL Per Cycle: Shows funding revenue/loss over time.

6. Requirements

Python 3.8+, matplotlib, websocket-client (for real Bybit data)

Install dependencies: pip install matplotlib websocket-client

Run the simulator: python main.py

Enable real-time Bybit data: USE_REAL_BYBIT = True  # in main.py
