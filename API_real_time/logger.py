# logger.py

import logging
from logging.handlers import RotatingFileHandler


LOG_FILENAME = "trading_sim.log"


def get_logger():
    """
    Returns a unified logger used across ALL modules (engine, real_bybit, mock_bybit).
    - Console: medium verbosity (no timestamps)
    - File: full debug info with timestamps
    - Rotating file: 5 MB max, keep 3 backups
    """

    logger = logging.getLogger("TradingSimLogger")

    # If already configured, return it
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # ---------------------------
    # FILE HANDLER (detailed log)
    # ---------------------------
    file_handler = RotatingFileHandler(
        LOG_FILENAME,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3
    )
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)

    # ---------------------------
    # CONSOLE HANDLER (cleaner)
    # ---------------------------
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter("%(message)s")  # no timestamps
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(logging.INFO)

    # ---------------------------
    # Attach handlers
    # ---------------------------
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.propagate = False

    logger.info("Unified trading logger initialized.")

    return logger
