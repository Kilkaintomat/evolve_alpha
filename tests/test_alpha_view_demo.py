"""Accounting and causal-order checks for the small synthetic example engine."""

import copy
import unittest

from alpha_view.demo import PROTOCOL, replay_targets, run, validate_config
from alpha_view.example_plugin import total_costs
from alpha_view.store import configuration


class RecordingWriter:
    def __init__(self):
        self.entities = {}
        self.rows = {}
        self.progress_updates = []
        self.logs = []
        self.append_sizes = []
        self.cancelled = False

    def entity(self, entity_id, **kwargs):
        self.entities[entity_id] = kwargs
        self.rows[entity_id] = []

    def append(self, entity_id, rows):
        self.rows[entity_id].extend(copy.deepcopy(rows))
        self.append_sizes.append(len(rows))

    def progress(self, current, total, message):
        self.progress_updates.append((current, total, message))

    def log(self, message):
        self.logs.append(message)

    def check_cancelled(self):
        if self.cancelled:
            raise RuntimeError("cancelled")


class TestReplayTargets(unittest.TestCase):
    def test_previous_bar_decisions_and_initial_trade(self):
        rows = list(replay_targets([[0.5], [0.1], [0.2]], [[1.0], [0.0], [1.0]], 0))
        self.assertEqual([row["net_return"] for row in rows], [0.0, 0.1, 0.0])
        self.assertEqual([row["turnover"] for row in rows], [0.0, 1.0, 1.0])
        self.assertEqual([row['max_abs_weight'] for row in rows], [0.0, 1.0, 0.0])

    def test_largest_short_is_included_in_maximum_weight(self):
        rows = list(replay_targets([[0., 0.]]*2, [[.2, -.8]]*2, 0))
        self.assertEqual(rows[1]['max_abs_weight'], .8)

    def test_unchanged_target_rebalances_drifted_holdings(self):
        rows = list(replay_targets([[0.0], [0.2], [0.0]], [[0.5], [0.5], [0.5]], 0))
        # Start interval 1 with NAV=1, holdings=.5, cash=.5; finish at 1.1.
        # Target .55 versus drifted .6 sells .05, despite unchanged .5 weight.
        self.assertAlmostEqual(rows[2]["turnover"], 0.05 / 1.1)
        self.assertAlmostEqual(rows[1]["net_return"], 0.1)

    def test_commissions_are_paid_from_cash_and_affect_next_trade(self):
        rows = list(replay_targets([[0.0], [0.0], [0.0]], [[0.5], [0.5], [0.5]], 100))
        self.assertAlmostEqual(rows[1]["cost"], 0.005)
        self.assertAlmostEqual(rows[1]["net_return"], -0.005)
        # Post-fee NAV=.995, next target=.4975, held=.5: sell .0025.
        self.assertAlmostEqual(rows[2]["turnover"], 0.0025 / 0.995)

    def test_pool_combines_positions_before_fees(self):
        returns = [[0.0, 0.0], [0.1, -0.1], [0.0, 0.0]]
        first = [[0.5, -0.5]] * 3
        second = [[-0.5, 0.5]] * 3
        pool = [[(a + b) / 2 for a, b in zip(left, right)] for left, right in zip(first, second)]
        individual = [list(replay_targets(returns, target, 10)) for target in (first, second)]
        combined = list(replay_targets(returns, pool, 10))
        self.assertEqual(combined[1]["net_return"], 0.0)
        self.assertEqual(combined[1]["turnover"], 0.0)
        self.assertLess(sum(rows[1]["net_return"] for rows in individual) / 2, 0.0)

    def test_future_decision_cannot_change_earlier_output(self):
        returns = [[0.01, -0.02]] * 4
        target = [[0.5, -0.5]] * 4
        modified = copy.deepcopy(target)
        modified[2] = [-0.5, 0.5]
        original = list(replay_targets(returns, target))
        changed = list(replay_targets(returns, modified))
        self.assertEqual(original[:3], changed[:3])
        self.assertNotEqual(original[3]["net_return"], changed[3]["net_return"])

    def test_invalid_input_fails_explicitly(self):
        cases = [
            ([], [], 5),
            ([[0.1]], [[0.1], [0.2]], 5),
            ([[float("nan")]], [[0.1]], 5),
            ([[-1.0]], [[0.1]], 5),
            ([[0.1]], [[11.0]], 5),
            ([[0.1]], [[0.1]], -1),
        ]
        for returns, targets, fee in cases:
            with self.subTest(returns=returns, targets=targets, fee=fee):
                with self.assertRaises(ValueError):
                    list(replay_targets(returns, targets, fee))


class TestDemo(unittest.TestCase):
    def test_run_streams_every_entity_and_is_deterministic(self):
        first, second = RecordingWriter(), RecordingWriter()
        settings = {"bars": 11, "batch_size": 4, "delay": 0}
        run(first, settings)
        run(second, settings)
        self.assertEqual(first.rows, second.rows)
        self.assertEqual(len(first.entities), 4)
        self.assertTrue(all(entity["metadata"]["synthetic"] for entity in first.entities.values()))
        self.assertTrue(all("Synthetic" in entity["label"] for entity in first.entities.values()))
        self.assertEqual(first.entities["pool"]["kind"], "pool")
        self.assertEqual([update[0] for update in first.progress_updates], [0, 4, 8, 11])
        self.assertEqual(first.append_sizes, [4] * 8 + [3] * 4)
        self.assertTrue(all(len(rows) == 11 for rows in first.rows.values()))
        self.assertTrue(all("equity" not in row for rows in first.rows.values() for row in rows))
        self.assertTrue(all(rows[0]["turnover"] == 0 for rows in first.rows.values()))

    def test_invalid_config_never_creates_entities(self):
        for settings in ({"bars": 1}, {"bars": True}, {"delay": -1}, {"delay": float("inf")},
                         {"batch_size": 0}, {"synthetic": False}, {"seed": 2.5}, {"typo": 1}):
            writer = RecordingWriter()
            with self.subTest(settings=settings):
                with self.assertRaises(ValueError):
                    run(writer, settings)
                self.assertEqual(writer.entities, {})

    def test_cancelled_run_stops_before_creating_entities(self):
        writer = RecordingWriter()
        writer.cancelled = True
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            run(writer, {"delay": 0})
        self.assertEqual(writer.entities, {})

    def test_valid_defaults(self):
        settings = validate_config({})
        self.assertEqual(settings["bars"], 252)
        self.assertEqual(settings["commission_bps"], 5)

    def test_run_accepts_normalized_common_configuration(self):
        settings = configuration({"bars": 5, "delay": 0, "currency": "RUB",
                                  "protocol_id": PROTOCOL, "initial_capital": 1234})
        writer = RecordingWriter()
        run(writer, settings)
        self.assertEqual(writer.entities["pool"]["metadata"]["initial_capital"], 1234)
        self.assertEqual(len(writer.rows["pool"]), 5)

    def test_demo_cannot_claim_another_protocol(self):
        with self.assertRaises(ValueError):
            validate_config({"protocol_id": "pretend-real-execution"})


class TestCostsPlugin(unittest.TestCase):
    def test_costs_use_previous_nav_not_ending_nav(self):
        rows = [{"net_return": 0.1, "cost": 0.01}, {"net_return": -0.2, "cost": 0.02}]
        self.assertAlmostEqual(total_costs(rows, {"initial_capital": 100}), 1 + 2.2)

    def test_missing_cost_is_unknown(self):
        self.assertIsNone(total_costs([], {"initial_capital": 100}))
        self.assertIsNone(total_costs([{"net_return": 0.1}], {"initial_capital": 100}))
        self.assertIsNone(total_costs([{"net_return": 0.1, "cost": None}], {"initial_capital": 100}))


if __name__ == "__main__":
    unittest.main()
