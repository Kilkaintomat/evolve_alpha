"""Validate the strategy actually consumed by stage_finale, before a costly run."""
from datetime import date
import math
from pathlib import Path

import yaml


def load_strategy(path):
    config = yaml.safe_load(Path(path).read_text())
    if not isinstance(config, dict) or not isinstance(config.get('strategy'), dict):
        raise ValueError(f'{path}: expected strategy mapping')
    st = config['strategy']
    if isinstance(st.get('costs'), dict):
        st['costs'].setdefault('spread_bps', 0.0)
        st['costs'].setdefault('borrow_rate_annual', 0.0)
    schemas = {
        '': {'capital_rub', 'sim_start', 'selection', 'book', 'costs'},
        'selection': {'train_months', 'confirm_months', 'block_months', 'min_positive_blocks',
                      'rank_by', 'corr_max', 'min_corr_names', 'min_ic_names', 'n_alphas', 'refit'},
        'book': {'k_per_side', 'side_weight', 'untradable'},
        'costs': {'fee', 'participation', 'adv_window', 'short_div_tax_gap', 'spread_bps', 'borrow_rate_annual'},
    }
    for section, keys in schemas.items():
        values = st if not section else st.get(section)
        if not isinstance(values, dict) or set(values) != keys:
            raise ValueError(f'{path}: strategy.{section}: expected keys {sorted(keys)}')
    date.fromisoformat(st['sim_start'])
    for section, keys in {'selection': ('train_months', 'confirm_months', 'block_months', 'min_positive_blocks',
                                        'min_corr_names', 'min_ic_names', 'n_alphas'),
                          'book': ('k_per_side',), 'costs': ('adv_window',)}.items():
        for key in keys:
            if type(st[section][key]) is not int or st[section][key] < 1:
                raise ValueError(f'{path}: {section}.{key} must be integer >= 1')
    for key, value, lo, hi in [
        ('capital_rub', st['capital_rub'], 1, float('inf')),
        ('corr_max', st['selection']['corr_max'], 0, 1),
        ('side_weight', st['book']['side_weight'], 0, 1),
        *[(key, st['costs'][key], 0, 1) for key in ('fee', 'participation', 'short_div_tax_gap')],
        ('spread_bps', st['costs']['spread_bps'], 0, 10000),
        ('borrow_rate_annual', st['costs']['borrow_rate_annual'], 0, 10),
    ]:
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f'{path}: {key} must be finite number in [{lo}, {hi}]')
    sel, book = st['selection'], st['book']
    if sel['rank_by'] != 'icir' or sel['refit'] != 'monthly_first_day' or book['untradable'] != 'freeze':
        raise ValueError(f'{path}: supported modes: icir, monthly_first_day, freeze')
    if sel['train_months'] % sel['block_months'] or sel['min_positive_blocks'] > sel['train_months'] // sel['block_months']:
        raise ValueError(f'{path}: blocks must divide training window; min_positive_blocks cannot exceed block count')
    if not 0 < 2 * book['k_per_side'] * book['side_weight'] <= 1:
        raise ValueError(f'{path}: require 0 < 2 * k_per_side * side_weight <= 1 (gross budget)')
    return st
