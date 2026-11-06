"""Prepare a fixed-method, full-history experiment for alpha_view submit."""
import argparse
from dataclasses import asdict
import hashlib
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from alpha_view.open_study_engine import CANDIDATES, SIGNAL_KEYS, UNIVERSES, SCENARIOS, atomic_json
from scripts.open_study_vwap_20261103 import Execution


def specification(capital=1_000_000., cadence='weekly', panel_path=None):
    if cadence not in {'weekly', 'monthly'}:
        raise ValueError('Choose weekly or monthly execution')
    if panel_path is None:
        panels = sorted((ROOT / 'reports/open_study_liq90_2025_2026_20261103/panels').glob('????-??-??.pkl'))
        if not panels:
            raise ValueError('No dated market panel; prepare Open Study data first or pass --panel')
        panel_path = panels[-1]
    panel_path = Path(panel_path).resolve()
    panel = pd.read_pickle(panel_path)
    index = panel['close'].index
    folder = ROOT / 'reports/open_study_explorer_20261106' / uuid.uuid4().hex[:12]
    start, end = index[1].strftime('%Y-%m-%d'), index[-1].strftime('%Y-%m-%d')
    config = {'initial_capital': capital, 'currency': 'RUB', 'periods_per_year': 252,
        'synthetic': False, 'start': start, 'end': end, 'cadence': cadence,
        'protocol_id': 'open-study/full-history/' + cadence + '-vwap/fixed-borrow-2pct/v2',
        'original_max_names': len(panel['close'].columns), 'weekdays_only': True,
        'source_panel': str(panel_path), 'source_panel_sha256': hashlib.sha256(panel_path.read_bytes()).hexdigest(),
        'execution': asdict(Execution(capital=capital, weekly_only=cadence == 'weekly', monthly_only=cadence == 'monthly')),
        'universe': 'Общий топ 90 / 50 / 40 / 20 или исходный универсум каждого сигнала',
        'execution_schedule': 'first market session of ISO week' if cadence == 'weekly' else 'first market session of calendar month',
        'initial_positions': 'cash at full-history start; date windows retain historical positions',
        'prefix_cuts': ['2025-09-30', '2026-03-31', '2026-06-30'],
        'explorer': {'engine': 'open_study_weekly_v1', 'family': 'open-study-all-full-v2', 'bundle': str(folder),
                     'signals': CANDIDATES, 'signal_labels': SIGNAL_KEYS, 'universes': UNIVERSES, 'scenarios': list(SCENARIOS),
                     'capacity': True, 'capacity_capitals': [100_000, 300_000, 1_000_000, 3_000_000, 10_000_000, 30_000_000, 100_000_000]},
        'selection_after_2026_observation': True,
        'limitations': ['Кандидаты выбраны после просмотра 2026; он не является независимым тестом.',
            'Цены с 2014 года, фундаментальная история с 2015; ранние дни без позиций включены.',
            'Отчётность заканчивается в 2025; исторические версии значений и доступность займа не сертифицированы.',
            'Текущая классификация секторов; возможен риск выживших компаний.',
            'Выбор дат показывает часть непрерывной истории с унаследованными позициями, без повторной платы за вход.']}
    label = 'раз в неделю' if cadence == 'weekly' else 'раз в месяц'
    return {'name': 'Все 14 альф · ' + label + ' · 1 млн ₽ · 5 универсумов',
            'entrypoint': 'alpha_view.open_study_engine:run', 'max_seconds': 7200, 'config': config}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capital', type=float, default=1_000_000.)
    parser.add_argument('--cadence', choices=['weekly', 'monthly'], default='weekly')
    parser.add_argument('--panel', type=Path, help='Prepared dated Open Study panel; defaults to latest cached panel')
    args = parser.parse_args()
    spec = specification(args.capital, args.cadence, args.panel)
    folder = Path(spec['config']['explorer']['bundle'])
    folder.mkdir(parents=True)
    atomic_json(folder / 'run_spec.json', spec)
    print(folder / 'run_spec.json')
