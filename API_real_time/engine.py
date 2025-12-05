# engine.py

import time

from config import (
    SIMULATION_TIME_SECONDS,
    ORDERBOOK_UPDATE_INTERVAL,
    FUNDING_INTERVAL_SECONDS,
    threshold,
    btc_capqty,
    CAP_SELL_LEVELS,
    PERP_LEVEL,
    SPOT_BOOK_LEVELS,
    PERP_BOOK_LEVELS,
)

from positions import total_btc_spot, sell_spot_at_price
from funding import compute_funding


def run_simulation(logger, api):
    """
    Continuous-time simulation using an injected ExchangeAPI (mock or real).
    Uses a single unified logger for:
      - full orderbook updates
      - mood
      - BBO, spread
      - threshold triggers
      - spot/perp actions
      - inventory updates
      - funding events
    """

    btc_spot = []     # [{"qty": float, "entry_price": float}]
    btc_perp = []     # [{"qty": float, "side": "long"/"short"}]

    realized_spot_pnl = 0.0
    realized_perp_funding_pnl = 0.0

    spot_avg_list = []
    perp_avg_list = []
    spot_pnl_list = []
    perp_pnl_list = []

    start_time = time.time()
    last_funding_time = start_time

    logger.info("Simulation initialized. Waiting for first SPOT orderbook...")

    # Wait for first SPOT orderbook (important for RealBybit)
    while True:
        spot_bids, spot_asks = api.get_orderbook("BTC-SPOT", SPOT_BOOK_LEVELS)
        if spot_bids and spot_asks:
            break
        logger.info("Waiting for initial BTC-SPOT orderbook data...")
        time.sleep(ORDERBOOK_UPDATE_INTERVAL)

    best_spot_bid, _ = spot_bids[0]
    best_spot_ask, _ = spot_asks[0]
    init_avg_spot = (best_spot_bid + best_spot_ask) / 2

    btc_spot.append({"qty": 1.0, "entry_price": init_avg_spot})
    logger.info(f"INIT: Bought 1 BTC_SPOT @ {init_avg_spot:.2f}")

    spot_avg_list.append(init_avg_spot)
    perp_avg_list.append(init_avg_spot)  # dummy first
    spot_pnl_list.append(0.0)
    perp_pnl_list.append(0.0)

    # ===============================
    # CONTINUOUS SIMULATION LOOP
    # ===============================
    while True:
        now = time.time()
        elapsed = now - start_time
        if elapsed >= SIMULATION_TIME_SECONDS:
            logger.info("Simulation time limit reached. Ending simulation.")
            break

        time.sleep(ORDERBOOK_UPDATE_INTERVAL)

        # -----------------------------------------
        # Fetch latest orderbooks from the API
        # -----------------------------------------
        spot_bids, spot_asks = api.get_orderbook("BTC-SPOT", SPOT_BOOK_LEVELS)
        perp_bids, perp_asks = api.get_orderbook("BTC-PERP", PERP_BOOK_LEVELS)

        # If data not yet ready (RealBybit startup), skip this tick
        if not spot_bids or not spot_asks or not perp_bids or not perp_asks:
            logger.info("Orderbook data incomplete this tick, skipping...")
            spot_pnl_list.append(0.0)
            perp_pnl_list.append(0.0)
            continue

        avg_spot = (spot_bids[0][0] + spot_asks[0][0]) / 2
        avg_perp = (perp_bids[0][0] + perp_asks[0][0]) / 2

        spot_avg_list.append(avg_spot)
        perp_avg_list.append(avg_perp)

        mood = getattr(api, "last_mood", "optimistic")
        logger.info(
            f"[UPDATE] avg_spot={avg_spot:.2f}, avg_perp={avg_perp:.2f}, mood={mood}"
        )

        # FULL ORDERBOOK SNAPSHOT
        logger.info("=== ORDERBOOK UPDATE ===")
        logger.info(f"Spot Bids: {spot_bids}")
        logger.info(f"Spot Asks: {spot_asks}")
        logger.info(f"Perp Bids: {perp_bids}")
        logger.info(f"Perp Asks: {perp_asks}")
        logger.info(f"BTC_SPOT inventory: {btc_spot}")
        logger.info(f"BTC_PERP positions: {btc_perp}")
        logger.info("--------------------------------")

        # -----------------------------------------
        # Compute Global BBO
        # -----------------------------------------
        best_spot_bid_price, best_spot_bid_qty = spot_bids[0]
        best_spot_ask_price, best_spot_ask_qty = spot_asks[0]
        best_perp_bid_price, best_perp_bid_qty = perp_bids[0]
        best_perp_ask_price, best_perp_ask_qty = perp_asks[0]

        all_bids = [
            ("spot", best_spot_bid_price, best_spot_bid_qty),
            ("perp", best_perp_bid_price, best_perp_bid_qty),
        ]
        all_asks = [
            ("spot", best_spot_ask_price, best_spot_ask_qty),
            ("perp", best_perp_ask_price, best_perp_ask_qty),
        ]

        best_bid_mkt, best_bid_price, best_bid_qty = max(all_bids, key=lambda x: x[1])
        best_ask_mkt, best_ask_price, best_ask_qty = min(all_asks, key=lambda x: x[1])

        spread = best_bid_price - best_ask_price

        logger.info(
            f"[BBO] best_bid={best_bid_price:.2f}({best_bid_mkt}), "
            f"best_ask={best_ask_price:.2f}({best_ask_mkt}), spread={spread:.2f}"
        )

        # -----------------------------------------
        # Spot CAP logic
        # -----------------------------------------
        spot_profit_this_tick = 0.0
        spot_sell_done = False

        total_qty = total_btc_spot(btc_spot)
        if total_qty > btc_capqty:
            logger.info(f"[CAP] total qty {total_qty:.4f} > cap {btc_capqty}")
            for lvl in range(min(CAP_SELL_LEVELS, len(spot_bids))):
                bid_price, bid_qty = spot_bids[lvl]
                profitable_positions = [p for p in btc_spot if p["entry_price"] < bid_price]
                profitable_qty = sum(p["qty"] for p in profitable_positions)
                if profitable_qty > 0:
                    qty_to_sell = min(profitable_qty, bid_qty)
                    profit, updated, sold_qty = sell_spot_at_price(
                        profitable_positions, bid_price, qty_to_sell
                    )

                    realized_spot_pnl += profit
                    spot_profit_this_tick += profit
                    spot_sell_done = True

                    remaining_map = {p["entry_price"]: p["qty"] for p in updated}
                    new_inv = []
                    for entry in btc_spot:
                        if entry["entry_price"] < bid_price:
                            remain = remaining_map.get(entry["entry_price"], 0)
                            if remain > 1e-12:
                                new_inv.append({"qty": remain, "entry_price": entry["entry_price"]})
                        else:
                            new_inv.append(entry)
                    btc_spot = new_inv

                    logger.info(
                        f"[CAP SELL] sold {sold_qty:.4f} @ {bid_price:.2f}, profit={profit:.2f}"
                    )

        # -----------------------------------------
        # Arbitrage logic (spread-based)
        # -----------------------------------------
        if spread > threshold:
            logger.info("Spread > threshold → ACTION")

            # SPOT side
            if mood == "optimistic":
                btc_spot.append({"qty": best_spot_ask_qty, "entry_price": best_spot_ask_price})
                logger.info(f"BUY SPOT @ {best_spot_ask_price:.2f}")
            else:
                if not spot_sell_done and best_bid_mkt == "spot":
                    profitable_positions = [
                        p for p in btc_spot if p["entry_price"] < best_bid_price
                    ]
                    profitable_qty = sum(p["qty"] for p in profitable_positions)
                    if profitable_qty > 0:
                        qty_to_sell = min(profitable_qty, best_bid_qty)
                        profit, updated, sold_qty = sell_spot_at_price(
                            profitable_positions, best_bid_price, qty_to_sell
                        )
                        realized_spot_pnl += profit
                        spot_profit_this_tick += profit
                        spot_sell_done = True

                        remaining_map = {p["entry_price"]: p["qty"] for p in updated}
                        new_inv = []
                        for entry in btc_spot:
                            if entry["entry_price"] < best_bid_price:
                                remain = remaining_map.get(entry["entry_price"], 0)
                                if remain > 1e-12:
                                    new_inv.append({"qty": remain, "entry_price": entry["entry_price"]})
                            else:
                                new_inv.append(entry)
                        btc_spot = new_inv

                        logger.info(
                            f"PESSIMISTIC SELL: sold {sold_qty:.4f} @ {best_bid_price:.2f}, "
                            f"profit={profit:.2f}"
                        )

            # PERP side
            if best_ask_mkt == "perp":
                btc_perp.append({"qty": best_perp_ask_qty, "side": "long"})
                logger.info(f"PERP LONG qty={best_perp_ask_qty:.4f}")
            if best_bid_mkt == "perp":
                btc_perp.append({"qty": best_perp_bid_qty, "side": "short"})
                logger.info(f"PERP SHORT qty={best_perp_bid_qty:.4f}")

        spot_pnl_list.append(spot_profit_this_tick)

        # -----------------------------------------
        # Funding event (time-based)
        # -----------------------------------------
        perp_profit_this_tick = 0.0

        if now - last_funding_time >= FUNDING_INTERVAL_SECONDS:
            last_funding_time = now
            logger.info("====== FUNDING EVENT ======")

            if mood == "optimistic":
                for i in range(min(PERP_LEVEL, len(perp_asks))):
                    price_i, qty_i = perp_asks[i]
                    btc_perp.append({"qty": qty_i, "side": "short"})
                    logger.info(f"FUNDING EXTRA SHORT lvl={i} qty={qty_i}")
            else:
                for i in range(min(PERP_LEVEL, len(perp_bids))):
                    price_i, qty_i = perp_bids[i]
                    btc_perp.append({"qty": qty_i, "side": "long"})
                    logger.info(f"FUNDING EXTRA LONG lvl={i} qty={qty_i}")

            net_perp = sum(
                p["qty"] if p["side"] == "long" else -p["qty"]
                for p in btc_perp
            )
            logger.info(f"NET_PERP = {net_perp:.4f}")

            perp_profit = compute_funding(net_perp, mood, avg_perp, perp_bids, perp_asks)
            realized_perp_funding_pnl += perp_profit
            perp_profit_this_tick = perp_profit

            logger.info(f"Funding PnL = {perp_profit:.6f}")
            btc_perp = []

        perp_pnl_list.append(perp_profit_this_tick)

        logger.info(
            f"[SUMMARY] spot_PnL={realized_spot_pnl:.2f}, "
            f"perp_PnL={realized_perp_funding_pnl:.2f}"
        )

    # Final summary
    logger.info("========== FINAL RESULTS ==========")
    logger.info(f"BTC_SPOT inventory: {btc_spot}")
    logger.info(f"TOTAL Spot PnL: {realized_spot_pnl}")
    logger.info(f"TOTAL Perp Funding PnL: {realized_perp_funding_pnl}")
    logger.info(f"TOTAL PnL: {realized_spot_pnl + realized_perp_funding_pnl}")

    return spot_avg_list, perp_avg_list, spot_pnl_list, perp_pnl_list
