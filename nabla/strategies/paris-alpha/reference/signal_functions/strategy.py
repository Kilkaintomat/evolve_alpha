"""
Trading strategy functions for pairs trading (standard deviation strategy only)

This module contains functions for:
- Simple signal generation with fixed parameters (educational)
- Walk-forward parameter optimization
- RUONIA performance filtering
- Complete pipeline for batch processing
"""

import pandas as pd
import numpy as np
import os
import sys
import optuna
from pyarrow import feather

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import *
from signal_functions.metrics import calculate_returns, calculate_calmar_ratio


# ============================================================================
# CORE SIGNAL GENERATION FUNCTIONS
# ============================================================================

def add_std(df, window, std_multiplier):
    """
    Add standard deviation bands to the DataFrame
    
    Args:
        df: DataFrame with log_ratio column
        window: Rolling window size
        std_multiplier: Standard deviation multiplier for bands
        
    Returns:
        DataFrame with added columns for mean, std, and bands
    """
    df = df.copy()
    df['median'] = df['log_ratio'].rolling(window).mean()
    df['std'] = df['log_ratio'].rolling(window).std()
    df['upper_band'] = df['median'] + df['std'] * std_multiplier
    df['lower_band'] = df['median'] + df['std'] * (-std_multiplier)
    return df


def generate_signals_std_fixed(df, window=100, std_multiplier=2.0):
    """
    Generate trading signals using fixed STD parameters
    
    This is the simplest approach - uses constant parameters throughout.
    Good for understanding the basic strategy logic.
    
    Args:
        df: DataFrame with log_ratio column
        window: Rolling window for mean/std calculation
        std_multiplier: How many standard deviations for entry/exit
        
    Returns:
        DataFrame with signals and bands
    """
    df = df.copy()
    
    # Add standard deviation bands
    df = add_std(df, window, std_multiplier)
    
    # Generate signals using the bands
    df = generate_signals_from_bands(
        df, 
        upper_sell_col='upper_band',
        upper_buy_col='median',  # Exit short at mean
        lower_buy_col='lower_band',
        lower_sell_col='median'  # Exit long at mean
    )
    
    return df


def generate_signals_from_bands(df, column_name='signal',
                                 upper_sell_col='upper_band', 
                                 upper_buy_col='median', 
                                 lower_buy_col='lower_band', 
                                 lower_sell_col='median'):
    """
    Generate trading signals based on threshold bands
    
    Signal logic:
    - Enter short (-1) when log_ratio > upper_sell threshold
    - Exit short (0) when log_ratio < upper_buy threshold
    - Enter long (1) when log_ratio < lower_buy threshold
    - Exit long (0) when log_ratio > lower_sell threshold
    
    Args:
        df: DataFrame with threshold columns
        column_name: Name for the signal column
        upper_sell_col: Column for short entry threshold
        upper_buy_col: Column for short exit threshold
        lower_buy_col: Column for long entry threshold
        lower_sell_col: Column for long exit threshold
        
    Returns:
        DataFrame with signal column added
    """
    df = df.copy()
    
    # Drop rows with NaN in threshold columns
    required_cols = [upper_sell_col, upper_buy_col, lower_buy_col, lower_sell_col]
    cols_to_drop = [col for col in required_cols if col in df.columns]
    df = df.dropna(subset=cols_to_drop)

    # Generate signals using state machine logic
    position = 0
    signals = []
    
    for _, row in df.iterrows():
        if position == 0:  # Flat - look for entry
            if row['log_ratio'] > row[upper_sell_col]:
                position = -1  # Enter short
            elif row['log_ratio'] < row[lower_buy_col]:
                position = 1  # Enter long
        elif position == -1:  # Short position - look for exit
            if row['log_ratio'] < row[upper_buy_col]:
                position = 0  # Exit short
        elif position == 1:  # Long position - look for exit
            if row['log_ratio'] > row[lower_sell_col]:
                position = 0  # Exit long
                
        signals.append(position)
    
    df[column_name] = signals
    return df


def apply_upside_entry_gate(df, base_signal_col, output_signal_col='signal', threshold_col='upside_threshold', apply_upside_filter=False):
    """Build a stateful final signal series that gates only new entries and reversals."""
    df = df.copy()

    df['upside_target'] = np.nan
    df['upside_entry_gate'] = 0
    df['forecast_long_available'] = False
    df['forecast_short_available'] = False

    filtered_signal = 0
    filtered_signals = []

    for idx, row in df.iterrows():
        desired_signal = row.get(base_signal_col, 0)
        if pd.isna(desired_signal):
            desired_signal = 0
        desired_signal = int(np.sign(desired_signal))

        target_value = np.nan
        gate_value = 1 if desired_signal == 0 else 0
        forecast_long_available = False
        forecast_short_available = False

        if desired_signal > 0:
            long_ratio = row.get('symbol_1_forecast_ratio', np.nan)
            short_ratio = row.get('symbol_2_forecast_ratio', np.nan)
            forecast_long_available = bool(row.get('symbol_1_forecast_available', False))
            forecast_short_available = bool(row.get('symbol_2_forecast_available', False))
        elif desired_signal < 0:
            long_ratio = row.get('symbol_2_forecast_ratio', np.nan)
            short_ratio = row.get('symbol_1_forecast_ratio', np.nan)
            forecast_long_available = bool(row.get('symbol_2_forecast_available', False))
            forecast_short_available = bool(row.get('symbol_1_forecast_available', False))
        else:
            long_ratio = np.nan
            short_ratio = np.nan

        if desired_signal != 0 and forecast_long_available and forecast_short_available and pd.notna(long_ratio) and pd.notna(short_ratio):
            target_value = float(long_ratio) - float(short_ratio)

        if desired_signal != 0:
            if apply_upside_filter:
                threshold_value = row.get(threshold_col, np.nan)
                gate_value = int(
                    pd.notna(target_value)
                    and pd.notna(threshold_value)
                    and float(target_value) >= float(threshold_value)
                )
            else:
                gate_value = 1

        if filtered_signal == 0:
            next_filtered_signal = desired_signal if (desired_signal != 0 and gate_value == 1) else 0
        else:
            if desired_signal == filtered_signal:
                next_filtered_signal = filtered_signal
            elif desired_signal == 0:
                next_filtered_signal = 0
            else:
                next_filtered_signal = desired_signal if gate_value == 1 else 0

        filtered_signal = next_filtered_signal
        filtered_signals.append(filtered_signal)

        df.at[idx, 'upside_target'] = target_value
        df.at[idx, 'upside_entry_gate'] = gate_value
        df.at[idx, 'forecast_long_available'] = forecast_long_available
        df.at[idx, 'forecast_short_available'] = forecast_short_available

    df[output_signal_col] = filtered_signals
    return df


def apply_regime_entry_gate(
    df,
    base_signal_col,
    output_signal_col='signal',
    apply_half_life_filter=False,
    apply_volatility_filter=False,
    volatility_window=20,
    volatility_lookback=100,
    volatility_quantile=0.90,
):
    """Gate only new entries and reversals using half-life and volatility regime checks."""
    df = df.copy()
    row_count = len(df)
    log_ratio_values = df['log_ratio'].to_numpy(dtype=float)

    half_life_window_series = None
    if 'window_std' in df.columns:
        half_life_window_series = df['window_std'].to_numpy(dtype=float)
    else:
        half_life_window_series = np.full(row_count, np.nan)

    realized_vol = df['log_ratio'].diff().rolling(volatility_window).std()
    vol_threshold = realized_vol.rolling(
        volatility_lookback,
        min_periods=max(volatility_window, volatility_lookback // 2),
    ).quantile(volatility_quantile)

    half_life_values = np.full(row_count, np.nan)
    half_life_pass = np.ones(row_count, dtype=int)

    if apply_half_life_filter:
        for i in range(row_count):
            window_value = half_life_window_series[i]
            if np.isnan(window_value):
                half_life_pass[i] = 0
                continue

            half_life_window = max(int(window_value), 20)
            if i + 1 < half_life_window:
                half_life_pass[i] = 0
                continue

            half_life = _estimate_halflife(log_ratio_values[i - half_life_window + 1:i + 1])
            half_life_values[i] = half_life
            half_life_pass[i] = int(half_life <= half_life_window)

    volatility_pass = np.ones(row_count, dtype=int)
    if apply_volatility_filter:
        volatility_pass = (
            realized_vol.notna()
            & vol_threshold.notna()
            & (realized_vol <= vol_threshold)
        ).astype(int).to_numpy()

    regime_entry_gate = np.where(
        (half_life_pass == 1) & (volatility_pass == 1),
        1,
        0,
    )

    filtered_signal = 0
    filtered_signals = []

    for i, (_, row) in enumerate(df.iterrows()):
        desired_signal = row.get(base_signal_col, 0)
        if pd.isna(desired_signal):
            desired_signal = 0
        desired_signal = int(np.sign(desired_signal))

        gate_value = 1 if desired_signal == 0 else int(regime_entry_gate[i])

        if filtered_signal == 0:
            next_filtered_signal = desired_signal if (desired_signal != 0 and gate_value == 1) else 0
        else:
            if desired_signal == filtered_signal:
                next_filtered_signal = filtered_signal
            elif desired_signal == 0:
                next_filtered_signal = 0
            else:
                next_filtered_signal = desired_signal if gate_value == 1 else 0

        filtered_signal = next_filtered_signal
        filtered_signals.append(filtered_signal)

    df['half_life_filter_value'] = half_life_values
    df['half_life_filter_pass'] = half_life_pass
    df['volatility_filter_value'] = realized_vol.to_numpy()
    df['volatility_filter_threshold'] = vol_threshold.to_numpy()
    df['volatility_filter_pass'] = volatility_pass
    df['regime_entry_gate'] = regime_entry_gate
    df[output_signal_col] = filtered_signals
    return df


def _estimate_halflife(lr_window):
    """Estimate mean-reversion half-life from a simple AR(1) fit."""
    values = np.asarray(lr_window, dtype=float)
    if len(values) < 5:
        return 60.0

    y_values = values[1:]
    x_values = values[:-1]
    x_centered = x_values - x_values.mean()
    y_centered = y_values - y_values.mean()
    denominator = np.square(x_centered).sum()

    if abs(denominator) < 1e-12:
        return 60.0

    rho = float((x_centered * y_centered).sum() / denominator)
    rho = float(np.clip(rho, 0.001, 0.999))
    theta = 1.0 - rho
    return float(np.log(2.0) / theta)


def _estimate_ou_process_parameters(log_ratio_window):
    """Estimate OU drift parameters from a trailing log-ratio window."""
    lr_series = pd.Series(log_ratio_window).dropna()
    if len(lr_series) < 5:
        return np.nan, np.nan, np.nan

    aligned = pd.DataFrame(
        {
            'lagged': lr_series.shift(1),
            'diffs': lr_series.diff(),
        }
    ).dropna()
    if len(aligned) < 5:
        return np.nan, np.nan, np.nan

    slope, intercept = np.polyfit(aligned['lagged'], aligned['diffs'], 1)
    kappa = -float(slope)
    if not np.isfinite(kappa) or kappa <= 1e-6:
        return np.nan, float(lr_series.mean()), np.nan

    mu = float(-intercept / slope) if abs(slope) > 1e-6 else float(lr_series.mean())
    diff_std = float(aligned['diffs'].std())
    if not np.isfinite(diff_std) or diff_std < 1e-9:
        return np.nan, mu, np.nan

    ou_scale = diff_std / np.sqrt(2.0 * kappa + 1e-6)
    if not np.isfinite(ou_scale) or ou_scale < 1e-9:
        return np.nan, mu, np.nan

    return kappa, mu, float(ou_scale)


def _generate_ou_signal_frame(
    df,
    entry_col,
    exit_col,
    window_col,
    output_signal_col='mr_signal_raw',
    cooldown_days=2,
):
    """Generate OU-based signals row-by-row using trailing parameter windows."""
    df = df.copy()
    row_count = len(df)

    signals = np.zeros(row_count, dtype=int)
    ou_kappa_values = np.full(row_count, np.nan)
    ou_mu_values = np.full(row_count, np.nan)
    ou_scale_values = np.full(row_count, np.nan)
    ou_zscore_values = np.full(row_count, np.nan)

    position = 0
    hold_counter = 0

    for i, (idx, row) in enumerate(df.iterrows()):
        if pd.isna(row[entry_col]) or pd.isna(row[exit_col]) or pd.isna(row[window_col]):
            signals[i] = 0
            continue

        ou_window = int(row[window_col])
        if ou_window < 5 or i < ou_window - 1:
            signals[i] = 0
            continue

        window_slice = df['log_ratio'].iloc[i - ou_window + 1:i + 1]
        kappa, mu, ou_scale = _estimate_ou_process_parameters(window_slice)

        if not np.isfinite(mu):
            mu = float(window_slice.mean())

        ou_kappa_values[i] = kappa
        ou_mu_values[i] = mu
        ou_scale_values[i] = ou_scale

        if not np.isfinite(ou_scale) or ou_scale < 1e-9:
            signals[i] = position
            continue

        current_z = float((row['log_ratio'] - mu) / ou_scale)
        ou_zscore_values[i] = current_z

        if hold_counter > 0:
            hold_counter -= 1
        else:
            if position == 0:
                if current_z > float(row[entry_col]):
                    position = -1
                    hold_counter = cooldown_days
                elif current_z < -float(row[entry_col]):
                    position = 1
                    hold_counter = cooldown_days
            elif position == 1 and current_z > -float(row[exit_col]):
                position = 0
                hold_counter = cooldown_days
            elif position == -1 and current_z < float(row[exit_col]):
                position = 0
                hold_counter = cooldown_days

        signals[i] = position

    df['ou_kappa'] = ou_kappa_values
    df['ou_mu'] = ou_mu_values
    df['ou_scale'] = ou_scale_values
    df['ou_zscore'] = ou_zscore_values
    df[output_signal_col] = signals
    return df


def _generate_colleague_b72732df_signal(adj_1, adj_2, entry, exit_):
    """Exact OU/VR candidate signal logic imported from colleague winner b72732df."""
    lr = np.log(adj_1 / adj_2)
    diffs = lr.diff().dropna()
    lagged = lr.shift(1).dropna()

    if len(diffs) < 5 or len(lagged) < 5:
        return pd.Series(0, index=lr.index, dtype=int)

    slope, intercept = np.polyfit(lagged, diffs, 1)
    kappa = -float(slope)
    mu = float(-intercept / slope) if kappa > 1e-6 and abs(slope) > 1e-6 else float(lr.mean())
    std = float(diffs.std())
    if not np.isfinite(std) or std < 1e-9:
        return pd.Series(0, index=lr.index, dtype=int)

    zscore = (lr - mu) / (std / np.sqrt(2.0 * max(kappa, 1e-6) + 1e-6))

    signal = np.zeros(len(lr), dtype=int)
    position = 0
    hold_counter = 0

    for i in range(len(zscore)):
        current_value = zscore.iloc[i]
        if hold_counter > 0:
            hold_counter -= 1
        else:
            if position == 0:
                if current_value > entry:
                    position = -1
                    hold_counter = 2
                elif current_value < -entry:
                    position = 1
                    hold_counter = 2
            elif position == 1 and current_value > -exit_:
                position = 0
                hold_counter = 2
            elif position == -1 and current_value < exit_:
                position = 0
                hold_counter = 2
        signal[i] = position

    return pd.Series(signal, index=lr.index, dtype=int)


def _colleague_b72732df_variance_ratio_pass(validate_slice, vr_threshold):
    """Exact validation gate used by colleague winner b72732df."""
    lr = np.log(validate_slice['symbol_1_adj'] / validate_slice['symbol_2_adj'])
    diffs = np.diff(lr.values)
    if len(diffs) < 20:
        return True

    denominator = 2.0 * np.var(diffs)
    if denominator <= 1e-12:
        return True

    variance_ratio = np.var(lr.diff(2).dropna()) / denominator
    return bool(variance_ratio < vr_threshold)


def generate_signals_colleague_b72732df_walkforward(
    df,
    train_window=252,
    apply_window=30,
    optuna_trials=30,
    performance_window=50,
):
    """Generate signals using the exact imported colleague winner b72732df logic."""
    from foundation.splits import TRAIN_END

    df = df.copy()
    row_count = len(df)
    signal = pd.Series(0, index=df.index, dtype=int)
    params_history = []

    entry_arr = np.full(row_count, np.nan)
    exit_arr = np.full(row_count, np.nan)
    vr_thr_arr = np.full(row_count, np.nan)
    signal_activation = np.zeros(row_count, dtype=int)

    last_params = None
    last_use_params = False
    tune_locked = False
    start = 0

    while start + train_window + apply_window <= row_count:
        train_start = start
        train_end = start + train_window
        apply_start = train_end
        apply_end = min(train_end + apply_window, row_count)

        if df.index[train_end - 1] > TRAIN_END:
            break

        df_train = df.iloc[train_start:train_end].copy()
        pair_returns = (
            df_train['symbol_1_adj'].pct_change().fillna(0.0).to_numpy()
            - df_train['symbol_2_adj'].pct_change().fillna(0.0).to_numpy()
        )

        def objective(trial):
            entry = trial.suggest_float('entry', 1.5, 3.5)
            exit_ = trial.suggest_float('exit', 0.2, 1.2)
            vr_thr = trial.suggest_float('vr_thr', 0.8, 2.0)

            raw_signal = _generate_colleague_b72732df_signal(
                df_train['symbol_1_adj'],
                df_train['symbol_2_adj'],
                entry,
                exit_,
            )
            signal_values = raw_signal.to_numpy(dtype=float)
            returns = signal_values * pair_returns
            turnover = np.mean(np.abs(np.diff(signal_values, prepend=0.0)))
            cumulative_returns = np.cumprod(1.0 + returns)

            if cumulative_returns[-1] <= 0:
                return -1e6

            cagr = cumulative_returns[-1] ** (252.0 / len(cumulative_returns)) - 1.0
            peak = np.maximum.accumulate(cumulative_returns)
            max_drawdown = float(((cumulative_returns - peak) / peak).min())
            calmar = cagr / abs(max_drawdown) if abs(max_drawdown) > 1e-4 else 0.0
            sharpe = (returns.mean() / returns.std()) * np.sqrt(252.0) if returns.std() > 0 else 0.0
            return 0.7 * calmar + 0.3 * sharpe - 0.5 * turnover

        study = optuna.create_study(
            direction='maximize',
            sampler=optuna.samplers.TPESampler(seed=42),
        )
        study.optimize(objective, n_trials=optuna_trials, show_progress_bar=False)
        best_params = study.best_params

        validate_start = max(train_start, train_end - performance_window)
        validate_slice = df.iloc[validate_start:train_end].copy()
        use_params = _colleague_b72732df_variance_ratio_pass(validate_slice, best_params['vr_thr'])

        apply_context_start = max(0, apply_start - train_window)
        apply_context = df.iloc[apply_context_start:apply_end].copy()
        apply_signal = _generate_colleague_b72732df_signal(
            apply_context['symbol_1_adj'],
            apply_context['symbol_2_adj'],
            best_params['entry'],
            best_params['exit'],
        )
        signal_chunk = apply_signal.iloc[apply_start - apply_context_start:].copy()
        signal_chunk.index = df.index[apply_start:apply_end]
        if not use_params:
            signal_chunk.loc[:] = 0
        signal.loc[signal_chunk.index] = signal_chunk.astype(int)

        entry_arr[apply_start:apply_end] = best_params['entry']
        exit_arr[apply_start:apply_end] = best_params['exit']
        vr_thr_arr[apply_start:apply_end] = best_params['vr_thr']
        signal_activation[apply_start:apply_end] = 1 if use_params else 0

        params_history.append({
            'window_start': train_start,
            'window_end': train_end,
            'apply_start': apply_start,
            'apply_end': apply_end,
            'params': dict(best_params),
            'used': use_params,
            'best_value': study.best_value,
        })

        last_params = dict(best_params)
        last_use_params = use_params

        if df.index[apply_end - 1] >= TRAIN_END:
            tune_locked = True
            break

        start += apply_window

    if last_params is not None:
        first_post_train = np.searchsorted(df.index.values, np.datetime64(TRAIN_END), side='right')
        position = max(start + apply_window, first_post_train) if tune_locked else first_post_train

        while position < row_count:
            apply_end = min(position + apply_window, row_count)
            apply_context_start = max(0, position - train_window)
            apply_context = df.iloc[apply_context_start:apply_end].copy()
            apply_signal = _generate_colleague_b72732df_signal(
                apply_context['symbol_1_adj'],
                apply_context['symbol_2_adj'],
                last_params['entry'],
                last_params['exit'],
            )
            signal_chunk = apply_signal.iloc[position - apply_context_start:].copy()
            signal_chunk.index = df.index[position:apply_end]
            if not last_use_params:
                signal_chunk.loc[:] = 0
            signal.loc[signal_chunk.index] = signal_chunk.astype(int)

            entry_arr[position:apply_end] = last_params['entry']
            exit_arr[position:apply_end] = last_params['exit']
            vr_thr_arr[position:apply_end] = last_params['vr_thr']
            signal_activation[position:apply_end] = 1 if last_use_params else 0

            params_history.append({
                'window_start': position,
                'window_end': apply_end,
                'apply_start': position,
                'apply_end': apply_end,
                'params': dict(last_params),
                'used': last_use_params,
                'best_value': np.nan,
            })
            position += apply_window

    df['b72732df_entry'] = entry_arr
    df['b72732df_exit'] = exit_arr
    df['b72732df_vr_thr'] = vr_thr_arr
    df['signal_activation'] = signal_activation
    df['mr_signal_raw'] = signal.astype(int)
    df['signal_pre_upside'] = signal.astype(int)
    df['signal'] = signal.astype(int)
    return df, params_history


def _align_ruonia_daily_rate(df_index, ruonia_df):
    """Align RUONIA to the pair timeline as a daily decimal rate series."""
    if ruonia_df is None:
        return pd.Series(0.0, index=df_index)

    if 'daily_rate' in ruonia_df.columns:
        daily_rate = ruonia_df['daily_rate']
    elif 'ruonia_value' in ruonia_df.columns:
        daily_rate = ruonia_df['ruonia_value'] / 365.0 / 100.0
    else:
        daily_rate = pd.Series(0.0, index=ruonia_df.index)

    return daily_rate.reindex(df_index).ffill().fillna(0.0)


def _compute_ruonia_cumulative_filter_series(df_index, ruonia_df, window=50):
    """Build the rolling cumulative RUONIA filter series on the pair timeline."""
    daily_rate = _align_ruonia_daily_rate(df_index, ruonia_df)
    cumulative_rate = (1.0 + daily_rate).rolling(window).apply(np.prod, raw=True) - 1.0
    return daily_rate, cumulative_rate


def _generate_adaptive_signal_frame(
    df,
    entry_mult,
    exit_mult,
    w_calib,
    w_eff_max,
    ruonia_threshold=None,
    apply_ruonia_filter=False,
    ruonia_daily_rate=None,
    ruonia_cumulative=None,
):
    """Generate adaptive half-life bands and a raw signal series with fixed parameters."""
    df = df.copy()
    log_ratio_values = df['log_ratio'].to_numpy(dtype=float)
    row_count = len(df)
    min_effective_window = 20

    if ruonia_daily_rate is None:
        ruonia_daily_rate = pd.Series(0.0, index=df.index)
    else:
        ruonia_daily_rate = ruonia_daily_rate.reindex(df.index).ffill().fillna(0.0)

    if ruonia_cumulative is None:
        ruonia_cumulative = pd.Series(np.nan, index=df.index)
    else:
        ruonia_cumulative = ruonia_cumulative.reindex(df.index)

    signals = np.zeros(row_count, dtype=int)
    half_life_values = np.full(row_count, np.nan)
    effective_windows = np.full(row_count, np.nan)
    mean_values = np.full(row_count, np.nan)
    std_values = np.full(row_count, np.nan)
    upper_entry_values = np.full(row_count, np.nan)
    lower_entry_values = np.full(row_count, np.nan)
    upper_exit_values = np.full(row_count, np.nan)
    lower_exit_values = np.full(row_count, np.nan)

    position = 0

    for i in range(row_count):
        if i < w_calib:
            signals[i] = 0
            continue

        calibration_window = log_ratio_values[i - w_calib:i]
        half_life = _estimate_halflife(calibration_window)
        effective_window = int(np.clip(round(2.0 * half_life), min_effective_window, w_eff_max))
        effective_slice = log_ratio_values[max(0, i - effective_window):i]

        if len(effective_slice) == 0:
            signals[i] = position
            continue

        mean_eff = float(effective_slice.mean())
        std_eff = float(effective_slice.std())

        half_life_values[i] = half_life
        effective_windows[i] = effective_window
        mean_values[i] = mean_eff
        std_values[i] = std_eff

        if std_eff < 1e-9:
            signals[i] = position
            continue

        upper_entry = mean_eff + entry_mult * std_eff
        lower_entry = mean_eff - entry_mult * std_eff
        upper_exit = mean_eff + exit_mult * std_eff
        lower_exit = mean_eff - exit_mult * std_eff
        current_value = log_ratio_values[i]

        upper_entry_values[i] = upper_entry
        lower_entry_values[i] = lower_entry
        upper_exit_values[i] = upper_exit
        lower_exit_values[i] = lower_exit

        if position == 0:
            if current_value > upper_entry:
                position = -1
            elif current_value < lower_entry:
                position = 1
        elif position == -1:
            if current_value < upper_exit:
                position = 0
        elif position == 1:
            if current_value > lower_exit:
                position = 0

        signals[i] = position

    df['adaptive_half_life'] = half_life_values
    df['adaptive_window'] = effective_windows
    df['adaptive_mean'] = mean_values
    df['adaptive_std'] = std_values
    df['adaptive_upper_entry'] = upper_entry_values
    df['adaptive_lower_entry'] = lower_entry_values
    df['adaptive_upper_exit'] = upper_exit_values
    df['adaptive_lower_exit'] = lower_exit_values
    df['mr_signal_raw'] = signals
    df['ruonia_daily_rate'] = ruonia_daily_rate.reindex(df.index).to_numpy()
    df['ruonia_50d_cum'] = ruonia_cumulative.reindex(df.index).to_numpy()
    return df


# ============================================================================
# PARAMETER OPTIMIZATION FUNCTIONS
# ============================================================================

def optimize_std_parameters_walkforward(df, ruonia_df, initial_window=100, step=30, 
                                       optuna_trials=30, min_trades=5, 
                                       performance_window=50, 
                                       optimization_objective='calmar',
                                       apply_ruonia_filter=False,
                                       apply_upside_filter=False,
                                       apply_half_life_filter=False,
                                       apply_volatility_filter=False,
                                       training_commission_bps=None):
    """
    Walk-forward optimization of STD parameters
    
    For each rolling window:
    1. Optimize parameters on training window
    2. Optionally check performance vs RUONIA
    3. Apply parameters to next period
    
    Args:
        df: DataFrame with log_ratio
        ruonia_df: RUONIA data for performance comparison
        initial_window: Size of training window
        step: Step size for rolling forward
        optuna_trials: Number of Optuna trials per window
        min_trades: Minimum trades required
        performance_window: Window for RUONIA comparison
        optimization_objective: 'pnl' or 'calmar' - what to maximize
        apply_ruonia_filter: Whether to apply RUONIA filter
        
    Returns:
        tuple: (df_with_params, params_history)
        - df_with_params: DataFrame with optimal parameters per date
        - params_history: List of optimization results
    """
    df = df.copy()
    if training_commission_bps is None:
        training_commission_bps = COMMISSION_BPS
    n = len(df)
    
    # Initialize arrays for parameters
    upper_sell_std_arr = np.full(n, np.nan)
    upper_buy_std_arr = np.full(n, np.nan)
    lower_buy_std_arr = np.full(n, np.nan)
    lower_sell_std_arr = np.full(n, np.nan)
    window_std_arr = np.full(n, np.nan)
    upside_threshold_arr = np.full(n, np.nan)
    params_history = []
    
    start = 0
    
    # Walk forward through data
    while start + initial_window + step <= n:
        train_idx = slice(start, start + initial_window)
        df_train = df.iloc[train_idx]
        
        # Define optimization objective
        def objective(trial):
            # Suggest parameters
            upper_sell_std = trial.suggest_float('upper_sell_std', 1.0, 3.0)
            upper_buy_std = trial.suggest_float('upper_buy_std', 0.5, 2.0)
            lower_buy_std = trial.suggest_float('lower_buy_std', -3.0, -1.0)
            lower_sell_std = trial.suggest_float('lower_sell_std', -2.0, -0.5)
            window_std = trial.suggest_int('window_std', 10, min(120, len(df_train)//2))
            upside_threshold = None
            if apply_upside_filter:
                upside_threshold = trial.suggest_float(
                    'upside_threshold',
                    UPSIDE_TARGET_THRESHOLD_MIN,
                    UPSIDE_TARGET_THRESHOLD_MAX
                )
            
            # Generate signals with these parameters
            df_opt = df_train.copy()
            df_opt['median'] = df_opt['log_ratio'].rolling(window_std).mean()
            df_opt['std'] = df_opt['log_ratio'].rolling(window_std).std()
            df_opt['upper_sell_band'] = df_opt['median'] + df_opt['std'] * upper_sell_std
            df_opt['upper_buy_band'] = df_opt['median'] + df_opt['std'] * upper_buy_std
            df_opt['lower_buy_band'] = df_opt['median'] + df_opt['std'] * lower_buy_std
            df_opt['lower_sell_band'] = df_opt['median'] + df_opt['std'] * lower_sell_std
            
            df_opt = generate_signals_from_bands(
                df_opt, 'signal_temp',
                upper_sell_col='upper_sell_band',
                upper_buy_col='upper_buy_band',
                lower_buy_col='lower_buy_band',
                lower_sell_col='lower_sell_band'
            )

            signal_col_for_returns = 'signal_temp'
            if apply_half_life_filter or apply_volatility_filter:
                df_opt = apply_regime_entry_gate(
                    df_opt,
                    base_signal_col='signal_temp',
                    output_signal_col='signal_regime_filtered',
                    apply_half_life_filter=apply_half_life_filter,
                    apply_volatility_filter=apply_volatility_filter,
                )
                signal_col_for_returns = 'signal_regime_filtered'

            if apply_upside_filter:
                df_opt['upside_threshold'] = upside_threshold
                df_opt = apply_upside_entry_gate(
                    df_opt,
                    base_signal_col=signal_col_for_returns,
                    output_signal_col='signal_filtered',
                    threshold_col='upside_threshold',
                    apply_upside_filter=True
                )
                signal_col_for_returns = 'signal_filtered'
            
            df_opt = calculate_returns(
                df_opt,
                signal_col_for_returns,
                'return_temp',
                commission_bps=training_commission_bps,
            )
            
            # Check if we have enough data
            if (len(df_opt) == 0 or 
                df_opt['return_temp'].isna().all() or 
                df_opt[signal_col_for_returns].abs().sum() < min_trades):
                return -np.inf
            
            # Calculate objective based on optimization_objective parameter
            returns = df_opt['return_temp'] - 1
            returns_clean = returns.dropna()
            
            if len(returns_clean) < 10:
                return -np.inf
            
            # Choose objective
            if optimization_objective == 'pnl':
                # Maximize total return
                objective_value = (df_opt['return_temp']).prod() - 1
            elif optimization_objective == 'calmar':
                # Maximize Calmar ratio
                objective_value = calculate_calmar_ratio(returns_clean)
            else:
                raise ValueError(f"Unknown optimization objective: {optimization_objective}")
            
            # Penalty for too few trades
            trade_count = df_opt[signal_col_for_returns].abs().sum()
            if trade_count < min_trades * 2:
                objective_value *= (trade_count / (min_trades * 2))
            
            return objective_value if not np.isinf(objective_value) else -np.inf

        # Run Optuna optimization
        study = optuna.create_study(direction='maximize', 
                                    sampler=optuna.samplers.TPESampler(seed=42))
        study.optimize(objective, n_trials=optuna_trials, show_progress_bar=False)
        
        best_params = study.best_params
        
        # Check performance vs RUONIA
        performance_start = max(0, start + initial_window - performance_window)
        performance_end = start + initial_window
        df_perf = df.iloc[performance_start:performance_end].copy()
        
        # Test parameters on performance window
        df_perf['median'] = df_perf['log_ratio'].rolling(best_params['window_std']).mean()
        df_perf['std'] = df_perf['log_ratio'].rolling(best_params['window_std']).std()
        df_perf['upper_sell_band'] = df_perf['median'] + df_perf['std'] * best_params['upper_sell_std']
        df_perf['upper_buy_band'] = df_perf['median'] + df_perf['std'] * best_params['upper_buy_std']
        df_perf['lower_buy_band'] = df_perf['median'] + df_perf['std'] * best_params['lower_buy_std']
        df_perf['lower_sell_band'] = df_perf['median'] + df_perf['std'] * best_params['lower_sell_std']
        
        df_perf = generate_signals_from_bands(
            df_perf, 'signal_temp',
            upper_sell_col='upper_sell_band',
            upper_buy_col='upper_buy_band',
            lower_buy_col='lower_buy_band',
            lower_sell_col='lower_sell_band'
        )

        perf_signal_col = 'signal_temp'
        if apply_half_life_filter or apply_volatility_filter:
            df_perf = apply_regime_entry_gate(
                df_perf,
                base_signal_col='signal_temp',
                output_signal_col='signal_regime_filtered',
                apply_half_life_filter=apply_half_life_filter,
                apply_volatility_filter=apply_volatility_filter,
            )
            perf_signal_col = 'signal_regime_filtered'

        if apply_upside_filter and 'upside_threshold' in best_params:
            df_perf['upside_threshold'] = best_params['upside_threshold']
            df_perf = apply_upside_entry_gate(
                df_perf,
                base_signal_col=perf_signal_col,
                output_signal_col='signal_filtered',
                threshold_col='upside_threshold',
                apply_upside_filter=True
            )
            perf_signal_col = 'signal_filtered'

        df_perf = calculate_returns(
            df_perf,
            perf_signal_col,
            'return_temp',
            commission_bps=training_commission_bps,
        )
        
        # Compare with RUONIA (only if filter is enabled)
        use_params = True  # Default to using parameters
        if apply_ruonia_filter and len(df_perf) > 0 and not df_perf['return_temp'].isna().all():
            df_perf = df_perf.reset_index()
            df_perf = pd.merge(df_perf, ruonia_df[['ruonia_value']], 
                             left_on='date', right_index=True, how='left')
            
            # Calculate strategy return
            strategy_final = (df_perf['return_temp']).prod()
            
            # Calculate RUONIA-1% benchmark (matching notebook_short.py)
            # This is the risk-free rate minus 1% as the hurdle rate
            ruonia_minus_1_daily = (df_perf['ruonia_value'] - 1) / 365 / 100 + 1
            ruonia_benchmark = ruonia_minus_1_daily.prod()
            
            # Only use parameters if strategy outperforms RUONIA-1%
            use_params = strategy_final > ruonia_benchmark
        
        # Apply parameters to next step
        apply_start = start + initial_window
        apply_end = min(start + initial_window + step, n)
        
        # ALWAYS fill parameters (even when rejected)
        # This matches notebook_short.py behavior
        upper_sell_std_arr[apply_start:apply_end] = best_params['upper_sell_std']
        upper_buy_std_arr[apply_start:apply_end] = best_params['upper_buy_std']
        lower_buy_std_arr[apply_start:apply_end] = best_params['lower_buy_std']
        lower_sell_std_arr[apply_start:apply_end] = best_params['lower_sell_std']
        window_std_arr[apply_start:apply_end] = best_params['window_std']
        if apply_upside_filter:
            upside_threshold_arr[apply_start:apply_end] = best_params['upside_threshold']
        
        # Store activation decision for signal filtering
        for idx in range(apply_start, apply_end):
            if idx < n:
                if not hasattr(df, 'signal_activation'):
                    df['signal_activation'] = np.ones(n)
                df.iloc[idx, df.columns.get_loc('signal_activation')] = 1 if use_params else 0
        
        params_history.append({
            'window_start': start,
            'window_end': start + initial_window,
            'apply_start': apply_start,
            'apply_end': apply_end,
            'params': best_params,
            'used': use_params,
            'best_value': study.best_value
        })
        
        start += step

    # Fill uncovered tail rows with the last selected parameter set.
    # Without this, final remainder rows keep NaN params and are dropped,
    # creating artificial end-of-series truncation in cached signal files.
    if params_history:
        last_history = params_history[-1]
        tail_start = last_history['apply_end']
        if tail_start < n:
            last_params = last_history['params']
            upper_sell_std_arr[tail_start:n] = last_params['upper_sell_std']
            upper_buy_std_arr[tail_start:n] = last_params['upper_buy_std']
            lower_buy_std_arr[tail_start:n] = last_params['lower_buy_std']
            lower_sell_std_arr[tail_start:n] = last_params['lower_sell_std']
            window_std_arr[tail_start:n] = last_params['window_std']
            if apply_upside_filter and 'upside_threshold' in last_params:
                upside_threshold_arr[tail_start:n] = last_params['upside_threshold']

            if 'signal_activation' not in df.columns:
                df['signal_activation'] = np.ones(n)
            df.iloc[tail_start:n, df.columns.get_loc('signal_activation')] = 1 if last_history['used'] else 0
    
    # Add parameters to dataframe
    df['upper_sell_std'] = upper_sell_std_arr
    df['upper_buy_std'] = upper_buy_std_arr
    df['lower_buy_std'] = lower_buy_std_arr
    df['lower_sell_std'] = lower_sell_std_arr
    df['window_std'] = window_std_arr
    if apply_upside_filter:
        df['upside_threshold'] = upside_threshold_arr
    
    return df, params_history


def optimize_adaptive_parameters_walkforward(
    df,
    ruonia_df,
    initial_window=100,
    step=30,
    optuna_trials=30,
    min_trades=5,
    performance_window=50,
    optimization_objective='calmar',
    apply_ruonia_filter=False,
    apply_upside_filter=False,
):
    """Walk-forward optimization for the adaptive half-life mean-reversion strategy."""
    df = df.copy()
    row_count = len(df)
    params_history = []

    entry_mult_arr = np.full(row_count, np.nan)
    exit_mult_arr = np.full(row_count, np.nan)
    w_eff_max_arr = np.full(row_count, np.nan)
    w_calib_arr = np.full(row_count, np.nan)
    upside_threshold_arr = np.full(row_count, np.nan)

    ruonia_daily_rate, ruonia_cumulative = _compute_ruonia_cumulative_filter_series(df.index, ruonia_df)
    df['ruonia_daily_rate'] = ruonia_daily_rate.to_numpy()
    df['ruonia_50d_cum'] = ruonia_cumulative.to_numpy()
    df['signal_activation'] = np.ones(row_count)

    start = 0

    while start + initial_window + step <= row_count:
        train_slice = slice(start, start + initial_window)
        df_train = df.iloc[train_slice].copy()
        train_ruonia_daily = ruonia_daily_rate.iloc[train_slice]
        train_ruonia_cumulative = ruonia_cumulative.iloc[train_slice]

        max_w_calib = min(240, max(30, len(df_train) - 1))

        def objective(trial):
            entry_mult = trial.suggest_float('entry_mult', 1.0, 3.5)
            exit_mult = trial.suggest_float('exit_mult', 0.1, 1.2)
            w_eff_max = trial.suggest_int('w_eff_max', 100, 400)
            w_calib = trial.suggest_int('w_calib', 30, max_w_calib)
            upside_threshold = None

            if apply_upside_filter:
                upside_threshold = trial.suggest_float(
                    'upside_threshold',
                    UPSIDE_TARGET_THRESHOLD_MIN,
                    UPSIDE_TARGET_THRESHOLD_MAX,
                )

            df_opt = _generate_adaptive_signal_frame(
                df_train,
                entry_mult=entry_mult,
                exit_mult=exit_mult,
                w_calib=w_calib,
                w_eff_max=w_eff_max,
                ruonia_threshold=None,
                apply_ruonia_filter=False,
                ruonia_daily_rate=train_ruonia_daily,
                ruonia_cumulative=train_ruonia_cumulative,
            )

            signal_col_for_returns = 'mr_signal_raw'
            if apply_upside_filter:
                df_opt['upside_threshold'] = upside_threshold
                df_opt = apply_upside_entry_gate(
                    df_opt,
                    base_signal_col='mr_signal_raw',
                    output_signal_col='signal_filtered',
                    threshold_col='upside_threshold',
                    apply_upside_filter=True,
                )
                signal_col_for_returns = 'signal_filtered'

            df_opt = calculate_returns(df_opt, signal_col_for_returns, 'return_temp')

            if (
                len(df_opt) == 0
                or df_opt['return_temp'].isna().all()
                or df_opt[signal_col_for_returns].abs().sum() < min_trades
            ):
                return -np.inf

            returns = df_opt['return_temp'] - 1
            returns_clean = returns.dropna()
            if len(returns_clean) < 10:
                return -np.inf

            if optimization_objective == 'pnl':
                objective_value = df_opt['return_temp'].prod() - 1
            elif optimization_objective == 'calmar':
                objective_value = calculate_calmar_ratio(returns_clean)
            else:
                raise ValueError(f"Unknown optimization objective: {optimization_objective}")

            trade_count = df_opt[signal_col_for_returns].abs().sum()
            if trade_count < min_trades * 2:
                objective_value *= trade_count / (min_trades * 2)

            return objective_value if not np.isinf(objective_value) else -np.inf

        study = optuna.create_study(
            direction='maximize',
            sampler=optuna.samplers.TPESampler(seed=42),
        )
        study.optimize(objective, n_trials=optuna_trials, show_progress_bar=False)

        best_params = study.best_params
        use_params = True

        performance_start = max(0, start + initial_window - performance_window)
        performance_end = start + initial_window
        performance_eval_start = max(0, performance_start - best_params['w_calib'] - best_params['w_eff_max'])
        df_perf_full = df.iloc[performance_eval_start:performance_end].copy()
        perf_ruonia_daily = ruonia_daily_rate.iloc[performance_eval_start:performance_end]
        perf_ruonia_cumulative = ruonia_cumulative.iloc[performance_eval_start:performance_end]

        df_perf_full = _generate_adaptive_signal_frame(
            df_perf_full,
            entry_mult=best_params['entry_mult'],
            exit_mult=best_params['exit_mult'],
            w_calib=best_params['w_calib'],
            w_eff_max=best_params['w_eff_max'],
            ruonia_threshold=None,
            apply_ruonia_filter=False,
            ruonia_daily_rate=perf_ruonia_daily,
            ruonia_cumulative=perf_ruonia_cumulative,
        )

        perf_signal_col = 'mr_signal_raw'
        if apply_upside_filter and 'upside_threshold' in best_params:
            df_perf_full['upside_threshold'] = best_params['upside_threshold']
            df_perf_full = apply_upside_entry_gate(
                df_perf_full,
                base_signal_col='mr_signal_raw',
                output_signal_col='signal_filtered',
                threshold_col='upside_threshold',
                apply_upside_filter=True,
            )
            perf_signal_col = 'signal_filtered'

        df_perf_full = calculate_returns(df_perf_full, perf_signal_col, 'return_temp')
        df_perf = df_perf_full.iloc[performance_start - performance_eval_start:].copy()

        if apply_ruonia_filter and len(df_perf) > 0 and not df_perf['return_temp'].isna().all():
            strategy_final = df_perf['return_temp'].prod()
            eval_ruonia_daily = perf_ruonia_daily.iloc[performance_start - performance_eval_start:]
            ruonia_minus_1_daily = (eval_ruonia_daily - 0.01 / 365.0) + 1.0
            ruonia_benchmark = ruonia_minus_1_daily.prod()
            use_params = strategy_final > ruonia_benchmark

        apply_start = start + initial_window
        apply_end = min(start + initial_window + step, row_count)

        entry_mult_arr[apply_start:apply_end] = best_params['entry_mult']
        exit_mult_arr[apply_start:apply_end] = best_params['exit_mult']
        w_eff_max_arr[apply_start:apply_end] = best_params['w_eff_max']
        w_calib_arr[apply_start:apply_end] = best_params['w_calib']

        if apply_upside_filter:
            upside_threshold_arr[apply_start:apply_end] = best_params['upside_threshold']

        df.iloc[apply_start:apply_end, df.columns.get_loc('signal_activation')] = 1 if use_params else 0

        params_history.append({
            'window_start': start,
            'window_end': start + initial_window,
            'apply_start': apply_start,
            'apply_end': apply_end,
            'params': best_params,
            'used': use_params,
            'best_value': study.best_value,
        })

        start += step

    if params_history:
        last_history = params_history[-1]
        tail_start = last_history['apply_end']
        if tail_start < row_count:
            last_params = last_history['params']
            entry_mult_arr[tail_start:row_count] = last_params['entry_mult']
            exit_mult_arr[tail_start:row_count] = last_params['exit_mult']
            w_eff_max_arr[tail_start:row_count] = last_params['w_eff_max']
            w_calib_arr[tail_start:row_count] = last_params['w_calib']
            if apply_upside_filter and 'upside_threshold' in last_params:
                upside_threshold_arr[tail_start:row_count] = last_params['upside_threshold']
            df.iloc[tail_start:row_count, df.columns.get_loc('signal_activation')] = 1 if last_history['used'] else 0

    df['entry_mult'] = entry_mult_arr
    df['exit_mult'] = exit_mult_arr
    df['w_eff_max'] = w_eff_max_arr
    df['w_calib'] = w_calib_arr
    if apply_upside_filter:
        df['upside_threshold'] = upside_threshold_arr

    return df, params_history




def generate_signals_std_optimized(
    df_with_params,
    apply_half_life_filter=False,
    apply_volatility_filter=False,
):
    """
    Generate signals using optimized parameters from walk-forward optimization
    
    Uses row-by-row calculation to properly handle variable window sizes.
    This matches the legacy implementation that gave good results.
    
    Args:
        df_with_params: DataFrame with parameter columns from optimization
        
    Returns:
        DataFrame with signals based on optimized parameters
    """
    df = df_with_params.copy()
    
    # Initialize band columns
    df['median'] = np.nan
    df['std'] = np.nan
    df['upper_sell_band'] = np.nan
    df['upper_buy_band'] = np.nan
    df['lower_buy_band'] = np.nan
    df['lower_sell_band'] = np.nan
    
    # Calculate bands row-by-row using proper window slicing
    # This ensures we always use continuous historical data
    for i, (idx, row) in enumerate(df.iterrows()):
        if not np.isnan(row['window_std']):
            window_std = int(row['window_std'])
            if i >= window_std - 1:
                # Take a slice of the ORIGINAL continuous data
                window_slice = df.iloc[i - window_std + 1:i + 1]
                median = window_slice['log_ratio'].mean()
                std = window_slice['log_ratio'].std()
                
                # Calculate bands using optimal multipliers for this row
                df.at[idx, 'median'] = median
                df.at[idx, 'std'] = std
                df.at[idx, 'upper_sell_band'] = median + std * row['upper_sell_std']
                df.at[idx, 'upper_buy_band'] = median + std * row['upper_buy_std']
                df.at[idx, 'lower_buy_band'] = median + std * row['lower_buy_std']
                df.at[idx, 'lower_sell_band'] = median + std * row['lower_sell_std']
    
    # Generate raw signals
    df = generate_signals_from_bands(
        df, 'mr_signal_raw',
        upper_sell_col='upper_sell_band',
        upper_buy_col='upper_buy_band',
        lower_buy_col='lower_buy_band',
        lower_sell_col='lower_sell_band'
    )
    
    # Apply activation filter first; upside gate is applied after this step.
    if 'signal_activation' in df.columns:
        df['signal_pre_regime'] = df['mr_signal_raw'] * df['signal_activation']
    else:
        df['signal_pre_regime'] = df['mr_signal_raw']

    regime_signal_col = 'signal_pre_regime'
    if apply_half_life_filter or apply_volatility_filter:
        df = apply_regime_entry_gate(
            df,
            base_signal_col='signal_pre_regime',
            output_signal_col='signal_pre_upside',
            apply_half_life_filter=apply_half_life_filter,
            apply_volatility_filter=apply_volatility_filter,
        )
        regime_signal_col = 'signal_pre_upside'
    else:
        df['signal_pre_upside'] = df['signal_pre_regime']

    apply_filter = 'upside_threshold' in df.columns and df['upside_threshold'].notna().any()
    if apply_filter:
        df = apply_upside_entry_gate(
            df,
            base_signal_col=regime_signal_col,
            output_signal_col='signal',
            threshold_col='upside_threshold',
            apply_upside_filter=True
        )
    else:
        df['signal'] = df[regime_signal_col]
    
    return df


def generate_signals_adaptive_optimized(df_with_params):
    """Generate final signals for the adaptive half-life walk-forward strategy."""
    df = df_with_params.copy()
    row_count = len(df)
    log_ratio_values = df['log_ratio'].to_numpy(dtype=float)
    min_effective_window = 20

    ruonia_cumulative = df['ruonia_50d_cum'] if 'ruonia_50d_cum' in df.columns else pd.Series(np.nan, index=df.index)

    signals = np.zeros(row_count, dtype=int)
    half_life_values = np.full(row_count, np.nan)
    effective_windows = np.full(row_count, np.nan)
    mean_values = np.full(row_count, np.nan)
    std_values = np.full(row_count, np.nan)
    upper_entry_values = np.full(row_count, np.nan)
    lower_entry_values = np.full(row_count, np.nan)
    upper_exit_values = np.full(row_count, np.nan)
    lower_exit_values = np.full(row_count, np.nan)

    position = 0

    for i, (idx, row) in enumerate(df.iterrows()):
        if np.isnan(row['entry_mult']) or np.isnan(row['exit_mult']) or np.isnan(row['w_calib']) or np.isnan(row['w_eff_max']):
            signals[i] = 0
            continue

        w_calib = int(row['w_calib'])
        if i < w_calib:
            signals[i] = 0
            continue

        calibration_window = log_ratio_values[i - w_calib:i]
        half_life = _estimate_halflife(calibration_window)
        effective_window = int(np.clip(round(2.0 * half_life), min_effective_window, int(row['w_eff_max'])))
        effective_slice = log_ratio_values[max(0, i - effective_window):i]

        if len(effective_slice) == 0:
            signals[i] = position
            continue

        mean_eff = float(effective_slice.mean())
        std_eff = float(effective_slice.std())

        half_life_values[i] = half_life
        effective_windows[i] = effective_window
        mean_values[i] = mean_eff
        std_values[i] = std_eff

        if std_eff < 1e-9:
            signals[i] = position
            continue

        upper_entry = mean_eff + float(row['entry_mult']) * std_eff
        lower_entry = mean_eff - float(row['entry_mult']) * std_eff
        upper_exit = mean_eff + float(row['exit_mult']) * std_eff
        lower_exit = mean_eff - float(row['exit_mult']) * std_eff
        current_value = log_ratio_values[i]

        upper_entry_values[i] = upper_entry
        lower_entry_values[i] = lower_entry
        upper_exit_values[i] = upper_exit
        lower_exit_values[i] = lower_exit

        if position == 0:
            if current_value > upper_entry:
                position = -1
            elif current_value < lower_entry:
                position = 1
        elif position == -1:
            if current_value < upper_exit:
                position = 0
        elif position == 1:
            if current_value > lower_exit:
                position = 0

        signals[i] = position

    df['adaptive_half_life'] = half_life_values
    df['adaptive_window'] = effective_windows
    df['adaptive_mean'] = mean_values
    df['adaptive_std'] = std_values
    df['adaptive_upper_entry'] = upper_entry_values
    df['adaptive_lower_entry'] = lower_entry_values
    df['adaptive_upper_exit'] = upper_exit_values
    df['adaptive_lower_exit'] = lower_exit_values
    df['mr_signal_raw'] = signals

    if 'signal_activation' in df.columns:
        df['signal_pre_upside'] = df['mr_signal_raw'] * df['signal_activation']
    else:
        df['signal_pre_upside'] = df['mr_signal_raw']

    if 'upside_threshold' in df.columns and df['upside_threshold'].notna().any():
        df = apply_upside_entry_gate(
            df,
            base_signal_col='signal_pre_upside',
            output_signal_col='signal',
            threshold_col='upside_threshold',
            apply_upside_filter=True,
        )
    else:
        df['signal'] = df['signal_pre_upside']

    return df
