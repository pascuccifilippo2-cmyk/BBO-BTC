# main.py

from logger import get_logger
from engine import run_simulation
from plots import plot_results

from api.mock_bybit import MockBybit   # your mock implementation
from api.real_bybit import RealBybitAPI


def main():
    logger = get_logger()

    # Choose which API to use:
    USE_REAL_BYBIT = True  # set True to use live Bybit orderbooks

    if USE_REAL_BYBIT:
        api = RealBybitAPI(
            spot_symbol="BTCUSDT",
            perp_symbol="BTCUSDT",
            depth=50,
            testnet=False,
        )
        logger.info("Using RealBybitAPI (live Bybit orderbooks).")
    else:
        api = MockBybit()
        logger.info("Using MockBybit (synthetic orderbooks).")

    spot_avg, perp_avg, spot_pnl, perp_pnl = run_simulation(
        logger,
        api=api
    )

    plot_results(spot_avg, perp_avg, spot_pnl, perp_pnl)

    logger.info("Simulation completed.")


if __name__ == "__main__":
    main()
