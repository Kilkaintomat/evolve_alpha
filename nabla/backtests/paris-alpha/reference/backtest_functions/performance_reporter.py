"""
Performance Reporter Module

Generates comprehensive performance reports with advanced metrics including:
- Alpha (mean annual outperformance vs RUONIA)
- Beta (correlation with IMOEX market index)
- Sharpe ratio (risk-adjusted returns)
- Income breakdown (RUONIA, dividends, trading P&L)
"""

import numpy as np
import pandas as pd
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import INITIAL_CAPITAL


def _first_positive_row_index(frame, value_columns):
    """Return the first row index where all requested value columns are strictly positive."""
    if frame.empty:
        return None

    positive_mask = np.ones(len(frame), dtype=bool)
    for column in value_columns:
        if column in frame.columns:
            values = pd.to_numeric(frame[column], errors='coerce')
            positive_mask &= values.gt(0).to_numpy()

    positive_indices = np.flatnonzero(positive_mask)
    if len(positive_indices) == 0:
        return None

    return int(positive_indices[0])


def _build_metric_frame(master_df, include_market=False):
    """Build a date-aligned metric frame with interval-aware return series."""
    required_columns = ['date', 'portfolio_value']
    if not set(required_columns).issubset(master_df.columns):
        return pd.DataFrame()

    metric_df = master_df.copy()
    metric_df['date'] = pd.to_datetime(metric_df['date'], errors='coerce')
    metric_df = metric_df.dropna(subset=['date']).sort_values('date').reset_index(drop=True)

    start_columns = ['portfolio_value']
    if 'ruonia_1_baseline' in metric_df.columns:
        start_columns.append('ruonia_1_baseline')
    start_index = _first_positive_row_index(metric_df, start_columns)
    if start_index is not None:
        metric_df = metric_df.iloc[start_index:].reset_index(drop=True)

    if metric_df.empty:
        return pd.DataFrame()

    if 'calendar_days_since_prev' in metric_df.columns:
        gap_days = pd.to_numeric(metric_df['calendar_days_since_prev'], errors='coerce').fillna(1)
    else:
        gap_days = metric_df['date'].diff().dt.days.fillna(1)
    metric_df['calendar_days_since_prev'] = gap_days.clip(lower=1).astype(int)

    metric_df['strategy_interval_return'] = metric_df['portfolio_value'].pct_change()
    metric_df['strategy_interval_return'] = metric_df['strategy_interval_return'].where(
        np.isfinite(metric_df['strategy_interval_return'])
    )

    if 'ruonia_1_period_return' in metric_df.columns:
        metric_df['ruonia_interval_return'] = pd.to_numeric(metric_df['ruonia_1_period_return'], errors='coerce')
    elif 'ruonia_1_daily_return' in metric_df.columns:
        daily_return = pd.to_numeric(metric_df['ruonia_1_daily_return'], errors='coerce')
        metric_df['ruonia_interval_return'] = daily_return * metric_df['calendar_days_since_prev']
    else:
        metric_df['ruonia_interval_return'] = np.nan

    metric_df['ruonia_interval_return'] = metric_df['ruonia_interval_return'].where(
        np.isfinite(metric_df['ruonia_interval_return'])
    )

    valid_strategy = metric_df['strategy_interval_return'] > -1
    valid_ruonia = metric_df['ruonia_interval_return'] > -1
    metric_df['strategy_log_daily_return'] = np.where(
        valid_strategy,
        np.log1p(metric_df['strategy_interval_return']) / metric_df['calendar_days_since_prev'],
        np.nan,
    )
    metric_df['ruonia_log_daily_return'] = np.where(
        valid_ruonia,
        np.log1p(metric_df['ruonia_interval_return']) / metric_df['calendar_days_since_prev'],
        np.nan,
    )

    if include_market and 'imoex_value' in metric_df.columns:
        metric_df['market_interval_return'] = metric_df['imoex_value'].pct_change()
        metric_df['market_interval_return'] = metric_df['market_interval_return'].where(
            np.isfinite(metric_df['market_interval_return'])
        )
        valid_market = metric_df['market_interval_return'] > -1
        metric_df['market_log_daily_return'] = np.where(
            valid_market,
            np.log1p(metric_df['market_interval_return']) / metric_df['calendar_days_since_prev'],
            np.nan,
        )

    return metric_df


def calculate_portfolio_cagr(master_df, value_column='portfolio_value'):
    """Calculate CAGR from a portfolio value series using actual calendar elapsed time."""
    if value_column not in master_df.columns or 'date' not in master_df.columns:
        return 0.0

    value_df = master_df[['date', value_column]].copy()
    value_df['date'] = pd.to_datetime(value_df['date'], errors='coerce')
    value_df[value_column] = pd.to_numeric(value_df[value_column], errors='coerce')
    value_df = value_df.dropna(subset=['date', value_column]).sort_values('date')

    start_index = _first_positive_row_index(value_df, [value_column])
    if start_index is not None:
        value_df = value_df.iloc[start_index:]

    if len(value_df) < 2:
        return 0.0

    start_value = float(value_df[value_column].iloc[0])
    end_value = float(value_df[value_column].iloc[-1])
    if start_value <= 0 or end_value <= 0:
        return 0.0

    elapsed_years = max((value_df['date'].iloc[-1] - value_df['date'].iloc[0]).days / 365.25, 1 / 365.25)
    return (end_value / start_value) ** (1 / elapsed_years) - 1


def calculate_portfolio_max_drawdown(master_df, value_column='portfolio_value'):
    """Calculate max drawdown directly from portfolio value levels."""
    if value_column not in master_df.columns:
        return 0.0

    values = pd.to_numeric(master_df[value_column], errors='coerce').dropna()
    if len(values) < 2:
        return 0.0

    running_peak = values.cummax()
    drawdown = values / running_peak - 1
    return float(drawdown.min())


def calculate_calmar_ratio(master_df, value_column='portfolio_value'):
    """Calculate Calmar ratio as CAGR divided by absolute max drawdown."""
    cagr = calculate_portfolio_cagr(master_df, value_column=value_column)
    max_drawdown = calculate_portfolio_max_drawdown(master_df, value_column=value_column)

    if max_drawdown >= 0:
        return np.inf if cagr > 0 else 0.0

    return cagr / abs(max_drawdown)


def calculate_calendar_year_returns(master_df, value_columns):
    """Calculate calendar-year returns from year-end levels for selected value columns."""
    if 'date' not in master_df.columns:
        return pd.DataFrame()

    returns_df = master_df[['date', *value_columns]].copy()
    returns_df['date'] = pd.to_datetime(returns_df['date'], errors='coerce')
    returns_df = returns_df.dropna(subset=['date']).sort_values('date').set_index('date')

    for column in value_columns:
        returns_df[column] = pd.to_numeric(returns_df[column], errors='coerce')

    reset_returns_df = returns_df.reset_index()
    start_index = _first_positive_row_index(reset_returns_df, value_columns)
    if start_index is not None:
        returns_df = reset_returns_df.iloc[start_index:].set_index('date')

    if returns_df.empty:
        return pd.DataFrame()

    year_end_values = returns_df[value_columns].resample('Y').last()
    annual_returns = year_end_values.pct_change()

    first_year = returns_df.index.year.min()
    first_year_values = returns_df.loc[returns_df.index.year == first_year, value_columns]
    if not first_year_values.empty:
        annual_returns.iloc[0] = year_end_values.iloc[0] / first_year_values.iloc[0] - 1

    annual_returns.index = annual_returns.index.year
    annual_returns.index.name = 'Year'
    return annual_returns


def calculate_strategy_trade_metrics(master_df):
    """
    Calculate strategy-level trade activity and realized trade profit metrics.

    Metrics are computed from realized pair P&L segments on rebalance days,
    split by previous signal direction (long or short spread).

    Args:
        master_df: DataFrame with backtest results and pair-level columns

    Returns:
        dict: Mean trades and mean realized profit metrics
    """
    pair_names = [col[:-7] for col in master_df.columns if col.endswith('_signal')]
    if len(pair_names) == 0:
        return {
            'Mean Trades Total': 0.0,
            'Mean Trades/Month': 0.0,
            'Mean Trades/Year': 0.0,
            'Mean Profit/Long Trade (RUB)': 0.0,
            'Mean Profit/Short Trade (RUB)': 0.0,
        }

    dates = pd.to_datetime(master_df['date'])
    span_days = max((dates.max() - dates.min()).days, 1)
    months = span_days / 30.44
    years = span_days / 365.25

    trades_total_by_pair = []
    long_trade_profits = []
    short_trade_profits = []
    signals_changed = master_df['signals_changed'].fillna(False).astype(bool)

    for pair_name in pair_names:
        signal_col = f'{pair_name}_signal'
        accumulated_col = f'{pair_name}_accumulated'

        if accumulated_col not in master_df.columns:
            trades_total_by_pair.append(0)
            continue

        signal = master_df[signal_col].fillna(0)
        prev_signal = signal.shift(1).fillna(0)
        realized_trade_mask = signals_changed & (prev_signal != 0)
        realized_pnl = master_df[accumulated_col].fillna(0)

        trades_total_by_pair.append(int(realized_trade_mask.sum()))
        long_trade_profits.extend(realized_pnl[realized_trade_mask & (prev_signal > 0)].tolist())
        short_trade_profits.extend(realized_pnl[realized_trade_mask & (prev_signal < 0)].tolist())

    mean_trades_total = float(np.mean(trades_total_by_pair)) if trades_total_by_pair else 0.0

    return {
        'Mean Trades Total': mean_trades_total,
        'Mean Trades/Month': mean_trades_total / months if months > 0 else 0.0,
        'Mean Trades/Year': mean_trades_total / years if years > 0 else 0.0,
        'Mean Profit/Long Trade (RUB)': float(np.mean(long_trade_profits)) if long_trade_profits else 0.0,
        'Mean Profit/Short Trade (RUB)': float(np.mean(short_trade_profits)) if short_trade_profits else 0.0,
    }


def calculate_alpha(master_df):
    """
    Calculate Alpha: Mean Annual Outperformance
    Counts ACTUAL yearly periods, not daily rolling windows
    
    Args:
        master_df: DataFrame with portfolio_value and ruonia_1_baseline columns
        
    Returns:
        Float with alpha value
    """
    try:
        if 'portfolio_value' not in master_df.columns or 'ruonia_1_baseline' not in master_df.columns:
            print("Warning: Missing required columns for alpha calculation")
            return 0.0

        annual_returns = calculate_calendar_year_returns(master_df, ['portfolio_value', 'ruonia_1_baseline'])
        if annual_returns.empty:
            print("Warning: No valid yearly periods found for alpha calculation")
            return 0.0

        complete_year_returns = annual_returns.iloc[1:].copy()
        last_date = pd.to_datetime(master_df['date'], errors='coerce').dropna().max()
        if not complete_year_returns.empty and pd.notna(last_date) and last_date.month < 12:
            complete_year_returns = complete_year_returns.iloc[:-1]

        if complete_year_returns.empty:
            print("Warning: No complete annual periods found for alpha calculation")
            return 0.0

        alphas = complete_year_returns['portfolio_value'] - complete_year_returns['ruonia_1_baseline']
        alpha_mean = float(alphas.mean())

        print(f"  Alpha calculated over {len(alphas)} calendar-year periods")
        print(f"  Yearly alphas: {[f'{a:.4f}' for a in alphas.tolist()]}")
        return alpha_mean
        
    except Exception as e:
        print(f"Error calculating alpha: {e}")
        return 0.0


def calculate_beta(master_df):
    """
    Calculate Beta: cov(strategy_returns, market_returns) / var(market_returns)
    Using daily returns: close_t / close_(t-1) - 1
    
    Args:
        master_df: DataFrame with portfolio_value and imoex_value columns
        
    Returns:
        Float with beta value
    """
    try:
        if 'portfolio_value' not in master_df.columns:
            print("Warning: Missing portfolio_value for beta calculation")
            return 0.0
        
        # Check if we have IMOEX data
        if 'imoex_value' not in master_df.columns:
            print("Warning: Missing IMOEX data for beta calculation")
            return 0.0
        
        metric_df = _build_metric_frame(master_df, include_market=True)
        if metric_df.empty or 'market_log_daily_return' not in metric_df.columns:
            print("Warning: Not enough data for beta calculation")
            return 0.0

        aligned_df = metric_df[['strategy_log_daily_return', 'market_log_daily_return']].dropna()
        strategy_returns_aligned = aligned_df['strategy_log_daily_return']
        market_returns_aligned = aligned_df['market_log_daily_return']
        
        if len(strategy_returns_aligned) < 2:
            print("Warning: Not enough data for beta calculation")
            return 0.0
        
        # Calculate beta: cov(strategy, market) / var(market)
        covariance = strategy_returns_aligned.cov(market_returns_aligned)
        market_variance = market_returns_aligned.var()
        
        if market_variance == 0:
            print("Warning: Market variance is zero, cannot calculate beta")
            return 0.0
        
        beta = covariance / market_variance
        
        print(f"  Beta calculated over {len(strategy_returns_aligned)} calendar-normalized intervals")
        print(f"  Strategy-Market covariance: {covariance:.6f}")
        print(f"  Market variance: {market_variance:.6f}")
        
        return beta
        
    except Exception as e:
        print(f"Error calculating beta: {e}")
        return 0.0


def calculate_sharpe_ratio(master_df):
    """
    Calculate Sharpe Ratio: (mean_return - risk_free_rate) / std_deviation
    Using daily returns and annualizing
    
    Args:
        master_df: DataFrame with portfolio_value and ruonia_1_daily_return columns
        
    Returns:
        Float with Sharpe ratio
    """
    try:
        metric_df = _build_metric_frame(master_df)
        if metric_df.empty:
            print("Warning: Missing required columns for Sharpe ratio calculation")
            return 0.0

        aligned_df = metric_df[['strategy_log_daily_return', 'ruonia_log_daily_return']].dropna()
        if len(aligned_df) < 2:
            print("Warning: Not enough data for Sharpe ratio calculation")
            return 0.0

        excess_returns = aligned_df['strategy_log_daily_return'] - aligned_df['ruonia_log_daily_return']

        annual_factor = 365.25
        mean_excess_return = float(excess_returns.mean()) * annual_factor
        std_excess_return = float(excess_returns.std()) * (annual_factor ** 0.5)
        
        if std_excess_return == 0:
            return 0.0
        
        # Sharpe ratio
        sharpe_ratio = mean_excess_return / std_excess_return
        
        print(f"  Sharpe ratio calculated over {len(excess_returns)} calendar-normalized intervals")
        return sharpe_ratio
        
    except Exception as e:
        print(f"Error calculating Sharpe ratio: {e}")
        return 0.0


def generate_performance_report(master_df, pair_names, tracking_vars):
    """
    Generate end-of-simulation performance report with comprehensive metrics.
    
    Reports:
    - Overall performance (returns)
    - Income breakdown (RUONIA, dividends, trading, commission)
    - Advanced metrics (alpha, beta, Sharpe ratio)
    - Per-pair performance
    
    Args:
        master_df: Master dataframe with backtest results
        pair_names: List of pair names
        tracking_vars: Tracking variables dictionary
    """
    print("\n" + "="*80)
    print("PORTFOLIO PERFORMANCE REPORT")
    print("="*80)
    
    # Calculate basic metrics
    initial_capital = INITIAL_CAPITAL
    final_capital = master_df['capital_end'].iloc[-1]
    total_return = (final_capital - initial_capital) / initial_capital * 100
    
    print(f"\nOVERALL PERFORMANCE:")
    print(f"Initial Capital: {initial_capital:,.2f} RUB")
    print(f"Final Capital: {final_capital:,.2f} RUB") 
    print(f"Total Return: {total_return:.2f}%")
    
    # Income breakdown
    print(f"\nINCOME BREAKDOWN:")
    print(f"RUONIA Income: {tracking_vars['total_ruonia_income']:,.2f} RUB")
    print(f"Dividend Income: {tracking_vars['total_dividend_income']:,.2f} RUB")
    print(f"Pair Trading P&L: {tracking_vars['total_pair_income']:,.2f} RUB")
    print(f"Total Commission: {tracking_vars['total_commission_paid']:,.2f} RUB")
    
    # Verification
    calculated_final = (initial_capital + 
                       tracking_vars['total_ruonia_income'] + 
                       tracking_vars['total_dividend_income'] + 
                       tracking_vars['total_pair_income'] - 
                       tracking_vars['total_commission_paid'])
    
    print(f"\nVERIFICATION:")
    print(f"Calculated Final Capital: {calculated_final:,.2f} RUB")
    print(f"Actual Final Capital: {final_capital:,.2f} RUB")
    print(f"Difference: {final_capital - calculated_final:,.2f} RUB")
    
    # Calculate advanced metrics
    print(f"\nADVANCED METRICS:")
    
    # Check if we have the required data for metrics
    has_portfolio_data = 'portfolio_value' in master_df.columns and master_df['portfolio_value'].notna().any()
    has_imoex_data = 'imoex_value' in master_df.columns and master_df['imoex_value'].notna().any()
    has_ruonia_returns = (
        ('ruonia_1_period_return' in master_df.columns and master_df['ruonia_1_period_return'].notna().any())
        or ('ruonia_1_daily_return' in master_df.columns and master_df['ruonia_1_daily_return'].notna().any())
    )
    
    if has_portfolio_data:
        # 1. Alpha (Mean Annual Outperformance)
        alpha_mean = calculate_alpha(master_df)
        print(f"Alpha (Mean Annual Outperformance): {alpha_mean:.4f}")
        
        # 2. Beta - only if we have IMOEX data
        if has_imoex_data:
            beta = calculate_beta(master_df)
            print(f"Beta: {beta:.4f}")
        else:
            print(f"Beta: N/A (Missing IMOEX data)")
        
        # 3. Sharpe Ratio - only if we have RUONIA returns
        if has_ruonia_returns:
            sharpe_ratio = calculate_sharpe_ratio(master_df)
            print(f"Sharpe Ratio: {sharpe_ratio:.4f}")
        else:
            print(f"Sharpe Ratio: N/A (Missing RUONIA returns data)")
    else:
        print("Advanced metrics: N/A (Portfolio data not available)")
    
    # Pair performance
    print(f"\nPAIR PERFORMANCE:")
    print(f"{'Pair':<20} {'Realized P&L':<15} {'Commission':<15} {'Net P&L':<15}")
    print("-" * 65)
    
    for pair_name in pair_names:
        pnl = tracking_vars['pair_total_realized_pnl'][pair_name]
        commission = tracking_vars['pair_total_commission'].get(pair_name, 0.0)
        net_pnl = pnl - commission
        print(f"{pair_name:<20} {pnl:>12,.2f} {commission:>12,.2f} {net_pnl:>12,.2f}")
    
    print("="*80)
