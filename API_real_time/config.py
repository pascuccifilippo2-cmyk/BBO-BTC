# config.py

# Simulation duration (in seconds)
SIMULATION_TIME_SECONDS = 60*5    

# How often to update the orderbook (in seconds)
ORDERBOOK_UPDATE_INTERVAL = 0.1       

# How often a funding event occurs (in seconds)
FUNDING_INTERVAL_SECONDS = 30       

#cycles = 100            #total number of cycle
threshold = 17          # spread threshold
funding_rate = 0.01     # % Founding rate
btc_capqty = 1.25        # threshold spot capacity
#cycle_FR= 5             # periodicity founding event


SPOT_BOOK_LEVELS = 10      #levels order book
PERP_BOOK_LEVELS = SPOT_BOOK_LEVELS
CAP_SELL_LEVELS = 3         #levels for spot selling
PERP_LEVEL = 3              # levels for perp trading

