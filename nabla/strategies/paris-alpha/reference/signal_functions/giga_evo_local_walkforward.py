"""Local walk-forward wrappers for selected Giga Evo strategy cores.

The source Giga Evo files are used only as signal ideas. This module evaluates
them with the Pairs Alpha data loader, lagged returns, cache schema, and
portfolio backtest contract.
"""

import os
import sys

import numpy as np
import optuna
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import USD_RUB_FILE
from signal_functions.data_loader import load_imoex_data
from signal_functions.metrics import calculate_calmar_ratio, calculate_returns


GIGA_EVO_STRATEGY_NAMES = {
    'wf_giga_evo_b287dc93': ('b287dc93', False),
    'wf_giga_evo_b287dc93_ruonia': ('b287dc93', True),
    'wf_giga_evo_d789f6ca': ('d789f6ca', False),
    'wf_giga_evo_d789f6ca_ruonia': ('d789f6ca', True),
    'wf_giga_evo_b57cedc0': ('b57cedc0', False),
    'wf_giga_evo_b57cedc0_ruonia': ('b57cedc0', True),
    'wf_giga_evo_1e8127a7': ('1e8127a7', False),
    'wf_giga_evo_b3f668b3': ('b3f668b3', True),
    'wf_giga_evo_c059fe57': ('c059fe57', True),
    'wf_giga_evo_575394b6': ('575394b6', False),
    'wf_giga_evo_2a7eaa64': ('2a7eaa64', True),
    'wf_giga_evo_2a7eaa64_exact_gate': ('2a7eaa64_exact_gate', True),
    'wf_giga_evo_6cf2f10d': ('6cf2f10d', True),
    'wf_giga_evo_b50894dd': ('b50894dd', True),
    'wf_giga_evo_370544bf': ('370544bf', True),
    'wf_giga_evo_6a931948': ('6a931948', True),
    'wf_giga_evo_7d23392a': ('7d23392a', True),
}


def parse_giga_evo_strategy_type(strategy_type):
    """Return `(core_name, apply_ruonia_gate)` for a local Giga Evo mode."""
    return GIGA_EVO_STRATEGY_NAMES[strategy_type]


def _attach_imoex(df):
    df = df.copy()
    imoex = load_imoex_data()
    if imoex.empty:
        raise ValueError('IMOEX/MCFTRR data is required for Giga Evo strategies')

    df['giga_imoex'] = (
        pd.to_numeric(imoex['imoex_value'], errors='coerce')
        .reindex(df.index)
        .ffill()
        .bfill()
    )
    if df['giga_imoex'].isna().any():
        raise ValueError('Could not align IMOEX/MCFTRR values to pair dates')
    return df


def _attach_usd_rub(df):
    df = df.copy()
    usd_rub = pd.read_csv(USD_RUB_FILE, sep=';', comment='#', names=['date', 'usd_rub'])
    usd_rub['date'] = pd.to_datetime(usd_rub['date'], errors='coerce').dt.normalize()
    usd_rub['usd_rub'] = pd.to_numeric(usd_rub['usd_rub'], errors='coerce')
    usd_rub = (
        usd_rub.dropna(subset=['date', 'usd_rub'])
        .sort_values('date')
        .drop_duplicates(subset=['date'], keep='last')
        .set_index('date')
    )
    df['giga_usd_rub'] = usd_rub['usd_rub'].reindex(df.index).ffill().bfill()
    if df['giga_usd_rub'].isna().any():
        raise ValueError('Could not align USD/RUB values to pair dates')
    return df


def _ruonia_daily_rate(ruonia_df, index):
    if ruonia_df is None:
        return pd.Series(0.0, index=index)

    if 'daily_rate' in ruonia_df.columns:
        daily = pd.to_numeric(ruonia_df['daily_rate'], errors='coerce')
    elif 'ruonia_value' in ruonia_df.columns:
        daily = pd.to_numeric(ruonia_df['ruonia_value'], errors='coerce') / 100.0 / 365.0
    else:
        daily = pd.Series(0.0, index=ruonia_df.index)

    return daily.reindex(index).ffill().fillna(0.0)


def _ols_residual(adj1, adj2, imoex):
    l1 = np.log(pd.to_numeric(adj1, errors='coerce'))
    l2 = np.log(pd.to_numeric(adj2, errors='coerce'))
    li = np.log(pd.to_numeric(imoex, errors='coerce'))
    spread = l1 - l2
    cov = li.rolling(60).cov(spread)
    var = li.rolling(60).var().replace(0.0, np.nan)
    beta = (cov / var).fillna(0.0)
    return spread - beta * li


def _hurst_exponent(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) < 20:
        return 0.5

    lags = range(2, 20)
    tau = []
    used_lags = []
    for lag in lags:
        if len(values) <= lag:
            continue
        diff_std = np.std(values[lag:] - values[:-lag])
        if np.isfinite(diff_std) and diff_std > 0.0:
            tau.append(np.sqrt(diff_std))
            used_lags.append(lag)

    if len(tau) < 2:
        return 0.5

    slope = np.polyfit(np.log(used_lags), np.log(tau), 1)[0]
    hurst = float(slope * 2.0)
    return hurst if np.isfinite(hurst) else 0.5


def _adf_tstat(values):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if len(values) < 30:
        return 0.0

    dx = np.diff(values)
    x_lag = values[:-1]
    x_lag_centered = x_lag - x_lag.mean()
    denom = float((x_lag_centered ** 2).sum())
    if denom < 1e-12:
        return 0.0

    beta = float((x_lag_centered * (dx - dx.mean())).sum() / denom)
    residual = (dx - dx.mean()) - beta * x_lag_centered
    sigma2 = float((residual ** 2).sum()) / max(len(values) - 2, 1)
    se = np.sqrt(sigma2 / denom) if denom > 0 else 0.0
    return beta / se if se > 1e-12 else 0.0


def _kalman_spread(values, q, r):
    x, p = 0.0, 1.0
    residual = np.zeros(len(values))
    for i, value in enumerate(np.asarray(values, dtype=float)):
        p += q
        k = p / (p + r)
        x += k * (value - x)
        p *= (1.0 - k)
        residual[i] = value - x
    return residual


def _rolling_ols_beta(y, x, window):
    xy = (x * y).rolling(window).mean()
    x_mean = x.rolling(window).mean()
    y_mean = y.rolling(window).mean()
    xx = (x * x).rolling(window).mean()
    cov = xy - x_mean * y_mean
    var = xx - x_mean * x_mean
    return cov / var.replace(0.0, np.nan).fillna(1e-9)


def _variance_ratio(series, window):
    series = pd.Series(series).astype(float)
    if len(series) < window * 2:
        return 1.0
    short_ret = series.pct_change().fillna(0.0)
    long_ret = series.pct_change(periods=window).fillna(0.0)
    denom = window * float(np.var(short_ret))
    if denom <= 1e-12:
        return 1.0
    return float(np.clip(float(np.var(long_ret)) / denom, 1e-9, 10.0))


def _sortino_ratio(returns, annual_factor=252):
    returns = np.asarray(returns, dtype=float)
    returns = returns[np.isfinite(returns)]
    if len(returns) < 2:
        return 0.0
    mu = float(np.mean(returns)) * annual_factor
    downside = returns[returns < 0.0]
    if len(downside) < 1:
        return mu / 1e-9 if mu > 0.0 else 0.0
    downside_risk = float(np.std(downside)) * np.sqrt(annual_factor)
    return mu / downside_risk if downside_risk > 1e-9 else 0.0


def _cost_aware_lagged_path(signal, pair_return, commission_bps=3):
    signal = np.nan_to_num(np.asarray(signal, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    signal = np.clip(signal, -1.0, 1.0).astype(int)
    pair_return = np.nan_to_num(np.asarray(pair_return, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    row_count = min(len(signal), len(pair_return))
    if row_count == 0:
        return np.asarray([], dtype=float)

    signal = signal[:row_count]
    pair_return = pair_return[:row_count]
    signal_prev = np.concatenate([[0.0], signal[:-1].astype(float)])
    factors = 1.0 + signal_prev * pair_return
    commission = float(commission_bps) / 10000.0
    if commission > 0.0:
        units = np.abs(signal.astype(float) - signal_prev)
        factors *= (1.0 - commission) ** units
    return np.cumprod(factors)


def _signal_from_zscore(zscore, params):
    signal = np.zeros(len(zscore), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(np.asarray(zscore, dtype=float)):
        if not np.isnan(value):
            if position == 0:
                if value > params['z_entry']:
                    position = -1
                elif value < -params['z_entry']:
                    position = 1
            elif (position == 1 and value > -params['z_exit']) or (
                position == -1 and value < params['z_exit']
            ):
                position = 0
        signal[i] = position
    return signal


def _generate_1e8127a7_signal(df, params):
    log_ratio = np.log(
        pd.to_numeric(df['symbol_1_adj'], errors='coerce')
        / pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    )
    ewm_mean = log_ratio.ewm(span=20, adjust=False).mean()
    ewm_std = log_ratio.ewm(span=20, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
    zscore = (log_ratio - ewm_mean) / ewm_std
    return pd.Series(_signal_from_zscore(zscore.to_numpy(dtype=float), params), index=df.index, dtype=int)


def _generate_c059fe57_signal(df, params):
    log_ratio = np.log(
        pd.to_numeric(df['symbol_1_adj'], errors='coerce')
        / pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    )
    alpha = 1.0 - float(params['lambda'])
    mean = log_ratio.ewm(alpha=alpha, adjust=False).mean()
    vol = (log_ratio - mean).abs().ewm(alpha=alpha, adjust=False).mean() * 1.4826
    zscore = ((log_ratio - mean) / vol.replace(0.0, np.nan)).fillna(0.0).to_numpy(dtype=float)

    signal = np.zeros(len(log_ratio), dtype=int)
    position = int(params.get('_previous_signal', 0))
    exit_threshold = float(params['entry']) * float(params['exit_ratio'])
    for i, value in enumerate(zscore):
        if position == 0:
            if value > params['entry']:
                position = -1
            elif value < -params['entry']:
                position = 1
        elif position == 1 and value > -exit_threshold:
            position = 0
        elif position == -1 and value < exit_threshold:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_b287_signal(df, params):
    residual = _ols_residual(df['symbol_1_adj'], df['symbol_2_adj'], df['giga_imoex'])
    window = int(params['w'])
    zscore = (residual - residual.rolling(window).mean()) / residual.rolling(window).std().replace(0.0, np.nan)

    signal = np.zeros(len(df), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(zscore.to_numpy(dtype=float)):
        if np.isnan(value):
            signal[i] = position
            continue
        if position == 0:
            if value > params['entry']:
                position = -1
            elif value < -params['entry']:
                position = 1
        elif position == 1 and value > params['exit']:
            position = 0
        elif position == -1 and value < -params['exit']:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_b3f668b3_signal(df, params):
    window = int(params['window'])
    log1 = np.log(pd.to_numeric(df['symbol_1_adj'], errors='coerce'))
    log2 = np.log(pd.to_numeric(df['symbol_2_adj'], errors='coerce'))
    log_idx = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))

    spread = log1 - log2
    cov = spread.rolling(window).cov(log_idx)
    var = log_idx.rolling(window).var().replace(0.0, np.nan)
    beta = (cov / var).fillna(0.0)
    residual = spread - beta * log_idx

    mean = residual.rolling(window).mean()
    std = residual.ewm(span=20, adjust=False).std().replace(0.0, np.nan)
    zscore = ((residual - mean) / std).to_numpy(dtype=float)

    signal = np.zeros(len(df), dtype=int)
    position = int(params.get('_previous_signal', 0))
    hold_days = 0
    for i, value in enumerate(zscore):
        if np.isnan(value):
            signal[i] = position
            continue

        if position != 0:
            hold_days += 1
            if hold_days > 80:
                position = 0
                hold_days = 0

        if position == 0:
            if value > params['entry']:
                position = -1
                hold_days = 0
            elif value < -params['entry']:
                position = 1
                hold_days = 0
        elif position == 1 and value > -params['exit']:
            position = 0
            hold_days = 0
        elif position == -1 and value < params['exit']:
            position = 0
            hold_days = 0

        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_575394b6_signal(df, params):
    log1 = np.log(pd.to_numeric(df['symbol_1_adj'], errors='coerce'))
    log2 = np.log(pd.to_numeric(df['symbol_2_adj'], errors='coerce'))
    beta = log1.rolling(90).cov(log2) / log2.rolling(90).var()
    spread = log1 - beta.fillna(1.0) * log2
    alpha = 1.0 - float(params['lambda'])
    mean = spread.ewm(alpha=alpha, adjust=False).mean()
    std = spread.rolling(30).std().replace(0.0, np.nan)
    zscore = ((spread - mean) / std).to_numpy(dtype=float)
    market_vol = (
        pd.to_numeric(df['giga_imoex'], errors='coerce')
        .pct_change()
        .rolling(20)
        .std()
        .fillna(0.0)
        .to_numpy(dtype=float)
    )

    signal = np.zeros(len(spread), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(zscore):
        scaled_entry = float(params['entry']) * (1.0 + market_vol[i] * 5.0)
        if np.isnan(value) or market_vol[i] > params['vol_limit']:
            signal[i] = position
            continue
        if position == 0:
            if value > scaled_entry:
                position = -1
            elif value < -scaled_entry:
                position = 1
        elif position == 1 and value > -(scaled_entry * params['exit_ratio']):
            position = 0
        elif position == -1 and value < scaled_entry * params['exit_ratio']:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_2a7eaa64_signal(df, params):
    adj1 = pd.to_numeric(df['symbol_1_adj'], errors='coerce')
    adj2 = pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    log_ratio = np.log(adj1 / adj2)
    log_imoex = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))

    beta = _rolling_ols_beta(log_ratio, log_imoex, int(params['w_beta'])).replace(0.0, np.nan).fillna(1e-9)
    spread = log_ratio - beta * log_imoex
    center = spread.rolling(int(params['w_center'])).mean()
    residual = spread - center
    volatility = np.sqrt(residual.ewm(span=int(params['w_scale']), adjust=False).var())
    vol_safe = volatility.replace(0.0, np.nan).fillna(1e-9)
    z = ((spread - center) / vol_safe).fillna(0.0).to_numpy(dtype=float)

    long_vol = vol_safe.rolling(window=252, min_periods=100).median()
    vol_regime = vol_safe / long_vol.replace(0.0, np.nan).fillna(1e-9)
    vol_regime = np.clip(vol_regime.to_numpy(dtype=float), 0.5, 2.0)

    w_vol_leg = int(params['w_vol_leg'])
    vol1 = adj1.pct_change().ewm(span=w_vol_leg, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
    vol2 = adj2.pct_change().ewm(span=w_vol_leg, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
    inv_vol1 = 1.0 / vol1
    inv_vol2 = 1.0 / vol2
    weight_sum = inv_vol1 + inv_vol2
    combined_weight = np.sqrt((2.0 * inv_vol1 / weight_sum) * (2.0 * inv_vol2 / weight_sum))
    z_scaled = z * combined_weight.to_numpy(dtype=float)

    signal = np.zeros(len(z_scaled), dtype=int)
    position = int(params.get('_previous_signal', 0))
    entry_idx = -1
    peak_z_run = 0.0
    for i, value in enumerate(z_scaled):
        if np.isnan(value):
            signal[i] = position
            continue

        current_abs_z = abs(value)
        if position != 0:
            if entry_idx == -1:
                entry_idx = i
                peak_z_run = current_abs_z
            else:
                peak_z_run = max(peak_z_run, current_abs_z)

        if position != 0 and peak_z_run > 0.0:
            adaptive_stop = float(params['trail_stop_z']) * vol_regime[i]
            if peak_z_run - current_abs_z > adaptive_stop:
                position = 0
                entry_idx = -1
                peak_z_run = 0.0

        if position == 0:
            if value > params['k_entry']:
                position = -1
                entry_idx = i
                peak_z_run = abs(value)
            elif value < -params['k_entry']:
                position = 1
                entry_idx = i
                peak_z_run = abs(value)
        elif position == 1 and value > -params['k_exit']:
            position = 0
            entry_idx = -1
            peak_z_run = 0.0
        elif position == -1 and value < params['k_exit']:
            position = 0
            entry_idx = -1
            peak_z_run = 0.0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_6cf2f10d_signal(df, params):
    adj1 = pd.to_numeric(df['symbol_1_adj'], errors='coerce')
    adj2 = pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    log_ratio = np.log(adj1 / adj2)
    log_imoex = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))
    window = int(params['window'])
    beta = (log_ratio.rolling(window).cov(log_imoex) / log_imoex.rolling(window).var().replace(0.0, np.nan)).fillna(0.0)
    residual = log_ratio - beta * log_imoex
    spread = _kalman_spread(residual.to_numpy(dtype=float), float(params['q']), float(params['r']))
    vol = pd.Series(spread, index=df.index).rolling(window).std().fillna(1e-9).to_numpy(dtype=float)
    z = spread / vol

    signal = np.zeros(len(z), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(z):
        if np.isnan(value):
            signal[i] = position
            continue
        if position == 0:
            if value > params['entry_up']:
                position = -1
            elif value < -params['entry_dn']:
                position = 1
        elif position == 1 and value > -params['exit_up']:
            position = 0
        elif position == -1 and value < params['exit_dn']:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_370544bf_signal(df, params):
    adj1 = pd.to_numeric(df['symbol_1_adj'], errors='coerce')
    adj2 = pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    log_ratio = np.log(adj1 / adj2)
    log_imoex = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))
    window = int(params['window'])
    beta = (log_ratio.rolling(window).cov(log_imoex) / log_imoex.rolling(window).var().replace(0.0, np.nan)).fillna(0.0)
    residual = log_ratio - beta * log_imoex
    spread = _kalman_spread(residual.to_numpy(dtype=float), float(params['q']), float(params['r']))
    vol = pd.Series(spread, index=df.index).rolling(window).std().fillna(1e-9).to_numpy(dtype=float)
    z = spread / vol

    signal = np.zeros(len(z), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(z):
        if np.isnan(value):
            signal[i] = position
            continue
        if position == 0:
            if value > params['entry']:
                position = -1
            elif value < -params['entry']:
                position = 1
        elif position == 1 and value > -params['exit_s']:
            position = 0
        elif position == -1 and value < params['exit_l']:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_b50894dd_signal(df, params):
    log1 = np.log(pd.to_numeric(df['symbol_1_adj'], errors='coerce'))
    log2 = np.log(pd.to_numeric(df['symbol_2_adj'], errors='coerce'))
    log_market = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))
    log_currency = np.log(pd.to_numeric(df['giga_usd_rub'], errors='coerce'))
    log_ratio = log1 - log2
    window_beta = int(params['w_beta'])
    beta_market = (log_ratio.rolling(window_beta).cov(log_market) / log_market.rolling(window_beta).var().replace(0.0, np.nan)).ffill().fillna(0.0)
    beta_currency = (log_ratio.rolling(window_beta).cov(log_currency) / log_currency.rolling(window_beta).var().replace(0.0, np.nan)).ffill().fillna(0.0)
    residual = log_ratio - beta_market * log_market - beta_currency * log_currency

    span = int(params['span'])
    mean = residual.ewm(span=span, adjust=False).mean()
    rolling_median = residual.rolling(span, min_periods=max(1, span // 2)).median()
    mad = (residual - rolling_median).abs().rolling(span, min_periods=max(1, span // 2)).median().replace(0.0, 1e-6)
    zscore = ((residual - mean) / (mad * float(params['mad_mult']))).to_numpy(dtype=float)
    vol_fast = residual.diff().rolling(20).std()
    vol_slow = residual.diff().rolling(80).std().replace(0.0, np.nan)
    vol_ratio = (vol_fast / vol_slow).fillna(1.0).to_numpy(dtype=float)

    signal = np.zeros(len(zscore), dtype=int)
    position = int(params.get('_previous_signal', 0))
    hold_days = 0
    peak_z = 0.0
    for i, value in enumerate(zscore):
        if np.isnan(value):
            signal[i] = position
            continue

        regime = vol_ratio[i]
        dynamic_max_hold = max(5, int(int(params['max_hold']) / max(0.5, regime)))
        if position == 0:
            gate_scaler = 1.0 / (1.0 + np.exp(5.0 * (regime - float(params['v_gate']))))
            if value > params['entry_up'] * (2.0 - gate_scaler):
                position, hold_days, peak_z = -1, 0, value
            elif value < -params['entry_dn'] * (2.0 - gate_scaler):
                position, hold_days, peak_z = 1, 0, value
        else:
            hold_days += 1
            if position == 1:
                peak_z = min(peak_z, value)
            else:
                peak_z = max(peak_z, value)

            time_ratio = min(1.0, hold_days / dynamic_max_hold)
            decay = 1.0 - np.exp(-3.0 * time_ratio)
            adjusted_exit = params['exit'] + (max(params['entry_up'], params['entry_dn']) - params['exit']) * 0.5 * (1.0 - decay)
            trail_exit = False
            if position == 1 and value > peak_z + (abs(peak_z) * params['trail_sens']):
                trail_exit = True
            if position == -1 and value < peak_z - (abs(peak_z) * params['trail_sens']):
                trail_exit = True
            if (
                (position == 1 and (value > -adjusted_exit or hold_days > dynamic_max_hold or trail_exit))
                or (position == -1 and (value < adjusted_exit or hold_days > dynamic_max_hold or trail_exit))
            ):
                position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_exp35_moex_residual_signal(df, params):
    adj1 = pd.to_numeric(df['symbol_1_adj'], errors='coerce')
    adj2 = pd.to_numeric(df['symbol_2_adj'], errors='coerce')
    log1 = np.log(adj1)
    log2 = np.log(adj2)
    log_idx = np.log(pd.to_numeric(df['giga_imoex'], errors='coerce'))
    log_ratio = log1 - log2
    w_beta = int(params['w_beta'])
    w_spread = int(params['w_spread'])

    cov = log_ratio.rolling(w_beta).cov(log_idx)
    var = log_idx.rolling(w_beta).var().replace(0.0, np.nan)
    beta = (cov / var).fillna(0.0)
    residual = log_ratio - beta * log_idx
    mean = residual.rolling(w_spread).mean()
    ewm_std = residual.ewm(span=20, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
    zscore = ((residual - mean) / ewm_std).to_numpy(dtype=float)
    vol_state = ewm_std.rolling(w_spread).mean().fillna(1.0).to_numpy(dtype=float)

    signal = np.zeros(len(residual), dtype=int)
    position = int(params.get('_previous_signal', 0))
    hold_days = 0
    for i, value in enumerate(zscore):
        if np.isnan(value):
            signal[i] = position
            continue

        if position != 0:
            hold_days += 1
            max_hold = int(40 / np.clip(vol_state[i], 0.5, 2.0))
            if hold_days > max_hold:
                position = 0
                hold_days = 0

        if position == 0:
            if value > params['entry']:
                position = -1
                hold_days = 0
            elif value < -params['entry']:
                position = 1
                hold_days = 0
        elif position == 1 and value > -params['exit']:
            position = 0
            hold_days = 0
        elif position == -1 and value < params['exit']:
            position = 0
            hold_days = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_d789_signal(df, params):
    residual = _ols_residual(df['symbol_1_adj'], df['symbol_2_adj'], df['giga_imoex'])
    window = int(params['w'])
    zscore = (residual - residual.rolling(window).mean()) / residual.rolling(window).std().replace(0.0, np.nan)

    signal = np.zeros(len(df), dtype=int)
    position = int(params.get('_previous_signal', 0))
    for i, value in enumerate(zscore.to_numpy(dtype=float)):
        if np.isnan(value):
            signal[i] = position
            continue
        if position == 0:
            if value > params['entry_up']:
                position = -1
            elif value < -params['entry_down']:
                position = 1
        elif position == 1 and value > params['exit_down']:
            position = 0
        elif position == -1 and value < -params['exit_up']:
            position = 0
        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_b57_signal(df, params):
    log_ratio = pd.to_numeric(df['log_ratio'], errors='coerce')
    window = int(params['w'])
    center = log_ratio.ewm(span=max(window // 2, 1), adjust=False).mean()
    std = log_ratio.rolling(window).std()

    upper_sell = center + std * params['u_s']
    upper_buy = center + std * params['u_b']
    lower_buy = center + std * params['l_s']
    lower_sell = center + std * params['l_b']

    signal = np.zeros(len(df), dtype=int)
    position = int(params.get('_previous_signal', 0))
    entry_price = np.nan

    for i, value in enumerate(log_ratio.to_numpy(dtype=float)):
        current_std = float(std.iloc[i]) if pd.notna(std.iloc[i]) else np.nan
        if pd.isna(upper_sell.iloc[i]) or not np.isfinite(current_std) or current_std <= 0.0:
            signal[i] = position
            continue

        if position != 0 and np.isfinite(entry_price) and abs(value - entry_price) > params['stop'] * current_std:
            position = 0
            entry_price = np.nan
        elif position == 0:
            if value > upper_sell.iloc[i]:
                position = -1
                entry_price = value
            elif value < lower_buy.iloc[i]:
                position = 1
                entry_price = value
        elif position == -1 and value < upper_buy.iloc[i]:
            position = 0
            entry_price = np.nan
        elif position == 1 and value > lower_sell.iloc[i]:
            position = 0
            entry_price = np.nan

        signal[i] = position

    return pd.Series(signal, index=df.index, dtype=int)


def _generate_signal_for_params(df, core_name, params):
    if core_name == 'b287dc93':
        return _generate_b287_signal(df, params)
    if core_name == 'd789f6ca':
        return _generate_d789_signal(df, params)
    if core_name == 'b57cedc0':
        return _generate_b57_signal(df, params)
    if core_name == '1e8127a7':
        return _generate_1e8127a7_signal(df, params)
    if core_name == 'b3f668b3':
        return _generate_b3f668b3_signal(df, params)
    if core_name == 'c059fe57':
        return _generate_c059fe57_signal(df, params)
    if core_name == '575394b6':
        return _generate_575394b6_signal(df, params)
    if core_name in {'2a7eaa64', '2a7eaa64_exact_gate'}:
        return _generate_2a7eaa64_signal(df, params)
    if core_name == '6cf2f10d':
        return _generate_6cf2f10d_signal(df, params)
    if core_name == 'b50894dd':
        return _generate_b50894dd_signal(df, params)
    if core_name == '370544bf':
        return _generate_370544bf_signal(df, params)
    if core_name in {'6a931948', '7d23392a'}:
        return _generate_exp35_moex_residual_signal(df, params)
    raise ValueError(f'Unknown Giga Evo core: {core_name}')


def _suggest_params(trial, core_name):
    if core_name == 'b287dc93':
        return {
            'w': trial.suggest_int('w', 40, 80),
            'entry': trial.suggest_float('entry', 1.5, 2.5),
            'exit': trial.suggest_float('exit', 0.2, 1.0),
        }
    if core_name == 'd789f6ca':
        return {
            'w': trial.suggest_int('w', 40, 80),
            'entry_up': trial.suggest_float('entry_up', 1.5, 3.0),
            'entry_down': trial.suggest_float('entry_down', 1.5, 3.0),
            'exit_up': trial.suggest_float('exit_up', 0.1, 2.0),
            'exit_down': trial.suggest_float('exit_down', 0.1, 2.0),
        }
    if core_name == 'b57cedc0':
        return {
            'w': trial.suggest_int('w', 40, 100),
            'u_s': trial.suggest_float('u_s', 2.0, 3.0),
            'u_b': trial.suggest_float('u_b', 0.5, 1.5),
            'l_b': trial.suggest_float('l_b', -1.5, -0.5),
            'l_s': trial.suggest_float('l_s', -3.0, -2.0),
            'stop': trial.suggest_float('stop', 1.5, 2.5),
        }
    if core_name == '1e8127a7':
        return {
            'z_entry': trial.suggest_float('z_entry', 1.5, 3.5),
            'z_exit': trial.suggest_float('z_exit', 0.1, 1.5),
        }
    if core_name == 'b3f668b3':
        return {
            'window': trial.suggest_int('window', 80, 150),
            'entry': trial.suggest_float('entry', 1.5, 3.0),
            'exit': trial.suggest_float('exit', 0.5, 2.0),
        }
    if core_name == 'c059fe57':
        return {
            'entry': trial.suggest_float('entry', 2.0, 3.0),
            'exit_ratio': trial.suggest_float('exit_ratio', 0.2, 0.6),
            'lambda': trial.suggest_float('lambda', 0.7, 0.9),
        }
    if core_name == '575394b6':
        return {
            'entry': trial.suggest_float('entry', 1.5, 3.5),
            'exit_ratio': trial.suggest_float('exit_ratio', 0.1, 0.9),
            'lambda': trial.suggest_float('lambda', 0.5, 0.8),
            'vol_limit': trial.suggest_float('vol_limit', 0.05, 0.20),
        }
    if core_name in {'2a7eaa64', '2a7eaa64_exact_gate'}:
        return {
            'w_center': trial.suggest_int('w_center', 30, 120),
            'w_scale': trial.suggest_int('w_scale', 15, 25),
            'w_beta': trial.suggest_int('w_beta', 40, 120),
            'w_vol_leg': trial.suggest_int('w_vol_leg', 10, 30),
            'w_vr': trial.suggest_int('w_vr', 20, 60),
            'k_entry': trial.suggest_float('k_entry', 1.5, 3.0),
            'k_exit': trial.suggest_float('k_exit', 0.1, 1.0),
            'trail_stop_z': trial.suggest_float('trail_stop_z', 0.3, 1.5),
        }
    if core_name == '6cf2f10d':
        return {
            'window': trial.suggest_int('window', 60, 200),
            'entry_up': trial.suggest_float('entry_up', 1.2, 3.0),
            'entry_dn': trial.suggest_float('entry_dn', 1.2, 3.0),
            'exit_up': trial.suggest_float('exit_up', 0.1, 1.5),
            'exit_dn': trial.suggest_float('exit_dn', 0.1, 1.5),
            'q': trial.suggest_float('q', 1e-5, 1e-3, log=True),
            'r': trial.suggest_float('r', 1e-2, 1e-1, log=True),
        }
    if core_name == 'b50894dd':
        return {
            'w_beta': trial.suggest_int('w_beta', 80, 160),
            'span': trial.suggest_int('span', 40, 90),
            'mad_mult': trial.suggest_float('mad_mult', 1.3, 1.8),
            'entry_up': trial.suggest_float('entry_up', 1.7, 2.5),
            'entry_dn': trial.suggest_float('entry_dn', 1.7, 2.5),
            'exit': trial.suggest_float('exit', 0.0, 0.5),
            'max_hold': trial.suggest_int('max_hold', 20, 50),
            'v_gate': trial.suggest_float('v_gate', 1.1, 1.7),
            'trail_sens': trial.suggest_float('trail_sens', 0.2, 0.5),
        }
    if core_name == '370544bf':
        return {
            'window': trial.suggest_int('window', 60, 200),
            'entry': trial.suggest_float('entry', 1.0, 3.0),
            'exit_l': trial.suggest_float('exit_l', 0.1, 1.2),
            'exit_s': trial.suggest_float('exit_s', 0.1, 1.2),
            'q': trial.suggest_float('q', 1e-5, 1e-3, log=True),
            'r': trial.suggest_float('r', 1e-2, 1.0, log=True),
        }
    if core_name in {'6a931948', '7d23392a'}:
        return {
            'w_beta': trial.suggest_int('w_beta', 40, 100),
            'w_spread': trial.suggest_int('w_spread', 80, 200),
            'entry': trial.suggest_float('entry', 1.2, 3.0),
            'exit': trial.suggest_float('exit', 0.3, 0.7),
        }
    raise ValueError(f'Unknown Giga Evo core: {core_name}')


def _parameter_names(core_name):
    if core_name == 'b287dc93':
        return ['w', 'entry', 'exit']
    if core_name == 'd789f6ca':
        return ['w', 'entry_up', 'entry_down', 'exit_up', 'exit_down']
    if core_name == 'b57cedc0':
        return ['w', 'u_s', 'u_b', 'l_b', 'l_s', 'stop']
    if core_name == '1e8127a7':
        return ['z_entry', 'z_exit']
    if core_name == 'b3f668b3':
        return ['window', 'entry', 'exit']
    if core_name == 'c059fe57':
        return ['entry', 'exit_ratio', 'lambda']
    if core_name == '575394b6':
        return ['entry', 'exit_ratio', 'lambda', 'vol_limit']
    if core_name in {'2a7eaa64', '2a7eaa64_exact_gate'}:
        return ['w_center', 'w_scale', 'w_beta', 'w_vol_leg', 'w_vr', 'k_entry', 'k_exit', 'trail_stop_z']
    if core_name == '6cf2f10d':
        return ['window', 'entry_up', 'entry_dn', 'exit_up', 'exit_dn', 'q', 'r']
    if core_name == 'b50894dd':
        return ['w_beta', 'span', 'mad_mult', 'entry_up', 'entry_dn', 'exit', 'max_hold', 'v_gate', 'trail_sens']
    if core_name == '370544bf':
        return ['window', 'entry', 'exit_l', 'exit_s', 'q', 'r']
    if core_name in {'6a931948', '7d23392a'}:
        return ['w_beta', 'w_spread', 'entry', 'exit']
    raise ValueError(f'Unknown Giga Evo core: {core_name}')


def _score_objective(df_opt, core_name, min_trades, training_commission_bps=3):
    if core_name == '2a7eaa64_exact_gate':
        pair_return = (
            pd.to_numeric(df_opt['symbol_1_adj'], errors='coerce').pct_change().fillna(0.0).to_numpy()
            - pd.to_numeric(df_opt['symbol_2_adj'], errors='coerce').pct_change().fillna(0.0).to_numpy()
        )
        signal = df_opt['signal_temp'].fillna(0).to_numpy(dtype=float)
        path = _cost_aware_lagged_path(
            signal,
            pair_return,
            commission_bps=training_commission_bps,
        )
        if len(path) < 2:
            return -1e6
        pnl = float(path[-1] - 1.0)
        returns = np.diff(path) / np.clip(path[:-1], 1e-9, None)
        sortino = _sortino_ratio(returns)
        score = (pnl + 1.0) * (1.0 + max(0.0, sortino))
        return float(score) if np.isfinite(score) else -1e6

    df_opt = calculate_returns(
        df_opt,
        'signal_temp',
        'return_temp',
        commission_bps=training_commission_bps,
    )
    if (
        len(df_opt) == 0
        or df_opt['return_temp'].isna().all()
        or df_opt['signal_temp'].abs().sum() < min_trades
    ):
        return -np.inf

    returns_clean = df_opt['return_temp'].dropna() - 1.0
    if len(returns_clean) < 10:
        return -np.inf

    calmar = calculate_calmar_ratio(returns_clean)
    if not np.isfinite(calmar):
        return -np.inf

    if core_name == 'b57cedc0':
        factors = df_opt['return_temp'].dropna()
        downside_std = np.std(np.minimum(factors - 1.0, 0.0))
        calmar *= 1.0 + float(np.mean(factors - 1.0)) / (float(downside_std) + 1e-9)
    elif core_name == '1e8127a7':
        signals = df_opt['signal_temp'].fillna(0).to_numpy(dtype=float)
        turnover = np.abs(np.diff(signals, prepend=0.0)).mean()
        calmar *= 1.0 - 0.5 * turnover
    elif core_name == 'c059fe57':
        factors = df_opt['return_temp'].dropna()
        downside_vol = np.sqrt(np.mean(np.minimum(0.0, factors - 1.0) ** 2))
        calmar /= 1.0 + downside_vol * 50.0

    trade_count = df_opt['signal_temp'].abs().sum()
    if trade_count < min_trades * 2:
        calmar *= trade_count / (min_trades * 2)

    return float(calmar) if np.isfinite(calmar) else -np.inf


def _validation_pass(df_perf, validate_slice, ruonia_daily, core_name, apply_ruonia_filter):
    if core_name == '2a7eaa64_exact_gate':
        if len(validate_slice) >= 50:
            w_vr = int(df_perf.attrs.get('w_vr', 40))
            price_ratio = (
                pd.to_numeric(validate_slice['symbol_1_adj'], errors='coerce')
                / pd.to_numeric(validate_slice['symbol_2_adj'], errors='coerce')
            )
            vr_values = []
            for idx in range(w_vr * 2, len(price_ratio)):
                window_series = price_ratio.iloc[idx - w_vr * 2:idx]
                vr_values.append(_variance_ratio(window_series, w_vr))
            if len(vr_values) < 20:
                current_vr = _variance_ratio(price_ratio, w_vr)
                is_mean_reverting = current_vr < 1.1 and current_vr > 0.9
            else:
                recent_mean_vr = float(np.mean(vr_values[-20:]))
                current_vr = _variance_ratio(price_ratio, w_vr)
                is_mean_reverting = current_vr < recent_mean_vr + 0.1
            if not is_mean_reverting:
                return False

        pair_return = (
            pd.to_numeric(validate_slice['symbol_1_adj'], errors='coerce').pct_change().fillna(0.0).to_numpy()
            - pd.to_numeric(validate_slice['symbol_2_adj'], errors='coerce').pct_change().fillna(0.0).to_numpy()
        )
        signal_validate = df_perf['signal_temp'].reindex(validate_slice.index).fillna(0.0)
        signal_prev = signal_validate.shift(1).fillna(0.0).to_numpy(dtype=float)
        strategy_pnl = float((signal_prev * pair_return).sum())
        ruonia_pnl = float(ruonia_daily.reindex(validate_slice.index).ffill().fillna(0.0).sum())
        return strategy_pnl > ruonia_pnl - 0.01

    if core_name == '1e8127a7':
        log_ratio = np.log(
            pd.to_numeric(validate_slice['symbol_1_adj'], errors='coerce')
            / pd.to_numeric(validate_slice['symbol_2_adj'], errors='coerce')
        )
        if _adf_tstat(log_ratio.to_numpy(dtype=float)) >= -1.5:
            return False

    if core_name in {'b287dc93', 'd789f6ca'}:
        residual = _ols_residual(
            validate_slice['symbol_1_adj'],
            validate_slice['symbol_2_adj'],
            validate_slice['giga_imoex'],
        )
        if _hurst_exponent(residual.dropna().to_numpy(dtype=float)) > 0.5:
            return False

    if core_name == 'c059fe57':
        strategy_returns = df_perf['return_temp'].dropna() - 1.0
        strategy_pnl = float(strategy_returns.sum())
        ruonia_pnl = float(ruonia_daily.reindex(df_perf.index).ffill().fillna(0.0).sum())
        if strategy_pnl <= ruonia_pnl + 0.001:
            return False
        return float(strategy_returns.std()) < 0.05

    if core_name == '575394b6':
        strategy_returns = df_perf['return_temp'].dropna() - 1.0
        if len(strategy_returns) < 2:
            return False
        calmar = calculate_calmar_ratio(strategy_returns)
        return bool(np.isfinite(calmar) and calmar > 0.5)

    if not apply_ruonia_filter:
        return True

    strategy_pnl = float((df_perf['return_temp'].dropna() - 1.0).sum())
    ruonia_pnl = float(ruonia_daily.reindex(df_perf.index).ffill().fillna(0.0).sum())
    if core_name == 'b57cedc0':
        ruonia_pnl -= 0.005
    return strategy_pnl > ruonia_pnl


def optimize_giga_evo_local_walkforward(
    df,
    ruonia_df,
    core_name,
    apply_ruonia_filter=False,
    initial_window=100,
    step=30,
    optuna_trials=30,
    min_trades=5,
    performance_window=50,
    training_commission_bps=3,
):
    """Optimize a selected Giga Evo core with local Pairs walk-forward semantics."""
    df = _attach_imoex(df)
    if core_name == 'b50894dd':
        df = _attach_usd_rub(df)
    row_count = len(df)
    params_history = []
    parameter_names = _parameter_names(core_name)
    parameter_arrays = {name: np.full(row_count, np.nan) for name in parameter_names}
    df['signal_activation'] = np.ones(row_count)
    ruonia_daily = _ruonia_daily_rate(ruonia_df, df.index)
    df['giga_ruonia_daily_rate'] = ruonia_daily.to_numpy()

    start = 0
    while start + initial_window + step <= row_count:
        train_slice = slice(start, start + initial_window)
        df_train = df.iloc[train_slice].copy()

        def objective(trial):
            params = _suggest_params(trial, core_name)
            df_opt = df_train.copy()
            df_opt['signal_temp'] = _generate_signal_for_params(df_opt, core_name, params)
            return _score_objective(
                df_opt,
                core_name,
                min_trades,
                training_commission_bps=training_commission_bps,
            )

        study = optuna.create_study(
            direction='maximize',
            sampler=optuna.samplers.TPESampler(seed=42),
        )
        study.optimize(objective, n_trials=optuna_trials, show_progress_bar=False)
        best_params = study.best_params

        performance_start = max(0, start + initial_window - performance_window)
        performance_end = start + initial_window
        max_lookback = max(100, int(best_params.get('w', best_params.get('window', initial_window))))
        performance_eval_start = max(0, performance_start - max_lookback + 1)

        df_perf_full = df.iloc[performance_eval_start:performance_end].copy()
        df_perf_full['signal_temp'] = _generate_signal_for_params(df_perf_full, core_name, best_params)
        df_perf_full = calculate_returns(
            df_perf_full,
            'signal_temp',
            'return_temp',
            commission_bps=training_commission_bps,
        )
        df_perf = df_perf_full.iloc[performance_start - performance_eval_start:].copy()
        if core_name == '2a7eaa64_exact_gate':
            df_perf.attrs['w_vr'] = best_params['w_vr']
        validate_slice = df.iloc[performance_start:performance_end].copy()
        use_params = _validation_pass(
            df_perf,
            validate_slice,
            ruonia_daily,
            core_name,
            apply_ruonia_filter=apply_ruonia_filter,
        )

        apply_start = start + initial_window
        apply_end = min(start + initial_window + step, row_count)
        for name in parameter_names:
            parameter_arrays[name][apply_start:apply_end] = best_params[name]
        df.iloc[apply_start:apply_end, df.columns.get_loc('signal_activation')] = 1 if use_params else 0

        params_history.append({
            'window_start': start,
            'window_end': start + initial_window,
            'apply_start': apply_start,
            'apply_end': apply_end,
            'params': dict(best_params),
            'used': use_params,
            'best_value': study.best_value,
            'training_commission_bps': float(training_commission_bps),
        })
        start += step

    if params_history:
        last_history = params_history[-1]
        tail_start = last_history['apply_end']
        if tail_start < row_count:
            for name in parameter_names:
                parameter_arrays[name][tail_start:row_count] = last_history['params'][name]
            df.iloc[tail_start:row_count, df.columns.get_loc('signal_activation')] = (
                1 if last_history['used'] else 0
            )

    prefix = f'giga_{core_name}'
    for name, values in parameter_arrays.items():
        df[f'{prefix}_{name}'] = values
    df[f'{prefix}_apply_ruonia_filter'] = bool(apply_ruonia_filter)
    df[f'{prefix}_training_commission_bps'] = float(training_commission_bps)
    return df, params_history


def generate_signals_giga_evo_optimized(df_with_params, core_name):
    """Generate final continuous signal series from optimized Giga Evo parameters."""
    df = df_with_params.copy()
    row_count = len(df)
    prefix = f'giga_{core_name}'
    parameter_names = _parameter_names(core_name)

    if core_name in {'b287dc93', 'd789f6ca'}:
        residual = _ols_residual(df['symbol_1_adj'], df['symbol_2_adj'], df['giga_imoex'])
        df[f'{prefix}_residual'] = residual
        df[f'{prefix}_zscore'] = np.nan
    elif core_name == 'b57cedc0':
        df[f'{prefix}_ewma_center'] = np.nan
        df[f'{prefix}_std'] = np.nan
        df[f'{prefix}_upper_sell'] = np.nan
        df[f'{prefix}_upper_buy'] = np.nan
        df[f'{prefix}_lower_buy'] = np.nan
        df[f'{prefix}_lower_sell'] = np.nan
    elif core_name == '1e8127a7':
        log_ratio = np.log(
            pd.to_numeric(df['symbol_1_adj'], errors='coerce')
            / pd.to_numeric(df['symbol_2_adj'], errors='coerce')
        )
        df[f'{prefix}_ewm_mean'] = log_ratio.ewm(span=20, adjust=False).mean()
        df[f'{prefix}_ewm_std'] = (
            log_ratio.ewm(span=20, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
        )
        df[f'{prefix}_zscore'] = (log_ratio - df[f'{prefix}_ewm_mean']) / df[f'{prefix}_ewm_std']
    elif core_name == 'b3f668b3':
        df[f'{prefix}_beta'] = np.nan
        df[f'{prefix}_residual'] = np.nan
        df[f'{prefix}_mean'] = np.nan
        df[f'{prefix}_ewm_std'] = np.nan
        df[f'{prefix}_zscore'] = np.nan
    elif core_name == 'c059fe57':
        df[f'{prefix}_ewm_mean'] = np.nan
        df[f'{prefix}_ewm_abs_vol'] = np.nan
        df[f'{prefix}_zscore'] = np.nan
    elif core_name == '575394b6':
        df[f'{prefix}_beta'] = np.nan
        df[f'{prefix}_spread'] = np.nan
        df[f'{prefix}_ewm_mean'] = np.nan
        df[f'{prefix}_rolling_std'] = np.nan
        df[f'{prefix}_market_vol'] = np.nan
        df[f'{prefix}_zscore'] = np.nan
    elif core_name in {'2a7eaa64', '2a7eaa64_exact_gate', '6cf2f10d', '370544bf'}:
        df[f'{prefix}_zscore'] = np.nan
    elif core_name == 'b50894dd':
        df[f'{prefix}_zscore'] = np.nan
        df[f'{prefix}_vol_ratio'] = np.nan
    elif core_name in {'6a931948', '7d23392a'}:
        df[f'{prefix}_beta'] = np.nan
        df[f'{prefix}_residual'] = np.nan
        df[f'{prefix}_mean'] = np.nan
        df[f'{prefix}_ewm_std'] = np.nan
        df[f'{prefix}_zscore'] = np.nan
        df[f'{prefix}_vol_state'] = np.nan

    signals = np.zeros(row_count, dtype=int)
    position = 0
    entry_price = np.nan
    hold_days = 0
    peak_z_run = 0.0

    for i, idx in enumerate(df.index):
        params = {name: df.iloc[i][f'{prefix}_{name}'] for name in parameter_names}
        if any(pd.isna(value) for value in params.values()) or int(df.iloc[i].get('signal_activation', 1)) == 0:
            position = 0
            entry_price = np.nan
            hold_days = 0
            signals[i] = 0
            continue

        if core_name in {'b287dc93', 'd789f6ca'}:
            window = int(params['w'])
            if i < window - 1:
                signals[i] = position
                continue
            residual_window = df[f'{prefix}_residual'].iloc[i - window + 1:i + 1]
            std = float(residual_window.std())
            if not np.isfinite(std) or std <= 0.0:
                signals[i] = position
                continue
            zscore = float((df[f'{prefix}_residual'].iloc[i] - residual_window.mean()) / std)
            df.at[idx, f'{prefix}_zscore'] = zscore

            if core_name == 'b287dc93':
                if position == 0:
                    if zscore > params['entry']:
                        position = -1
                    elif zscore < -params['entry']:
                        position = 1
                elif position == 1 and zscore > params['exit']:
                    position = 0
                elif position == -1 and zscore < -params['exit']:
                    position = 0
            else:
                if position == 0:
                    if zscore > params['entry_up']:
                        position = -1
                    elif zscore < -params['entry_down']:
                        position = 1
                elif position == 1 and zscore > params['exit_down']:
                    position = 0
                elif position == -1 and zscore < -params['exit_up']:
                    position = 0

        elif core_name == 'b57cedc0':
            window = int(params['w'])
            if i < window - 1:
                signals[i] = position
                continue
            log_ratio_prefix = df['log_ratio'].iloc[:i + 1]
            center = float(log_ratio_prefix.ewm(span=max(window // 2, 1), adjust=False).mean().iloc[-1])
            std = float(log_ratio_prefix.iloc[-window:].std())
            if not np.isfinite(std) or std <= 0.0:
                signals[i] = position
                continue

            value = float(df['log_ratio'].iloc[i])
            upper_sell = center + std * params['u_s']
            upper_buy = center + std * params['u_b']
            lower_buy = center + std * params['l_s']
            lower_sell = center + std * params['l_b']
            df.at[idx, f'{prefix}_ewma_center'] = center
            df.at[idx, f'{prefix}_std'] = std
            df.at[idx, f'{prefix}_upper_sell'] = upper_sell
            df.at[idx, f'{prefix}_upper_buy'] = upper_buy
            df.at[idx, f'{prefix}_lower_buy'] = lower_buy
            df.at[idx, f'{prefix}_lower_sell'] = lower_sell

            if position != 0 and np.isfinite(entry_price) and abs(value - entry_price) > params['stop'] * std:
                position = 0
                entry_price = np.nan
            elif position == 0:
                if value > upper_sell:
                    position = -1
                    entry_price = value
                elif value < lower_buy:
                    position = 1
                    entry_price = value
            elif position == -1 and value < upper_buy:
                position = 0
                entry_price = np.nan
            elif position == 1 and value > lower_sell:
                position = 0
                entry_price = np.nan

        elif core_name == '1e8127a7':
            zscore = float(df[f'{prefix}_zscore'].iloc[i])
            if not np.isnan(zscore):
                if position == 0:
                    if zscore > params['z_entry']:
                        position = -1
                    elif zscore < -params['z_entry']:
                        position = 1
                elif (position == 1 and zscore > -params['z_exit']) or (
                    position == -1 and zscore < params['z_exit']
                ):
                    position = 0

        elif core_name == 'b3f668b3':
            window = int(params['window'])
            if i < window - 1:
                signals[i] = position
                continue

            log1 = np.log(pd.to_numeric(df['symbol_1_adj'].iloc[:i + 1], errors='coerce'))
            log2 = np.log(pd.to_numeric(df['symbol_2_adj'].iloc[:i + 1], errors='coerce'))
            log_idx = np.log(pd.to_numeric(df['giga_imoex'].iloc[:i + 1], errors='coerce'))
            spread = log1 - log2

            cov = spread.rolling(window).cov(log_idx)
            var = log_idx.rolling(window).var().replace(0.0, np.nan)
            beta_series = (cov / var).fillna(0.0)
            residual = spread - beta_series * log_idx
            current_residual = float(residual.iloc[-1])
            mean = float(residual.iloc[-window:].mean())
            ewm_std = float(residual.ewm(span=20, adjust=False).std().iloc[-1])

            df.at[idx, f'{prefix}_beta'] = float(beta_series.iloc[-1])
            df.at[idx, f'{prefix}_residual'] = current_residual
            df.at[idx, f'{prefix}_mean'] = mean
            df.at[idx, f'{prefix}_ewm_std'] = ewm_std

            if not np.isfinite(ewm_std) or ewm_std <= 0.0:
                signals[i] = position
                continue

            zscore = (current_residual - mean) / ewm_std
            df.at[idx, f'{prefix}_zscore'] = zscore

            if position != 0:
                hold_days += 1
                if hold_days > 80:
                    position = 0
                    hold_days = 0

            if position == 0:
                if zscore > params['entry']:
                    position = -1
                    hold_days = 0
                elif zscore < -params['entry']:
                    position = 1
                    hold_days = 0
            elif position == 1 and zscore > -params['exit']:
                position = 0
                hold_days = 0
            elif position == -1 and zscore < params['exit']:
                position = 0
                hold_days = 0

        elif core_name == 'c059fe57':
            log_ratio_prefix = np.log(
                pd.to_numeric(df['symbol_1_adj'].iloc[:i + 1], errors='coerce')
                / pd.to_numeric(df['symbol_2_adj'].iloc[:i + 1], errors='coerce')
            )
            alpha = 1.0 - float(params['lambda'])
            mean_series = log_ratio_prefix.ewm(alpha=alpha, adjust=False).mean()
            vol_series = (
                (log_ratio_prefix - mean_series)
                .abs()
                .ewm(alpha=alpha, adjust=False)
                .mean()
                * 1.4826
            )
            mean = float(mean_series.iloc[-1])
            vol = float(vol_series.iloc[-1])
            df.at[idx, f'{prefix}_ewm_mean'] = mean
            df.at[idx, f'{prefix}_ewm_abs_vol'] = vol

            if not np.isfinite(vol) or vol <= 0.0:
                signals[i] = position
                continue

            zscore = float((log_ratio_prefix.iloc[-1] - mean) / vol)
            df.at[idx, f'{prefix}_zscore'] = zscore
            exit_threshold = float(params['entry']) * float(params['exit_ratio'])

            if position == 0:
                if zscore > params['entry']:
                    position = -1
                elif zscore < -params['entry']:
                    position = 1
            elif position == 1 and zscore > -exit_threshold:
                position = 0
            elif position == -1 and zscore < exit_threshold:
                position = 0

        elif core_name == '575394b6':
            if i < 89:
                signals[i] = position
                continue

            log1 = np.log(pd.to_numeric(df['symbol_1_adj'].iloc[:i + 1], errors='coerce'))
            log2 = np.log(pd.to_numeric(df['symbol_2_adj'].iloc[:i + 1], errors='coerce'))
            beta_series = log1.rolling(90).cov(log2) / log2.rolling(90).var()
            spread_series = log1 - beta_series.fillna(1.0) * log2
            alpha = 1.0 - float(params['lambda'])
            mean_series = spread_series.ewm(alpha=alpha, adjust=False).mean()
            std_series = spread_series.rolling(30).std()
            market_vol_series = (
                pd.to_numeric(df['giga_imoex'].iloc[:i + 1], errors='coerce')
                .pct_change()
                .rolling(20)
                .std()
                .fillna(0.0)
            )

            beta = float(beta_series.iloc[-1]) if pd.notna(beta_series.iloc[-1]) else 1.0
            spread = float(spread_series.iloc[-1])
            mean = float(mean_series.iloc[-1])
            std = float(std_series.iloc[-1])
            market_vol = float(market_vol_series.iloc[-1])
            df.at[idx, f'{prefix}_beta'] = beta
            df.at[idx, f'{prefix}_spread'] = spread
            df.at[idx, f'{prefix}_ewm_mean'] = mean
            df.at[idx, f'{prefix}_rolling_std'] = std
            df.at[idx, f'{prefix}_market_vol'] = market_vol

            if not np.isfinite(std) or std <= 0.0 or market_vol > params['vol_limit']:
                signals[i] = position
                continue

            zscore = float((spread - mean) / std)
            scaled_entry = float(params['entry']) * (1.0 + market_vol * 5.0)
            df.at[idx, f'{prefix}_zscore'] = zscore

            if position == 0:
                if zscore > scaled_entry:
                    position = -1
                elif zscore < -scaled_entry:
                    position = 1
            elif position == 1 and zscore > -(scaled_entry * params['exit_ratio']):
                position = 0
            elif position == -1 and zscore < scaled_entry * params['exit_ratio']:
                position = 0

        elif core_name in {'2a7eaa64', '2a7eaa64_exact_gate'}:
            max_window = max(int(params['w_center']), int(params['w_beta']), int(params['w_vol_leg']))
            if core_name == '2a7eaa64':
                max_window = max(max_window, 252)
            if i < max_window - 1:
                signals[i] = position
                continue

            prefix_df = df.iloc[:i + 1]
            adj1 = pd.to_numeric(prefix_df['symbol_1_adj'], errors='coerce')
            adj2 = pd.to_numeric(prefix_df['symbol_2_adj'], errors='coerce')
            log_ratio = np.log(adj1 / adj2)
            log_imoex = np.log(pd.to_numeric(prefix_df['giga_imoex'], errors='coerce'))
            beta = _rolling_ols_beta(log_ratio, log_imoex, int(params['w_beta'])).replace(0.0, np.nan).fillna(1e-9)
            spread = log_ratio - beta * log_imoex
            center = spread.rolling(int(params['w_center'])).mean()
            residual = spread - center
            volatility = np.sqrt(residual.ewm(span=int(params['w_scale']), adjust=False).var())
            vol_safe = volatility.replace(0.0, np.nan).fillna(1e-9)
            z = float(((spread - center) / vol_safe).fillna(0.0).iloc[-1])

            long_vol = vol_safe.rolling(window=252, min_periods=100).median()
            vol_regime = float((vol_safe / long_vol.replace(0.0, np.nan).fillna(1e-9)).iloc[-1])
            vol_regime = float(np.clip(vol_regime, 0.5, 2.0))

            vol1 = adj1.pct_change().ewm(span=int(params['w_vol_leg']), adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
            vol2 = adj2.pct_change().ewm(span=int(params['w_vol_leg']), adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
            inv_vol1 = 1.0 / float(vol1.iloc[-1])
            inv_vol2 = 1.0 / float(vol2.iloc[-1])
            combined_weight = np.sqrt((2.0 * inv_vol1 / (inv_vol1 + inv_vol2)) * (2.0 * inv_vol2 / (inv_vol1 + inv_vol2)))
            zscore = z * combined_weight
            df.at[idx, f'{prefix}_zscore'] = zscore

            if position != 0:
                peak_z_run = max(peak_z_run, abs(zscore))
                adaptive_stop = float(params['trail_stop_z']) * vol_regime
                if peak_z_run - abs(zscore) > adaptive_stop:
                    position = 0
                    peak_z_run = 0.0

            if position == 0:
                if zscore > params['k_entry']:
                    position = -1
                    peak_z_run = abs(zscore)
                elif zscore < -params['k_entry']:
                    position = 1
                    peak_z_run = abs(zscore)
            elif position == 1 and zscore > -params['k_exit']:
                position = 0
                peak_z_run = 0.0
            elif position == -1 and zscore < params['k_exit']:
                position = 0
                peak_z_run = 0.0

        elif core_name in {'6cf2f10d', '370544bf'}:
            window = int(params['window'])
            if i < window - 1:
                signals[i] = position
                continue

            prefix_df = df.iloc[:i + 1]
            adj1 = pd.to_numeric(prefix_df['symbol_1_adj'], errors='coerce')
            adj2 = pd.to_numeric(prefix_df['symbol_2_adj'], errors='coerce')
            log_ratio = np.log(adj1 / adj2)
            log_imoex = np.log(pd.to_numeric(prefix_df['giga_imoex'], errors='coerce'))
            beta = (log_ratio.rolling(window).cov(log_imoex) / log_imoex.rolling(window).var().replace(0.0, np.nan)).fillna(0.0)
            residual = log_ratio - beta * log_imoex
            spread = _kalman_spread(residual.to_numpy(dtype=float), float(params['q']), float(params['r']))
            vol = float(pd.Series(spread).rolling(window).std().fillna(1e-9).iloc[-1])
            if not np.isfinite(vol) or vol <= 0.0:
                signals[i] = position
                continue
            zscore = float(spread[-1] / vol)
            df.at[idx, f'{prefix}_zscore'] = zscore

            if core_name == '6cf2f10d':
                if position == 0:
                    if zscore > params['entry_up']:
                        position = -1
                    elif zscore < -params['entry_dn']:
                        position = 1
                elif position == 1 and zscore > -params['exit_up']:
                    position = 0
                elif position == -1 and zscore < params['exit_dn']:
                    position = 0
            else:
                if position == 0:
                    if zscore > params['entry']:
                        position = -1
                    elif zscore < -params['entry']:
                        position = 1
                elif position == 1 and zscore > -params['exit_s']:
                    position = 0
                elif position == -1 and zscore < params['exit_l']:
                    position = 0

        elif core_name == 'b50894dd':
            max_window = max(int(params['w_beta']), int(params['span']), 80)
            if i < max_window - 1:
                signals[i] = position
                continue

            prefix_df = df.iloc[:i + 1]
            log1 = np.log(pd.to_numeric(prefix_df['symbol_1_adj'], errors='coerce'))
            log2 = np.log(pd.to_numeric(prefix_df['symbol_2_adj'], errors='coerce'))
            log_market = np.log(pd.to_numeric(prefix_df['giga_imoex'], errors='coerce'))
            log_currency = np.log(pd.to_numeric(prefix_df['giga_usd_rub'], errors='coerce'))
            log_ratio = log1 - log2
            window_beta = int(params['w_beta'])
            beta_market = (log_ratio.rolling(window_beta).cov(log_market) / log_market.rolling(window_beta).var().replace(0.0, np.nan)).ffill().fillna(0.0)
            beta_currency = (log_ratio.rolling(window_beta).cov(log_currency) / log_currency.rolling(window_beta).var().replace(0.0, np.nan)).ffill().fillna(0.0)
            residual = log_ratio - beta_market * log_market - beta_currency * log_currency
            span = int(params['span'])
            mean = residual.ewm(span=span, adjust=False).mean()
            rolling_median = residual.rolling(span, min_periods=max(1, span // 2)).median()
            mad = (residual - rolling_median).abs().rolling(span, min_periods=max(1, span // 2)).median().replace(0.0, 1e-6)
            zscore = float(((residual - mean) / (mad * float(params['mad_mult']))).iloc[-1])
            vol_fast = residual.diff().rolling(20).std()
            vol_slow = residual.diff().rolling(80).std().replace(0.0, np.nan)
            vol_ratio = float((vol_fast / vol_slow).fillna(1.0).iloc[-1])
            df.at[idx, f'{prefix}_zscore'] = zscore
            df.at[idx, f'{prefix}_vol_ratio'] = vol_ratio

            dynamic_max_hold = max(5, int(int(params['max_hold']) / max(0.5, vol_ratio)))
            if position == 0:
                gate_scaler = 1.0 / (1.0 + np.exp(5.0 * (vol_ratio - float(params['v_gate']))))
                if zscore > params['entry_up'] * (2.0 - gate_scaler):
                    position, hold_days, peak_z_run = -1, 0, zscore
                elif zscore < -params['entry_dn'] * (2.0 - gate_scaler):
                    position, hold_days, peak_z_run = 1, 0, zscore
            else:
                hold_days += 1
                if position == 1:
                    peak_z_run = min(peak_z_run, zscore)
                else:
                    peak_z_run = max(peak_z_run, zscore)

                time_ratio = min(1.0, hold_days / dynamic_max_hold)
                decay = 1.0 - np.exp(-3.0 * time_ratio)
                adjusted_exit = params['exit'] + (max(params['entry_up'], params['entry_dn']) - params['exit']) * 0.5 * (1.0 - decay)
                trail_exit = False
                if position == 1 and zscore > peak_z_run + (abs(peak_z_run) * params['trail_sens']):
                    trail_exit = True
                if position == -1 and zscore < peak_z_run - (abs(peak_z_run) * params['trail_sens']):
                    trail_exit = True
                if (
                    (position == 1 and (zscore > -adjusted_exit or hold_days > dynamic_max_hold or trail_exit))
                    or (position == -1 and (zscore < adjusted_exit or hold_days > dynamic_max_hold or trail_exit))
                ):
                    position = 0
                    hold_days = 0
                    peak_z_run = 0.0

        elif core_name in {'6a931948', '7d23392a'}:
            max_window = max(int(params['w_beta']), int(params['w_spread']))
            if i < max_window - 1:
                signals[i] = position
                continue

            prefix_df = df.iloc[:i + 1]
            log1 = np.log(pd.to_numeric(prefix_df['symbol_1_adj'], errors='coerce'))
            log2 = np.log(pd.to_numeric(prefix_df['symbol_2_adj'], errors='coerce'))
            log_idx = np.log(pd.to_numeric(prefix_df['giga_imoex'], errors='coerce'))
            log_ratio = log1 - log2
            w_beta = int(params['w_beta'])
            w_spread = int(params['w_spread'])
            beta = (
                log_ratio.rolling(w_beta).cov(log_idx)
                / log_idx.rolling(w_beta).var().replace(0.0, np.nan)
            ).fillna(0.0)
            residual = log_ratio - beta * log_idx
            mean = residual.rolling(w_spread).mean()
            ewm_std = residual.ewm(span=20, adjust=False).std().replace(0.0, np.nan).fillna(1e-9)
            vol_state = float(ewm_std.rolling(w_spread).mean().fillna(1.0).iloc[-1])
            current_std = float(ewm_std.iloc[-1])
            current_residual = float(residual.iloc[-1])
            current_mean = float(mean.iloc[-1])

            df.at[idx, f'{prefix}_beta'] = float(beta.iloc[-1])
            df.at[idx, f'{prefix}_residual'] = current_residual
            df.at[idx, f'{prefix}_mean'] = current_mean
            df.at[idx, f'{prefix}_ewm_std'] = current_std
            df.at[idx, f'{prefix}_vol_state'] = vol_state

            if not np.isfinite(current_std) or current_std <= 0.0 or not np.isfinite(current_mean):
                signals[i] = position
                continue

            zscore = float((current_residual - current_mean) / current_std)
            df.at[idx, f'{prefix}_zscore'] = zscore

            if position != 0:
                hold_days += 1
                max_hold = int(40 / np.clip(vol_state, 0.5, 2.0))
                if hold_days > max_hold:
                    position = 0
                    hold_days = 0

            if position == 0:
                if zscore > params['entry']:
                    position = -1
                    hold_days = 0
                elif zscore < -params['entry']:
                    position = 1
                    hold_days = 0
            elif position == 1 and zscore > -params['exit']:
                position = 0
                hold_days = 0
            elif position == -1 and zscore < params['exit']:
                position = 0
                hold_days = 0

        signals[i] = position

    df['mr_signal_raw'] = signals
    df['signal_pre_upside'] = signals
    df['signal'] = signals
    return df
