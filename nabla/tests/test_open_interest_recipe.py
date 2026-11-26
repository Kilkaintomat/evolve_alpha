"""Exercise the recipe on controlled UTC observations with no external market access."""
import json
from pathlib import Path
import re
import sqlite3
import unittest


RECIPES = Path(__file__).resolve().parents[1] / "templates/data-query"
QUERY = (RECIPES / "open-interest-asof.sql").read_text()
PARAMS = json.loads((RECIPES / "open-interest-asof.parameters.json").read_text())


class OpenInterestRecipe(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("ATTACH DATABASE ':memory:' AS moex_derivative")
        self.db.execute("""CREATE TABLE moex_derivative.t_statistics
            (symbol TEXT, security_id INTEGER, entry_type TEXT, time TEXT,
             reader_write_db_time TEXT, size INTEGER, md_update_action TEXT)""")

    def put(self, event, arrival, value, action="UPDATE", symbol="SiM4", sec_id=12345, kind="C"):
        def timestamp(clock):
            return "2024-06-03 " + clock + ".000000"
        self.db.execute("INSERT INTO moex_derivative.t_statistics VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (symbol, sec_id, kind, timestamp(event), timestamp(arrival), value, action))

    def latest(self, at):
        # Keep the SQL body intact. SQLite's bind marker is :name.
        query = re.sub(r"\{(\w+):[^}]+\}", r":\1", QUERY)
        return self.db.execute(query, dict(PARAMS, decision_at="2024-06-03 " + at + ".000000")).fetchone()

    def test_late_revision_and_strict_decision_boundary(self):
        self.put("06:30:00", "06:30:01", 100)
        self.put("06:30:00", "07:03:00", 110)
        self.put("07:05:00", "07:05:01", 120)
        self.put("06:59:00", "06:58:00", 400)  # writer precedes event: invalid clock
        self.put("06:55:00", "06:55:01", 500, sec_id=99)
        self.put("06:56:00", "06:56:01", 600, kind="B")
        self.put("06:57:00", "06:57:01", 700, symbol="OTHER")
        self.assertEqual(self.latest("07:00:00")[-1], 100)
        self.assertEqual(self.latest("07:03:00")[-1], 100)
        self.assertEqual(self.latest("07:03:01")[-1], 110)
        self.assertEqual(self.latest("07:05:02")[-1], 120)

    def test_no_history_zero_deleted_and_conflicting_rows(self):
        self.put("05:59:59", "06:30:00", 900)
        self.assertIsNone(self.latest("07:00:00"))
        self.put("06:02:00", "06:02:01", 0)
        self.assertEqual(self.latest("07:00:00")[-1], 0)
        self.put("06:03:00", "06:03:01", 10)
        self.put("06:03:00", "06:03:01", 12)
        self.assertEqual(self.latest("07:00:00")[-2:], (2, None))
        self.put("06:03:01", "06:03:02", None)
        self.assertIsNone(self.latest("07:00:00")[-1])
        self.put("06:04:00", "06:04:01", 20, action="DELETE")
        self.assertIsNone(self.latest("07:00:00")[-1])
