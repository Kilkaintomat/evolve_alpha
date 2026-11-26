"""
Configuration settings for pairs trading strategy and backtesting

This unified configuration file contains:
- Strategy parameters for signal generation
- Optimization settings
- Backtest configuration
- All file paths
"""

import optuna
import os

# ============================================================================
# STRATEGY CONFIGURATION
# ============================================================================

# Window settings for optimization and analysis
INITIAL_WINDOW = 100   # Window for parameter optimization
STEP = 30              # Step size for walk-forward
PERFORMANCE_WINDOW = 50  # Window for performance comparison vs Ruonia

# Optuna optimization
OPTUNA_TRIALS = 30

# Pair-level signal generation workers. Keep 1 for the historical sequential
# path; set >1 to compute independent pair walk-forwards in parallel.
SIGNAL_WORKERS = 1

# Suppress Optuna logging
optuna.logging.set_verbosity(optuna.logging.WARNING)

# ============================================================================
# CACHE SETTINGS
# ============================================================================

# Use Cache or recalculate signals?
USE_CACHE = False

# Apply research-upside entry filter in walk-forward strategies?
APPLY_UPSIDE_FILTER = False

# ============================================================================
# PAIRS CONFIGURATION
# ============================================================================

# Define all pairs to process
# PAIRS = [
#     ['LKOH', 'TATN'],
#     ['ROSN', 'TATN'],
#     ['ROSN', 'SIBN'],
#     ['TATN', 'SIBN'],
#     ['LKOH', 'SIBN'],
#     ['GAZP', 'NVTK'],
#     ['SBER', 'MOEX'],
#     ['CHMF', 'NLMK'],
#     ['CHMF', 'TRMK'],
#     ['MAGN', 'NLMK'],
# ]

PAIRS = [
    ['ROSN', 'LKOH'],
    ['LKOH', 'TATN'],
    ['ROSN', 'TATN'],
    ['ROSN', 'SIBN'],
    ['TATN', 'SIBN'],
    ['LKOH', 'SIBN'],
    ['GAZP', 'NVTK'],
    ['SBER', 'VTBR'],
    ['SBER', 'MOEX'],
    ['SBER', 'TCSG'],
    ['SBER', 'SVCB'],
    ['VTBR', 'MOEX'],
    ['VTBR', 'TCSG'],
    ['VTBR', 'SVCB'],
    ['MOEX', 'TCSG'],
    ['MOEX', 'SVCB'],
    ['TCSG', 'SVCB'],
    ['CHMF', 'NLMK'],
    ['CHMF', 'MAGN'],
    # ['CHMF', 'TRMK'],
    ['MAGN', 'NLMK'],
    # ['MAGN', 'TRMK'],
    ['MGNT', 'X5'],
    ['RUAL', 'GMKN'],
]

# ============================================================================
# BACKTEST CONFIGURATION
# ============================================================================

# Initial capital for backtesting
INITIAL_CAPITAL = 1000000.0

# Commission in basis points
COMMISSION_BPS = 3

# RUONIA publication lag in trading days
RUONIA_LAG_DAYS = 1

# Dividend maturity delay in trading days
DIVIDEND_MATURITY_DAYS = 10

# Max absolute net exposure per stock at rebalance
MAX_NET_STOCK_EXPOSURE = 0.40

# Portfolio allocation policy. Keep default equal to the current Pairs baseline.
ALLOCATION_POLICY = 'equal_active'

# Max gross capital weight per active pair before stock exposure netting.
PAIR_WEIGHT_CAP = 0.20

# Inverse-vol risk parity-lite allocation settings.
RISK_PARITY_LOOKBACK = 100
RISK_PARITY_VOL_FLOOR = 1e-4
RISK_PARITY_PAIR_BUDGET = None

# Conditional allocation inspired by Lykov's binary filters model.
LYKOV_SHARPE_LOOKBACK = 100
LYKOV_MIN_OBSERVATIONS = 30
LYKOV_SHARPE_ANNUALIZATION = 252

# Manual market-regime overlay settings.
REGIME_OVERLAY_INVERSE_VOL_PAIR_BUDGET = 0.40
REGIME_OVERLAY_RUONIA_HIGH_THRESHOLD = 13.0
REGIME_OVERLAY_RUONIA_LOW_THRESHOLD = 8.0
REGIME_OVERLAY_TREND_WINDOW = 100
REGIME_OVERLAY_VOLATILITY_WINDOW = 60
REGIME_OVERLAY_TREND_BAND = 0.03

# Upside-entry filter threshold search range
UPSIDE_TARGET_THRESHOLD_MIN = -1.0
UPSIDE_TARGET_THRESHOLD_MAX = 1.0

# ============================================================================
# FILE PATHS
# ============================================================================

# Base directory (directory containing this config file)
BASE_DIR = os.environ['ALPHA_FACTORY_RUN_ROOT']

# Data directories
DATA_DIR = os.environ['ALPHA_FACTORY_DATA_ROOT']           # Raw Excel files
SIGNALS_DIR = os.path.join(BASE_DIR, 'data', 'signals')    # Cached signals (feather files)
RESULTS_DIR = os.path.join(BASE_DIR, 'results')            # Backtest results
UPSIDES_FILE = os.path.join(DATA_DIR, 'upsides.xlsx')
USD_RUB_FILE = os.path.join(DATA_DIR, 'Rtsudcur.csv')
DIVIDENDS_SOURCE_FILE = os.path.join(DATA_DIR, 'divs.txt')
DIVIDENDS_FILE = os.path.join(DATA_DIR, 'dividends.feather')
DIVIDEND_TICKER_MAP_FILE = os.path.join(DATA_DIR, 'dividend_ticker_map.csv')

# Cache directory (for backward compatibility)
CACHE_DIR = SIGNALS_DIR

# Ensure directories exist
# Input directory is read-only to the harness adapter.
os.makedirs(SIGNALS_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    # Strategy settings
    'INITIAL_WINDOW',
    'STEP',
    'PERFORMANCE_WINDOW',
    'OPTUNA_TRIALS',
    'SIGNAL_WORKERS',
    
    # Cache settings
    'USE_CACHE',
    'APPLY_UPSIDE_FILTER',
    
    # Pairs
    'PAIRS',
    
    # Backtest settings
    'INITIAL_CAPITAL',
    'COMMISSION_BPS',
    'RUONIA_LAG_DAYS',
    'DIVIDEND_MATURITY_DAYS',
    'MAX_NET_STOCK_EXPOSURE',
    'ALLOCATION_POLICY',
    'PAIR_WEIGHT_CAP',
    'RISK_PARITY_LOOKBACK',
    'RISK_PARITY_VOL_FLOOR',
    'RISK_PARITY_PAIR_BUDGET',
    'LYKOV_SHARPE_LOOKBACK',
    'LYKOV_MIN_OBSERVATIONS',
    'LYKOV_SHARPE_ANNUALIZATION',
    'REGIME_OVERLAY_INVERSE_VOL_PAIR_BUDGET',
    'REGIME_OVERLAY_RUONIA_HIGH_THRESHOLD',
    'REGIME_OVERLAY_RUONIA_LOW_THRESHOLD',
    'REGIME_OVERLAY_TREND_WINDOW',
    'REGIME_OVERLAY_VOLATILITY_WINDOW',
    'REGIME_OVERLAY_TREND_BAND',
    'UPSIDE_TARGET_THRESHOLD_MIN',
    'UPSIDE_TARGET_THRESHOLD_MAX',
    
    # Paths
    'BASE_DIR',
    'DATA_DIR',
    'SIGNALS_DIR',
    'CACHE_DIR',
    'RESULTS_DIR',
    'UPSIDES_FILE',
    'USD_RUB_FILE',
    'DIVIDENDS_SOURCE_FILE',
    'DIVIDENDS_FILE',
    'DIVIDEND_TICKER_MAP_FILE',
]
