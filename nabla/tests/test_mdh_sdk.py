"""Offline checks for the packaged MDH Python surface and daily request examples."""
import csv
from datetime import date
import importlib.util
from io import StringIO
from pathlib import Path
import os
import subprocess
import sys
import unittest

INTEGRATION = Path(__file__).resolve().parents[1] / "integrations/market-data"
PYTHON_ENV = dict(os.environ, PYTHONPATH=str(INTEGRATION / "sdk") + os.pathsep + str(INTEGRATION))


@unittest.skipUnless(importlib.util.find_spec("grpc"), "Install requirements-data.lock.txt")
class MDHDistributionTests(unittest.TestCase):
    def python(self, *args):
        proc = subprocess.run([sys.executable, *args], env=PYTHON_ENV, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def test_receivers_import_before_client(self):
        for module in ("market_data_receiver", "efx_receiver"):
            with self.subTest(module=module):
                self.python("-c", f"import mdh_sdk_py.receivers.{module}; "
                            "from mdh_sdk_py.client import ClickHouseClient, get_channel_secure")

    def test_catalog_matches_descriptors_and_cli_scope(self):
        text = self.python(str(INTEGRATION / "sdk_catalog.py"))
        self.assertEqual(text, (INTEGRATION / "sdk/rpc.csv").read_text())
        rows = list(csv.DictReader(StringIO(text)))
        self.assertEqual(len(rows), 223)
        self.assertEqual([r["rpc"] for r in rows if r["nabla_cli"]], [
            "/mdh_mds.MarketDataService/GetAggregatedTradesInfo", "/mdh_mds.MarketDataService/GetOBVWAPVolume",
            "/mdh_mds.MarketDataService/GetTradeVolumeForPeriod", "/mdh_mds.MarketDataService/GetTrades"])

    def test_daily_request_types_and_wire(self):
        self.python("-c", """
from datetime import date
from daily_requests import daily_requests
from mdh_sdk_py.generated.mdh_mds.api_pb2 import DESCRIPTOR
methods = DESCRIPTOR.services_by_name["MarketDataService"].methods_by_name
close, volume = daily_requests("SBER", date(2024, 6, 3), "TQBR")
for name, msg in [("GetOfficialClosingPrice", close), ("GetTradeVolumeForDay", volume)]:
    assert methods[name].input_type.full_name == msg.DESCRIPTOR.full_name
    decoded = type(msg).FromString(msg.SerializeToString())
    assert decoded == msg and decoded.symbol == "SBER" and decoded.trd_session_id == "TQBR"
    assert msg.DESCRIPTOR.fields_by_name["db"].enum_type.values_by_number[msg.db].name == "STOCKS"
assert close.time_span.start_time.ToJsonString() == "2024-06-02T21:00:00Z"
assert close.time_span.end_time.ToJsonString() == "2024-06-03T21:00:00Z"
assert volume.date == close.time_span.start_time
""")
