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
    if isinstance(st.get('selection'), dict):
        for key, default in {'mode': 'monthly_top', 'correlation': 'full', 'tail_k': 10}.items():
            st['selection'].setdefault(key, default)
    if isinstance(st.get('book'), dict):
        st['book'].setdefault('weighting', 'topk')
    if isinstance(st.get('costs'), dict):
        st['costs'].setdefault('spread_bps', 0.0)
        st['costs'].setdefault('borrow_rate_annual', 0.0)
    schemas = {
        '': {'capital_rub', 'sim_start', 'selection', 'book', 'costs'},
        'selection': {'train_months', 'confirm_months', 'block_months', 'min_positive_blocks',
                      'rank_by', 'corr_max', 'min_corr_names', 'min_ic_names', 'n_alphas', 'refit',
                      'mode', 'correlation', 'tail_k'},
        'book': {'k_per_side', 'side_weight', 'untradable', 'weighting'},
        'costs': {'fee', 'participation', 'adv_window', 'short_div_tax_gap', 'spread_bps', 'borrow_rate_annual'},
    }
    for section, keys in schemas.items():
        values = st if not section else st.get(section)
        if not isinstance(values, dict) or set(values) != keys:
            raise ValueError(f'{path}: strategy.{section}: expected keys {sorted(keys)}')
    date.fromisoformat(st['sim_start'])
    for section, keys in {'selection': ('train_months', 'confirm_months', 'block_months', 'min_positive_blocks',
                                        'min_corr_names', 'min_ic_names', 'n_alphas', 'tail_k'),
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
    if sel['mode'] not in {'monthly_top', 'all_admitted'} or sel['correlation'] not in {'full', 'tails'}:
        raise ValueError(f'{path}: selection.mode: monthly_top/all_admitted; correlation: full/tails')
    if sel['min_corr_names'] < 2:
        raise ValueError(f'{path}: min_corr_names must be >= 2')
    if sel['mode'] == 'monthly_top' and sel['correlation'] == 'tails' and sel['min_corr_names'] > 2 * sel['tail_k']:
        raise ValueError(f'{path}: tail correlation requires min_corr_names <= 2 * tail_k')
    if sel['rank_by'] != 'icir' or sel['refit'] != 'monthly_first_day' or book['untradable'] != 'freeze':
        raise ValueError(f'{path}: supported modes: icir, monthly_first_day, freeze')
    if sel['train_months'] % sel['block_months'] or sel['min_positive_blocks'] > sel['train_months'] // sel['block_months']:
        raise ValueError(f'{path}: blocks must divide training window; min_positive_blocks cannot exceed block count')
    if book['weighting'] not in ('topk', 'linear_raw'):
        raise ValueError(f'{path}: book.weighting must be topk or linear_raw')
    if book['weighting'] == 'topk' and not 0 < 2 * book['k_per_side'] * book['side_weight'] <= 1:
        raise ValueError(f'{path}: require 0 < 2 * k_per_side * side_weight <= 1 (gross budget)')
    return st


def freeze_strategy(source, destination, weighting):
    """Persist the exact finale strategy used by both postrun and the observer."""
    destination = Path(destination)
    if destination.exists():
        if weighting and load_strategy(destination)['book']['weighting'] != weighting:
            raise ValueError('Portfolio weighting differs from the frozen run; use a new experiment')
        return
    strategy = load_strategy(source)
    if weighting:
        if weighting not in ('topk', 'linear_raw'):
            raise ValueError(f'Unknown portfolio weighting: {weighting}')
        strategy['book']['weighting'] = weighting
    temp = destination.with_suffix('.tmp')
    if weighting:
        temp.write_text(yaml.safe_dump({'strategy': strategy}, sort_keys=False))
    else:
        temp.write_bytes(Path(source).read_bytes())
    temp.replace(destination)
