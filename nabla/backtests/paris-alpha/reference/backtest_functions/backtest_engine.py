"""
Backtest Engine Module

Main backtest orchestration including data loading, initialization, and daily loop execution.
This module coordinates all backtest components and runs the full portfolio simulation.
"""

import numpy as np
import pandas as pd
import os
import sys
from pyarrow import feather

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from signal_functions.data_loader import (
    get_market_trading_calendar,
    load_ruonia_data,
    load_imoex_data,
    merge_ruonia_data,
    merge_imoex_data,
)
from signal_functions.cache_utils import build_signal_cache_path, build_signal_cache_path_candidates
from backtest_functions.cash_manager import *
from backtest_functions.portfolio_manager import *


def regenerate_signal_caches(
    pairs_list,
    strategy_type,
    signals_dir=SIGNALS_DIR,
    apply_upside_filter=APPLY_UPSIDE_FILTER,
    commission_bps=COMMISSION_BPS,
    training_commission_bps=None,
    ruonia_lag_days=RUONIA_LAG_DAYS,
    start_date=None,
    end_date=None,
    optuna_trials=OPTUNA_TRIALS,
    signal_workers=SIGNAL_WORKERS,
):
    """Regenerate signal feather files for the requested pairs and strategy."""
    from signal_functions import analyze_strategy_on_all_pairs

    analysis_kwargs = {
        'pairs': pairs_list,
        'strategy_type': strategy_type,
        'signals_dir': signals_dir,
        'commission_bps': commission_bps,
        'training_commission_bps': training_commission_bps,
        'apply_upside_filter': apply_upside_filter,
        'start_date': start_date,
        'end_date': end_date,
        'signal_workers': signal_workers,
    }

    if strategy_type != 'fixed':
        analysis_kwargs.update({
            'ruonia': load_ruonia_data(ruonia_lag_days=ruonia_lag_days).set_index('date'),
            'initial_window': INITIAL_WINDOW,
            'step': STEP,
            'optuna_trials': optuna_trials,
            'performance_window': PERFORMANCE_WINDOW,
        })

    analyze_strategy_on_all_pairs(**analysis_kwargs)


def load_and_merge_pair_data(
    pairs_list,
    strategy_type='fixed',
    signals_dir=SIGNALS_DIR,
    use_cache=True,
    apply_upside_filter=APPLY_UPSIDE_FILTER,
    commission_bps=COMMISSION_BPS,
    training_commission_bps=None,
    ruonia_lag_days=RUONIA_LAG_DAYS,
    start_date=None,
    end_date=None,
    optuna_trials=OPTUNA_TRIALS,
    signal_workers=SIGNAL_WORKERS,
):
    """
    Load pair data from cache and merge into master dataframe.
    
    Args:
        pairs_list: List of (symbol1, symbol2) tuples
        strategy_type: Strategy type - 'fixed', 'wf_pnl', 'wf_pnl_ruonia', 'wf_calmar', 'wf_calmar_ruonia', 'wf_calmar_ruonia_halflife', 'wf_calmar_ruonia_std_hl', 'wf_calmar_ruonia_std_hlvol', 'wf_colleague_b72732df', 'wf_colleague_b72732df_local_wf', or a wf_giga_evo_* mode
        use_cache: Whether to use cached signals
        apply_upside_filter: Whether regenerated walk-forward caches should use the upside entry gate
        signals_dir: Directory with pair signal feather caches
        training_commission_bps: Optional commission used only inside signal optimization/objective
        
    Returns:
        DataFrame: Master dataframe with all pair data
    """
    print(f"Creating comprehensive pivot dataframe for {len(pairs_list)} pairs...")
    print(f"Strategy: {strategy_type}")

    if not use_cache:
        print("USE_CACHE is False: regenerating requested signal caches before backtest load...")
        print(f"Regeneration upside filter: {apply_upside_filter}")
        print(f"Regeneration commission: {commission_bps} bps")
        if training_commission_bps is not None:
            print(f"Signal training commission: {training_commission_bps} bps")
        regenerate_signal_caches(
            pairs_list,
            strategy_type,
            signals_dir=signals_dir,
            apply_upside_filter=apply_upside_filter,
            commission_bps=commission_bps,
            training_commission_bps=training_commission_bps,
            ruonia_lag_days=ruonia_lag_days,
            start_date=start_date,
            end_date=end_date,
            optuna_trials=optuna_trials,
            signal_workers=signal_workers,
        )
    
    master_df = None
    
    for i, pair in enumerate(pairs_list):
        symbol_1, symbol_2 = pair
        pair_name = f"{symbol_1.lower()}_{symbol_2.lower()}"
        
        print(f"Processing {i+1}/{len(pairs_list)}: {symbol_1}/{symbol_2}")
        
        try:
            # Load signals from feather file based on strategy type
            signal_file_candidates = build_signal_cache_path_candidates(
                signals_dir,
                symbol_1,
                symbol_2,
                strategy_type,
                apply_upside_filter=apply_upside_filter,
            )
            signal_file = next((path for path in signal_file_candidates if os.path.exists(path)), None)

            if signal_file is None:
                raise FileNotFoundError(
                    f"Signal file not found. Tried: {signal_file_candidates}. "
                    f"Generate signals first or rerun backtest with USE_CACHE=False."
                )
            
            df_pair = feather.read_feather(signal_file)
            if 'date' in df_pair.columns:
                df_pair = df_pair.set_index('date')
            
            df_pair = df_pair.reset_index()
            
            # Create unique column names
            pair_columns = {
                'date': 'date',
                f'symbol_1_price': f'{pair_name}_symbol1_price',
                f'symbol_2_price': f'{pair_name}_symbol2_price', 
                f'signal_prev': f'{pair_name}_signal',
                f'symbol_1_dividend': f'{pair_name}_symbol1_dividend',
                f'symbol_2_dividend': f'{pair_name}_symbol2_dividend'
            }

            optional_pair_columns = {
                f'symbol_1_split_ratio': f'{pair_name}_symbol1_split_ratio',
                f'symbol_2_split_ratio': f'{pair_name}_symbol2_split_ratio',
                f'mr_signal_raw_prev': f'{pair_name}_mr_signal_raw',
                f'signal_pre_upside_prev': f'{pair_name}_signal_pre_upside',
                f'upside_entry_gate_prev': f'{pair_name}_upside_entry_gate',
                f'upside_target_prev': f'{pair_name}_upside_target',
                f'upside_threshold_prev': f'{pair_name}_upside_threshold',
                f'forecast_long_available_prev': f'{pair_name}_forecast_long_available',
                f'forecast_short_available_prev': f'{pair_name}_forecast_short_available'
            }

            for source_col, target_col in optional_pair_columns.items():
                if source_col in df_pair.columns:
                    pair_columns[source_col] = target_col
            
            df_pair_subset = df_pair[list(pair_columns.keys())].copy()
            df_pair_subset = df_pair_subset.rename(columns=pair_columns)
            
            # Fill NaN prices - but don't create artificial data at edges
            price_cols = [f'{pair_name}_symbol1_price', f'{pair_name}_symbol2_price']
            for col in price_cols:
                if col in df_pair_subset.columns:
                    # Only forward fill within the existing data range
                    df_pair_subset[col] = df_pair_subset[col].ffill()
            
            if master_df is None:
                master_df = df_pair_subset
            else:
                master_df = pd.merge(master_df, df_pair_subset, on='date', how='outer')
            
        except Exception as e:
            print(f"Error processing {symbol_1}/{symbol_2}: {str(e)}")
    
    # Sort by date to ensure proper order
    if master_df is not None:
        master_df = master_df.sort_values('date').reset_index(drop=True)
        market_trading_calendar = get_market_trading_calendar()
        before_filter_rows = len(master_df)
        master_df['date'] = pd.to_datetime(master_df['date'], errors='coerce').dt.normalize()
        master_df = master_df[master_df['date'].isin(market_trading_calendar)].reset_index(drop=True)
        removed_rows = before_filter_rows - len(master_df)
        if removed_rows > 0:
            print(f"Filtered {removed_rows} non-trading market-calendar rows from backtest timeline")
    
    return master_df


def get_common_date_range_with_prices(master_df, pair_names):
    """
    Find the common date range where all pairs have non-NaN prices.
    
    Args:
        master_df: Master dataframe
        pair_names: List of pair names
        
    Returns:
        DataFrame: Filtered dataframe with common date range
    """
    # Find valid date ranges for each pair
    valid_date_masks = []
    
    for pair_name in pair_names:
        price1_col = f'{pair_name}_symbol1_price'
        price2_col = f'{pair_name}_symbol2_price'
        
        if price1_col in master_df.columns and price2_col in master_df.columns:
            # Create mask for dates where both prices are available
            price_mask = (master_df[price1_col].notna()) & (master_df[price2_col].notna())
            valid_date_masks.append(price_mask)
        else:
            # If pair columns don't exist, create a mask of all False
            valid_date_masks.append(pd.Series([False] * len(master_df), index=master_df.index))
    
    if not valid_date_masks:
        return master_df
    
    # Combine all masks - we need dates where ALL pairs have prices
    combined_mask = valid_date_masks[0]
    for mask in valid_date_masks[1:]:
        combined_mask = combined_mask & mask
    
    # Find the continuous date range
    valid_indices = combined_mask[combined_mask].index
    if len(valid_indices) == 0:
        print("Warning: No common dates with valid prices found!")
        return master_df
    
    start_idx = valid_indices[0]
    end_idx = valid_indices[-1]
    
    print(f"Common date range with prices: indices {start_idx} to {end_idx}")
    print(f"Date range: {master_df.loc[start_idx, 'date']} to {master_df.loc[end_idx, 'date']}")
    print(f"Reduced from {len(master_df)} to {len(valid_indices)} rows")
    
    # Filter to common range
    master_df_common = master_df.loc[start_idx:end_idx].copy().reset_index(drop=True)
    
    return master_df_common


def initialize_dataframe_columns(master_df, pair_names):
    """
    Initialize all required columns in dataframe.
    
    Args:
        master_df: Master dataframe
        pair_names: List of pair names
        
    Returns:
        DataFrame: Dataframe with initialized columns
    """
    # Create a copy to avoid fragmentation
    master_df = master_df.copy()
    
    # Create a dictionary of all columns to add (only if they don't exist)
    new_columns_data = {}
    
    # Basic tracking columns
    basic_columns = {
        'capital': INITIAL_CAPITAL,
        'capital_mtm': INITIAL_CAPITAL,
        'active_signals_count': 0,
        'signals_changed': False,
        'effective_invested_share': 0.0,
        'gross_pair_weight_before_netting': 0.0,
        'freed_share_from_netting': 0.0,
        'conflicted_stocks_count': 0,
        'conflicted_stocks': '',
        'max_abs_net_stock_exposure': 0.0,
        'net_exposure_breach_count': 0,
        'net_exposure_breach_stocks': '',
        'regime_overlay_selected_policy': '',
        'regime_overlay_selection_reason': '',
        'regime_overlay_ruonia_regime': '',
        'regime_overlay_imoex_trend_regime': '',
        'regime_overlay_imoex_vol_regime': '',
        'regime_overlay_active_count_regime': '',
        'ruonia_1_weight': 1.0,
        'ruonia_2_weight': 0.0,
        'ruonia_1_position': 0.0,
        'ruonia_2_position': 0.0,
        'daily_ruonia_1_return': 0.0,
        'daily_ruonia_2_return': 0.0,
        'ruonia_1_daily_income': 0.0,
        'ruonia_2_daily_income': 0.0,
        'daily_commission': 0.0,
        'total_dividend_pending': 0.0,
        'ruonia_income_today': 0.0,
        'dividend_income_today': 0.0,
        'pair_income_today': 0.0,
        'total_income_today': 0.0,
        'total_commission_paid': 0.0,
        'portfolio_value': 0.0,
        'ruonia_1_baseline': 0.0,
        'capital_end': 0.0
    }
    
    # Add basic columns only if they don't exist
    for col_name, default_value in basic_columns.items():
        if col_name not in master_df.columns:
            new_columns_data[col_name] = default_value
    
    # Pair-specific columns
    for pair_name in pair_names:
        pair_columns = {
            f'{pair_name}_weight': 0.0,
            f'{pair_name}_position': 0.0,
            f'{pair_name}_accumulated': 0.0,
            f'{pair_name}_daily_pnl': 0.0,
            f'{pair_name}_symbol1_dividend_pending': 0.0,
            f'{pair_name}_symbol2_dividend_pending': 0.0,
            f'{pair_name}_symbol1_amount': 0.0,
            f'{pair_name}_symbol2_amount': 0.0,
            f'{pair_name}_daily_commission': 0.0,
            f'{pair_name}_total_realized_pnl': 0.0,
            f'{pair_name}_total_commission': 0.0,
            f'{pair_name}_total_dividends': 0.0,
            f'{pair_name}_cumulative_realized_pnl': 0.0,
            f'{pair_name}_cumulative_commission': 0.0,
            f'{pair_name}_cumulative_dividends': 0.0,
            f'{pair_name}_cumulative_net_pnl': 0.0,
            f'{pair_name}_cumulative_total_income': 0.0
        }
        
        for col_name, default_value in pair_columns.items():
            if col_name not in master_df.columns:
                new_columns_data[col_name] = default_value
    
    # Add all new columns at once using assignment
    if new_columns_data:
        # Create a temporary DataFrame with the new columns
        temp_df = pd.DataFrame(new_columns_data, index=master_df.index)
        # Use join to add all columns at once
        master_df = master_df.join(temp_df)
    
    print(f"✓ Initialized {len(new_columns_data)} tracking columns")
    
    return master_df


def initialize_tracking_variables(pair_names):
    """
    Initialize all tracking dictionaries and variables.
    
    Args:
        pair_names: List of pair names
        
    Returns:
        dict: Tracking variables dictionary
    """
    # Pair tracking
    pair_accumulated = {pair_name: 0.0 for pair_name in pair_names}
    pair_entry_amounts = {
        pair_name: {
            'amount1': 0.0,
            'amount2': 0.0,
            'entry_price1': 0.0,
            'entry_price2': 0.0,
        }
        for pair_name in pair_names
    }
    pair_positions = {pair_name: 0.0 for pair_name in pair_names}
    pair_weights = {pair_name: 0.0 for pair_name in pair_names}
    pair_leg_scalers = {pair_name: {'symbol1': 1.0, 'symbol2': 1.0} for pair_name in pair_names}
    
    # Previous amounts tracking for commission calculation
    pair_prev_amounts = {pair_name: {'amount1': 0.0, 'amount2': 0.0} for pair_name in pair_names}
    
    # Commission tracking
    pair_commission_cumulative = {pair_name: 0.0 for pair_name in pair_names}
    pair_daily_commission = {pair_name: 0.0 for pair_name in pair_names}
    
    # Performance tracking dictionaries
    pair_total_realized_pnl = {pair_name: 0.0 for pair_name in pair_names}
    pair_total_commission = {pair_name: 0.0 for pair_name in pair_names}
    pair_total_dividends = {pair_name: 0.0 for pair_name in pair_names}
    
    # Dividend tracking
    dividend_queue = []
    
    # Basic tracking variables
    tracking_vars = {
        'current_capital': INITIAL_CAPITAL,
        'prev_signals': {},
        'prev_weights': pair_weights.copy(),
        'prev_leg_scalers': pair_leg_scalers.copy(),
        'active_leg_scalers': pair_leg_scalers.copy(),
        'conflicted_stocks': [],
        
        # Previous amounts for commission calculation
        'pair_prev_amounts': pair_prev_amounts,
        
        # RUONIA tracking
        'ruonia_1_position': 0.0,
        'ruonia_2_position': 0.0,
        'prev_ruonia_1_baseline': INITIAL_CAPITAL,
        
        # Commission tracking
        'total_commission_paid': 0.0,
        'daily_commission_total': 0.0,
        'pair_commission_cumulative': pair_commission_cumulative,
        'pair_daily_commission': pair_daily_commission,
        
        # Performance tracking
        'pair_total_realized_pnl': pair_total_realized_pnl,
        'pair_total_commission': pair_total_commission,
        'pair_total_dividends': pair_total_dividends,
        
        # Income tracking
        'total_ruonia_income': 0.0,
        'total_dividend_income': 0.0,
        'total_pair_income': 0.0,
        
        'pair_accumulated': pair_accumulated,
        'pair_entry_amounts': pair_entry_amounts,
        'pair_positions': pair_positions,
        'dividend_queue': dividend_queue
    }
    
    return tracking_vars


def ensure_required_columns(master_df):
    """
    Ensure all required columns for metrics calculation exist.
    
    Args:
        master_df: Master dataframe
    """
    # Ensure ruonia_1_daily_return exists
    if 'ruonia_1_daily_return' not in master_df.columns and 'ruonia_value' in master_df.columns:
        print("Creating ruonia_1_daily_return from ruonia_value...")
        master_df['ruonia_1_daily_return'] = (master_df['ruonia_value'] - 1) / 365 / 100

    if 'calendar_days_since_prev' not in master_df.columns and 'date' in master_df.columns:
        date_series = pd.to_datetime(master_df['date'], errors='coerce')
        day_gaps = date_series.diff().dt.days.fillna(1).clip(lower=1)
        master_df['calendar_days_since_prev'] = day_gaps.astype(int)

    if (
        'ruonia_1_period_return' not in master_df.columns
        and 'ruonia_1_daily_return' in master_df.columns
        and 'calendar_days_since_prev' in master_df.columns
    ):
        master_df['ruonia_1_period_return'] = (
            master_df['ruonia_1_daily_return'] * master_df['calendar_days_since_prev']
        )
    
    # Check IMOEX data
    if 'imoex_value' in master_df.columns:
        imoex_nan = master_df['imoex_value'].isna().sum()
        if imoex_nan > 0:
            print(f"Warning: {imoex_nan} NaN values in IMOEX data")
        else:
            print("✓ IMOEX data is ready for beta calculation")


def check_data_availability(master_df):
    """
    Check what data is available in the dataframe.
    
    Args:
        master_df: Master dataframe
    """
    print(f"\nTotal rows: {len(master_df)}")
    
    # Check key columns
    key_columns = ['portfolio_value', 'ruonia_1_daily_return', 'ruonia_1_period_return', 'imoex_value', 'ruonia_value']
    for col in key_columns:
        if col in master_df.columns:
            non_na = master_df[col].notna().sum()
            print(f"  {col}: {non_na}/{len(master_df)} non-NaN values")
        else:
            print(f"  {col}: COLUMN MISSING")
    
    # Check date range
    if 'date' in master_df.columns:
        print(f"  Date range: {master_df['date'].min()} to {master_df['date'].max()}")


def reorganize_dataframe_columns(master_df, pair_names):
    """
    Reorganize columns in logical order while preserving important columns.
    
    Args:
        master_df: Master dataframe
        pair_names: List of pair names
        
    Returns:
        DataFrame: Reorganized dataframe
    """
    columns_order = [
        'date', 'capital', 'capital_mtm', 'capital_end', 'portfolio_value', 'ruonia_1_baseline',
        'active_signals_count', 'signals_changed',
        'effective_invested_share', 'gross_pair_weight_before_netting',
        'freed_share_from_netting', 'conflicted_stocks_count', 'conflicted_stocks',
        'max_abs_net_stock_exposure', 'net_exposure_breach_count', 'net_exposure_breach_stocks',
        'ruonia_value', 'total_dividend_pending',
        'daily_commission',
        'ruonia_1_weight', 'ruonia_1_position', 'daily_ruonia_1_return',
        'ruonia_1_period_return', 'ruonia_1_daily_income',
        'ruonia_2_weight', 'ruonia_2_position', 'daily_ruonia_2_return',
        'ruonia_2_period_return', 'ruonia_2_daily_income',
        'calendar_days_since_prev'
    ]
    
    # Add IMOEX and RUONIA columns if they exist
    if 'imoex_value' in master_df.columns:
        columns_order.append('imoex_value')
    
    if 'ruonia_1_daily_return' in master_df.columns:
        columns_order.append('ruonia_1_daily_return')

    if 'ruonia_1_period_return' in master_df.columns:
        columns_order.append('ruonia_1_period_return')
    
    # Add pair columns in organized groups
    for pair_name in pair_names:
        pair_columns = [col for col in master_df.columns if col.startswith(pair_name)]
        
        # Group by type - make groups mutually exclusive
        signal_cols = [col for col in pair_columns if '_signal' in col]
        weight_cols = [col for col in pair_columns if '_weight' in col]
        position_cols = [col for col in pair_columns if '_position' in col]
        accumulated_cols = [col for col in pair_columns if '_accumulated' in col and 'cumulative' not in col]
        commission_cols = [col for col in pair_columns if 'daily_commission' in col]
        price_cols = [col for col in pair_columns if '_price' in col and 'dividend' not in col]
        amount_cols = [col for col in pair_columns if '_amount' in col]
        dividend_cols = [col for col in pair_columns if '_dividend' in col and 'pending' not in col and 'cumulative' not in col]
        dividend_pending_cols = [col for col in pair_columns if 'dividend_pending' in col]
        cumulative_cols = [col for col in pair_columns if 'cumulative' in col]
        
        columns_order.extend(signal_cols + weight_cols + position_cols +  
                           accumulated_cols + commission_cols + price_cols + amount_cols + 
                           dividend_cols + dividend_pending_cols + cumulative_cols)
    
    # Only include columns that actually exist in the dataframe
    existing_columns = [col for col in columns_order if col in master_df.columns]
    
    # Add any missing columns (especially IMOEX)
    all_columns = set(master_df.columns)
    missing_columns = all_columns - set(existing_columns)
    
    # Add missing columns to the end, exclude system columns
    system_columns = ['index', 'level_0']
    for col in missing_columns:
        if col not in system_columns:
            existing_columns.append(col)
    
    # Remove any duplicates
    existing_columns = list(dict.fromkeys(existing_columns))
    
    return master_df[existing_columns]


def preserve_important_columns(master_df):
    """
    Ensure important columns for metrics are preserved.
    
    Args:
        master_df: Master dataframe
        
    Returns:
        DataFrame: Dataframe with preserved columns
    """
    important_columns = ['imoex_value', 'ruonia_1_daily_return', 'ruonia_value']
    
    # Check which important columns exist
    existing_important = [col for col in important_columns if col in master_df.columns]
    
    if existing_important:
        print(f"Preserving important columns: {existing_important}")
    
    return master_df


def save_and_summarize_results(
    master_df,
    output_filename,
    dividend_queue,
    pair_names,
    strategy_type,
    use_cache,
    apply_upside_filter,
    commission_bps,
    ruonia_lag_days,
    dividend_maturity_days,
    allocation_policy,
    risk_parity_lookback,
    risk_parity_vol_floor,
    risk_parity_pair_budget,
    lykov_sharpe_lookback,
    lykov_min_observations,
    lykov_sharpe_annualization,
    regime_overlay_inverse_vol_pair_budget,
    regime_overlay_ruonia_high_threshold,
    regime_overlay_ruonia_low_threshold,
    regime_overlay_trend_window,
    regime_overlay_volatility_window,
    regime_overlay_trend_band,
    pair_weight_cap,
):
    """
    Save results to Excel and print summary statistics.
    
    Args:
        master_df: Master dataframe with results
        output_filename: Output Excel filename
        dividend_queue: Pending dividends queue
        pair_names: List of pair names
    """
    # Defragment and save
    master_df = master_df.copy()
    master_df['strategy_type'] = strategy_type
    master_df['use_cache'] = bool(use_cache)
    master_df['apply_upside_filter'] = bool(apply_upside_filter)
    master_df['commission_bps'] = float(commission_bps)
    master_df['ruonia_lag_days'] = int(ruonia_lag_days)
    master_df['dividend_maturity_days'] = int(dividend_maturity_days)
    master_df['allocation_policy'] = allocation_policy
    master_df['risk_parity_lookback'] = int(risk_parity_lookback)
    master_df['risk_parity_vol_floor'] = float(risk_parity_vol_floor)
    master_df['risk_parity_pair_budget'] = np.nan if risk_parity_pair_budget is None else float(risk_parity_pair_budget)
    master_df['lykov_sharpe_lookback'] = int(lykov_sharpe_lookback)
    master_df['lykov_min_observations'] = int(lykov_min_observations)
    master_df['lykov_sharpe_annualization'] = float(lykov_sharpe_annualization)
    master_df['regime_overlay_inverse_vol_pair_budget'] = float(regime_overlay_inverse_vol_pair_budget)
    master_df['regime_overlay_ruonia_high_threshold'] = float(regime_overlay_ruonia_high_threshold)
    master_df['regime_overlay_ruonia_low_threshold'] = float(regime_overlay_ruonia_low_threshold)
    master_df['regime_overlay_trend_window'] = int(regime_overlay_trend_window)
    master_df['regime_overlay_volatility_window'] = int(regime_overlay_volatility_window)
    master_df['regime_overlay_trend_band'] = float(regime_overlay_trend_band)
    master_df['pair_weight_cap'] = float(pair_weight_cap)
    
    # Construct full path using RESULTS_DIR
    output_path = os.path.join(RESULTS_DIR, output_filename)
    master_df.to_excel(output_path, index=False)
    print(f"✓ Saved {len(master_df)} rows to {output_path}")
    
    # Print dividend summary
    total_dividends_processed = sum(item[1] for item in dividend_queue)
    print(f"✓ Dividend processing: {len(dividend_queue)} pending dividends totaling {total_dividends_processed:.2f} rubles")
    
    # Print breakdown by pair
    for pair_name in pair_names:
        symbol1_pending = master_df[f'{pair_name}_symbol1_dividend_pending'].iloc[-1]
        symbol2_pending = master_df[f'{pair_name}_symbol2_dividend_pending'].iloc[-1]
        if symbol1_pending != 0 or symbol2_pending != 0:
            print(f"  {pair_name}: symbol1={symbol1_pending:.2f}, symbol2={symbol2_pending:.2f}")


def calculate_portfolio_value(master_df, date_idx, current_capital, pair_names, signals_changed):
    """
    Calculate daily mark-to-market liquidation value.

    The same value is also exposed through `capital_mtm` as an explicit
    analytical column without changing the accounting capital used by the
    rebalance path.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        current_capital: Current capital
        pair_names: List of pair names
        signals_changed: Whether signals changed today
        
    Returns:
        float: Daily mark-to-market portfolio value
    """
    if signals_changed and date_idx > 0:
        # On rebalance day, portfolio value = capital (since P&L was just realized)
        return current_capital
    else:
        # On non-rebalance days, add accumulated P&L from active pairs
        total_accumulated_pnl = 0.0
        for pair_name in pair_names:
            total_accumulated_pnl += master_df.loc[date_idx, f'{pair_name}_accumulated']
        return current_capital + total_accumulated_pnl


def run_backtest(
    pairs_list,
    strategy_type='fixed',
    output_filename='backtest_results.xlsx',
    max_net_stock_exposure=MAX_NET_STOCK_EXPOSURE,
    allocation_policy=ALLOCATION_POLICY,
    risk_parity_lookback=RISK_PARITY_LOOKBACK,
    risk_parity_vol_floor=RISK_PARITY_VOL_FLOOR,
    risk_parity_pair_budget=RISK_PARITY_PAIR_BUDGET,
    lykov_sharpe_lookback=LYKOV_SHARPE_LOOKBACK,
    lykov_min_observations=LYKOV_MIN_OBSERVATIONS,
    lykov_sharpe_annualization=LYKOV_SHARPE_ANNUALIZATION,
    regime_overlay_inverse_vol_pair_budget=REGIME_OVERLAY_INVERSE_VOL_PAIR_BUDGET,
    regime_overlay_ruonia_high_threshold=REGIME_OVERLAY_RUONIA_HIGH_THRESHOLD,
    regime_overlay_ruonia_low_threshold=REGIME_OVERLAY_RUONIA_LOW_THRESHOLD,
    regime_overlay_trend_window=REGIME_OVERLAY_TREND_WINDOW,
    regime_overlay_volatility_window=REGIME_OVERLAY_VOLATILITY_WINDOW,
    regime_overlay_trend_band=REGIME_OVERLAY_TREND_BAND,
    pair_weight_cap=PAIR_WEIGHT_CAP,
    use_cache=USE_CACHE,
    apply_upside_filter=APPLY_UPSIDE_FILTER,
    signals_dir=SIGNALS_DIR,
    commission_bps=COMMISSION_BPS,
    training_commission_bps=None,
    ruonia_lag_days=RUONIA_LAG_DAYS,
    dividend_maturity_days=DIVIDEND_MATURITY_DAYS,
    start_date=None,
    end_date=None,
    optuna_trials=OPTUNA_TRIALS,
    signal_workers=SIGNAL_WORKERS,
):
    """
    Main backtest orchestration function.
    
    Loads data, initializes tracking, runs daily loop, and saves results.
    
    Args:
        pairs_list: List of (symbol1, symbol2) tuples
        strategy_type: Strategy type - 'fixed', 'wf_pnl', 'wf_pnl_ruonia', 'wf_calmar', 'wf_calmar_ruonia', 'wf_calmar_ruonia_halflife', 'wf_calmar_ruonia_std_hl', 'wf_calmar_ruonia_std_hlvol', 'wf_colleague_b72732df', or a wf_giga_evo_* mode
        output_filename: Output Excel filename
        allocation_policy: Portfolio allocator - 'equal_active', 'inverse_vol', 'lykov_binary_filter', or 'regime_overlay'
        use_cache: If True, reuse existing feather signal caches; if False, regenerate them first
        apply_upside_filter: If True, regenerate walk-forward caches with the upside entry gate enabled
        signals_dir: Directory for pair signal feather caches. Defaults to the canonical `data/signals`.
        training_commission_bps: Optional commission used only during signal optimization.
        optuna_trials: Number of Optuna trials per walk-forward window when regenerating signals.
        signal_workers: Pair-level worker count used only when use_cache=False
            regenerates signal caches. 1 keeps the historical sequential path.
        
    Returns:
        DataFrame: Master dataframe with backtest results
    """
    print("=" * 80)
    print("BACKTEST EXECUTION")
    print(f"Strategy: {strategy_type}")
    print(f"Use cache: {use_cache}")
    print(f"Signals dir: {signals_dir}")
    print(f"Apply upside filter: {apply_upside_filter}")
    print(f"Commission: {commission_bps} bps")
    if training_commission_bps is not None:
        print(f"Signal training commission: {training_commission_bps} bps")
    print(f"RUONIA lag: {ruonia_lag_days} trading days")
    print(f"Dividend maturity: {dividend_maturity_days} trading days")
    print(f"Allocation policy: {allocation_policy}")
    print(f"Pair weight cap: {pair_weight_cap:.2%}")
    if not use_cache:
        print(f"Signal workers: {signal_workers}")
        print(f"Optuna trials: {optuna_trials}")
    if str(allocation_policy).strip().lower() == 'inverse_vol':
        print(f"Risk parity lookback: {risk_parity_lookback} trading days")
        print(f"Risk parity vol floor: {risk_parity_vol_floor}")
        print(f"Risk parity pair budget: {risk_parity_pair_budget if risk_parity_pair_budget is not None else 'active_count * cap'}")
    if str(allocation_policy).strip().lower() == 'lykov_binary_filter':
        print(f"Lykov Sharpe lookback: {lykov_sharpe_lookback} trading days")
        print(f"Lykov minimum observations: {lykov_min_observations}")
        print(f"Lykov Sharpe annualization: {lykov_sharpe_annualization}")
    if str(allocation_policy).strip().lower() == 'regime_overlay':
        print(f"Regime overlay inverse-vol pair budget: {regime_overlay_inverse_vol_pair_budget:.2%}")
        print(f"Regime overlay RUONIA thresholds: low<{regime_overlay_ruonia_low_threshold}, high>={regime_overlay_ruonia_high_threshold}")
        print(f"Regime overlay IMOEX trend window/band: {regime_overlay_trend_window} / {regime_overlay_trend_band:.2%}")
        print(f"Regime overlay IMOEX volatility window: {regime_overlay_volatility_window}")
    if start_date is not None or end_date is not None:
        print(f"Date filter: {start_date or 'start'} to {end_date or 'end'}")
    print("=" * 80)
    
    # 1. Load and prepare data
    master_df = load_and_merge_pair_data(
        pairs_list,
        strategy_type=strategy_type,
        signals_dir=signals_dir,
        use_cache=use_cache,
        apply_upside_filter=apply_upside_filter,
        commission_bps=commission_bps,
        training_commission_bps=training_commission_bps,
        ruonia_lag_days=ruonia_lag_days,
        start_date=start_date,
        end_date=end_date,
        optuna_trials=optuna_trials,
        signal_workers=signal_workers,
    )
    
    ruonia = load_ruonia_data(ruonia_lag_days=ruonia_lag_days)
    master_df = merge_ruonia_data(master_df, ruonia)
    
    # Load and merge IMOEX data for beta calculation
    imoex_data = load_imoex_data()
    master_df = merge_imoex_data(master_df, imoex_data)
    
    if master_df is None:
        return None
    
    # 2. Get pair names
    pair_names = [f"{pair[0].lower()}_{pair[1].lower()}" for pair in pairs_list]
    
    # 3. Keep full merged timeline and allow pairs to become live when data appears
    if len(master_df) == 0:
        print("Error: No valid data after merge!")
        return None

    print("Using dynamic pair universe across full merged timeline")
    print(f"Date range: {master_df['date'].min()} to {master_df['date'].max()}")

    # 4. Clean remaining NaN values
    print("Cleaning merged data with dynamic pair activation...")
    
    for pair_name in pair_names:
        price_cols = [f'{pair_name}_symbol1_price', f'{pair_name}_symbol2_price']
        for col in price_cols:
            if col in master_df.columns:
                # Keep pre-listing history as NaN; pair is inactive until prices exist.
                master_df[col] = master_df[col].ffill()
        
        dividend_cols = [f'{pair_name}_symbol1_dividend', f'{pair_name}_symbol2_dividend']
        for col in dividend_cols:
            if col in master_df.columns:
                master_df[col] = master_df[col].fillna(0)

        split_cols = [f'{pair_name}_symbol1_split_ratio', f'{pair_name}_symbol2_split_ratio']
        for col in split_cols:
            if col in master_df.columns:
                master_df[col] = master_df[col].fillna(1.0)
        
        signal_col = f'{pair_name}_signal'
        if signal_col in master_df.columns:
            master_df[signal_col] = master_df[signal_col].fillna(0)
    
    # Fill IMOEX data if available
    if 'imoex_value' in master_df.columns:
        master_df['imoex_value'] = master_df['imoex_value'].ffill().bfill()
        print(f"IMOEX data: {master_df['imoex_value'].notna().sum()} valid rows")
    
    # Ensure required columns exist
    ensure_required_columns(master_df)
    
    print("\nDATA AVAILABILITY CHECK (BEFORE BACKTEST):")
    check_data_availability(master_df)
    
    # 5. Initialize
    master_df = initialize_dataframe_columns(master_df, pair_names)
    master_df['capital_end'] = master_df['capital'].copy()
    tracking_vars = initialize_tracking_variables(pair_names)
    
    print(f"\n{'=' * 80}")
    print("RUNNING BACKTEST SIMULATION")
    print(f"{'=' * 80}\n")
    
    # 6. Main processing loop
    for date_idx in range(len(master_df)):
        # Reset commission columns
        master_df.loc[date_idx, 'daily_commission'] = 0.0
        for pair_name in pair_names:
            master_df.loc[date_idx, f'{pair_name}_daily_commission'] = 0.0

        date = master_df.loc[date_idx, 'date']
        ruonia_value = master_df.loc[date_idx, 'ruonia_value']
        calendar_days = 1
        if date_idx > 0:
            prev_date = pd.to_datetime(master_df.loc[date_idx - 1, 'date'], errors='coerce')
            current_date = pd.to_datetime(date, errors='coerce')
            if pd.notna(prev_date) and pd.notna(current_date):
                calendar_days = max((current_date - prev_date).days, 1)

        # Skip if essential data is missing
        if pd.isna(ruonia_value):
            print(f"Warning: Missing RUONIA value on date {date}, skipping day")
            continue

        # Initialize capital columns
        master_df.loc[date_idx, 'capital'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'capital_mtm'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'total_commission_paid'] = tracking_vars['total_commission_paid']

        # Calculate RUONIA returns and baseline
        daily_ruonia_1_return, daily_ruonia_2_return = calculate_ruonia_returns(ruonia_value)
        ruonia_1_period_return = calculate_ruonia_period_return(daily_ruonia_1_return, calendar_days)
        ruonia_2_period_return = calculate_ruonia_period_return(daily_ruonia_2_return, calendar_days)
        ruonia_1_daily_income = 0.0
        ruonia_2_daily_income = 0.0
        update_ruonia_returns_in_dataframe(
            master_df,
            date_idx,
            daily_ruonia_1_return,
            daily_ruonia_2_return,
            ruonia_1_period_return,
            ruonia_2_period_return,
            calendar_days,
        )

        prev_baseline = tracking_vars.get('prev_ruonia_1_baseline', INITIAL_CAPITAL)
        ruonia_1_baseline = calculate_ruonia_1_baseline(
            master_df,
            date_idx,
            prev_baseline,
            daily_ruonia_1_return,
            calendar_days=calendar_days,
        )
        master_df.loc[date_idx, 'ruonia_1_baseline'] = ruonia_1_baseline
        tracking_vars['prev_ruonia_1_baseline'] = ruonia_1_baseline

        # Apply current-row RUONIA accrual using the known shifted fixing.
        if date_idx > 0:
            ruonia_income_today = 0.0
            if tracking_vars['ruonia_1_position'] != 0.0 or tracking_vars['ruonia_2_position'] != 0.0:
                ruonia_1_daily_income, ruonia_2_daily_income = calculate_ruonia_income(
                    tracking_vars['ruonia_1_position'],
                    tracking_vars['ruonia_2_position'],
                    daily_ruonia_1_return,
                    daily_ruonia_2_return,
                    calendar_days=calendar_days,
                )
                ruonia_income_today = ruonia_1_daily_income + ruonia_2_daily_income
                tracking_vars['ruonia_1_position'] += ruonia_1_daily_income
                tracking_vars['ruonia_2_position'] += ruonia_2_daily_income
                tracking_vars['current_capital'] += ruonia_income_today
                tracking_vars['total_ruonia_income'] += ruonia_income_today

            master_df.loc[date_idx, 'ruonia_income_today'] = ruonia_income_today
            master_df.loc[date_idx, 'total_income_today'] += ruonia_income_today

        master_df.loc[date_idx, 'capital'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'capital_mtm'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']

        # Count active signals and detect changes
        signals_changed, current_signals, active_count = count_active_signals_and_detect_changes(
            master_df, date_idx, pair_names, tracking_vars['prev_signals']
        )

        # Apply split adjustments to open amounts before P&L/commission logic.
        apply_split_adjustments_to_open_amounts(
            master_df,
            date_idx,
            pair_names,
            tracking_vars['prev_signals'],
            tracking_vars['pair_entry_amounts']
        )

        # Dividend entitlement is based on positions already held into the ex-dividend gap,
        # before any same-day signal changes or rebalance trades are applied.
        current_pending_total = master_df.loc[date_idx, 'total_dividend_pending']
        tracking_vars['dividend_queue'], current_pending_total = detect_new_dividends(
            master_df, date_idx, pair_names, tracking_vars['pair_entry_amounts'],
            tracking_vars['dividend_queue'], current_pending_total,
            signal_values=tracking_vars['prev_signals'],
        )
        master_df.loc[date_idx, 'total_dividend_pending'] = current_pending_total

        # Validate active_count
        if pd.isna(active_count) or active_count < 0:
            active_count = 0
            master_df.loc[date_idx, 'active_signals_count'] = 0
            
        # Process all pairs
        effective_invested_share, gross_pair_weight = process_all_pairs(
            master_df, date_idx, pair_names, tracking_vars['current_capital'], 
            active_count, signals_changed, tracking_vars['prev_signals'],
            current_signals,
            tracking_vars['pair_entry_amounts'], tracking_vars['pair_positions'], tracking_vars,
            max_net_stock_exposure,
            allocation_policy=allocation_policy,
            risk_parity_lookback=risk_parity_lookback,
            risk_parity_vol_floor=risk_parity_vol_floor,
            risk_parity_pair_budget=risk_parity_pair_budget,
            lykov_sharpe_lookback=lykov_sharpe_lookback,
            lykov_min_observations=lykov_min_observations,
            lykov_sharpe_annualization=lykov_sharpe_annualization,
            regime_overlay_inverse_vol_pair_budget=regime_overlay_inverse_vol_pair_budget,
            regime_overlay_ruonia_high_threshold=regime_overlay_ruonia_high_threshold,
            regime_overlay_ruonia_low_threshold=regime_overlay_ruonia_low_threshold,
            regime_overlay_trend_window=regime_overlay_trend_window,
            regime_overlay_volatility_window=regime_overlay_volatility_window,
            regime_overlay_trend_band=regime_overlay_trend_band,
            max_pair_weight=pair_weight_cap,
        )

        # Diagnostics for post-netting invested share and conflict impact
        conflicted_stocks = tracking_vars.get('conflicted_stocks', []) if signals_changed else []
        freed_share = max(0.0, float(gross_pair_weight) - float(effective_invested_share))
        if abs(freed_share) < 1e-12:
            freed_share = 0.0
        net_exposure_breach_stocks = tracking_vars.get('net_exposure_breach_stocks', [])
        max_abs_net_stock_exposure = float(tracking_vars.get('max_abs_net_stock_exposure', 0.0))
        master_df.loc[date_idx, 'effective_invested_share'] = float(effective_invested_share)
        master_df.loc[date_idx, 'gross_pair_weight_before_netting'] = float(gross_pair_weight)
        master_df.loc[date_idx, 'freed_share_from_netting'] = float(freed_share)
        master_df.loc[date_idx, 'conflicted_stocks_count'] = int(len(conflicted_stocks))
        master_df.loc[date_idx, 'conflicted_stocks'] = ','.join(conflicted_stocks)
        master_df.loc[date_idx, 'max_abs_net_stock_exposure'] = max_abs_net_stock_exposure
        master_df.loc[date_idx, 'net_exposure_breach_count'] = int(len(net_exposure_breach_stocks))
        master_df.loc[date_idx, 'net_exposure_breach_stocks'] = ','.join(net_exposure_breach_stocks)
        regime_overlay_state = tracking_vars.get('regime_overlay_state', {})
        master_df.loc[date_idx, 'regime_overlay_selected_policy'] = regime_overlay_state.get('selected_policy', '')
        master_df.loc[date_idx, 'regime_overlay_selection_reason'] = regime_overlay_state.get('selection_reason', '')
        master_df.loc[date_idx, 'regime_overlay_ruonia_regime'] = regime_overlay_state.get('ruonia_regime', '')
        master_df.loc[date_idx, 'regime_overlay_imoex_trend_regime'] = regime_overlay_state.get('imoex_trend_regime', '')
        master_df.loc[date_idx, 'regime_overlay_imoex_vol_regime'] = regime_overlay_state.get('imoex_vol_regime', '')
        master_df.loc[date_idx, 'regime_overlay_active_count_regime'] = regime_overlay_state.get('active_count_regime', '')

        # Calculate RUONIA weights from actual invested pair weights.
        ruonia_1_weight, ruonia_2_weight = calculate_ruonia_weights(active_count, invested_pair_weight=effective_invested_share)

        # Validate weights
        if pd.isna(ruonia_1_weight) or pd.isna(ruonia_2_weight):
            ruonia_1_weight, ruonia_2_weight = 1.0, 0.0

        update_weights_in_dataframe(master_df, date_idx, ruonia_1_weight, ruonia_2_weight)

        # Process dividend queue
        (tracking_vars['dividend_queue'], tracking_vars['current_capital']) = process_dividend_queue(
            tracking_vars['dividend_queue'], date_idx, tracking_vars['current_capital'],
            master_df, pair_names, tracking_vars,
            dividend_maturity_days=dividend_maturity_days,
        )
        master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']

        # Rebalance section
        if signals_changed and date_idx > 0:
            # Close positions
            tracking_vars['current_capital'] = update_capital_for_closed_positions_no_commission(
                master_df, date_idx, pair_names, tracking_vars['prev_signals'], 
                current_signals, tracking_vars['current_capital'], 
                tracking_vars['pair_entry_amounts'], tracking_vars
            )
            master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']

            # Rebalance active pairs
            tracking_vars['current_capital'] = update_capital_on_rebalance(
                master_df, date_idx, pair_names, tracking_vars['prev_signals'], current_signals,
                tracking_vars['current_capital'], tracking_vars['pair_entry_amounts'], tracking_vars
            )
            master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']

            # Execute rebalance
            execute_rebalance_no_commission(
                master_df, date_idx, pair_names, tracking_vars['current_capital'],
                tracking_vars['pair_entry_amounts'], tracking_vars['pair_positions'], 
                current_signals, tracking_vars,
                leg_scalers=tracking_vars.get('active_leg_scalers')
            )

        # Calculate commission
        daily_commission_calculated = 0.0
        for pair_name in pair_names:
            pair_commission, _ = calculate_commission(
                master_df,
                date_idx,
                pair_name,
                commission_bps=commission_bps,
            )

            # Track per-pair daily/cumulative commission for reporting
            tracking_vars['pair_daily_commission'][pair_name] = pair_commission
            master_df.loc[date_idx, f'{pair_name}_daily_commission'] = pair_commission
            
            if pair_commission > 0:
                daily_commission_calculated += pair_commission
                tracking_vars['pair_total_commission'][pair_name] += pair_commission

        # Apply commission to capital
        if daily_commission_calculated > 0:
            tracking_vars['current_capital'] -= daily_commission_calculated
            tracking_vars['total_commission_paid'] += daily_commission_calculated
            master_df.loc[date_idx, 'daily_commission'] = daily_commission_calculated
        master_df.loc[date_idx, 'total_commission_paid'] = tracking_vars['total_commission_paid']
            
        master_df.loc[date_idx, 'capital'] = tracking_vars['current_capital']
        master_df.loc[date_idx, 'capital_end'] = tracking_vars['current_capital']

        # Reset closed positions after commission
        if signals_changed and date_idx > 0:
            reset_closed_positions(
                master_df, date_idx, pair_names, tracking_vars['prev_signals'], 
                current_signals, tracking_vars['pair_entry_amounts'], tracking_vars['pair_positions']
            )

        # Calculate portfolio value
        portfolio_value = calculate_portfolio_value(
            master_df, date_idx, tracking_vars['current_capital'], pair_names, signals_changed
        )
        master_df.loc[date_idx, 'capital_mtm'] = portfolio_value
        master_df.loc[date_idx, 'portfolio_value'] = portfolio_value

        # RUONIA processing
        if date_idx == 0 or signals_changed:
            tracking_vars['ruonia_1_position'], tracking_vars['ruonia_2_position'] = update_ruonia_positions(
                tracking_vars['ruonia_1_position'], tracking_vars['ruonia_2_position'],
                tracking_vars['current_capital'], ruonia_1_weight, ruonia_2_weight, date_idx
            )

        update_ruonia_data_in_dataframe(
            master_df, date_idx, 
            tracking_vars['ruonia_1_position'], tracking_vars['ruonia_2_position'],
            ruonia_1_daily_income, ruonia_2_daily_income
        )

        # Update cumulative tracking
        for pair_name in pair_names:
            master_df.loc[date_idx, f'{pair_name}_cumulative_realized_pnl'] = tracking_vars['pair_total_realized_pnl'][pair_name]
            master_df.loc[date_idx, f'{pair_name}_cumulative_commission'] = tracking_vars['pair_total_commission'][pair_name]
            master_df.loc[date_idx, f'{pair_name}_cumulative_dividends'] = tracking_vars['pair_total_dividends'][pair_name]
            master_df.loc[date_idx, f'{pair_name}_cumulative_net_pnl'] = (
                tracking_vars['pair_total_realized_pnl'][pair_name] - 
                tracking_vars['pair_total_commission'][pair_name]
            )
            master_df.loc[date_idx, f'{pair_name}_cumulative_total_income'] = (
                tracking_vars['pair_total_realized_pnl'][pair_name] - 
                tracking_vars['pair_total_commission'][pair_name] +
                tracking_vars['pair_total_dividends'][pair_name]
            )

        # Update previous signals
        tracking_vars['prev_signals'] = current_signals.copy()
        
        # Set next day's capital
        if date_idx < len(master_df) - 1:
            tracking_vars['current_capital'] = master_df.loc[date_idx, 'capital_end']
    
    print(f"\n{'=' * 80}")
    print("FINALIZING RESULTS")
    print(f"{'=' * 80}\n")
    
    # 7. Finalize and save results
    master_df = preserve_important_columns(master_df)
    master_df = reorganize_dataframe_columns(master_df, pair_names)
    save_and_summarize_results(
        master_df,
        output_filename,
        tracking_vars['dividend_queue'],
        pair_names,
        strategy_type,
        use_cache,
        apply_upside_filter,
        commission_bps,
        ruonia_lag_days,
        dividend_maturity_days,
        allocation_policy,
        risk_parity_lookback,
        risk_parity_vol_floor,
        risk_parity_pair_budget,
        lykov_sharpe_lookback,
        lykov_min_observations,
        lykov_sharpe_annualization,
        regime_overlay_inverse_vol_pair_budget,
        regime_overlay_ruonia_high_threshold,
        regime_overlay_ruonia_low_threshold,
        regime_overlay_trend_window,
        regime_overlay_volatility_window,
        regime_overlay_trend_band,
        pair_weight_cap,
    )
    
    print("\nDATA AVAILABILITY CHECK (AFTER BACKTEST):")
    check_data_availability(master_df)
    
    # 8. Print commission summary
    print(f"\n{'=' * 40}")
    print("COMMISSION SUMMARY")
    print(f"{'=' * 40}")
    total_commission = tracking_vars['total_commission_paid']
    final_capital = tracking_vars['current_capital']
    print(f"Total commission paid: {total_commission:,.2f} rubles")
    print(f"Final capital after commission: {final_capital:,.2f} rubles")
    print(f"Commission as % of initial capital: {total_commission / INITIAL_CAPITAL * 100:.2f}%")
    
    # Import and call performance reporter
    from backtest_functions.performance_reporter import generate_performance_report
    generate_performance_report(master_df, pair_names, tracking_vars)
    
    return master_df
