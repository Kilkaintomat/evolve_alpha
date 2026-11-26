"""
Cash Management Module

Handles RUONIA positions, dividends, and commission calculations.
This module manages all aspects of cash flow in the backtest including:
- RUONIA-1 and RUONIA-2 positions
- Dividend processing with 10-day maturity
- Commission tracking
"""

import numpy as np
import pandas as pd
import os
import sys

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import COMMISSION_BPS, DIVIDEND_MATURITY_DAYS
from backtest_functions.portfolio_manager import calculate_pair_mark_to_market_pnl


def calculate_ruonia_returns(ruonia_value):
    """
    Calculate daily RUONIA returns for RUONIA-1 and RUONIA-2.
    
    RUONIA-1: (value - 1%) annualized
    RUONIA-2: (value - 2%) annualized
    
    Args:
        ruonia_value: Annual RUONIA rate (e.g., 12.5 for 12.5%)
        
    Returns:
        tuple: (daily_ruonia_1_return, daily_ruonia_2_return)
    """
    daily_ruonia_1_return = (ruonia_value - 1) / 365 / 100
    daily_ruonia_2_return = (ruonia_value - 2) / 365 / 100
    return daily_ruonia_1_return, daily_ruonia_2_return


def calculate_ruonia_period_return(daily_ruonia_return, calendar_days):
    """
    Convert a daily RUONIA rate into the simple return for a calendar interval.

    We use simple day-count accrual across the gap because the backtest carries
    one shifted RUONIA fixing over the whole interval instead of modeling a
    sequence of separately published overnight fixings inside that gap.

    Args:
        daily_ruonia_return: Daily RUONIA return
        calendar_days: Number of calendar days in the interval

    Returns:
        float: Simple return over the interval
    """
    days = max(int(calendar_days), 1)
    return daily_ruonia_return * days


def update_ruonia_returns_in_dataframe(
    master_df,
    date_idx,
    daily_ruonia_1_return,
    daily_ruonia_2_return,
    ruonia_1_period_return,
    ruonia_2_period_return,
    calendar_days,
):
    """
    Store RUONIA returns in dataframe.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        daily_ruonia_1_return: Daily RUONIA-1 return
        daily_ruonia_2_return: Daily RUONIA-2 return
        ruonia_1_period_return: Simple RUONIA-1 return over the current calendar interval
        ruonia_2_period_return: Simple RUONIA-2 return over the current calendar interval
        calendar_days: Number of calendar days covered by the current row
    """
    master_df.loc[date_idx, 'daily_ruonia_1_return'] = daily_ruonia_1_return
    master_df.loc[date_idx, 'daily_ruonia_2_return'] = daily_ruonia_2_return
    master_df.loc[date_idx, 'ruonia_1_period_return'] = ruonia_1_period_return
    master_df.loc[date_idx, 'ruonia_2_period_return'] = ruonia_2_period_return
    master_df.loc[date_idx, 'calendar_days_since_prev'] = calendar_days


def update_ruonia_positions(ruonia_1_position, ruonia_2_position, current_capital, ruonia_1_weight, ruonia_2_weight, date_idx):
    """
    Update RUONIA positions to target weights.
    Called during rebalancing to align positions with new capital and weights.
    
    Args:
        ruonia_1_position: Current RUONIA-1 position (not used, will be recalculated)
        ruonia_2_position: Current RUONIA-2 position (not used, will be recalculated)
        current_capital: Current portfolio capital
        ruonia_1_weight: Target weight for RUONIA-1
        ruonia_2_weight: Target weight for RUONIA-2
        date_idx: Current date index
        
    Returns:
        tuple: (new_ruonia_1_position, new_ruonia_2_position)
    """
    # Set positions to exact target weights based on current capital
    ruonia_1_position = current_capital * ruonia_1_weight
    ruonia_2_position = current_capital * ruonia_2_weight
    return ruonia_1_position, ruonia_2_position


def calculate_ruonia_income(
    ruonia_1_position,
    ruonia_2_position,
    daily_ruonia_1_return,
    daily_ruonia_2_return,
    calendar_days=1,
):
    """
    Calculate daily RUONIA income.
    Income is calculated for the current row's known RUONIA fixing.
    
    Args:
        ruonia_1_position: Current RUONIA-1 position
        ruonia_2_position: Current RUONIA-2 position
        daily_ruonia_1_return: Daily RUONIA-1 return
        daily_ruonia_2_return: Daily RUONIA-2 return
        calendar_days: Number of calendar days over which RUONIA accrues
        
    Returns:
        tuple: (ruonia_1_daily_income, ruonia_2_daily_income)
    """
    ruonia_1_period_return = calculate_ruonia_period_return(daily_ruonia_1_return, calendar_days)
    ruonia_2_period_return = calculate_ruonia_period_return(daily_ruonia_2_return, calendar_days)
    ruonia_1_daily_income = ruonia_1_position * ruonia_1_period_return
    ruonia_2_daily_income = ruonia_2_position * ruonia_2_period_return
    return ruonia_1_daily_income, ruonia_2_daily_income


def update_ruonia_data_in_dataframe(master_df, date_idx, ruonia_1_position, ruonia_2_position, ruonia_1_daily_income, ruonia_2_daily_income):
    """
    Store RUONIA position and income data in dataframe.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        ruonia_1_position: RUONIA-1 position
        ruonia_2_position: RUONIA-2 position
        ruonia_1_daily_income: RUONIA-1 daily income
        ruonia_2_daily_income: RUONIA-2 daily income
    """
    master_df.loc[date_idx, 'ruonia_1_position'] = ruonia_1_position
    master_df.loc[date_idx, 'ruonia_2_position'] = ruonia_2_position
    master_df.loc[date_idx, 'ruonia_1_daily_income'] = ruonia_1_daily_income
    master_df.loc[date_idx, 'ruonia_2_daily_income'] = ruonia_2_daily_income


def calculate_ruonia_1_baseline(master_df, date_idx, prev_ruonia_1_baseline, daily_ruonia_1_return, calendar_days=1):
    """
    Calculate RUONIA-1 baseline for comparison.
    This tracks what a pure RUONIA-1 investment would be worth.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        prev_ruonia_1_baseline: Previous baseline value
        daily_ruonia_1_return: Daily RUONIA-1 return
        calendar_days: Number of calendar days covered by the current row
        
    Returns:
        float: New baseline value
    """
    if date_idx == 0:
        return 1000000.0  # Initial capital
    else:
        interval_return = calculate_ruonia_period_return(daily_ruonia_1_return, calendar_days)
        return prev_ruonia_1_baseline * (1 + interval_return)


def calculate_ruonia_weights(active_count, invested_pair_weight=None):
    """
    Calculate RUONIA-1 and RUONIA-2 weights.

    If `invested_pair_weight` is provided, RUONIA-2 tracks actual invested pair
    share after any rebalance adjustments (for example stock concentration caps),
    and RUONIA-1 receives the residual weight.

    If `invested_pair_weight` is omitted, the baseline scheme is used where each
    active pair contributes 20% up to 100% total pair allocation.
    
    Args:
        active_count: Number of active trading pairs
        invested_pair_weight: Optional actual sum of active pair weights after adjustments
        
    Returns:
        tuple: (ruonia_1_weight, ruonia_2_weight)
    """
    baseline_pair_weight = min(active_count * 0.20, 1.0)

    if invested_pair_weight is None:
        effective_pair_weight = baseline_pair_weight
    else:
        effective_pair_weight = max(0.0, min(float(invested_pair_weight), 1.0))

    # RUONIA-2 tracks actual invested pair share; freed capital naturally goes to RUONIA-1.
    ruonia_2_weight = effective_pair_weight
    ruonia_1_weight = 1.0 - ruonia_2_weight
    
    return ruonia_1_weight, ruonia_2_weight


def update_weights_in_dataframe(master_df, date_idx, ruonia_1_weight, ruonia_2_weight):
    """
    Store RUONIA weights in dataframe.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        ruonia_1_weight: RUONIA-1 weight
        ruonia_2_weight: RUONIA-2 weight
    """
    master_df.loc[date_idx, 'ruonia_1_weight'] = ruonia_1_weight
    master_df.loc[date_idx, 'ruonia_2_weight'] = ruonia_2_weight


def process_dividend_queue(
    dividend_queue,
    date_idx,
    current_capital,
    master_df,
    pair_names,
    tracking_vars,
    dividend_maturity_days=DIVIDEND_MATURITY_DAYS,
):
    """
    Process pending dividends and add them to capital after configured maturity.
    
    Dividends are held in a queue for the configured number of trading days
    before being applied to capital.
    This simulates the settlement period for dividend payments.
    
    Args:
        dividend_queue: List of pending dividends (date_idx, amount, pair_name, symbol)
        date_idx: Current date index
        current_capital: Current capital
        master_df: Master dataframe
        pair_names: List of pair names
        tracking_vars: Tracking variables dictionary
        
    Returns:
        tuple: (new_dividend_queue, updated_capital)
    """
    current_pending_total = 0.0
    new_dividend_queue = []
    total_dividends_added = 0.0
    
    for dividend_item in dividend_queue:
        div_date_idx, div_amount, div_pair_name, div_symbol = dividend_item
        days_passed = date_idx - div_date_idx
        
        if days_passed >= dividend_maturity_days:
            # Add dividend directly to capital
            current_capital += div_amount
            total_dividends_added += div_amount
            
            # Update tracking variables
            tracking_vars['total_dividend_income'] += div_amount
            tracking_vars['pair_total_dividends'][div_pair_name] += div_amount
        else:
            # Keep in queue
            new_dividend_queue.append(dividend_item)
            current_pending_total += div_amount
            
            # Update individual pending columns
            if div_symbol == 'symbol1':
                master_df.loc[date_idx, f'{div_pair_name}_symbol1_dividend_pending'] += div_amount
            elif div_symbol == 'symbol2':
                master_df.loc[date_idx, f'{div_pair_name}_symbol2_dividend_pending'] += div_amount
    
    # Update capital and dividend tracking for both long receipts and short payments.
    if total_dividends_added != 0:
        master_df.loc[date_idx, 'capital'] = current_capital
        master_df.loc[date_idx, 'capital_end'] = current_capital
        master_df.loc[date_idx, 'dividend_income_today'] = total_dividends_added
        master_df.loc[date_idx, 'total_income_today'] += total_dividends_added
    
    master_df.loc[date_idx, 'total_dividend_pending'] = current_pending_total
    return new_dividend_queue, current_capital


def detect_new_dividends(master_df, date_idx, pair_names, pair_entry_amounts, dividend_queue, current_pending_total, signal_values=None):
    """
    Detect new dividends for active positions and add them to the queue.
    
    Dividend treatment:
    - Long positions: receive 87% of dividend (13% tax)
    - Short positions: pay 87% of dividend (13% tax benefit)
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of pair names
        pair_entry_amounts: Dictionary of position amounts
        dividend_queue: Current dividend queue
        current_pending_total: Current total pending dividends
        
    Returns:
        tuple: (updated_dividend_queue, updated_pending_total)
    """
    for pair_name in pair_names:
        signal_col = f'{pair_name}_signal'
        if signal_col in master_df.columns:
            signal_value = signal_values.get(pair_name, 0) if signal_values is not None else master_df.loc[date_idx, signal_col]
            
            if signal_value != 0 and pair_entry_amounts[pair_name]['amount1'] > 0:
                # Check symbol 1 dividend
                dividend1_col = f'{pair_name}_symbol1_dividend'
                if (dividend1_col in master_df.columns and 
                    not pd.isna(master_df.loc[date_idx, dividend1_col]) and 
                    master_df.loc[date_idx, dividend1_col] != 0):

                    dividend_per_share = master_df.loc[date_idx, dividend1_col]
                    amount = pair_entry_amounts[pair_name]['amount1']

                    # Calculate dividend effect based on position type
                    if signal_value == 1:  # Long symbol1, short symbol2
                        # We receive dividend for long position
                        base_effect_1 = dividend_per_share * amount * 0.87
                    else:  # Short symbol1, long symbol2  
                        # We pay dividend for short position
                        base_effect_1 = -(dividend_per_share * amount * 0.87)

                    # Add to dividend queue
                    dividend_queue.append((date_idx, base_effect_1, pair_name, 'symbol1'))
                    current_pending_total += base_effect_1

            # Do the same for symbol 2
            if signal_value != 0 and pair_entry_amounts[pair_name]['amount2'] > 0:
                dividend2_col = f'{pair_name}_symbol2_dividend'
                if (dividend2_col in master_df.columns and 
                    not pd.isna(master_df.loc[date_idx, dividend2_col]) and 
                    master_df.loc[date_idx, dividend2_col] != 0):

                    dividend_per_share = master_df.loc[date_idx, dividend2_col]
                    amount = pair_entry_amounts[pair_name]['amount2']

                    # Calculate dividend effect based on position type
                    if signal_value == 1:  # Long symbol1, short symbol2
                        # We pay dividend for short position
                        base_effect_2 = -(dividend_per_share * amount * 0.87)
                    else:  # Short symbol1, long symbol2
                        # We receive dividend for long position
                        base_effect_2 = dividend_per_share * amount * 0.87

                    # Add to dividend queue
                    dividend_queue.append((date_idx, base_effect_2, pair_name, 'symbol2'))
                    current_pending_total += base_effect_2
    
    return dividend_queue, current_pending_total


def reset_dividend_pending_columns(master_df, date_idx, pair_names):
    """
    Reset individual dividend pending columns for current date before processing.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of pair names
    """
    for pair_name in pair_names:
        master_df.loc[date_idx, f'{pair_name}_symbol1_dividend_pending'] = 0.0
        master_df.loc[date_idx, f'{pair_name}_symbol2_dividend_pending'] = 0.0


def calculate_commission(master_df, date_idx, pair_name, commission_bps=COMMISSION_BPS):
    """
    Calculate commission based on actual amount changes for each symbol.
    
    Commission = abs(amount - prev_amount) * price * Commission_bp * 0.0001
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_name: Name of the pair
        
    Returns:
        tuple: (total_commission, commission_details dict)
    """
    COMMISSION_RATE = commission_bps * 0.0001
    
    total_commission = 0.0
    commission_details = {}
    
    # Get current amounts from current row
    current_amount1 = master_df.loc[date_idx, f'{pair_name}_symbol1_amount']
    current_amount2 = master_df.loc[date_idx, f'{pair_name}_symbol2_amount']
    
    # Get previous amounts from previous row (if available)
    if date_idx > 0:
        prev_amount1 = master_df.loc[date_idx-1, f'{pair_name}_symbol1_amount']
        prev_amount2 = master_df.loc[date_idx-1, f'{pair_name}_symbol2_amount']

        # Adjust previous amounts for today's split event to avoid charging
        # commission on non-trade corporate-action rescaling.
        split1_col = f'{pair_name}_symbol1_split_ratio'
        split2_col = f'{pair_name}_symbol2_split_ratio'

        split_ratio_1 = master_df.loc[date_idx, split1_col] if split1_col in master_df.columns else 1.0
        split_ratio_2 = master_df.loc[date_idx, split2_col] if split2_col in master_df.columns else 1.0

        if pd.notna(split_ratio_1) and split_ratio_1 > 0 and abs(float(split_ratio_1) - 1.0) > 1e-12:
            prev_amount1 = prev_amount1 * float(split_ratio_1)

        if pd.notna(split_ratio_2) and split_ratio_2 > 0 and abs(float(split_ratio_2) - 1.0) > 1e-12:
            prev_amount2 = prev_amount2 * float(split_ratio_2)
    else:
        # First day - previous amounts are 0
        prev_amount1 = 0.0
        prev_amount2 = 0.0
    
    # Skip if no meaningful changes
    amount_change1 = abs(current_amount1 - prev_amount1)
    amount_change2 = abs(current_amount2 - prev_amount2)
    
    if amount_change1 < 1e-6 and amount_change2 < 1e-6:
        return total_commission, commission_details
    
    # Get current prices
    price1_col = f'{pair_name}_symbol1_price'
    price2_col = f'{pair_name}_symbol2_price'
    
    if (price1_col in master_df.columns and 
        not pd.isna(master_df.loc[date_idx, price1_col]) and 
        amount_change1 > 1e-6):
        
        price1 = master_df.loc[date_idx, price1_col]
        # Calculate commission for symbol 1
        commission1 = amount_change1 * price1 * COMMISSION_RATE
        total_commission += commission1
        commission_details['symbol1'] = commission1
    
    if (price2_col in master_df.columns and 
        not pd.isna(master_df.loc[date_idx, price2_col]) and 
        amount_change2 > 1e-6):
        
        price2 = master_df.loc[date_idx, price2_col]
        # Calculate commission for symbol 2
        commission2 = amount_change2 * price2 * COMMISSION_RATE
        total_commission += commission2
        commission_details['symbol2'] = commission2
    
    return total_commission, commission_details


def update_capital_on_rebalance(master_df, date_idx, pair_names, prev_signals, current_signals, current_capital, pair_entry_amounts, tracking_vars):
    """
    Update capital when signals change - realizes P&L from pairs that remain active.
    
    When rebalancing occurs, pairs that remain active have their accumulated P&L
    realized and added to capital.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of pair names
        prev_signals: Previous signals dictionary
        current_signals: Current signals dictionary
        current_capital: Current capital
        pair_entry_amounts: Dictionary of position amounts
        tracking_vars: Tracking variables dictionary
        
    Returns:
        float: Updated capital
    """
    total_accumulated = 0.0
    
    for pair_name in pair_names:
        prev_signal = prev_signals.get(pair_name, 0)
        current_signal = current_signals.get(pair_name, 0)
        
        # Only include P&L from pairs that remain active
        if prev_signal != 0 and current_signal != 0:
            today_pnl = calculate_pair_mark_to_market_pnl(
                master_df=master_df,
                date_idx=date_idx,
                pair_name=pair_name,
                pair_entry_amounts=pair_entry_amounts,
                signal_value=prev_signal,
            )
                
            total_accumulated += today_pnl
            master_df.loc[date_idx, f'{pair_name}_accumulated'] = today_pnl
            
            # Track this P&L in the tracking variables
            tracking_vars['pair_total_realized_pnl'][pair_name] += today_pnl
            tracking_vars['total_pair_income'] += today_pnl

    if total_accumulated != 0:
        current_capital += total_accumulated
        master_df.loc[date_idx, 'capital'] = current_capital
        
        # Also track in today's income
        master_df.loc[date_idx, 'pair_income_today'] += total_accumulated
        master_df.loc[date_idx, 'total_income_today'] += total_accumulated

    return current_capital


def update_capital_for_closed_positions_no_commission(master_df, date_idx, pair_names, prev_signals, current_signals, current_capital, pair_entry_amounts, tracking_vars):
    """
    Add P&L from closed positions to capital (without commission calculation).
    
    When a position is closed, its final P&L is realized and added to capital.
    Commission is calculated separately.
    
    Args:
        master_df: Master dataframe
        date_idx: Current date index
        pair_names: List of pair names
        prev_signals: Previous signals dictionary
        current_signals: Current signals dictionary
        current_capital: Current capital
        pair_entry_amounts: Dictionary of position amounts
        tracking_vars: Tracking variables dictionary
        
    Returns:
        float: Updated capital
    """
    total_closed_pnl = 0.0
    
    for pair_name in pair_names:
        prev_signal = prev_signals.get(pair_name, 0)
        current_signal = current_signals.get(pair_name, 0)
        
        if prev_signal != 0 and current_signal == 0:
            final_pnl = calculate_pair_mark_to_market_pnl(
                master_df=master_df,
                date_idx=date_idx,
                pair_name=pair_name,
                pair_entry_amounts=pair_entry_amounts,
                signal_value=prev_signal,
            )
                
            total_closed_pnl += final_pnl
            master_df.loc[date_idx, f'{pair_name}_accumulated'] = final_pnl
            
            # Track pair P&L
            tracking_vars['pair_total_realized_pnl'][pair_name] += final_pnl
            tracking_vars['total_pair_income'] += final_pnl
    
    # Apply P&L only (commission handled separately)
    if total_closed_pnl != 0:
        current_capital += total_closed_pnl
        master_df.loc[date_idx, 'capital'] = current_capital
        master_df.loc[date_idx, 'capital_end'] = current_capital
        
        # Track pair income
        master_df.loc[date_idx, 'pair_income_today'] = total_closed_pnl
        master_df.loc[date_idx, 'total_income_today'] += total_closed_pnl

    return current_capital
