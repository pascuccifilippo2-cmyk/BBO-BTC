# Blackbird-assignment Spot–Perpetual Arbitrage Market Simulator

This repository contains a Python code that simulates a Spot BTC market and a Perpetual BTC futures market and executes an arbitrage-inspired strategy on top of them. It recreates market microstructure (orderbooks, quantities, spreads, funding, sentiment) without needing a real exchange connection.
The goal is to understand and test arbitrage logic before integrating with Bybit or any live trading API.

1. How Market Behavior Is Simulated
Each cycle generates realistic multi-level orderbooks for both Spot and Perp markets.

Spot Market (generate_spot_orderbook)

    i) Creates SPOT_BOOK_LEVELS bid and ask levels
    ii) Each level has a price and a random quantity
    iii) Average spot price stored in avg_spot
    iv) Perpetual Market (generate_perp_orderbook_from_spot)

A market mood is chosen:
    
    optimistic → perp priced above spot
    pessimistic → perp priced below spot

Perp levels are shifted relative to spot and Average perp price stored in avg_perp.
Both markets always satisfy: best_bid < best_ask. 

2. Main Features of the Trading Engine (Short Overview)


       i) Spread-based decision making. Spread = highest_bid_price - lowest_ask_price
       ii) Spot inventory (btc_spot) with FIFO selling and partial fills
       iii) Inventory cap (btc_capqty) with multi-level liquidation (CAP_SELL_LEVELS)
       iv) Perpetual exposure tracking (btc_perp) with long/short sides
       v) Funding application every cycle_FR cycles using net_perp and funding_rate
       vi) One-sell-per-cycle rule via spot_sell_done
       vii) PnL tracking for spot and perp (realized_spot_pnl, realized_perp_funding_pnl)

3. Strategy Overview

At each cycle compute global best bid & ask across Spot and Perp.
If spread > threshold:
    
    i) Optimistic market → buy spot (best_spot_ask), short perp
    ii) Pessimistic market → sell spot (if profitable), long perp

If total_btc_spot > btc_capqty, force a spot sell using up to CAP_SELL_LEVELS bid levels.

Every cycle_FR cycles compute net_perp and apply funding PnL
Reset perpetual exposure.

Then, Spot PnL is added to realized_spot_pnl, and funding PnL added to realized_perp_funding_pnl.

4. What the Program Prints & Plots
For each cycle, the simulator prints: Spot orderbook levels (spot_bids, spot_asks), Perp orderbook levels (perp_bids, perp_asks), Computed averages (avg_spot, avg_perp), Market mood (optimistic or pessimistic), Global highest bid & lowest ask, Spread value.

If spread>threshold Trading actions taken like: Spot buy, Spot partial/total sell, Perp long / short entry.
If cap triggered Forced liquidation due to inventory cap.
If Funding events accours: net_perp, funding PnL applied.

Inventory status after each cycle  and Cumulative PnL so far.

At the end:

    i) Final BTC spot inventory
    ii) Realized Spot PnL
    iii) Realized Perp Funding PnL
    iv) Total PnL

After the Simulation a three-panel figure is plotted:  

    i) Panel 1 – Market Prices spot_avg_list and perp_avg_list
    ii) Panel 2 – Spot Profit Per Cycle
    iii) Panel 3 – Perp Funding Profit Per Cycle


5. Requirements
   python 3.8+ and matplotlib
Install dependencies: pip install matplotlib
