from copy import deepcopy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
candidate = runpy.run_path(str(ROOT / "strategies/target-weights/pair_reversion.py"))
prepare = runpy.run_path(str(ROOT / "experiments/demo/prepare_target_bars.py"))["prepare"]
parameters = json.loads((ROOT / "experiments/demo/target-weights.json").read_text())["parameters"]


class EntryVolatilityTests(unittest.TestCase):
    def test_filter_only_suppresses_whole_trade_cycles(self):
        bars = prepare(None)
        symbols = ["CHMF", "NLMK"]
        base = candidate["generate"](bars, symbols, parameters)
        self.assertEqual(base.query("symbol == 'CHMF'").weight.tolist(), [-.2, 0, .2, 0])
        config = dict(parameters, max_entry_vol_bps=10000)
        pd.testing.assert_frame_equal(base, candidate["generate"](bars, symbols, config))
        self.assertTrue(candidate["generate"](bars, symbols, dict(parameters, max_entry_vol_bps=20)).empty)
        cutoff = bars.bar_end.sort_values().unique()[35]
        pd.testing.assert_frame_equal(base[base.decision_at <= cutoff],
                                      candidate["generate"](bars[bars.bar_end <= cutoff], symbols, config))

    def test_comparison_requires_same_inputs_and_costs(self):
        check = runpy.run_path(str(ROOT / "experiments/demo/pair_volatility.py"))["check_comparable"]
        config = json.loads((ROOT / "experiments/demo/target-weights.json").read_text())
        baseline = dict(bars_sha256="bars", engine_sha256="engine", candidate_sha256="candidate",
                        evaluator="v1", versions={"numpy": "same"}, config=config)
        variant = deepcopy(baseline)
        variant["config"]["parameters"]["max_entry_vol_bps"] = 20
        check(baseline, variant)
        with self.assertRaisesRegex(ValueError, "bars_sha256"):
            check(baseline, dict(variant, bars_sha256="other"))
        variant["config"]["fee_bps"] += 1
        with self.assertRaisesRegex(ValueError, "threshold"):
            check(baseline, variant)

    def test_staged_summary_checks_artifacts_and_reasons(self):
        demo = runpy.run_path(str(ROOT / "experiments/demo/pair_volatility.py"))
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp) / "demo"
            demo["run_pair"](study, None)
            result = json.loads((study / "comparison.json").read_text())
            self.assertEqual(result["blocked_entries"], 2)
            self.assertEqual(result["missing_window"] + result["above_threshold"], 2)
            demo["summarize"](study, study / "bars.parquet")
            (study / "filtered-replay/performance.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed artifact performance.json"):
                demo["summarize"](study, study / "bars.parquet")

    def test_gap_invalidates_window_and_known_volatility(self):
        times = pd.date_range("2015-03-19 10:00", periods=7, freq="min", tz="Europe/Moscow")
        ratio = pd.Series([0, .001, .004, .1, .102, .106], index=times.delete(3))
        vol = candidate["entry_volatility_bps"](ratio, 2)
        np.testing.assert_allclose(vol, [np.nan, np.nan, 10, np.nan, np.nan, 10])
