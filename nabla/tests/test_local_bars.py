import os
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from test_data_access import START, PROFILE, FakeProvider, request
from alpha_factory.cli import write_json
from alpha_factory.data.bars import collect
from alpha_factory.data.common import DataError
from alpha_factory.data.core import materialize
from alpha_factory.data.local_bars import plan, profile_scope
from alpha_factory.data.providers import ClickHouse


class LocalBars(unittest.TestCase):
    def test_reuse_raw_or_bars_offline_and_detect_corruption(self):
        for kind in ('trades', 'bars-1m'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                req = request()
                req['kind'] = kind
                write_json(root/'request.json', req)
                provider = FakeProvider()
                provider.provenance = {'database':'moex_stock','table':'moex_stock.t_trade','price_multiplier':1}
                profile = dict(PROFILE, database='moex_stock', table='moex_stock.t_trade', price_multiplier=1)
                materialize(req, profile, root, lambda *_: provider)
                query = dict(req, kind='candles-1m', end=(START+pd.Timedelta(minutes=3)).isoformat())
                pieces = plan(query,[root],profile)
                self.assertEqual(len(pieces),2)
                self.assertNotIn('dataset',pieces[-1])
                self.assertEqual(pieces[-1]['start'],req['end'])
                with patch.dict(os.environ, {"MDH_HOST":"other"}):
                    self.assertNotEqual(profile_scope(dict(profile,host_env='MDH_HOST')),profile_scope(profile))
                result, qa, _ = collect(dict(query,slices=pieces[:1]),None,self.fail)
                self.assertEqual(result.volume.tolist(),[3,1])
                self.assertFalse(qa['coverage_verified'])
                file = root/pieces[0]['artifact']
                file.write_bytes(file.read_bytes()+b'!')
                with self.assertRaisesRegex(DataError,'hash mismatch'):
                    plan(query,[root],profile)

    def test_offline_plan_rejects_nested_cache_from_another_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outer = request()
            inner = dict(outer, start=(START + pd.Timedelta(minutes=1)).isoformat())
            for endpoint, req in (('one', outer), ('two', inner)):
                directory = root / endpoint
                directory.mkdir()
                write_json(directory/'request.json', req)
                profile = dict(PROFILE, host=endpoint)
                provider = FakeProvider()
                provider.provenance = {}
                materialize(req, profile, directory, lambda *_: provider)
            with self.assertRaisesRegex(DataError, 'cached source'):
                plan(outer, [root])

    def test_profile_change_before_worker_fails_before_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            req = request()
            write_json(root/'request.json', req)
            profile = dict(PROFILE, database='stock', table='trades', price_multiplier=1, host='old')
            provider = FakeProvider()
            provider.provenance = dict(database='stock', table='trades', price_multiplier=1)
            materialize(req, profile, root, lambda *_: provider)
            query = dict(req, kind='candles-1m', end=(START+pd.Timedelta(minutes=3)).isoformat())
            query['slices'] = plan(query, [root], profile)
            self.assertEqual(len(query['slices']), 2)
            with self.assertRaisesRegex(DataError, 'profile'):
                collect(query, dict(profile, host='new'), self.fail)

    def test_standalone_inventory_uses_file_timezone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clock = pd.date_range('2024-06-03 10:00', periods=2, freq='min', tz='Europe/Moscow')
            pd.DataFrame(dict(symbol='SBER', board='TQBR', bar_start=clock, bar_end=clock+pd.Timedelta(minutes=1),
                              close=100., volume=10)).to_parquet(root/'local.parquet', index=False)
            cmd = [sys.executable,'scripts/af.py','data','inventory','--root',str(root),'--symbol','SBER',
                   '--start','2024-06-03T07:00:00Z','--end','2024-06-03T07:02:00Z']
            result = subprocess.run(cmd,check=True,capture_output=True,text=True)
            self.assertEqual(json.loads(result.stdout)['standalone_bars'][0]['observed_rows'], 2)

    def test_clickhouse_aggregates_return_only_buckets(self):
        provider = ClickHouse.__new__(ClickHouse)
        provider.profile = {'table':'moex_stock.t_trade','source_timezone':'Europe/Moscow'}
        provider.price_multiplier = 0.1
        provider.provenance = {}
        frame = pd.DataFrame([dict(bar_start=START,open=102,high=106,low=101,close=104,volume=20,
                                   max_versions=1,min_qty=1)])
        with patch.object(provider,'sql',return_value=frame) as query:
            bars = provider.candles('SBER','TQBR',START,START+pd.Timedelta(minutes=1))
            self.assertIn('GROUP BY bar_start', query.call_args.args[0])
            self.assertEqual(query.call_args.args[1]['symbol'],'SBER')
            self.assertAlmostEqual(bars.close.iloc[0],10.4)
        provider.profile.update(candles_table='moex_stock.t_trade_aggregation', candle_columns={
            k:k for k in ('symbol','board','bar_start','minutes','open','high','low','close','volume')})
        with patch.object(provider,'sql',return_value=frame.rename(columns={'bar_start':'utc_start'})) as query:
            bars = provider.candles('SBER','TQBR',START,START+pd.Timedelta(minutes=1))
            self.assertIn('`minutes`=1',query.call_args.args[0])
            self.assertNotIn('GROUP BY',query.call_args.args[0])
            self.assertEqual(bars.volume.iloc[0],20)
