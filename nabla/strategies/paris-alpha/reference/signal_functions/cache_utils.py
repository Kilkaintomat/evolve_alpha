"""Helpers for naming signal cache files consistently across generation and backtest."""

import os


UPSIDE_AWARE_STRATEGIES = {
    'wf_pnl',
    'wf_pnl_ruonia',
    'wf_calmar',
    'wf_calmar_ruonia',
    'wf_calmar_ruonia_halflife',
    'wf_calmar_ruonia_std_hl',
    'wf_calmar_ruonia_std_hlvol',
}


def get_legacy_signal_cache_strategy_suffix(strategy_type, apply_upside_filter=False):
    """Return the historical cache suffix used before the baseline naming cleanup."""
    if is_upside_aware_strategy(strategy_type):
        upside_suffix = 'upside_on' if apply_upside_filter else 'upside_off'
        return f'{strategy_type}_{upside_suffix}'

    return strategy_type


def is_upside_aware_strategy(strategy_type):
    """Return True when the strategy can produce distinct upside-on/off caches."""
    return strategy_type in UPSIDE_AWARE_STRATEGIES


def get_signal_cache_strategy_suffix(strategy_type, apply_upside_filter=False):
    """Build the strategy-specific cache suffix used in feather filenames."""
    if is_upside_aware_strategy(strategy_type) and apply_upside_filter:
        return f'{strategy_type}_upside_on'

    return strategy_type


def build_signal_cache_filename(symbol_1, symbol_2, strategy_type, apply_upside_filter=False):
    """Build the feather filename for a pair/strategy/upside-state cache."""
    strategy_suffix = get_signal_cache_strategy_suffix(
        strategy_type,
        apply_upside_filter=apply_upside_filter,
    )
    return f'{symbol_1.lower()}_{symbol_2.lower()}_{strategy_suffix}_signals.feather'


def build_signal_cache_path(signals_dir, symbol_1, symbol_2, strategy_type, apply_upside_filter=False):
    """Build the absolute path to a pair signal feather cache."""
    return os.path.join(
        signals_dir,
        build_signal_cache_filename(
            symbol_1,
            symbol_2,
            strategy_type,
            apply_upside_filter=apply_upside_filter,
        ),
    )


def build_signal_cache_path_candidates(signals_dir, symbol_1, symbol_2, strategy_type, apply_upside_filter=False):
    """Build candidate cache paths, preferring the current naming and then legacy baseline names."""
    primary_path = build_signal_cache_path(
        signals_dir,
        symbol_1,
        symbol_2,
        strategy_type,
        apply_upside_filter=apply_upside_filter,
    )
    candidates = [primary_path]

    if is_upside_aware_strategy(strategy_type) and not apply_upside_filter:
        legacy_path = os.path.join(
            signals_dir,
            f'{symbol_1.lower()}_{symbol_2.lower()}_'
            f'{get_legacy_signal_cache_strategy_suffix(strategy_type, apply_upside_filter=False)}_signals.feather',
        )
        if legacy_path != primary_path:
            candidates.append(legacy_path)

    return candidates