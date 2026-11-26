"""
Performance metrics and calculations for pairs trading
"""

import pandas as pd
import numpy as np
import os
import sys

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import COMMISSION_BPS


def calculate_returns(df, signal_column_name, return_column_name, commission_bps=COMMISSION_BPS):
    """
    Calculate returns with commission
    
    Args:
        df: DataFrame with signals and ratios
        signal_column_name: Name of signal column
        return_column_name: Name for return column
        commission_bps: Commission in basis points (e.g., 5 for 0.05%)
        
    Returns:
        DataFrame with calculated returns
    """
    df = df.copy()
    commission = commission_bps / 10000  # Convert basis points to decimal
    
    return_column_name_cumsum = 'cumsum_' + return_column_name
    df[return_column_name] = 1.0
    df['ratio_prev'] = df['ratio'].shift(1)
    df['signal_prev'] = df[signal_column_name].shift(1).fillna(0)
    
    # Calculate returns without commission first
    df.loc[df.signal_prev > 0, return_column_name] = df.loc[df.signal_prev > 0, 'ratio'] / df.loc[df.signal_prev > 0, 'ratio_prev']
    df.loc[df.signal_prev < 0, return_column_name] = df.loc[df.signal_prev < 0, 'ratio_prev'] / df.loc[df.signal_prev < 0, 'ratio']
    
    # Apply commission on entry, exit, and both legs of a direct reversal.
    df['position_change'] = df[signal_column_name] != df['signal_prev']
    commission_turns = df['position_change'].astype(int)
    commission_turns += ((df[signal_column_name] * df['signal_prev']) < 0).astype(int)
    df[return_column_name] *= (1 - commission) ** commission_turns
    
    df[return_column_name_cumsum] = df[return_column_name].cumprod()
    return df


def calculate_drawdown(returns_series):
    """
    Calculate drawdown series from returns series
    
    Args:
        returns_series: Series of returns
        
    Returns:
        Series with drawdown values
    """
    cumulative_returns = (1 + returns_series).cumprod()
    running_max = cumulative_returns.expanding().max()
    drawdown = (cumulative_returns - running_max) / running_max
    return drawdown


def calculate_max_drawdown(returns_series):
    """
    Calculate maximum drawdown from returns series
    
    Args:
        returns_series: Series of returns
        
    Returns:
        Float with maximum drawdown value
    """
    drawdown = calculate_drawdown(returns_series)
    return drawdown.min()


def calculate_calmar_ratio(returns_series, annualization_factor=252):
    """
    Calculate Calmar ratio: CAGR / Max Drawdown
    
    Args:
        returns_series: Series of returns
        annualization_factor: Trading days per year (default 252)
        
    Returns:
        Float with Calmar ratio
    """
    if len(returns_series) < 2:
        return -np.inf
    
    # Calculate CAGR
    total_return = (1 + returns_series).prod() - 1
    periods = len(returns_series)
    cagr = (1 + total_return) ** (annualization_factor / periods) - 1
    
    # Calculate max drawdown
    max_dd = calculate_max_drawdown(returns_series)
    
    # Avoid division by zero or very small numbers
    if max_dd >= -0.001:  # If drawdown is less than 0.1%, consider it zero
        return -np.inf if cagr <= 0 else np.inf
    
    calmar_ratio = cagr / abs(max_dd)
    return calmar_ratio


def calculate_trade_metrics(df, signal_column='signal', return_column='strategy_return', 
                           commission_bps=COMMISSION_BPS, annualization_factor=252):
    """
    Calculate comprehensive trade metrics with proper trade detection and commission
    
    Args:
        df: DataFrame with trading data
        signal_column: Name of signal column
        return_column: Name of return column
        commission_bps: Commission in basis points
        annualization_factor: Trading days per year
        
    Returns:
        Dictionary with comprehensive metrics
    """
    # Make a copy to avoid modifying original
    df_analysis = df.copy()
    
    # Ensure we have required columns
    required_columns = [signal_column, return_column, 'ratio']
    missing_columns = [col for col in required_columns if col not in df_analysis.columns]
    if missing_columns:
        raise ValueError(f"Required columns not found: {missing_columns}")
    
    # Clean data - remove rows without signals or returns
    df_analysis = df_analysis.dropna(subset=[signal_column, return_column])
    
    if len(df_analysis) == 0:
        print("Warning: No valid data after removing NaN values")
        return _empty_metrics()
    
    # Calculate commission factor
    commission = commission_bps / 10000  # Convert basis points to decimal
    commission_factor_entry = (1 - commission)  # Commission on entry
    commission_factor_exit = (1 - commission)   # Commission on exit
    
    # Debug info
    print(f"\nData summary:")
    print(f"  Total days: {len(df_analysis)}")
    print(f"  Signal distribution: {df_analysis[signal_column].value_counts().to_dict()}")
    print(f"  Commission: {commission_bps} bps ({commission:.4%} per trade)")
    
    # 1. IDENTIFY TRADES PROPERLY
    df_analysis['position'] = df_analysis[signal_column]
    
    # Create position change flags (entry, exit, or reversal)
    df_analysis['position_prev'] = df_analysis['position'].shift(1)
    df_analysis['position_change'] = df_analysis['position'] != df_analysis['position_prev']
    
    # Identify trade events
    trade_events = []
    for idx, row in df_analysis.iterrows():
        if pd.isna(row['position_prev']):
            continue
            
        if row['position'] != row['position_prev']:
            # This is a position change
            if row['position_prev'] == 0 and row['position'] != 0:
                # Entry
                trade_events.append({
                    'date': idx,
                    'type': 'entry',
                    'position': row['position'],
                    'ratio': row['ratio'],
                    'price_1': row.get('symbol_1_adj', np.nan),
                    'price_2': row.get('symbol_2_adj', np.nan)
                })
            elif row['position_prev'] != 0 and row['position'] == 0:
                # Exit
                trade_events.append({
                    'date': idx,
                    'type': 'exit',
                    'position': row['position_prev'],  # The position we're exiting
                    'ratio': row['ratio'],
                    'price_1': row.get('symbol_1_adj', np.nan),
                    'price_2': row.get('symbol_2_adj', np.nan)
                })
            elif row['position_prev'] != 0 and row['position'] != 0 and row['position'] != row['position_prev']:
                # Reversal (exit old position and enter new position on same day)
                # First exit old position
                trade_events.append({
                    'date': idx,
                    'type': 'exit',
                    'position': row['position_prev'],
                    'ratio': row['ratio'],
                    'price_1': row.get('symbol_1_adj', np.nan),
                    'price_2': row.get('symbol_2_adj', np.nan)
                })
                # Then enter new position
                trade_events.append({
                    'date': idx,
                    'type': 'entry',
                    'position': row['position'],
                    'ratio': row['ratio'],
                    'price_1': row.get('symbol_1_adj', np.nan),
                    'price_2': row.get('symbol_2_adj', np.nan)
                })
    
    # 2. GROUP EVENTS INTO TRADES
    trades = []
    current_trade = None
    
    for event in trade_events:
        if event['type'] == 'entry':
            if current_trade is None:
                current_trade = {
                    'entry_date': event['date'],
                    'exit_date': None,
                    'position': event['position'],
                    'entry_ratio': event['ratio'],
                    'exit_ratio': None,
                    'entry_price_1': event['price_1'],
                    'entry_price_2': event['price_2'],
                    'exit_price_1': None,
                    'exit_price_2': None,
                    'holding_days': 0,
                    'commission_paid': 0
                }
            else:
                # Should not happen - log warning
                print(f"Warning: Entry without exit at {event['date']}")
        elif event['type'] == 'exit':
            if current_trade is not None and event['position'] == current_trade['position']:
                current_trade['exit_date'] = event['date']
                current_trade['exit_ratio'] = event['ratio']
                current_trade['exit_price_1'] = event['price_1']
                current_trade['exit_price_2'] = event['price_2']
                current_trade['holding_days'] = (event['date'] - current_trade['entry_date']).days
                
                # Calculate trade return BEFORE commission
                if current_trade['position'] == 1:  # Long: buy stock1, sell stock2
                    trade_return_before_commission = (current_trade['exit_ratio'] / current_trade['entry_ratio'] - 1)
                else:  # Short (position = -1): sell stock1, buy stock2
                    trade_return_before_commission = (current_trade['entry_ratio'] / current_trade['exit_ratio'] - 1)
                
                # Apply commission for entry AND exit (round trip)
                trade_return = trade_return_before_commission * commission_factor_entry * commission_factor_exit
                
                # Also track commission cost separately
                commission_cost = trade_return_before_commission * (1 - commission_factor_entry * commission_factor_exit)
                
                current_trade['return_before_commission'] = trade_return_before_commission
                current_trade['return'] = trade_return
                current_trade['commission_paid'] = commission_cost
                trades.append(current_trade.copy())
                current_trade = None
            else:
                print(f"Warning: Exit without matching entry at {event['date']}")
    
    # Handle any open trade at the end
    if current_trade is not None:
        current_trade['exit_date'] = df_analysis.index[-1]
        current_trade['exit_ratio'] = df_analysis['ratio'].iloc[-1]
        current_trade['exit_price_1'] = df_analysis['symbol_1_adj'].iloc[-1] if 'symbol_1_adj' in df_analysis.columns else np.nan
        current_trade['exit_price_2'] = df_analysis['symbol_2_adj'].iloc[-1] if 'symbol_2_adj' in df_analysis.columns else np.nan
        current_trade['holding_days'] = (current_trade['exit_date'] - current_trade['entry_date']).days
        
        # Calculate trade return for open position
        if current_trade['position'] == 1:  # Long
            trade_return_before_commission = (current_trade['exit_ratio'] / current_trade['entry_ratio'] - 1)
        else:  # Short
            trade_return_before_commission = (current_trade['entry_ratio'] / current_trade['exit_ratio'] - 1)
        
        # Apply commission for entry (exit commission not applied since not exited yet)
        trade_return = trade_return_before_commission * commission_factor_entry
        
        commission_cost = trade_return_before_commission * (1 - commission_factor_entry)
        
        current_trade['return_before_commission'] = trade_return_before_commission
        current_trade['return'] = trade_return
        current_trade['commission_paid'] = commission_cost
        trades.append(current_trade)
    
    # 3. CALCULATE TRADE-BASED METRICS
    total_trades = len(trades)
    
    if total_trades == 0:
        print("No trades identified")
        return _empty_metrics()
    
    # Calculate metrics with commission
    trade_returns = [t['return'] for t in trades]
    trade_returns_before_commission = [t.get('return_before_commission', t['return']) for t in trades]
    total_commission = sum(t.get('commission_paid', 0) for t in trades)
    
    winning_trades = sum(1 for r in trade_returns if r > 0)
    win_rate = winning_trades / total_trades
    
    # Profit Factor (with commission)
    gross_profit = sum(r for r in trade_returns if r > 0)
    gross_loss = abs(sum(r for r in trade_returns if r < 0))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else np.inf
    
    # Profit Factor before commission (for comparison)
    gross_profit_before = sum(r for r in trade_returns_before_commission if r > 0)
    gross_loss_before = abs(sum(r for r in trade_returns_before_commission if r < 0))
    profit_factor_before = gross_profit_before / gross_loss_before if gross_loss_before > 0 else np.inf
    
    # Average win/loss
    winning_returns = [r for r in trade_returns if r > 0]
    losing_returns = [r for r in trade_returns if r < 0]
    avg_win = np.mean(winning_returns) if winning_returns else 0
    avg_loss = np.mean(losing_returns) if losing_returns else 0
    
    # Win/loss ratio
    win_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else np.inf
    
    # Holding period statistics
    holding_days = [t['holding_days'] for t in trades]
    avg_holding_period = np.mean(holding_days)
    max_holding_period = np.max(holding_days)
    min_holding_period = np.min(holding_days)
    
    # 4. CALCULATE STRATEGY RETURNS METRICS (already includes commission from calculate_returns)
    strategy_returns = df_analysis[return_column] - 1  # Convert from factors to simple returns
    strategy_returns = strategy_returns.dropna()
    
    if len(strategy_returns) < 2:
        print("Warning: Insufficient return data for strategy metrics")
        return _empty_metrics()
    
    # Basic return statistics
    total_periods = len(strategy_returns)
    total_return = (1 + strategy_returns).prod() - 1
    
    # Annualized return (CAGR)
    cagr = (1 + total_return) ** (annualization_factor / total_periods) - 1
    
    # Daily statistics
    avg_daily_return = strategy_returns.mean()
    std_daily_return = strategy_returns.std()
    
    # Sharpe Ratio (annualized)
    if std_daily_return > 0:
        sharpe_ratio = (avg_daily_return / std_daily_return) * np.sqrt(annualization_factor)
    else:
        sharpe_ratio = 0
    
    # Sortino Ratio (annualized, only downside deviation)
    downside_returns = strategy_returns[strategy_returns < 0]
    downside_std = downside_returns.std() if len(downside_returns) > 0 else 0
    
    if downside_std > 0:
        sortino_ratio = (avg_daily_return / downside_std) * np.sqrt(annualization_factor)
    else:
        sortino_ratio = 0 if avg_daily_return <= 0 else np.inf
    
    # Maximum Drawdown
    cumulative_returns = (1 + strategy_returns).cumprod()
    running_max = cumulative_returns.expanding().max()
    drawdown = (cumulative_returns - running_max) / running_max
    max_drawdown = drawdown.min()
    
    # Drawdown statistics
    avg_drawdown = drawdown.mean()
    
    # Recovery factor
    recovery_factor = total_return / abs(max_drawdown) if max_drawdown < 0 else np.inf
    
    # Calmar Ratio
    calmar_ratio = cagr / abs(max_drawdown) if max_drawdown < 0 else np.inf
    
    # 5. ADDITIONAL METRICS
    # Exposure
    total_days = len(df_analysis)
    days_in_market = (df_analysis['position'] != 0).sum()
    exposure_ratio = days_in_market / total_days
    
    # Long/Short breakdown
    long_trades = [t for t in trades if t['position'] == 1]
    short_trades = [t for t in trades if t['position'] == -1]
    
    long_win_rate = sum(1 for t in long_trades if t['return'] > 0) / len(long_trades) if long_trades else 0
    short_win_rate = sum(1 for t in short_trades if t['return'] > 0) / len(short_trades) if short_trades else 0
    
    # Trade frequency
    trading_days = total_days
    trades_per_year = total_trades * annualization_factor / trading_days if trading_days > 0 else 0
    
    # 6. PRINT TRADE SUMMARY
    print(f"\nTrade Analysis (Commission: {commission_bps} bps):")
    print(f"  Total trades: {total_trades} ({len(long_trades)} long, {len(short_trades)} short)")
    print(f"  Win rate: {win_rate:.2%} (Long: {long_win_rate:.2%}, Short: {short_win_rate:.2%})")
    print(f"  Average holding period: {avg_holding_period:.1f} days")
    print(f"  Market exposure: {exposure_ratio:.2%}")
    print(f"  Total commission cost: {total_commission*100:.2f}% of portfolio")
    print(f"  Profit factor (after commission): {profit_factor:.2f}")
    print(f"  Profit factor (before commission): {profit_factor_before:.2f}")
    
    # 7. RETURN COMPREHENSIVE METRICS
    metrics = {
        # Trade Statistics
        'total_trades': total_trades,
        'long_trades': len(long_trades),
        'short_trades': len(short_trades),
        'win_rate': win_rate,
        'long_win_rate': long_win_rate,
        'short_win_rate': short_win_rate,
        'profit_factor': profit_factor,
        'profit_factor_before_commission': profit_factor_before,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'win_loss_ratio': win_loss_ratio,
        
        # Commission Metrics
        'total_commission_pct': total_commission * 100,
        'commission_per_trade_pct': (total_commission / total_trades * 100) if total_trades > 0 else 0,
        
        # Holding Period
        'avg_holding_period': avg_holding_period,
        'max_holding_period': max_holding_period,
        'min_holding_period': min_holding_period,
        
        # Return Statistics
        'total_return': total_return,
        'cagr': cagr,
        'avg_daily_return': avg_daily_return,
        'std_daily_return': std_daily_return,
        
        # Risk-Adjusted Returns
        'sharpe_ratio': sharpe_ratio,
        'sortino_ratio': sortino_ratio,
        'calmar_ratio': calmar_ratio,
        'recovery_factor': recovery_factor,
        
        # Drawdown
        'max_drawdown': max_drawdown,
        'avg_drawdown': avg_drawdown,
        
        # Exposure & Activity
        'exposure_ratio': exposure_ratio,
        'trades_per_year': trades_per_year,
        
        # Profit/Loss Summary
        'gross_profit': gross_profit,
        'gross_loss': gross_loss,
        'net_profit': gross_profit - gross_loss,
        'gross_profit_before_commission': gross_profit_before,
        'gross_loss_before_commission': gross_loss_before,
        
        # Additional Info
        'total_days': total_days,
        'days_in_market': days_in_market,
        'commission_bps': commission_bps,
        
        # Raw data for further analysis
        'trades': trades,
        'strategy_returns': strategy_returns.tolist(),
        'drawdown_series': drawdown.tolist()
    }
    
    return metrics


def _empty_metrics():
    """Return empty metrics structure"""
    return {
        'total_trades': 0,
        'long_trades': 0,
        'short_trades': 0,
        'win_rate': 0,
        'long_win_rate': 0,
        'short_win_rate': 0,
        'profit_factor': 0,
        'avg_win': 0,
        'avg_loss': 0,
        'win_loss_ratio': 0,
        'avg_holding_period': 0,
        'max_holding_period': 0,
        'min_holding_period': 0,
        'total_return': 0,
        'cagr': 0,
        'avg_daily_return': 0,
        'std_daily_return': 0,
        'sharpe_ratio': 0,
        'sortino_ratio': 0,
        'calmar_ratio': 0,
        'recovery_factor': 0,
        'max_drawdown': 0,
        'avg_drawdown': 0,
        'exposure_ratio': 0,
        'trades_per_year': 0,
        'gross_profit': 0,
        'gross_loss': 0,
        'net_profit': 0,
        'total_days': 0,
        'days_in_market': 0,
        'trades': [],
        'strategy_returns': [],
        'drawdown_series': []
    }
