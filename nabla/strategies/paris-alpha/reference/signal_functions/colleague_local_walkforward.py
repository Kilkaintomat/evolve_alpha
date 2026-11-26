"""Local walk-forward wrapper for the colleague b72732df strategy core.

This module keeps the colleague OU-style signal idea, but evaluates it with the
repository's own walk-forward semantics:
- causal trailing-window signal estimation
- lagged return calculation via calculate_returns(...)
- rolling train/apply scheduling without the baseline STD or RUONIA filters
"""

import os
import sys
import warnings

import numpy as np
import optuna
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from signal_functions.metrics import calculate_calmar_ratio, calculate_returns


def _estimate_ou_snapshot(adj_1, adj_2):
    """Estimate the current OU state from a trailing price window."""
    lr = np.log(adj_1 / adj_2)
    diffs = lr.diff().dropna()
    lagged = lr.shift(1).dropna()

    if len(diffs) < 5 or len(lagged) < 5:
        return None

    with warnings.catch_warnings():
        warnings.simplefilter('error', np.RankWarning)
        try:
            slope, intercept = np.polyfit(lagged, diffs, 1)
        except np.RankWarning:
            return None

    kappa = -float(slope)
    if not np.isfinite(kappa) or kappa <= 1e-6 or abs(slope) <= 1e-6:
        return None

    mu = float(-intercept / slope)
    std = float(diffs.std())
    if not np.isfinite(std) or std < 1e-9:
        return None

    scale = std / np.sqrt(2.0 * kappa + 1e-6)
    if not np.isfinite(scale) or scale < 1e-9:
        return None

    zscore = float((lr.iloc[-1] - mu) / scale)
    return {
        'kappa': kappa,
        'mu': mu,
        'scale': scale,
        'zscore': zscore,
    }


def _variance_ratio_pass(validate_slice, vr_threshold):
    """Variance-ratio gate from the colleague strategy, evaluated on past-only data."""
    lr = np.log(validate_slice['symbol_1_adj'] / validate_slice['symbol_2_adj'])
    diffs = np.diff(lr.values)
    if len(diffs) < 20:
        return True

    denominator = 2.0 * np.var(diffs)
    if denominator <= 1e-12:
        return True

    variance_ratio = np.var(lr.diff(2).dropna()) / denominator
    return bool(variance_ratio < vr_threshold)


def generate_colleague_signal_frame_causal(
    df,
    entry_col,
    exit_col,
    signal_window_col='b72732df_local_signal_window',
    output_signal_col='mr_signal_raw',
):
    """Generate causal signals with row-wise trailing-window OU estimation."""
    df = df.copy()
    row_count = len(df)

    signals = np.zeros(row_count, dtype=int)
    ou_kappa = np.full(row_count, np.nan)
    ou_mu = np.full(row_count, np.nan)
    ou_scale = np.full(row_count, np.nan)
    ou_zscore = np.full(row_count, np.nan)

    position = 0
    hold_counter = 0

    for idx in range(row_count):
        entry_value = df.iloc[idx][entry_col]
        exit_value = df.iloc[idx][exit_col]
        signal_window = df.iloc[idx][signal_window_col] if signal_window_col in df.columns else np.nan

        if pd.isna(entry_value) or pd.isna(exit_value) or pd.isna(signal_window):
            position = 0
            hold_counter = 0
            signals[idx] = 0
            continue

        signal_window = int(signal_window)
        window_start = max(0, idx - signal_window + 1)
        window_slice = df.iloc[window_start:idx + 1]

        snapshot = _estimate_ou_snapshot(window_slice['symbol_1_adj'], window_slice['symbol_2_adj'])
        if snapshot is None:
            signals[idx] = position
            continue

        ou_kappa[idx] = snapshot['kappa']
        ou_mu[idx] = snapshot['mu']
        ou_scale[idx] = snapshot['scale']
        ou_zscore[idx] = snapshot['zscore']

        if hold_counter > 0:
            hold_counter -= 1
        else:
            current_value = snapshot['zscore']
            if position == 0:
                if current_value > entry_value:
                    position = -1
                    hold_counter = 2
                elif current_value < -entry_value:
                    position = 1
                    hold_counter = 2
            elif position == 1 and current_value > -exit_value:
                position = 0
                hold_counter = 2
            elif position == -1 and current_value < exit_value:
                position = 0
                hold_counter = 2

        signals[idx] = position

    df['ou_kappa'] = ou_kappa
    df['ou_mu'] = ou_mu
    df['ou_scale'] = ou_scale
    df['ou_zscore'] = ou_zscore
    df[output_signal_col] = signals
    return df


def optimize_colleague_b72732df_local_walkforward(
    df,
    ruonia_df,
    initial_window=100,
    step=30,
    optuna_trials=30,
    min_trades=5,
    performance_window=50,
    optimization_objective='calmar',
    apply_ruonia_filter=False,
):
    """Optimize the colleague signal core with the repo's own walk-forward semantics."""
    df = df.copy()
    row_count = len(df)

    entry_arr = np.full(row_count, np.nan)
    exit_arr = np.full(row_count, np.nan)
    vr_thr_arr = np.full(row_count, np.nan)
    signal_window_arr = np.full(row_count, initial_window)
    params_history = []

    df['signal_activation'] = np.ones(row_count)

    start = 0
    while start + initial_window + step <= row_count:
        train_idx = slice(start, start + initial_window)
        df_train = df.iloc[train_idx].copy()
        df_train['b72732df_local_signal_window'] = initial_window

        def objective(trial):
            entry_value = trial.suggest_float('entry', 1.5, 3.5)
            exit_value = trial.suggest_float('exit', 0.2, 1.2)
            vr_thr = trial.suggest_float('vr_thr', 0.8, 2.0)

            df_opt = df_train.copy()
            df_opt['b72732df_local_entry'] = entry_value
            df_opt['b72732df_local_exit'] = exit_value
            df_opt['b72732df_local_vr_thr'] = vr_thr

            df_opt = generate_colleague_signal_frame_causal(
                df_opt,
                entry_col='b72732df_local_entry',
                exit_col='b72732df_local_exit',
                signal_window_col='b72732df_local_signal_window',
                output_signal_col='signal_temp',
            )
            df_opt = calculate_returns(df_opt, 'signal_temp', 'return_temp')

            if (
                len(df_opt) == 0
                or df_opt['return_temp'].isna().all()
                or df_opt['signal_temp'].abs().sum() < min_trades
            ):
                return -np.inf

            returns_clean = df_opt['return_temp'].dropna() - 1.0
            if len(returns_clean) < 10:
                return -np.inf

            if optimization_objective == 'pnl':
                objective_value = float(df_opt['return_temp'].prod() - 1.0)
            elif optimization_objective == 'calmar':
                objective_value = calculate_calmar_ratio(returns_clean)
            else:
                raise ValueError(f'Unknown optimization objective: {optimization_objective}')

            trade_count = df_opt['signal_temp'].abs().sum()
            if trade_count < min_trades * 2:
                objective_value *= trade_count / (min_trades * 2)

            return objective_value if not np.isinf(objective_value) else -np.inf

        study = optuna.create_study(
            direction='maximize',
            sampler=optuna.samplers.TPESampler(seed=42),
        )
        study.optimize(objective, n_trials=optuna_trials, show_progress_bar=False)
        best_params = study.best_params

        performance_start = max(0, start + initial_window - performance_window)
        performance_end = start + initial_window
        performance_eval_start = max(0, performance_start - initial_window + 1)

        df_perf = df.iloc[performance_eval_start:performance_end].copy()
        df_perf['b72732df_local_entry'] = best_params['entry']
        df_perf['b72732df_local_exit'] = best_params['exit']
        df_perf['b72732df_local_vr_thr'] = best_params['vr_thr']
        df_perf['b72732df_local_signal_window'] = initial_window
        df_perf = generate_colleague_signal_frame_causal(
            df_perf,
            entry_col='b72732df_local_entry',
            exit_col='b72732df_local_exit',
            signal_window_col='b72732df_local_signal_window',
            output_signal_col='signal_temp',
        )
        df_perf = calculate_returns(df_perf, 'signal_temp', 'return_temp')
        df_perf_eval = df_perf.iloc[performance_start - performance_eval_start:].copy()

        validate_slice = df.iloc[performance_start:performance_end].copy()
        use_params = _variance_ratio_pass(validate_slice, best_params['vr_thr'])

        if apply_ruonia_filter and use_params and len(df_perf_eval) > 0 and not df_perf_eval['return_temp'].isna().all():
            df_perf_eval = df_perf_eval.reset_index()
            df_perf_eval = pd.merge(
                df_perf_eval,
                ruonia_df[['ruonia_value']],
                left_on='date',
                right_index=True,
                how='left',
            )
            strategy_final = float(df_perf_eval['return_temp'].prod())
            ruonia_minus_1_daily = (df_perf_eval['ruonia_value'] - 1) / 365 / 100 + 1
            ruonia_benchmark = float(ruonia_minus_1_daily.prod())
            use_params = strategy_final > ruonia_benchmark

        apply_start = start + initial_window
        apply_end = min(start + initial_window + step, row_count)

        entry_arr[apply_start:apply_end] = best_params['entry']
        exit_arr[apply_start:apply_end] = best_params['exit']
        vr_thr_arr[apply_start:apply_end] = best_params['vr_thr']
        signal_window_arr[apply_start:apply_end] = initial_window
        df.iloc[apply_start:apply_end, df.columns.get_loc('signal_activation')] = 1 if use_params else 0

        params_history.append({
            'window_start': start,
            'window_end': start + initial_window,
            'apply_start': apply_start,
            'apply_end': apply_end,
            'params': dict(best_params),
            'used': use_params,
            'best_value': study.best_value,
        })

        start += step

    if params_history:
        last_history = params_history[-1]
        tail_start = last_history['apply_end']
        if tail_start < row_count:
            last_params = last_history['params']
            entry_arr[tail_start:row_count] = last_params['entry']
            exit_arr[tail_start:row_count] = last_params['exit']
            vr_thr_arr[tail_start:row_count] = last_params['vr_thr']
            signal_window_arr[tail_start:row_count] = initial_window
            df.iloc[tail_start:row_count, df.columns.get_loc('signal_activation')] = 1 if last_history['used'] else 0

    df['b72732df_local_entry'] = entry_arr
    df['b72732df_local_exit'] = exit_arr
    df['b72732df_local_vr_thr'] = vr_thr_arr
    df['b72732df_local_signal_window'] = signal_window_arr
    return df, params_history


def generate_signals_colleague_b72732df_local_optimized(df_with_params):
    """Generate final signals for the causal local walk-forward colleague strategy."""
    df = df_with_params.copy()
    df = generate_colleague_signal_frame_causal(
        df,
        entry_col='b72732df_local_entry',
        exit_col='b72732df_local_exit',
        signal_window_col='b72732df_local_signal_window',
        output_signal_col='mr_signal_raw',
    )

    if 'signal_activation' in df.columns:
        df['signal_pre_upside'] = df['mr_signal_raw'] * df['signal_activation']
    else:
        df['signal_pre_upside'] = df['mr_signal_raw']

    df['signal'] = df['signal_pre_upside']
    return df