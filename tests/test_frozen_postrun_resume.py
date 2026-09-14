"""A failed reporting pass resumes saved membership, never admission or selection."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from foundation.development_protocol import make_manifest


def module():
    spec = importlib.util.spec_from_file_location('resume_postrun', Path(__file__).parents[1]/'scripts/robust_postrun.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def frozen_fixture(tmp_path):
    exp = tmp_path/'exp_39'
    (exp/'robust').mkdir(parents=True)
    folder = exp/'all_elites/candidate'; folder.mkdir(parents=True)
    code = 'def entrypoint(panel): return panel["close"].unstack("secid")\n'
    (folder/'strategy.py').write_text(code)
    manifest = make_manifest()
    frozen = dict(fitness_book='b2', manifest=manifest,
                  selected=[dict(id='candidate', sign=-1, code_sha256=hashlib.sha256(code.encode()).hexdigest())])
    original = json.dumps(frozen, indent=2).encode()
    (exp/'robust/frozen_selection.json').write_bytes(original)
    return exp, frozen, original


def test_resume_copies_exact_frozen_selection_without_admission(tmp_path, monkeypatch):
    mod = module(); exp, frozen, original = frozen_fixture(tmp_path)
    import dataclasses
    import foundation.eval_protocol as protocol
    monkeypatch.setenv('ALPHA_FITNESS_BOOK', 'b1')
    monkeypatch.setattr(protocol, 'EVAL_PROTOCOL', dataclasses.replace(protocol.EVAL_PROTOCOL, horizon_bars=frozen['manifest']['horizon_bars']))
    out = tmp_path/'replay'
    monkeypatch.setattr(mod, 'load_manifest', lambda: frozen['manifest'])
    calls = []
    def evaluate(actual_exp, actual_out, actual_frozen):
        assert actual_frozen == frozen
        assert (actual_out/'frozen_selection.json').read_bytes() == original
        calls.append((actual_exp, actual_out))
    monkeypatch.setattr(mod, 'evaluate_frozen', evaluate)
    monkeypatch.setattr(mod, 'load_panel', lambda *a, **kw: pytest.fail('Admission prices were accessed'))
    monkeypatch.setattr(sys, 'argv', ['robust_postrun.py', '--exp', '39', '--experiment-dir', str(exp), '--output-dir', str(out), '--resume-frozen'])
    mod.main()
    assert calls == [(exp, out)]
    assert (exp/'robust/frozen_selection.json').read_bytes() == original


def test_changed_frozen_source_is_rejected_before_reporting_prices(tmp_path, monkeypatch):
    mod = module(); exp, frozen, _ = frozen_fixture(tmp_path)
    (exp/'all_elites/candidate/strategy.py').write_text('def entrypoint(panel): return None\n')
    monkeypatch.setattr(mod, 'load_panel', lambda *a, **kw: pytest.fail('Reporting prices were accessed'))
    with pytest.raises(RuntimeError, match='Frozen candidate changed'):
        mod.evaluate_frozen(exp, tmp_path/'replay', frozen)


def test_changed_manifest_cannot_resume(tmp_path, monkeypatch):
    mod = module(); exp, frozen, _ = frozen_fixture(tmp_path)
    monkeypatch.setattr(mod, 'load_manifest', lambda: dict(frozen['manifest'], sha256='different'))
    monkeypatch.setattr(mod, 'evaluate_frozen', lambda *a: pytest.fail('Mismatched replay ran'))
    monkeypatch.setattr(sys, 'argv', ['robust_postrun.py', '--exp', '39', '--experiment-dir', str(exp), '--resume-frozen'])
    with pytest.raises(ValueError, match='Runtime manifest differs'):
        mod.main()
