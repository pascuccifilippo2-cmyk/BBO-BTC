# funding.py

from config import funding_rate

def compute_funding(net_perp, mood, avg_perp, perp_bids, perp_asks):
    unit_payment = funding_rate * avg_perp / 100

    if abs(net_perp) < 1e-12:
        return 0.0

    total_longs_pay = sum(q * unit_payment for (p, q) in perp_bids)
    total_shorts_pay = sum(q * unit_payment for (p, q) in perp_asks)

    if mood == "optimistic":
        if net_perp > 0:
            return -net_perp * unit_payment
        else:
            return abs(net_perp) * (total_longs_pay / 4)
    else:
        if net_perp > 0:
            return abs(net_perp) * (total_shorts_pay / 4)
        else:
            return net_perp * unit_payment

