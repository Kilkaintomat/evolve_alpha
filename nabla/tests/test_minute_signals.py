from types import SimpleNamespace
import unittest
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from alpha_factory.minute_signals import packet, SavedModes


class SavedSignalTests(unittest.TestCase):
    def setUp(self):
        self.day = SimpleNamespace(day="20150105", rows=np.array([[601], [602], [603]]))
        self.table = packet(0, self.day, np.array([2, -1, 0]))

    def test_rejects_shift_missing_row_and_wrong_window(self):
        for invalid in (self.table.assign(minute_msk=[602, 603, 604]),
                        self.table.iloc[:-1], self.table.assign(window=1),
                        self.table.assign(mode=[2, 0.5, 0])):
            with self.subTest(rows=len(invalid)), self.assertRaisesRegex(ValueError, self.day.day):
                SavedModes(invalid).apply(self.day, {})

    def test_reads_each_decision_in_order(self):
        reader = SavedModes(self.table)
        np.testing.assert_array_equal(reader.apply(self.day, {}), [2, -1, 0])
        with self.assertRaises(ValueError):
            reader.apply(self.day, {})
