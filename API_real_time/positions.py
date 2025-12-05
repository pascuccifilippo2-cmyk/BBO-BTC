# positions.py

def total_btc_spot(btc_spot):
    return sum(p["qty"] for p in btc_spot)


def sell_spot_at_price(btc_spot, sell_price, sell_qty):
    remaining = sell_qty
    profit = 0.0
    new_positions = []

    btc_spot_sorted = sorted(btc_spot, key=lambda x: x["entry_price"])

    for pos in btc_spot_sorted:
        if remaining <= 0:
            new_positions.append(pos)
            continue

        available = pos["qty"]
        qty_to_sell = min(available, remaining)

        profit += qty_to_sell * (sell_price - pos["entry_price"])
        remaining -= qty_to_sell
        left = available - qty_to_sell

        if left > 1e-12:
            new_positions.append({"qty": left, "entry_price": pos["entry_price"]})

    sold_qty = sell_qty - remaining

    return profit, new_positions, sold_qty

