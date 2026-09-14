"""Poison inputs at the actual loader, formatter and selection boundaries."""
import copy
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from foundation.development_protocol import make_manifest
from foundation.quality_monitor import select_train_candidates

ROOT = Path(__file__).resolve().parents[1]


def builder():
    spec = importlib.util.spec_from_file_location('audit_prompt_builder', ROOT/'scripts/build_run_contract.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_changing_private_evaluation_metadata_cannot_change_model_prompt():
    module = builder()
    manifest = make_manifest()
    text = module._contourize((ROOT/'src/alpha_factors/task_description.txt').read_text(), 'intraday_hour')
    original = module._robust_task(text, manifest, 448, 'alpha_448_hourly', 'b2')
    changed = copy.deepcopy(manifest)
    changed.update(test_start='PRIVATE_DATE_CANARY', test_end_exclusive='PRIVATE_DATE_CANARY',
                   selection_fdr_q=.9988, selection_hourly_hac_lags=9998,
                   selection_session_hac_lags=9999, secret_test_sharpe='PRIVATE_METRIC_CANARY')
    for block in changed['blocks']:
        if block['role']=='admission':
            block['start']='PRIVATE_DATE_CANARY'
    assert module._robust_task(text, changed, 448, 'alpha_448_hourly', 'b2') == original
    for forbidden in ('2023', '2024', '2025', 'test_start', 'selection_fdr', 'ADMISSION'):
        assert forbidden not in original


def test_unregistered_test_metrics_cannot_enter_feedback_or_top32():
    from gigaevo.programs.metrics.context import MetricsContext
    from gigaevo.programs.metrics.formatter import MetricsFormatter
    module = builder()
    raw = (ROOT/'src/alpha_factors/metrics.yaml').read_text()
    context = MetricsContext.model_validate(yaml.safe_load(module._robust_metrics(raw, 'b2')))
    formatter = MetricsFormatter(context)
    baseline = {key: 1. for key in context.specs}
    injected = dict(baseline, test_sharpe=987654.321, test_pnl=987654.321, admission_sharpe=987654.321)
    assert formatter.format_metrics_block(injected) == formatter.format_metrics_block(baseline)
    records = [dict(id=str(i), code=f'code {i}', metrics=dict(is_valid=1., fitness=float(i), test_sharpe=-float(i))) for i in range(40)]
    before = [p['id'] for p in select_train_candidates(dict(programs=records), 32)]
    for record in records:
        record['metrics']['test_sharpe'] = 1e9 if record['id']=='0' else -1e9
        record['metrics']['test_pnl'] = record['metrics']['test_sharpe']
    assert [p['id'] for p in select_train_candidates(dict(programs=records), 32)] == before


@pytest.mark.parametrize('phase', ['evolution', 'admission'])
def test_real_loader_blocks_test_file_before_any_read_and_removes_future_columns(tmp_path, monkeypatch, phase):
    import foundation.panel_loader as loader
    manifest = make_manifest()
    path = tmp_path/'manifest.json'; path.write_text(json.dumps(manifest))
    for name in ('train','val','test'):
        (tmp_path/f'{name}.parquet').touch()
    monkeypatch.setattr(loader, '_PANEL_DIR', tmp_path)
    for key, value in dict(ALPHA_ROBUST_PROTOCOL='1', ALPHA_ROBUST_PHASE=phase,
                            ALPHA_ROBUST_MANIFEST=str(path), ALPHA_PARTITION='test').items():
        monkeypatch.setenv(key, value)
    index = pd.MultiIndex.from_product([pd.to_datetime(['2021-01-01','2023-01-01']), ['A']], names=['begin','secid'])
    poison = pd.DataFrame(dict(close=[10.,999999.], ret=[0.,999999.], target=[999999.,999999.]),index=index)
    calls=[]
    def reader(path, **kwargs):
        calls.append(Path(path).name)
        return poison.copy()
    monkeypatch.setattr(pd,'read_parquet',reader)
    train=loader.load_panel('train')
    assert train.index.get_level_values('begin').max().year==2021
    assert 'target' not in train
    assert 999999. not in train.to_numpy()
    calls.clear()
    with pytest.raises(PermissionError):loader.load_panel('val')
    with pytest.raises(PermissionError):loader.load_panel('test')
    assert calls==[]


def test_delayed_exit_does_not_expand_a_training_segment():
    from tests.test_prepared_b2 import fixture
    from factor_portfolio.prepared_b2 import simulate_prepared_b2
    import numpy as np
    data, factor = fixture(8)
    data.book.tradeable[3,0]=False
    data.book.ret[4:,0]=1000.
    result=simulate_prepared_b2(data,factor,[('TRAIN',np.arange(1,4))],liquidate=True)
    assert result['net'].index.max()==data.book.dates[3]
    assert result['terminal_states'][0]['pending_exit_symbols']==['A']
