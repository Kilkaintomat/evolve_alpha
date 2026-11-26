"""
Batch analysis functions for running strategies across multiple pairs

This module provides high-level functions for:
- Running strategies on all pairs with unified interface
- Printing summary statistics
- Creating comparison visualizations
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from signal_functions.data_loader import load_and_prepare_data_xlsx
from signal_functions.colleague_local_walkforward import (
    generate_signals_colleague_b72732df_local_optimized,
    optimize_colleague_b72732df_local_walkforward,
)
from signal_functions.giga_evo_local_walkforward import (
    GIGA_EVO_STRATEGY_NAMES,
    generate_signals_giga_evo_optimized,
    optimize_giga_evo_local_walkforward,
    parse_giga_evo_strategy_type,
)
from signal_functions.upside_filter import attach_upside_filter_features
from signal_functions.cache_utils import build_signal_cache_path
from signal_functions.strategy import (
    generate_signals_adaptive_optimized,
    generate_signals_colleague_b72732df_walkforward,
    generate_signals_std_fixed,
    generate_signals_std_optimized,
    optimize_adaptive_parameters_walkforward,
    optimize_std_parameters_walkforward
)
from signal_functions.metrics import calculate_returns, calculate_trade_metrics


def _analyze_single_pair_worker(args):
    """Run one pair through the existing sequential analyzer.

    This top-level wrapper keeps multiprocessing picklable while reusing the
    exact same per-pair code path as the historical sequential implementation.
    """
    pair, kwargs = args
    return analyze_strategy_on_all_pairs(
        pairs=[pair],
        signal_workers=1,
        **kwargs,
    )


def analyze_strategy_on_all_pairs(
    pairs,
    strategy_type,
    ruonia=None,
    signals_dir=None,
    commission_bps=10,
    start_date=None,
    end_date=None,
    # Parameters for fixed strategy
    fixed_window=100,
    fixed_std_multiplier=2.0,
    # Parameters for walk-forward strategies
    initial_window=252,
    step=63,
    optuna_trials=50,
    performance_window=126,
    optimization_objective='pnl',
    apply_ruonia_filter=False,
    apply_upside_filter=APPLY_UPSIDE_FILTER,
    training_commission_bps=None,
    signal_workers=SIGNAL_WORKERS
):
    """
    Analyze a trading strategy across all pairs
    
    Args:
        pairs: List of (symbol_1, symbol_2) tuples
        strategy_type: 'fixed', 'wf_pnl', 'wf_pnl_ruonia', 'wf_calmar', 'wf_calmar_ruonia', 'wf_calmar_ruonia_halflife', 'wf_calmar_ruonia_std_hl', 'wf_calmar_ruonia_std_hlvol', 'wf_colleague_b72732df', 'wf_colleague_b72732df_local_wf', or a wf_giga_evo_* mode
        ruonia: DataFrame with RUONIA data (required for walk-forward strategies)
        signals_dir: Directory to save signal files
        commission_bps: Commission in basis points
        
        # Fixed strategy parameters
        fixed_window: Window for fixed strategy
        fixed_std_multiplier: Std multiplier for fixed strategy
        
        # Walk-forward strategy parameters
        initial_window: Initial optimization window
        step: Walk-forward step
        optuna_trials: Number of Optuna trials
        performance_window: Performance evaluation window
        optimization_objective: 'pnl' or 'calmar'
        apply_ruonia_filter: Whether to apply RUONIA filter
        signal_workers: Number of pair-level worker processes. `1` preserves
            the historical sequential path; values >1 parallelize independent
            pair walk-forward jobs and merge results in input order.
        
    Returns:
        results_list: List of dictionaries with metrics for each pair
        cumulative_returns_dict: Dictionary with cumulative returns for each pair
    """
    if training_commission_bps is None:
        training_commission_bps = commission_bps

    # Validate strategy type
    valid_strategies = ['fixed', 'wf_pnl', 'wf_pnl_ruonia', 'wf_calmar', 'wf_calmar_ruonia', 'wf_calmar_ruonia_halflife', 'wf_calmar_ruonia_std_hl', 'wf_calmar_ruonia_std_hlvol', 'wf_colleague_b72732df', 'wf_colleague_b72732df_local_wf']
    valid_strategies.extend(GIGA_EVO_STRATEGY_NAMES.keys())
    if strategy_type not in valid_strategies:
        raise ValueError(f"strategy_type must be one of {valid_strategies}")
    
    # Determine strategy configuration
    if strategy_type == 'fixed':
        strategy_name = "Fixed Parameters"
    elif strategy_type == 'wf_pnl':
        strategy_name = "Walk-Forward PnL Optimization"
        optimization_objective = 'pnl'
        apply_ruonia_filter = False
    elif strategy_type == 'wf_pnl_ruonia':
        strategy_name = "Walk-Forward PnL + RUONIA Filter"
        optimization_objective = 'pnl'
        apply_ruonia_filter = True
    elif strategy_type == 'wf_calmar':
        strategy_name = "Walk-Forward Calmar Optimization"
        optimization_objective = 'calmar'
        apply_ruonia_filter = False
    elif strategy_type == 'wf_calmar_ruonia':
        strategy_name = "Walk-Forward Calmar + RUONIA Filter"
        optimization_objective = 'calmar'
        apply_ruonia_filter = True
    elif strategy_type == 'wf_calmar_ruonia_halflife':
        strategy_name = "Walk-Forward Adaptive Half-Life + RUONIA Filter"
        optimization_objective = 'calmar'
        apply_ruonia_filter = True
    elif strategy_type == 'wf_calmar_ruonia_std_hl':
        strategy_name = "Walk-Forward Calmar + RUONIA + Half-Life Gate"
        optimization_objective = 'calmar'
        apply_ruonia_filter = True
    elif strategy_type == 'wf_calmar_ruonia_std_hlvol':
        strategy_name = "Walk-Forward Calmar + RUONIA + Half-Life/Volatility Gates"
        optimization_objective = 'calmar'
        apply_ruonia_filter = True
    elif strategy_type == 'wf_colleague_b72732df':
        strategy_name = "Imported Colleague Winner b72732df"
    elif strategy_type == 'wf_colleague_b72732df_local_wf':
        strategy_name = "Colleague Winner b72732df With Local Walk-Forward"
        optimization_objective = 'calmar'
        apply_ruonia_filter = False
    elif strategy_type in GIGA_EVO_STRATEGY_NAMES:
        giga_core, giga_apply_ruonia = parse_giga_evo_strategy_type(strategy_type)
        strategy_name = f"Giga Evo {giga_core} With Local Walk-Forward"
        optimization_objective = 'calmar'
        apply_ruonia_filter = giga_apply_ruonia
    
    print(f"Analyzing all pairs with {strategy_name} strategy...")
    print("This will take several minutes...")
    print(f"\nPairs to analyze: {pairs}")
    print(f"Total pairs: {len(pairs)}")
    
    if signal_workers is None:
        signal_workers = 1
    signal_workers = max(1, int(signal_workers))

    if signal_workers > 1 and len(pairs) > 1:
        workers = min(signal_workers, len(pairs))
        print(f"Running pair signal generation with {workers} worker processes...")

        worker_kwargs = {
            'strategy_type': strategy_type,
            'ruonia': ruonia,
            'signals_dir': signals_dir,
            'commission_bps': commission_bps,
            'start_date': start_date,
            'end_date': end_date,
            'fixed_window': fixed_window,
            'fixed_std_multiplier': fixed_std_multiplier,
            'initial_window': initial_window,
            'step': step,
            'optuna_trials': optuna_trials,
            'performance_window': performance_window,
            'optimization_objective': optimization_objective,
            'apply_ruonia_filter': apply_ruonia_filter,
            'apply_upside_filter': apply_upside_filter,
            'training_commission_bps': training_commission_bps,
        }

        ctx = mp.get_context('fork') if os.name == 'posix' else None
        executor_kwargs = {'max_workers': workers}
        if ctx is not None:
            executor_kwargs['mp_context'] = ctx

        results_list = []
        cumulative_returns_dict = {}
        worker_args = [(pair, worker_kwargs) for pair in pairs]
        with ProcessPoolExecutor(**executor_kwargs) as executor:
            for worker_results, worker_cumulative in executor.map(_analyze_single_pair_worker, worker_args):
                results_list.extend(worker_results)
                cumulative_returns_dict.update(worker_cumulative)

        print(f"\n✓ Analysis complete! Processed {len(results_list)} pairs successfully.")
        return results_list, cumulative_returns_dict

    results_list = []
    cumulative_returns_dict = {}
    
    for pair in pairs:
        symbol_1, symbol_2 = pair
        print(f"\nProcessing {symbol_1}/{symbol_2}...")
        
        try:
            # Load data
            df_pair = load_and_prepare_data_xlsx(
                symbol_1,
                symbol_2,
                start_date=start_date,
                end_date=end_date,
            )
            use_upside_filter = strategy_type != 'fixed' and apply_upside_filter

            if use_upside_filter:
                df_pair = attach_upside_filter_features(df_pair, symbol_1, symbol_2)
            
            # Apply strategy
            if strategy_type == 'fixed':
                # Fixed parameters strategy
                df_signals = generate_signals_std_fixed(
                    df_pair.copy(),
                    window=fixed_window,
                    std_multiplier=fixed_std_multiplier
                )
                params_history = None
                
            elif strategy_type == 'wf_calmar_ruonia_halflife':
                df_optimized, params_history = optimize_adaptive_parameters_walkforward(
                    df_pair.copy(),
                    ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    optimization_objective=optimization_objective,
                    apply_ruonia_filter=apply_ruonia_filter,
                    apply_upside_filter=use_upside_filter,
                )
                df_signals = generate_signals_adaptive_optimized(df_optimized.copy())

            elif strategy_type == 'wf_calmar_ruonia_std_hl':
                df_optimized, params_history = optimize_std_parameters_walkforward(
                    df_pair.copy(),
                    ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    optimization_objective=optimization_objective,
                    apply_ruonia_filter=apply_ruonia_filter,
                    apply_upside_filter=use_upside_filter,
                    training_commission_bps=training_commission_bps,
                )
                df_signals = generate_signals_std_optimized(
                    df_optimized.copy(),
                    apply_half_life_filter=True,
                    apply_volatility_filter=False,
                )

            elif strategy_type == 'wf_calmar_ruonia_std_hlvol':
                df_optimized, params_history = optimize_std_parameters_walkforward(
                    df_pair.copy(),
                    ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    optimization_objective=optimization_objective,
                    apply_ruonia_filter=apply_ruonia_filter,
                    apply_upside_filter=use_upside_filter,
                    training_commission_bps=training_commission_bps,
                )
                df_signals = generate_signals_std_optimized(
                    df_optimized.copy(),
                    apply_half_life_filter=True,
                    apply_volatility_filter=True,
                )

            elif strategy_type == 'wf_colleague_b72732df':
                df_signals, params_history = generate_signals_colleague_b72732df_walkforward(
                    df_pair.copy(),
                    train_window=252,
                    apply_window=30,
                    optuna_trials=optuna_trials,
                    performance_window=50,
                )

            elif strategy_type == 'wf_colleague_b72732df_local_wf':
                df_optimized, params_history = optimize_colleague_b72732df_local_walkforward(
                    df_pair.copy(),
                    ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    optimization_objective=optimization_objective,
                    apply_ruonia_filter=apply_ruonia_filter,
                )
                df_signals = generate_signals_colleague_b72732df_local_optimized(df_optimized.copy())

            elif strategy_type in GIGA_EVO_STRATEGY_NAMES:
                giga_core, giga_apply_ruonia = parse_giga_evo_strategy_type(strategy_type)
                df_optimized, params_history = optimize_giga_evo_local_walkforward(
                    df_pair.copy(),
                    ruonia,
                    core_name=giga_core,
                    apply_ruonia_filter=giga_apply_ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    training_commission_bps=training_commission_bps,
                )
                df_signals = generate_signals_giga_evo_optimized(df_optimized.copy(), core_name=giga_core)

            else:
                # Walk-forward optimization strategies
                df_optimized, params_history = optimize_std_parameters_walkforward(
                    df_pair.copy(),
                    ruonia,
                    initial_window=initial_window,
                    step=step,
                    optuna_trials=optuna_trials,
                    performance_window=performance_window,
                    optimization_objective=optimization_objective,
                    apply_ruonia_filter=apply_ruonia_filter,
                    apply_upside_filter=use_upside_filter,
                    training_commission_bps=training_commission_bps,
                )
                df_signals = generate_signals_std_optimized(df_optimized.copy())
            
            # Calculate returns
            df_signals = calculate_returns(
                df_signals,
                'signal',
                'strategy_return',
                commission_bps=commission_bps,
            )

            diagnostic_shift_columns = [
                'mr_signal_raw',
                'signal_pre_upside',
                'upside_entry_gate',
                'upside_target',
                'upside_threshold',
                'forecast_long_available',
                'forecast_short_available',
            ]
            for column_name in diagnostic_shift_columns:
                if column_name in df_signals.columns:
                    df_signals[f'{column_name}_prev'] = df_signals[column_name].shift(1)
            
            # Calculate metrics
            metrics = calculate_trade_metrics(df_signals, 'signal', 'strategy_return', commission_bps=commission_bps)
            
            # Store cumulative returns for visualization
            df_signals['cumulative_return'] = df_signals['strategy_return'].cumprod()
            cumulative_returns_dict[f"{symbol_1}/{symbol_2}"] = df_signals[['cumulative_return']].copy()
            
            # Save signals to feather file (if directory provided)
            if signals_dir:
                signal_file = build_signal_cache_path(
                    signals_dir,
                    symbol_1,
                    symbol_2,
                    strategy_type,
                    apply_upside_filter=use_upside_filter,
                )
                df_signals.reset_index().to_feather(signal_file)
                print(f"  💾 Saved signals to {signal_file}")
            
            # Store results
            result = {
                'symbol_1': symbol_1,
                'symbol_2': symbol_2,
                'pair': f"{symbol_1}/{symbol_2}",
                'total_return': metrics['total_return'],
                'cagr': metrics['cagr'],
                'sharpe_ratio': metrics['sharpe_ratio'],
                'calmar_ratio': metrics['calmar_ratio'],
                'max_drawdown': metrics['max_drawdown'],
                'win_rate': metrics['win_rate'],
                'total_trades': metrics['total_trades']
            }
            
            # Add strategy-specific metrics
            if params_history is not None:
                if apply_ruonia_filter:
                    used_count = sum(1 for p in params_history if p['used'])
                    rejected_count = sum(1 for p in params_history if not p['used'])
                    result['windows_used'] = used_count
                    result['windows_rejected'] = rejected_count
                    result['rejection_rate'] = rejected_count / len(params_history) if len(params_history) > 0 else 0
                else:
                    result['optimization_windows'] = len(params_history)
            
            results_list.append(result)
            
            print(f"  ✓ Total Return: {metrics['total_return']*100:.2f}%, Sharpe: {metrics['sharpe_ratio']:.2f}, Calmar: {metrics['calmar_ratio']:.2f}")
            
        except Exception as e:
            print(f"  ✗ Error processing {symbol_1}/{symbol_2}: {e}")
            continue
    
    print(f"\n✓ Analysis complete! Processed {len(results_list)} pairs successfully.")
    
    return results_list, cumulative_returns_dict


def print_strategy_summary(results_df, strategy_name, include_rejection_rate=False):
    """
    Print formatted summary statistics for a strategy
    
    Args:
        results_df: DataFrame with strategy results
        strategy_name: Name of the strategy for display
        include_rejection_rate: Whether to include rejection rate in output
    """
    # Sort by Calmar ratio
    results_df = results_df.sort_values('calmar_ratio', ascending=False)
    
    # Select columns based on whether rejection rate is included
    columns = ['pair', 'total_return', 'cagr', 'sharpe_ratio', 'calmar_ratio', 
               'max_drawdown', 'win_rate', 'total_trades']
    
    if include_rejection_rate and 'rejection_rate' in results_df.columns:
        columns.append('rejection_rate')
    
    print("\n" + "="*120)
    print(f"ALL PAIRS PERFORMANCE SUMMARY - {strategy_name}")
    print("="*120)
    print(results_df[columns].to_string(index=False))
    print("="*120)
    
    # Calculate portfolio statistics
    print("\n" + "="*60)
    print("PORTFOLIO STATISTICS")
    print("="*60)
    print(f"Number of pairs:           {len(results_df)}")
    print(f"Average Total Return:      {results_df['total_return'].mean()*100:7.2f}%")
    print(f"Median Total Return:       {results_df['total_return'].median()*100:7.2f}%")
    print(f"Average CAGR:              {results_df['cagr'].mean()*100:7.2f}%")
    print(f"Average Sharpe Ratio:      {results_df['sharpe_ratio'].mean():7.2f}")
    print(f"Average Calmar Ratio:      {results_df['calmar_ratio'].mean():7.2f}")
    print(f"Average Max Drawdown:      {results_df['max_drawdown'].mean()*100:7.2f}%")
    print(f"Average Win Rate:          {results_df['win_rate'].mean()*100:7.2f}%")
    
    if include_rejection_rate and 'rejection_rate' in results_df.columns:
        print(f"Average Rejection Rate:    {results_df['rejection_rate'].mean()*100:7.2f}%")
    
    print(f"\nProfitable pairs:          {(results_df['total_return'] > 0).sum()} ({(results_df['total_return'] > 0).sum()/len(results_df)*100:.1f}%)")
    print(f"Pairs with Sharpe > 1:     {(results_df['sharpe_ratio'] > 1).sum()} ({(results_df['sharpe_ratio'] > 1).sum()/len(results_df)*100:.1f}%)")
    print(f"Pairs with Calmar > 1:     {(results_df['calmar_ratio'] > 1).sum()} ({(results_df['calmar_ratio'] > 1).sum()/len(results_df)*100:.1f}%)")
    print("="*60)


def plot_mean_returns(cumulative_returns_dict, strategy_name, color='blue'):
    """
    Plot mean cumulative returns across all pairs for a strategy
    
    Args:
        cumulative_returns_dict: Dictionary with cumulative returns for each pair
        strategy_name: Name of the strategy for title
        color: Color for the plot
    """
    # Create dataframe with all pairs' cumulative returns
    cumulative_df = pd.concat(cumulative_returns_dict, axis=1)
    cumulative_df.columns = [col[0] for col in cumulative_df.columns]
    
    # Calculate mean across all pairs
    mean_return = cumulative_df.mean(axis=1)
    std_return = cumulative_df.std(axis=1)
    
    # Create plot
    fig, ax = plt.subplots(figsize=(16, 8))
    
    # Plot individual pairs (light lines)
    for col in cumulative_df.columns:
        ax.plot(cumulative_df.index, cumulative_df[col], alpha=0.2, linewidth=0.5, color='gray')
    
    # Plot mean return (bold line)
    ax.plot(mean_return.index, mean_return, linewidth=3, color=color, 
            label='Mean Return Across All Pairs', zorder=10)
    
    # Add confidence bands (mean ± 1 std)
    ax.fill_between(mean_return.index, 
                    mean_return - std_return, 
                    mean_return + std_return, 
                    alpha=0.2, color=color, label='±1 Std Dev')
    
    # Add reference line
    ax.axhline(y=1.0, color='red', linestyle='--', alpha=0.5, label='Initial Capital', linewidth=1)
    
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Cumulative Return (Multiplier)', fontsize=12)
    ax.set_title(f'Mean Cumulative Return Across All Pairs\n({strategy_name})', 
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=10, loc='upper left')
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()
    
    # Print final statistics
    print(f"\nFinal Statistics:")
    print(f"  Mean final return: {mean_return.iloc[-1]:.2f}x ({(mean_return.iloc[-1]-1)*100:.1f}%)")
    print(f"  Std dev of final returns: {cumulative_df.iloc[-1].std():.2f}")
    print(f"  Best pair: {cumulative_df.iloc[-1].idxmax()} ({cumulative_df.iloc[-1].max():.2f}x)")
    print(f"  Worst pair: {cumulative_df.iloc[-1].idxmin()} ({cumulative_df.iloc[-1].min():.2f}x)")
    print(f"  Pairs above initial capital: {(cumulative_df.iloc[-1] > 1).sum()}/{len(cumulative_df.columns)}")


def create_strategy_comparison_table(all_results_dict, all_cumulative_dict):
    """
    Create comparison table for all strategies
    
    Args:
        all_results_dict: Dictionary with {strategy_name: results_list} for each strategy
        all_cumulative_dict: Dictionary with {strategy_name: cumulative_returns_dict} for each strategy
        
    Returns:
        comparison_df: DataFrame with comparison metrics
    """
    strategy_comparison = []
    
    for strategy_name, results_list in all_results_dict.items():
        if len(results_list) > 0:
            results_df = pd.DataFrame(results_list)
            cumulative_dict = all_cumulative_dict[strategy_name]
            
            # Calculate mean total return from cumulative returns (consistent with graph)
            cumulative_df_temp = pd.concat(cumulative_dict, axis=1)
            cumulative_df_temp.columns = [col[0] for col in cumulative_df_temp.columns]
            mean_final_return = cumulative_df_temp.iloc[-1].mean() - 1  # Convert multiplier to return
            
            strategy_comparison.append({
                'Strategy': strategy_name,
                'Mean Total Return': mean_final_return,
                'Mean Max Drawdown': results_df['max_drawdown'].mean(),
                'Mean Sharpe': results_df['sharpe_ratio'].mean(),
                'Mean Calmar': results_df['calmar_ratio'].mean(),
                'Mean Win Rate': results_df['win_rate'].mean(),
                'Mean Total Trades': results_df['total_trades'].mean(),
                'Profitable Pairs': (results_df['total_return'] > 0).sum()
            })
    
    comparison_df = pd.DataFrame(strategy_comparison)
    
    # Print formatted table
    print("\n" + "="*140)
    print("STRATEGY COMPARISON TABLE")
    print("="*140)
    formatted_df = comparison_df.copy()
    formatted_df['Mean Total Return'] = formatted_df['Mean Total Return'].apply(lambda x: f"{x*100:.2f}%")
    formatted_df['Mean Max Drawdown'] = formatted_df['Mean Max Drawdown'].apply(lambda x: f"{x*100:.2f}%")
    formatted_df['Mean Sharpe'] = formatted_df['Mean Sharpe'].apply(lambda x: f"{x:.2f}")
    formatted_df['Mean Calmar'] = formatted_df['Mean Calmar'].apply(lambda x: f"{x:.2f}")
    formatted_df['Mean Win Rate'] = formatted_df['Mean Win Rate'].apply(lambda x: f"{x*100:.2f}%")
    formatted_df['Mean Total Trades'] = formatted_df['Mean Total Trades'].apply(lambda x: f"{x:.0f}")
    formatted_df['Profitable Pairs'] = formatted_df['Profitable Pairs'].apply(lambda x: f"{x}")
    
    print(formatted_df.to_string(index=False))
    print("="*140)
    
    return comparison_df


def plot_strategy_comparison(all_cumulative_dict, colors=None):
    """
    Plot mean returns across all pairs for multiple strategies on one graph
    
    Args:
        all_cumulative_dict: Dictionary with {strategy_name: cumulative_returns_dict}
        colors: Dictionary with {strategy_name: color} or None for default colors
    """
    if colors is None:
        default_colors = ['blue', 'green', 'orange', 'red', 'purple', 'brown', 'pink']
        colors = {name: default_colors[i % len(default_colors)] 
                 for i, name in enumerate(all_cumulative_dict.keys())}
    
    fig, ax = plt.subplots(figsize=(18, 10))
    
    strategies_data = []
    
    for strategy_name, cumulative_dict in all_cumulative_dict.items():
        if len(cumulative_dict) > 0:
            cumulative_df = pd.concat(cumulative_dict, axis=1)
            cumulative_df.columns = [col[0] for col in cumulative_df.columns]
            mean_return = cumulative_df.mean(axis=1)
            color = colors.get(strategy_name, 'blue')
            strategies_data.append((strategy_name, mean_return, color))
    
    # Plot all strategies
    for strategy_name, mean_return, color in strategies_data:
        ax.plot(mean_return.index, mean_return, linewidth=2.5, color=color, 
                label=strategy_name, alpha=0.85)
    
    # Add reference line
    ax.axhline(y=1.0, color='black', linestyle='--', alpha=0.5, label='Initial Capital', linewidth=1.5)
    
    ax.set_xlabel('Date', fontsize=13)
    ax.set_ylabel('Cumulative Return (Multiplier)', fontsize=13)
    ax.set_title('Mean Cumulative Returns Across All Pairs - Strategy Comparison', 
                 fontsize=16, fontweight='bold')
    ax.legend(fontsize=11, loc='upper left')
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()
    
    # Print final statistics for all strategies
    print("\n" + "="*100)
    print("FINAL STATISTICS FOR ALL STRATEGIES")
    print("="*100)
    for strategy_name, mean_return, _ in strategies_data:
        final_return = mean_return.iloc[-1]
        print(f"{strategy_name:40s}: {final_return:.2f}x ({(final_return-1)*100:7.2f}%)")
    print("="*100)
