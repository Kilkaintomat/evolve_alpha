"""
Portfolio Management Module

Handles portfolio position sizing, weight calculation, and rebalancing logic.
This module manages all aspects of pair trading positions including:
- Weight calculation based on active signals
- Position sizing and tracking
- Rebalancing execution
- Cumulative P&L calculation
"""

import numpy as np
import pandas as pd
import os
import sys

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from backtest_functions.allocation import (
    EQUAL_ACTIVE_ALLOCATION,
    INVERSE_VOL_ALLOCATION,
    LYKOV_BINARY_FILTER_ALLOCATION,
    REGIME_OVERLAY_ALLOCATION,
    calculate_equal_active_weights,
    calculate_inverse_vol_weights,
    calculate_lykov_binary_filter_weights,
    calculate_regime_overlay_weights,
    validate_allocation_policy,
)


def _extract_pair_symbols(pair_name):
    """Split pair name into lowercase symbols."""
    symbol_1, symbol_2 = pair_name.split('_', 1)
    return symbol_1, symbol_2


def _get_pair_entry_state(pair_entry_amounts, pair_name):
    """Return mutable pair entry state with backward-compatible defaults."""
    state = pair_entry_amounts.get(pair_name)
    if not isinstance(state, dict):
        state = {}

    state.setdefault('amount1', 0.0)
    state.setdefault('amount2', 0.0)
    state.setdefault('entry_price1', 0.0)
    state.setdefault('entry_price2', 0.0)
    pair_entry_amounts[pair_name] = state
    return state


def calculate_pair_mark_to_market_pnl(master_df, date_idx, pair_name, pair_entry_amounts, signal_value):
    """Calculate pair PnL from entry prices to avoid synthetic base offsets."""
    if signal_value == 0:
        return 0.0

    price1_col = f'{pair_name}_symbol1_price'
    price2_col = f'{pair_name}_symbol2_price'
    price1 = master_df.loc[date_idx, price1_col]
    price2 = master_df.loc[date_idx, price2_col]

    state = _get_pair_entry_state(pair_entry_amounts, pair_name)
    amount1 = float(state.get('amount1', 0.0) or 0.0)
    amount2 = float(state.get('amount2', 0.0) or 0.0)
    entry_price1 = float(state.get('entry_price1', 0.0) or 0.0)
    entry_price2 = float(state.get('entry_price2', 0.0) or 0.0)

    if signal_value == 1:
        # Long symbol1 and short symbol2
        return (price1 - entry_price1) * amount1 + (entry_price2 - price2) * amount2

    # signal_value == -1: short symbol1 and long symbol2
    return (entry_price1 - price1) * amount1 + (price2 - entry_price2) * amount2


def is_pair_live_on_date(master_df, date_idx, pair_name):
    """Return True when both legs have prices on this date."""
    price1_col = f'{pair_name}_symbol1_price'
    price2_col = f'{pair_name}_symbol2_price'

    if price1_col not in master_df.columns or price2_col not in master_df.columns:
        return False

    return pd.notna(master_df.loc[date_idx, price1_col]) and pd.notna(master_df.loc[date_idx, price2_col])


def calculate_net_stock_exposures(pair_weights, current_signals):
    """
    Calculate net exposure per stock from pair weights and signal directions.

    Signal direction mapping:
    - signal = 1: long symbol1, short symbol2
    - signal = -1: short symbol1, long symbol2
    """
    exposures = {}

    for pair_name, weight in pair_weights.items():
        signal_value = current_signals.get(pair_name, 0)
        if signal_value == 0 or pd.isna(signal_value) or pd.isna(weight) or weight <= 0:
            continue

        symbol_1, symbol_2 = _extract_pair_symbols(pair_name)
        exposures.setdefault(symbol_1, 0.0)
        exposures.setdefault(symbol_2, 0.0)

        if signal_value == 1:
            exposures[symbol_1] += weight
            exposures[symbol_2] -= weight
        elif signal_value == -1:
            exposures[symbol_1] -= weight
            exposures[symbol_2] += weight

    return exposures


def calculate_effective_net_stock_exposures(pair_weights, current_signals, leg_scalers=None):
    """
    Calculate net stock exposure after optional per-leg cancellation scaling.

    `leg_scalers` format:
    {
        'pair_name': {'symbol1': float in [0, 1], 'symbol2': float in [0, 1]}
    }
    """
    exposures = {}

    for pair_name, weight in pair_weights.items():
        signal_value = current_signals.get(pair_name, 0)
        if signal_value == 0 or pd.isna(signal_value) or pd.isna(weight) or weight <= 0:
            continue

        symbol_1, symbol_2 = _extract_pair_symbols(pair_name)
        exposures.setdefault(symbol_1, 0.0)
        exposures.setdefault(symbol_2, 0.0)

        pair_scalers = (leg_scalers or {}).get(pair_name, {})
        scaler_1 = max(0.0, min(float(pair_scalers.get('symbol1', 1.0)), 1.0))
        scaler_2 = max(0.0, min(float(pair_scalers.get('symbol2', 1.0)), 1.0))
        leg_1_weight = weight * scaler_1
        leg_2_weight = weight * scaler_2

        if signal_value == 1:
            exposures[symbol_1] += leg_1_weight
            exposures[symbol_2] -= leg_2_weight
        elif signal_value == -1:
            exposures[symbol_1] -= leg_1_weight
            exposures[symbol_2] += leg_2_weight

    return exposures


def resolve_conflicting_stock_legs(pair_weights, current_signals, tolerance=1e-12):
    """
    Cancel opposite stock intents across different pairs by proportional leg scaling.

    For each stock, if there are both long and short intents, we cancel the overlap
    proportionally on each side. This preserves non-conflicting legs and enables
    synthetic residual exposures (for example NLMK/TRMK after CHMF netting).
    """
    leg_scalers = {
        pair_name: {'symbol1': 1.0, 'symbol2': 1.0}
        for pair_name in pair_weights
    }
    stock_requests = {}

    for pair_name, weight in pair_weights.items():
        signal_value = current_signals.get(pair_name, 0)
        if signal_value == 0 or pd.isna(signal_value) or pd.isna(weight) or weight <= 0:
            continue

        symbol_1, symbol_2 = _extract_pair_symbols(pair_name)
        stock_requests.setdefault(symbol_1, {'long': [], 'short': []})
        stock_requests.setdefault(symbol_2, {'long': [], 'short': []})

        if signal_value == 1:
            stock_requests[symbol_1]['long'].append((pair_name, 'symbol1', weight))
            stock_requests[symbol_2]['short'].append((pair_name, 'symbol2', weight))
        elif signal_value == -1:
            stock_requests[symbol_1]['short'].append((pair_name, 'symbol1', weight))
            stock_requests[symbol_2]['long'].append((pair_name, 'symbol2', weight))

    conflicted_stocks = []

    for stock_name, sides in stock_requests.items():
        long_total = sum(item[2] for item in sides['long'])
        short_total = sum(item[2] for item in sides['short'])

        if long_total <= tolerance or short_total <= tolerance:
            continue

        conflicted_stocks.append(stock_name)
        cancel_weight = min(long_total, short_total)
        long_factor = max(0.0, (long_total - cancel_weight) / long_total)
        short_factor = max(0.0, (short_total - cancel_weight) / short_total)

        for pair_name, leg_name, _ in sides['long']:
            leg_scalers[pair_name][leg_name] *= long_factor

        for pair_name, leg_name, _ in sides['short']:
            leg_scalers[pair_name][leg_name] *= short_factor

    return leg_scalers, conflicted_stocks


def calculate_effective_invested_share(pair_weights, current_signals, leg_scalers=None):
    """
    Convert net stock exposures into invested share used for RUONIA routing.

    Invested share is defined as half of the absolute net stock exposure sum:
    invested = 0.5 * sum(abs(net_stock_exposure)).
    """
    net_exposures = calculate_effective_net_stock_exposures(
        pair_weights,
        current_signals,
        leg_scalers=leg_scalers
    )
    invested_share = 0.5 * sum(abs(value) for value in net_exposures.values())
    return max(0.0, min(float(invested_share), 1.0))


def apply_net_stock_exposure_cap(pair_weights, current_signals, max_net_stock_exposure, tolerance=1e-9, max_iterations=50):
    """
    Iteratively enforce max absolute net stock exposure by proportional pair scaling.

    All active pairs containing a breached stock are scaled proportionally.
    """
    adjusted_weights = pair_weights.copy()

    for _ in range(max_iterations):
        exposures = calculate_net_stock_exposures(adjusted_weights, current_signals)
        breached = {
            stock: exposure
            for stock, exposure in exposures.items()
            if abs(exposure) > (max_net_stock_exposure + tolerance)
        }

        if not breached:
            break

        for stock, exposure in breached.items():
            if abs(exposure) <= 0:
                continue

            scale_factor = max_net_stock_exposure / abs(exposure)
            if scale_factor >= 1.0:
                continue

            for pair_name, weight in list(adjusted_weights.items()):
                signal_value = current_signals.get(pair_name, 0)
                if signal_value == 0 or weight <= 0:
                    continue

                symbol_1, symbol_2 = _extract_pair_symbols(pair_name)
                if stock == symbol_1 or stock == symbol_2:
                    adjusted_weights[pair_name] = weight * scale_factor

    return adjusted_weights


def build_target_pair_weights(
    master_df,
    date_idx,
    pair_names,
    active_count,
    current_signals,
    should_recompute_weights,
    tracking_vars,
    max_net_stock_exposure,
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
    max_pair_weight=PAIR_WEIGHT_CAP,
):
    """Build daily pair target weights with rebalance-time stock exposure cap."""
    allocation_policy = validate_allocation_policy(allocation_policy)

    if should_recompute_weights:
        if allocation_policy == EQUAL_ACTIVE_ALLOCATION:
            target_weights = calculate_equal_active_weights(
                pair_names,
                active_count,
                current_signals,
                max_pair_weight=max_pair_weight,
            )
        elif allocation_policy == INVERSE_VOL_ALLOCATION:
            target_weights = calculate_inverse_vol_weights(
                master_df,
                date_idx,
                pair_names,
                active_count,
                current_signals,
                lookback=risk_parity_lookback,
                vol_floor=risk_parity_vol_floor,
                max_pair_weight=max_pair_weight,
                pair_budget=risk_parity_pair_budget,
            )
        elif allocation_policy == LYKOV_BINARY_FILTER_ALLOCATION:
            target_weights = calculate_lykov_binary_filter_weights(
                master_df,
                date_idx,
                pair_names,
                active_count,
                current_signals,
                lookback=lykov_sharpe_lookback,
                min_observations=lykov_min_observations,
                sharpe_annualization=lykov_sharpe_annualization,
                max_pair_weight=max_pair_weight,
            )
        elif allocation_policy == REGIME_OVERLAY_ALLOCATION:
            target_weights, regime_state = calculate_regime_overlay_weights(
                master_df,
                date_idx,
                pair_names,
                active_count,
                current_signals,
                risk_parity_lookback=risk_parity_lookback,
                risk_parity_vol_floor=risk_parity_vol_floor,
                lykov_sharpe_lookback=lykov_sharpe_lookback,
                lykov_min_observations=lykov_min_observations,
                lykov_sharpe_annualization=lykov_sharpe_annualization,
                max_pair_weight=max_pair_weight,
                inverse_vol_pair_budget=regime_overlay_inverse_vol_pair_budget,
                ruonia_high_threshold=regime_overlay_ruonia_high_threshold,
                ruonia_low_threshold=regime_overlay_ruonia_low_threshold,
                trend_window=regime_overlay_trend_window,
                volatility_window=regime_overlay_volatility_window,
                trend_band=regime_overlay_trend_band,
            )
            tracking_vars['regime_overlay_state'] = regime_state
        else:
            raise ValueError(f"Unhandled allocation_policy={allocation_policy!r}")
    else:
        target_weights = {}
        for pair_name in pair_names:
            signal_value = current_signals.get(pair_name, 0)
            if signal_value != 0:
                target_weights[pair_name] = tracking_vars['prev_weights'].get(pair_name, 0.0)
            else:
                target_weights[pair_name] = 0.0

    if should_recompute_weights:
        target_weights = apply_net_stock_exposure_cap(
            target_weights,
            current_signals,
            max_net_stock_exposure=max_net_stock_exposure
        )

        leg_scalers, conflicted_stocks = resolve_conflicting_stock_legs(target_weights, current_signals)
        tracking_vars['conflicted_stocks'] = conflicted_stocks
    else:
        leg_scalers = {
            pair_name: tracking_vars['prev_leg_scalers'].get(
                pair_name,
                {'symbol1': 1.0, 'symbol2': 1.0}
            )
            for pair_name in pair_names
        }

    for pair_name in pair_names:
        if current_signals.get(pair_name, 0) == 0:
            leg_scalers[pair_name] = {'symbol1': 0.0, 'symbol2': 0.0}

    return target_weights, leg_scalers


def calculate_pair_weight(active_count, signal_value, max_pair_weight=PAIR_WEIGHT_CAP):
    """
    Calculate weight for a single pair.
    
    Each active pair gets equal weight, capped at 20% maximum.
    Weight = min(1/active_count, 0.20)
    
    Args:
        active_count: Number of active trading pairs
        signal_value: Signal for this pair (1, -1, or 0)
        
    Returns:
        float: Weight for this pair (0.0 to 0.20)
    """
    # Handle all edge cases
    if pd.isna(active_count) or active_count <= 0:
        return 0.0
    
    if pd.isna(signal_value) or signal_value == 0:
        return 0.0
    
    try:
        # Calculate base weight
        base_weight = 1.0 / active_count
        weight = min(base_weight, float(max_pair_weight))
        
        return weight if not pd.isna(weight) and weight > 0 else 0.0
        
    except (ZeroDivisionError, ValueError, TypeError):
        return 0.0


def update_pair_position_and_weight(master_df, date_idx, pair_name, weight, pair_positions, current_capital, signals_changed, tracking_vars):
    """
    Update pair position and weight in dataframe.
    
    Position is only recalculated when signals change (rebalancing).
    Uses the current row's capital, after same-row RUONIA accrual if any.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_name: Name of the pair
        weight: Target weight for this pair
        pair_positions: Dictionary of current positions
        current_capital: Current portfolio capital
        signals_changed: Boolean indicating if any signals changed
        tracking_vars: Tracking variables dictionary
        
    Returns:
        float: Position value for this pair
    """
    # Update pair position only when signals change
    if date_idx == 0 or signals_changed:
        pair_positions[pair_name] = current_capital * weight
    
    # Use fixed position for display
    position = pair_positions[pair_name]
    master_df.loc[date_idx, f'{pair_name}_position'] = position
    master_df.loc[date_idx, f'{pair_name}_weight'] = weight
    
    return position


def calculate_cumulative_pnl_for_pair(master_df, date_idx, pair_name, pair_entry_amounts, prev_signal, signal_value, signals_changed):
    """
    Calculate cumulative P&L for a single pair.
    
    P&L calculation depends on position direction:
    - Signal = 1: Long symbol1, short symbol2 → P&L = price1*amount1 - price2*amount2
    - Signal = -1: Short symbol1, long symbol2 → P&L = price2*amount2 - price1*amount1
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_name: Name of the pair
        pair_entry_amounts: Dictionary of position amounts
        prev_signal: Previous signal value
        signal_value: Current signal value
        signals_changed: Boolean indicating if signals changed
        
    Returns:
        float: Cumulative P&L for this pair
    """
    return calculate_pair_mark_to_market_pnl(
        master_df=master_df,
        date_idx=date_idx,
        pair_name=pair_name,
        pair_entry_amounts=pair_entry_amounts,
        signal_value=signal_value,
    )


def update_pair_amounts(master_df, date_idx, pair_name, pair_entry_amounts, position, signal_value, prev_signal, signals_changed, leg_scalers=None):
    """
    Update share amounts for a pair based on position type.
    
    Amounts are calculated when:
    - New position opened (prev_signal=0, signal!=0)
    - Position rebalanced (handled separately)
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_name: Name of the pair
        pair_entry_amounts: Dictionary of position amounts
        position: Target position size
        signal_value: Current signal value
        prev_signal: Previous signal value
        signals_changed: Boolean indicating if signals changed
    """
    price1_col = f'{pair_name}_symbol1_price'
    price2_col = f'{pair_name}_symbol2_price'
    
    if signal_value != 0:
        # Check if this is a new position
        if prev_signal == 0 and signal_value != 0:
            # NEW POSITION: Calculate today's amounts as entry amounts
            price1 = master_df.loc[date_idx, price1_col]
            price2 = master_df.loc[date_idx, price2_col]
            
            pair_scalers = (leg_scalers or {}).get(pair_name, {'symbol1': 1.0, 'symbol2': 1.0})
            scaler_1 = max(0.0, min(float(pair_scalers.get('symbol1', 1.0)), 1.0))
            scaler_2 = max(0.0, min(float(pair_scalers.get('symbol2', 1.0)), 1.0))

            amount1 = (position / price1) * scaler_1 if price1 != 0 else 0.0
            amount2 = (position / price2) * scaler_2 if price2 != 0 else 0.0
            
            pair_entry_amounts[pair_name] = {
                'amount1': amount1,
                'amount2': amount2,
                'entry_price1': float(price1) if pd.notna(price1) else 0.0,
                'entry_price2': float(price2) if pd.notna(price2) else 0.0,
            }
            
        elif signals_changed and prev_signal != 0 and signal_value != 0:
            # REBALANCE: Handled separately in the rebalance function
            pass
        # For continuing positions, amounts remain the same
    
    # Store amounts in dataframe
    state = _get_pair_entry_state(pair_entry_amounts, pair_name)
    master_df.loc[date_idx, f'{pair_name}_symbol1_amount'] = state['amount1']
    master_df.loc[date_idx, f'{pair_name}_symbol2_amount'] = state['amount2']


def apply_split_adjustments_to_open_amounts(master_df, date_idx, pair_names, prev_signals, pair_entry_amounts, tolerance=1e-12):
    """
    Adjust open share amounts for corporate splits on the current date.

    Split ratio is treated as one-day event metadata used in adjusted return logic:
    effective_price_t = raw_price_t * split_ratio.
    To preserve economic exposure with raw post-action prices, open amount is
    rescaled directly by split ratio:
    new_amount = old_amount * split_ratio

    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of pair names
        prev_signals: Previous-day signals (open positions are prev_signal != 0)
        pair_entry_amounts: Mutable dict with current open leg amounts
        tolerance: Small numeric tolerance
    """
    for pair_name in pair_names:
        prev_signal = prev_signals.get(pair_name, 0)
        if prev_signal == 0:
            continue

        split1_col = f'{pair_name}_symbol1_split_ratio'
        split2_col = f'{pair_name}_symbol2_split_ratio'

        split_ratio_1 = master_df.loc[date_idx, split1_col] if split1_col in master_df.columns else 1.0
        split_ratio_2 = master_df.loc[date_idx, split2_col] if split2_col in master_df.columns else 1.0

        state = _get_pair_entry_state(pair_entry_amounts, pair_name)

        if pd.notna(split_ratio_1) and split_ratio_1 > 0 and abs(float(split_ratio_1) - 1.0) > tolerance:
            ratio_1 = float(split_ratio_1)
            state['amount1'] = state['amount1'] * ratio_1
            if state['entry_price1'] != 0:
                state['entry_price1'] = state['entry_price1'] / ratio_1

        if pd.notna(split_ratio_2) and split_ratio_2 > 0 and abs(float(split_ratio_2) - 1.0) > tolerance:
            ratio_2 = float(split_ratio_2)
            state['amount2'] = state['amount2'] * ratio_2
            if state['entry_price2'] != 0:
                state['entry_price2'] = state['entry_price2'] / ratio_2


def process_all_pairs(
    master_df,
    date_idx,
    pair_names,
    current_capital,
    active_count,
    signals_changed,
    prev_signals,
    current_signals,
    pair_entry_amounts,
    pair_positions,
    tracking_vars,
    max_net_stock_exposure,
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
    max_pair_weight=PAIR_WEIGHT_CAP,
):
    """
    Process all pairs and calculate their weights, positions, and P&L.
    
    This is the main function that processes all pairs on each day:
    1. Calculate weight for each pair
    2. Update position based on weight
    3. Calculate cumulative P&L
    4. Update share amounts
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of all pair names
        current_capital: Current portfolio capital
        active_count: Number of active signals
        signals_changed: Boolean indicating if any signals changed
        prev_signals: Dictionary of previous signals
        pair_entry_amounts: Dictionary of position amounts
        pair_positions: Dictionary of current positions
        tracking_vars: Tracking variables dictionary
    """
    should_recompute_weights = (date_idx == 0) or signals_changed
    target_weights, leg_scalers = build_target_pair_weights(
        master_df=master_df,
        date_idx=date_idx,
        pair_names=pair_names,
        active_count=active_count,
        current_signals=current_signals,
        should_recompute_weights=should_recompute_weights,
        tracking_vars=tracking_vars,
        max_net_stock_exposure=max_net_stock_exposure,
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
        max_pair_weight=max_pair_weight,
    )

    tracking_vars['active_leg_scalers'] = leg_scalers
    tracking_vars['prev_leg_scalers'] = {
        pair_name: {
            'symbol1': float(leg_scalers.get(pair_name, {}).get('symbol1', 1.0)),
            'symbol2': float(leg_scalers.get(pair_name, {}).get('symbol2', 1.0)),
        }
        for pair_name in pair_names
    }

    for pair_name in pair_names:
        signal_value = current_signals.get(pair_name, 0)
        prev_signal = prev_signals.get(pair_name, 0) if date_idx > 0 else 0

        # Use precomputed target weights
        weight = target_weights.get(pair_name, 0.0)

        # Set the weight in the dataframe - critical for tracking
        master_df.loc[date_idx, f'{pair_name}_weight'] = weight

        # Persist active pair weights for non-rebalance days
        if signal_value != 0 and not pd.isna(signal_value):
            tracking_vars['prev_weights'][pair_name] = weight
        else:
            tracking_vars['prev_weights'][pair_name] = 0.0

        # Skip if prices are NaN or weight is invalid
        price1_col = f'{pair_name}_symbol1_price'
        price2_col = f'{pair_name}_symbol2_price'

        if (price1_col not in master_df.columns or price2_col not in master_df.columns or
            pd.isna(master_df.loc[date_idx, price1_col]) or pd.isna(master_df.loc[date_idx, price2_col]) or
            weight <= 0):
            continue

        # Update position
        position = update_pair_position_and_weight(
            master_df, date_idx, pair_name, weight, pair_positions,
            current_capital, signals_changed, tracking_vars
        )

        # Calculate cumulative P&L
        cumulative_pnl = calculate_cumulative_pnl_for_pair(
            master_df, date_idx, pair_name, pair_entry_amounts,
            prev_signal, signal_value, signals_changed
        )

        # Update amounts (except for rebalance, which is handled separately)
        if not (signals_changed and prev_signal != 0 and signal_value != 0):
            update_pair_amounts(
                master_df, date_idx, pair_name, pair_entry_amounts,
                position, signal_value, prev_signal, signals_changed,
                leg_scalers=leg_scalers
            )

        # Store cumulative P&L
        master_df.loc[date_idx, f'{pair_name}_accumulated'] = cumulative_pnl
        master_df.loc[date_idx, f'{pair_name}_daily_pnl'] = 0.0

    gross_pair_weight = sum(
        weight
        for pair_name, weight in target_weights.items()
        if current_signals.get(pair_name, 0) != 0 and not pd.isna(weight) and weight > 0
    )
    effective_invested_share = calculate_effective_invested_share(
        target_weights,
        current_signals,
        leg_scalers=leg_scalers
    )

    effective_net_exposures = calculate_effective_net_stock_exposures(
        target_weights,
        current_signals,
        leg_scalers=leg_scalers
    )
    breached_stocks = [
        stock_name
        for stock_name, exposure_value in effective_net_exposures.items()
        if abs(exposure_value) > (max_net_stock_exposure + 1e-9)
    ]
    tracking_vars['effective_net_exposures'] = effective_net_exposures
    tracking_vars['net_exposure_breach_stocks'] = breached_stocks
    tracking_vars['max_abs_net_stock_exposure'] = max(
        (abs(exposure_value) for exposure_value in effective_net_exposures.values()),
        default=0.0
    )

    return effective_invested_share, gross_pair_weight


def execute_rebalance_no_commission(master_df, date_idx, pair_names, current_capital, pair_entry_amounts, pair_positions, current_signals, tracking_vars, leg_scalers=None):
    """
    Execute portfolio rebalance without commission calculation.
    
    When signals change, positions need to be rebalanced to match new weights.
    This function:
    1. Calculates new position sizes based on updated capital
    2. Updates share amounts at current prices
    3. Commission is calculated separately
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of all pair names
        current_capital: Current portfolio capital
        pair_entry_amounts: Dictionary of position amounts
        pair_positions: Dictionary of current positions
        current_signals: Dictionary of current signals
        tracking_vars: Tracking variables dictionary
        
    Returns:
        float: Updated capital (unchanged in this function)
    """
    for pair_name in pair_names:
        signal_value = current_signals.get(pair_name, 0)
        if signal_value != 0:  # If pair is still active after rebalance
            # Calculate new position based on current capital after same-row accrual/rebalancing.
            new_weight = master_df.loc[date_idx, f'{pair_name}_weight']
            position = current_capital * new_weight
            pair_positions[pair_name] = position
            
            # Update previous weight
            tracking_vars['prev_weights'][pair_name] = new_weight
            
            # Calculate new amounts using today's prices
            price1 = master_df.loc[date_idx, f'{pair_name}_symbol1_price']
            price2 = master_df.loc[date_idx, f'{pair_name}_symbol2_price']
            
            pair_scalers = (leg_scalers or {}).get(pair_name, {'symbol1': 1.0, 'symbol2': 1.0})
            scaler_1 = max(0.0, min(float(pair_scalers.get('symbol1', 1.0)), 1.0))
            scaler_2 = max(0.0, min(float(pair_scalers.get('symbol2', 1.0)), 1.0))

            amount1 = (position / price1) * scaler_1 if price1 != 0 else 0.0
            amount2 = (position / price2) * scaler_2 if price2 != 0 else 0.0
            pair_entry_amounts[pair_name] = {
                'amount1': amount1,
                'amount2': amount2,
                'entry_price1': float(price1) if pd.notna(price1) else 0.0,
                'entry_price2': float(price2) if pd.notna(price2) else 0.0,
            }
            
            # Update amounts and position in dataframe
            master_df.loc[date_idx, f'{pair_name}_symbol1_amount'] = amount1
            master_df.loc[date_idx, f'{pair_name}_symbol2_amount'] = amount2
            master_df.loc[date_idx, f'{pair_name}_position'] = position
    
    return current_capital


def reset_closed_positions(master_df, date_idx, pair_names, prev_signals, current_signals, pair_entry_amounts, pair_positions):
    """
    Reset amounts and positions for pairs that were closed.
    
    When a position is closed (signal changes to 0), all amounts and positions
    are reset to zero.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of all pair names
        prev_signals: Dictionary of previous signals
        current_signals: Dictionary of current signals
        pair_entry_amounts: Dictionary of position amounts
        pair_positions: Dictionary of current positions
    """
    for pair_name in pair_names:
        prev_signal = prev_signals.get(pair_name, 0)
        current_signal = current_signals.get(pair_name, 0)
        
        if prev_signal != 0 and current_signal == 0:
            # Reset amounts and position for closed position
            pair_entry_amounts[pair_name] = {
                'amount1': 0.0,
                'amount2': 0.0,
                'entry_price1': 0.0,
                'entry_price2': 0.0,
            }
            pair_positions[pair_name] = 0.0
            
            # Update dataframe
            master_df.loc[date_idx, f'{pair_name}_symbol1_amount'] = 0.0
            master_df.loc[date_idx, f'{pair_name}_symbol2_amount'] = 0.0
            master_df.loc[date_idx, f'{pair_name}_position'] = 0.0


def count_active_signals_and_detect_changes(master_df, date_idx, pair_names, prev_signals):
    """
    Count active signals and detect if any signals changed.
    
    This function:
    1. Counts how many pairs have non-zero signals
    2. Detects if any signals changed from previous day
    3. Updates dataframe with counts and change flag
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of all pair names
        prev_signals: Dictionary of previous signals
        
    Returns:
        tuple: (signals_changed, current_signals, active_count)
    """
    active_count = 0
    signals_changed = False
    current_signals = {}
    
    # First pass: count non-zero signals only for live pairs.
    for pair_name in pair_names:
        signal_col = f'{pair_name}_signal'
        raw_signal = 0
        if signal_col in master_df.columns and not pd.isna(master_df.loc[date_idx, signal_col]):
            raw_signal = master_df.loc[date_idx, signal_col]

        pair_is_live = is_pair_live_on_date(master_df, date_idx, pair_name)
        signal_value = raw_signal if (pair_is_live and raw_signal != 0 and not pd.isna(raw_signal)) else 0
        current_signals[pair_name] = signal_value

        if signal_value != 0:
            active_count += 1
    
    # Second pass: check for changes
    for pair_name in pair_names:
        signal_value = current_signals.get(pair_name, 0)
        if date_idx > 0:
            prev_signal = prev_signals.get(pair_name, 0)
            if signal_value != prev_signal:
                signals_changed = True
    
    # Update dataframe
    master_df.loc[date_idx, 'active_signals_count'] = active_count
    master_df.loc[date_idx, 'signals_changed'] = signals_changed
    
    return signals_changed, current_signals, active_count
