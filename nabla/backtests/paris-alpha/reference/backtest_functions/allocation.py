"""
Portfolio allocation policies for pair-level backtests.

Signal generation decides whether a pair is active. Allocation decides how much
capital each active pair receives.
"""

import numpy as np
import pandas as pd


EQUAL_ACTIVE_ALLOCATION = 'equal_active'
INVERSE_VOL_ALLOCATION = 'inverse_vol'
LYKOV_BINARY_FILTER_ALLOCATION = 'lykov_binary_filter'
REGIME_OVERLAY_ALLOCATION = 'regime_overlay'
SUPPORTED_ALLOCATION_POLICIES = {
    EQUAL_ACTIVE_ALLOCATION,
    INVERSE_VOL_ALLOCATION,
    LYKOV_BINARY_FILTER_ALLOCATION,
    REGIME_OVERLAY_ALLOCATION,
}


def validate_allocation_policy(allocation_policy):
    """Validate and normalize an allocation policy name."""
    policy = str(allocation_policy or EQUAL_ACTIVE_ALLOCATION).strip().lower()
    if policy not in SUPPORTED_ALLOCATION_POLICIES:
        allowed = ', '.join(sorted(SUPPORTED_ALLOCATION_POLICIES))
        raise ValueError(f"Unknown allocation_policy={allocation_policy!r}. Expected one of: {allowed}")
    return policy


def calculate_equal_active_weights(pair_names, active_count, current_signals, max_pair_weight):
    """Current Pairs baseline: equal active pair weights capped per pair."""
    weights = {}
    if pd.isna(active_count) or active_count <= 0:
        return {pair_name: 0.0 for pair_name in pair_names}

    base_weight = min(1.0 / float(active_count), float(max_pair_weight))

    for pair_name in pair_names:
        signal_value = current_signals.get(pair_name, 0)
        weights[pair_name] = base_weight if pd.notna(signal_value) and signal_value != 0 else 0.0

    return weights


def calculate_inverse_vol_weights(
    master_df,
    date_idx,
    pair_names,
    active_count,
    current_signals,
    lookback,
    vol_floor,
    max_pair_weight,
    pair_budget=None,
):
    """
    Allocate active pairs by inverse trailing spread volatility.

    The estimator uses only rows strictly before `date_idx`, so rebalance sizing
    does not look at the current bar. If volatility history is unavailable, the
    policy falls back to equal active weights.
    """
    if pd.isna(active_count) or active_count <= 0:
        return {pair_name: 0.0 for pair_name in pair_names}

    active_pairs = [
        pair_name
        for pair_name in pair_names
        if pd.notna(current_signals.get(pair_name, 0)) and current_signals.get(pair_name, 0) != 0
    ]
    if not active_pairs:
        return {pair_name: 0.0 for pair_name in pair_names}

    vol_by_pair = {}
    for pair_name in active_pairs:
        vol = estimate_pair_spread_volatility(master_df, date_idx, pair_name, lookback)
        if vol is not None and np.isfinite(vol) and vol > 0:
            vol_by_pair[pair_name] = max(float(vol), float(vol_floor))

    if not vol_by_pair:
        return calculate_equal_active_weights(pair_names, active_count, current_signals, max_pair_weight)

    fallback_vol = float(np.median(list(vol_by_pair.values())))
    scores = {
        pair_name: 1.0 / max(vol_by_pair.get(pair_name, fallback_vol), float(vol_floor))
        for pair_name in active_pairs
    }

    max_feasible_budget = min(len(active_pairs) * float(max_pair_weight), 1.0)
    if pair_budget is None:
        total_budget = max_feasible_budget
    else:
        total_budget = min(max(float(pair_budget), 0.0), max_feasible_budget)
    active_weights = normalize_scores_with_cap(scores, total_budget, float(max_pair_weight))

    return {
        pair_name: float(active_weights.get(pair_name, 0.0))
        for pair_name in pair_names
    }


def calculate_lykov_binary_filter_weights(
    master_df,
    date_idx,
    pair_names,
    active_count,
    current_signals,
    lookback,
    min_observations,
    sharpe_annualization,
    max_pair_weight,
):
    """
    Allocate active pairs using Lykov's binary-filter conditional leverage idea.

    Signals are treated as binary filters: a pair is either allowable to trade
    today or not. Active pairs are equal-weighted, but their total gross budget
    is scaled by the conditional leverage term from the binary filters model:

        l(R) = (s^2 + 1/N) / (s^2 + 1/R),

    where N is the pair universe size, R is today's active-pair count, and s is
    a trailing signal-conditioned Sharpe estimate computed only from rows
    strictly before `date_idx`.
    """
    if pd.isna(active_count) or active_count <= 0:
        return {pair_name: 0.0 for pair_name in pair_names}

    active_pairs = [
        pair_name
        for pair_name in pair_names
        if pd.notna(current_signals.get(pair_name, 0)) and current_signals.get(pair_name, 0) != 0
    ]
    if not active_pairs:
        return {pair_name: 0.0 for pair_name in pair_names}

    universe_size = max(len(pair_names), 1)
    active_size = len(active_pairs)
    sharpe = estimate_signal_conditioned_sharpe(
        master_df=master_df,
        date_idx=date_idx,
        pair_names=pair_names,
        lookback=lookback,
        min_observations=min_observations,
        sharpe_annualization=sharpe_annualization,
    )
    positive_sharpe_sq = max(float(sharpe), 0.0) ** 2

    budget = calculate_lykov_binary_filter_budget(
        active_size=active_size,
        universe_size=universe_size,
        positive_sharpe_sq=positive_sharpe_sq,
        max_pair_weight=max_pair_weight,
    )
    scores = {pair_name: 1.0 for pair_name in active_pairs}
    active_weights = normalize_scores_with_cap(scores, budget, float(max_pair_weight))

    return {
        pair_name: float(active_weights.get(pair_name, 0.0))
        for pair_name in pair_names
    }


def calculate_regime_overlay_weights(
    master_df,
    date_idx,
    pair_names,
    active_count,
    current_signals,
    risk_parity_lookback,
    risk_parity_vol_floor,
    lykov_sharpe_lookback,
    lykov_min_observations,
    lykov_sharpe_annualization,
    max_pair_weight,
    inverse_vol_pair_budget=0.40,
    ruonia_high_threshold=13.0,
    ruonia_low_threshold=8.0,
    trend_window=100,
    volatility_window=60,
    trend_band=0.03,
):
    """
    Manual regime overlay selected from the first regime leaderboard.

    The overlay chooses among existing locked allocators. It does not alter
    signals or accounting:
    - high RUONIA: historical aggressive `equal_active`
    - IMOEX up or many active signals: defensive `inverse_vol` with 40% budget
    - medium RUONIA, neutral trend, or high volatility: `lykov_binary_filter`
    - otherwise: `equal_active`
    """
    regime_state = infer_regime_overlay_state(
        master_df=master_df,
        date_idx=date_idx,
        active_count=active_count,
        ruonia_high_threshold=ruonia_high_threshold,
        ruonia_low_threshold=ruonia_low_threshold,
        trend_window=trend_window,
        volatility_window=volatility_window,
        trend_band=trend_band,
    )
    selected_policy = regime_state['selected_policy']

    if selected_policy == INVERSE_VOL_ALLOCATION:
        weights = calculate_inverse_vol_weights(
            master_df=master_df,
            date_idx=date_idx,
            pair_names=pair_names,
            active_count=active_count,
            current_signals=current_signals,
            lookback=risk_parity_lookback,
            vol_floor=risk_parity_vol_floor,
            max_pair_weight=max_pair_weight,
            pair_budget=inverse_vol_pair_budget,
        )
    elif selected_policy == LYKOV_BINARY_FILTER_ALLOCATION:
        weights = calculate_lykov_binary_filter_weights(
            master_df=master_df,
            date_idx=date_idx,
            pair_names=pair_names,
            active_count=active_count,
            current_signals=current_signals,
            lookback=lykov_sharpe_lookback,
            min_observations=lykov_min_observations,
            sharpe_annualization=lykov_sharpe_annualization,
            max_pair_weight=max_pair_weight,
        )
    else:
        weights = calculate_equal_active_weights(
            pair_names=pair_names,
            active_count=active_count,
            current_signals=current_signals,
            max_pair_weight=max_pair_weight,
        )

    return weights, regime_state


def infer_regime_overlay_state(
    master_df,
    date_idx,
    active_count,
    ruonia_high_threshold,
    ruonia_low_threshold,
    trend_window,
    volatility_window,
    trend_band,
):
    """Infer causal regime labels and the manual overlay allocator choice."""
    ruonia_regime = 'unknown'
    trend_regime = 'unknown'
    vol_regime = 'unknown'
    active_count_regime = classify_active_count(active_count)

    history_end = int(date_idx)
    if history_end > 0:
        prev_idx = history_end - 1
        if 'ruonia_value' in master_df.columns:
            ruonia_value = master_df.loc[prev_idx, 'ruonia_value']
            ruonia_regime = classify_ruonia_regime(
                ruonia_value,
                low_threshold=ruonia_low_threshold,
                high_threshold=ruonia_high_threshold,
            )

        if 'imoex_value' in master_df.columns:
            imoex_history = master_df.iloc[:history_end]['imoex_value'].astype(float).dropna()
            trend_regime = classify_imoex_trend(
                imoex_history,
                trend_window=trend_window,
                trend_band=trend_band,
            )
            vol_regime = classify_imoex_volatility(
                imoex_history,
                volatility_window=volatility_window,
            )

    if ruonia_regime == 'high':
        selected_policy = EQUAL_ACTIVE_ALLOCATION
        reason = 'high_ruonia'
    elif active_count_regime == 'many' or trend_regime == 'up':
        selected_policy = INVERSE_VOL_ALLOCATION
        reason = 'imoex_up_or_many_signals'
    elif ruonia_regime == 'medium' or trend_regime == 'neutral' or vol_regime == 'high':
        selected_policy = LYKOV_BINARY_FILTER_ALLOCATION
        reason = 'medium_ruonia_or_neutral_trend_or_high_vol'
    else:
        selected_policy = EQUAL_ACTIVE_ALLOCATION
        reason = 'default_equal_active'

    return {
        'selected_policy': selected_policy,
        'selection_reason': reason,
        'ruonia_regime': ruonia_regime,
        'imoex_trend_regime': trend_regime,
        'imoex_vol_regime': vol_regime,
        'active_count_regime': active_count_regime,
    }


def classify_ruonia_regime(value, low_threshold, high_threshold):
    """Classify a known RUONIA fixing into low/medium/high."""
    if pd.isna(value):
        return 'unknown'
    numeric_value = float(value)
    if numeric_value < float(low_threshold):
        return 'low'
    if numeric_value >= float(high_threshold):
        return 'high'
    return 'medium'


def classify_active_count(active_count):
    """Classify current known active signal count."""
    if pd.isna(active_count):
        return 'unknown'
    count = float(active_count)
    if count <= 0:
        return 'none'
    if count <= 2:
        return 'few'
    if count >= 6:
        return 'many'
    return 'normal'


def classify_imoex_trend(imoex_history, trend_window, trend_band):
    """Classify previous IMOEX close vs trailing moving average."""
    if len(imoex_history) < max(5, int(trend_window) // 3):
        return 'unknown'

    recent = imoex_history.tail(int(trend_window))
    moving_average = recent.mean()
    if pd.isna(moving_average) or moving_average <= 0:
        return 'unknown'

    trend_ratio = float(imoex_history.iloc[-1]) / float(moving_average) - 1.0
    if trend_ratio > float(trend_band):
        return 'up'
    if trend_ratio < -float(trend_band):
        return 'down'
    return 'neutral'


def classify_imoex_volatility(imoex_history, volatility_window):
    """Classify previous trailing IMOEX volatility by causal expanding terciles."""
    min_history = max(20, int(volatility_window))
    if len(imoex_history) < min_history + 2:
        return 'unknown'

    returns = imoex_history.pct_change()
    rolling_vol = returns.rolling(
        int(volatility_window),
        min_periods=max(5, int(volatility_window) // 3),
    ).std(ddof=1) * np.sqrt(252)
    vol_history = rolling_vol.dropna()
    if len(vol_history) < min_history:
        return 'unknown'

    current_vol = float(vol_history.iloc[-1])
    low_cutoff = float(vol_history.quantile(0.33))
    high_cutoff = float(vol_history.quantile(0.67))
    if current_vol < low_cutoff:
        return 'low'
    if current_vol >= high_cutoff:
        return 'high'
    return 'normal'


def calculate_lykov_binary_filter_budget(active_size, universe_size, positive_sharpe_sq, max_pair_weight):
    """Return total active-pair budget for the binary filters model."""
    if active_size <= 0 or universe_size <= 0:
        return 0.0

    numerator = float(positive_sharpe_sq) + (1.0 / float(universe_size))
    denominator = float(positive_sharpe_sq) + (1.0 / float(active_size))
    if denominator <= 0:
        return 0.0

    raw_budget = numerator / denominator
    max_feasible_budget = min(float(active_size) * float(max_pair_weight), 1.0)
    return min(max(raw_budget, 0.0), max_feasible_budget)


def estimate_signal_conditioned_sharpe(
    master_df,
    date_idx,
    pair_names,
    lookback,
    min_observations,
    sharpe_annualization,
):
    """
    Estimate trailing Sharpe of signal-directed pair returns.

    For interval t-1 -> t, the estimator uses the signal from t-1, matching the
    project convention that close-derived signals are tradable only after the
    close. The slice ends strictly before `date_idx`.
    """
    end_idx = int(date_idx)
    if end_idx <= 2:
        return 0.0

    start_idx = max(0, end_idx - int(lookback) - 1)
    returns = []

    for pair_name in pair_names:
        signal_col = f'{pair_name}_signal'
        price1_col = f'{pair_name}_symbol1_price'
        price2_col = f'{pair_name}_symbol2_price'
        required_cols = [signal_col, price1_col, price2_col]
        if any(col not in master_df.columns for col in required_cols):
            continue

        pair_data = master_df.iloc[start_idx:end_idx][required_cols].copy()
        pair_data = pair_data.dropna(subset=[price1_col, price2_col])
        if len(pair_data) < 3:
            continue

        directed_signal = pair_data[signal_col].shift(1)
        spread_return = pair_data[price1_col].pct_change() - pair_data[price2_col].pct_change()
        pair_returns = (directed_signal * spread_return).replace([np.inf, -np.inf], np.nan)
        pair_returns = pair_returns[(directed_signal != 0) & pair_returns.notna()]
        if len(pair_returns) > 0:
            returns.append(pair_returns)

    if not returns:
        return 0.0

    combined_returns = pd.concat(returns, ignore_index=True)
    combined_returns = combined_returns.dropna()
    if len(combined_returns) < int(min_observations):
        return 0.0

    std = combined_returns.std(ddof=1)
    if pd.isna(std) or std <= 0:
        return 0.0

    scale = np.sqrt(max(float(sharpe_annualization), 1.0))
    return float((combined_returns.mean() / std) * scale)


def estimate_pair_spread_volatility(master_df, date_idx, pair_name, lookback):
    """Estimate trailing volatility of a one-ruble long/short spread return."""
    end_idx = int(date_idx)
    if end_idx <= 1:
        return None

    start_idx = max(0, end_idx - int(lookback))
    price1_col = f'{pair_name}_symbol1_price'
    price2_col = f'{pair_name}_symbol2_price'

    if price1_col not in master_df.columns or price2_col not in master_df.columns:
        return None

    prices = master_df.iloc[start_idx:end_idx][[price1_col, price2_col]].copy()
    prices = prices.dropna()
    if len(prices) < 3:
        return None

    ret1 = prices[price1_col].pct_change()
    ret2 = prices[price2_col].pct_change()
    spread_returns = (ret1 - ret2).replace([np.inf, -np.inf], np.nan).dropna()
    if len(spread_returns) < 2:
        return None

    vol = spread_returns.std(ddof=1)
    if pd.isna(vol):
        return None
    return float(vol)


def normalize_scores_with_cap(scores, total_budget, max_weight):
    """Normalize positive scores to a total budget while respecting per-pair cap."""
    remaining_pairs = {key for key, value in scores.items() if value > 0 and np.isfinite(value)}
    weights = {key: 0.0 for key in scores}
    remaining_budget = max(0.0, float(total_budget))
    cap = max(0.0, float(max_weight))

    while remaining_pairs and remaining_budget > 1e-12:
        score_sum = sum(float(scores[key]) for key in remaining_pairs)
        if score_sum <= 0:
            equal_weight = min(cap, remaining_budget / len(remaining_pairs))
            for key in list(remaining_pairs):
                weights[key] = equal_weight
            break

        capped_this_round = []
        for key in list(remaining_pairs):
            candidate = remaining_budget * float(scores[key]) / score_sum
            if candidate >= cap:
                weights[key] = cap
                capped_this_round.append(key)

        if not capped_this_round:
            for key in remaining_pairs:
                weights[key] = remaining_budget * float(scores[key]) / score_sum
            break

        for key in capped_this_round:
            remaining_pairs.remove(key)
            remaining_budget -= weights[key]

    return weights
