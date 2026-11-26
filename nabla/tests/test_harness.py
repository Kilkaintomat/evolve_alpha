"""Behavior at the harness boundary; no private market data or network."""
import ast
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from alpha_factory.worker import input_files, record_studies


class HarnessTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT/'scripts/af.py'), *args], capture_output=True, text=True)

    def test_existing_run_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'owned.txt';p.write_text('keep')
            result = self.cli('run', 'paris-baseline', '--output', directory)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(p.read_text(), 'keep')

    def test_missing_inputs_produce_failed_manifest_not_success(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'run'
            result = self.cli('run', 'paris-baseline', '--data-root', str(Path(directory)/'missing'), '--output', str(output))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads((output/'manifest.json').read_text())['status'], 'failed')
            self.assertFalse((output/'summary.json').exists())

    def test_minute_holdout_is_rejected_before_market_files_are_read(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'context.json'
            p.write_text(json.dumps({'source_dates':['20250101'], 'eligible_dates':['20250101']}))
            with self.assertRaises(ValueError):
                input_files({'backend':'pairs-minute','config':{'data_root':directory,'context':str(p),'days':280}})

    def test_trial_recording_preserves_results_and_records_failures(self):
        import optuna
        def run():
            study=optuna.create_study(sampler=optuna.samplers.RandomSampler(seed=42))
            study.optimize(lambda t: t.suggest_float('x', 0, 1)**2, n_trials=3)
            return [(t.params,t.value,t.state.name) for t in study.trials]
        expected=run()
        with tempfile.TemporaryDirectory() as directory:
            original=optuna.create_study
            with record_studies(Path(directory)):
                actual=run()
                failed=optuna.create_study()
                failed.optimize(lambda t: float('nan'),n_trials=1)
            self.assertIs(optuna.create_study,original)
            self.assertEqual(actual,expected)
            saved=json.loads((Path(directory)/'optimization.json').read_text())
            self.assertEqual(saved[1]['trials'][0]['state'],'FAIL')

    def test_kalman_signal_is_prefix_invariant_and_handles_previous_position(self):
        import numpy as np
        import pandas as pd
        tree=ast.parse((ROOT/'strategies/paris-alpha/reference/signal_functions/giga_evo_local_walkforward.py').read_text())
        nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'_kalman_spread','_generate_370544bf_signal'}]
        namespace={'np':np,'pd':pd}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),'captured-kalman','exec'),namespace)
        t=np.arange(240)
        df=pd.DataFrame({'symbol_1_adj':100*np.exp(.001*t+.03*np.sin(t/5)),
                         'symbol_2_adj':80*np.exp(.0008*t),'giga_imoex':1000*np.exp(.001*t)})
        params={'window':60,'q':.00005,'r':.02,'entry':1.5,'exit_l':.5,'exit_s':.5,'_previous_signal':1}
        fn=namespace['_generate_370544bf_signal']
        full=fn(df,params)
        pd.testing.assert_series_equal(fn(df.iloc[:180],params),full.iloc[:180])
        self.assertTrue(set(full.unique()) <= {-1,0,1})
        self.assertTrue((full != 0).any())


if __name__ == '__main__':
    unittest.main()
