"""Data behavior without bank access; fake providers never enter production CLI."""
from argparse import Namespace
from datetime import timedelta
import json
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from alpha_factory.cli import write_json
from alpha_factory.data.cli import inspect_dataset, make_request, mark_failed
from alpha_factory.data.core import DataError, bars_1m, materialize, normalize, timestamp
from alpha_factory.data.providers import ClickHouse, GRPC

START = timestamp('2024-06-03T10:00:00+03:00')
BUDGET = dict(max_rows=100,max_bytes=1_000_000,max_rows_to_read=1000,
              max_bytes_to_read=1_000_000,max_memory_bytes=1_000_000,
              timeout_seconds=3,job_timeout_seconds=15)
PROFILE = {'source_timezone':'Europe/Moscow','price_unit':'RUB','size_unit':'source_quantity'}


def raw():
    return pd.DataFrame({'time':[START,START+timedelta(seconds=30),START+timedelta(minutes=1)],
                         'trade_id':['2','10','11'],'price':[10,12,13],'size':[1,2,1],
                         'aggressor_side':[0,1,None]})


def request(chunk=30):
    return {'source':'clickhouse','kind':'bars-1m','symbols':['CHMF'],'board':'TQBR',
            'start':START.isoformat(),'end':(START+timedelta(minutes=2)).isoformat(),
            'chunk_minutes':chunk,'budget':BUDGET.copy(),'profile':'test'}


class FakeProvider:
    price_multiplier = 1
    provenance = {'provider':'unit-test'}
    closed = False
    def trades(self,symbol,board,start,end):
        frame = raw()
        # Deliberately inclusive source right boundary, as in legacy gRPC deployments.
        return frame.loc[(frame.time>=start)&(frame.time<=end)].copy()
    def close(self):
        self.closed = True


class DataTests(unittest.TestCase):
    def build(self,path,req=None,provider=None):
        path.mkdir()
        req = req or request()
        write_json(path/'request.json',req)
        provider = provider or FakeProvider()
        return materialize(req,PROFILE,path,lambda *_:provider)

    def test_chunk_invariance_low_prices_and_half_open(self):
        with tempfile.TemporaryDirectory() as directory:
            a,b = Path(directory)/'a',Path(directory)/'b'
            self.build(a,request(1)); self.build(b,request(30))
            x,y = pd.read_parquet(a/'bars.parquet'),pd.read_parquet(b/'bars.parquet')
            pd.testing.assert_frame_equal(x,y)
            self.assertEqual(x.iloc[0]['open'],10)
            self.assertEqual(x.iloc[0]['close'],12)
            self.assertEqual(x.iloc[0]['volume'],3)
            self.assertAlmostEqual(x.iloc[0]['vwap'],34/3)
            self.assertEqual(json.loads((a/'quality.json').read_text())['trimmed_boundary_rows'],1)
            with contextlib.redirect_stdout(io.StringIO()):
                inspect_dataset(a)
            (a/'bars.parquet').write_bytes(b'corrupt')
            with self.assertRaisesRegex(DataError,'hash mismatch'):
                inspect_dataset(a)

    def test_timezones_right_endpoint_and_unknown_side(self):
        frame = raw(); frame['time'] = ['2024-06-03 10:00:00','2024-06-03 10:00:30','2024-06-03 10:01:00']
        result,trimmed = normalize(frame,'CHMF','TQBR',START,START+timedelta(minutes=1),'Europe/Moscow',1)
        self.assertEqual(len(result),2); self.assertEqual(trimmed,1)
        self.assertEqual(result.time.iloc[0],START)
        frame = raw(); frame.loc[1,'aggressor_side'] = 77
        result,_ = normalize(frame,'CHMF','TQBR',START,START+timedelta(minutes=2),'Europe/Moscow',1)
        self.assertEqual(result.aggressor_side.tolist(),['BUY','UNKNOWN','UNKNOWN'])

    def test_empty_and_duplicate_policy(self):
        class Duplicate(FakeProvider):
            def trades(self,*args):
                f=raw(); return pd.concat([f,f.iloc[:1]],ignore_index=True)
        class Conflict(Duplicate):
            def trades(self,*args):
                f=super().trades(); f.loc[len(f)-1,'price']=99; return f
        class Empty(FakeProvider):
            def trades(self,*args): return pd.DataFrame()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.build(root/'duplicate',provider=Duplicate())
            self.assertEqual(json.loads((root/'duplicate/quality.json').read_text())['duplicate_rows_removed'],1)
            with self.assertRaisesRegex(DataError,'Conflicting duplicate'):
                self.build(root/'conflict',provider=Conflict())
            self.build(root/'empty',provider=Empty())
            empty=pd.read_parquet(root/'empty/trades.parquet')
            self.assertEqual(len(empty),0)
            self.assertIn('UTC',str(empty.time.dtype))
            self.assertEqual(len(pd.read_parquet(root/'empty/bars.parquet')),0)

    def test_bad_values_fail_instead_of_filtering(self):
        for column,value in [('price',0),('size',float('inf')),('trade_id',1.2),('time',None)]:
            with self.subTest(column=column):
                frame=raw().astype({column:object}); frame.loc[0,column]=value
                with self.assertRaises((DataError,ValueError)):
                    normalize(frame,'CHMF','TQBR',START,START+timedelta(minutes=2),'Europe/Moscow',1)

    def test_aggregate_budget_and_failure_closes_provider(self):
        req=request(1); req['budget']['max_rows']=3
        provider=FakeProvider()
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'sample'
            with self.assertRaisesRegex(DataError,'Row budget exceeded.*--max-rows 3'):
                self.build(output,req,provider)
            self.assertTrue(provider.closed)
            self.assertFalse((output/'bars.parquet').exists())
            mark_failed(output,'budget exceeded')
            self.assertEqual(json.loads((output/'manifest.json').read_text())['status'],'failed')

    def test_budget_error_names_the_limit_that_tripped(self):
        from alpha_factory.data.core import over_budget
        budget={'max_rows':100,'max_bytes':1024}
        self.assertIsNone(over_budget(100,1024,budget))
        self.assertIn('Row budget exceeded',over_budget(101,10,budget))
        message=over_budget(50,2048,budget)
        self.assertIn('Byte budget exceeded',message)
        self.assertIn('--max-bytes',message)
        self.assertIn('at 50 rows',message)

    def test_dry_run_reports_scope_and_skips_sql(self):
        from alpha_factory.data.cli import estimate_scope
        daily=request(1440)
        daily['end']=(START+timedelta(days=3)).isoformat()
        scope=estimate_scope(daily)
        self.assertEqual(scope['symbols'],1)
        self.assertEqual(scope['calendar_days'],3.0)
        self.assertIn('traded volume',scope['note'])
        self.assertIsNone(estimate_scope({'kind':'sql'}))

    def test_clickhouse_parameterization_and_limits(self):
        import clickhouse_connect
        profile={**PROFILE,'database':'moex_stock','table':'moex_stock.t_trade','price_multiplier':1,
                 'host_env':'TEST_HOST','username_env':'TEST_USER','password_env':'TEST_PASS','port':8123,'secure':False}
        client=MagicMock(); client.query_df.return_value=raw()
        with patch.dict('os.environ',{'TEST_HOST':'local','TEST_USER':'reader','TEST_PASS':'secret'}), patch.object(clickhouse_connect,'get_client',return_value=client) as factory:
            provider=ClickHouse(profile,BUDGET)
            provider.trades("A' OR 1=1",'TQBR',START,START+timedelta(minutes=1))
            query=client.query_df.call_args.args[0]; kwargs=client.query_df.call_args.kwargs
            self.assertNotIn("A' OR",query)
            self.assertEqual(kwargs['parameters']['symbol'],"A' OR 1=1")
            self.assertIn('time < {end:',query)
            self.assertEqual(kwargs['settings']['result_overflow_mode'],'throw')
            self.assertEqual(kwargs['settings']['readonly'],1)
            self.assertEqual(factory.call_args.kwargs['query_limit'],0)
            self.assertNotIn('secret',json.dumps(provider.provenance))
            provider.sql('SELECT {n:UInt64} AS n',{'n':3})
            self.assertEqual(client.query_df.call_args.kwargs['parameters'],{'n':3})
            provider.close(); client.close.assert_called_once()

    def test_clickhouse_readonly_profile(self):
        from alpha_factory.data.cli import profile_for
        profiles = json.loads((ROOT/'config/data.example.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'profile.json'
            for mode in (0, True, 3, 2):
                profiles['clickhouse']['readonly'] = mode
                write_json(path, profiles)
                if mode == 2:
                    self.assertEqual(profile_for(path, 'clickhouse', 'clickhouse')['readonly'], 2)
                else:
                    with self.assertRaises(DataError):
                        profile_for(path, 'clickhouse', 'clickhouse')

    def test_sql_materialization_preserves_result_and_parameters(self):
        class QueryProvider(FakeProvider):
            def sql(self,query,parameters):
                self.query,self.parameters=query,parameters
                return pd.DataFrame({'n':pd.Series([1,None],dtype='Int64')})
        provider=QueryProvider()
        req=request(); req.update(kind='sql',sql='SELECT {n:UInt64}',parameters={'n':1})
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'query'
            self.build(output,req,provider)
            self.assertEqual(provider.parameters,{'n':1})
            self.assertEqual(pd.read_parquet(output/'result.parquet').n.tolist(),[1,pd.NA])
            self.assertFalse((output/'trades.parquet').exists())
            qa=json.loads((output/'quality.json').read_text())
            self.assertEqual(qa['null_counts'],{'n':1})
            self.assertFalse(qa['coverage_verified'])
            self.assertTrue(provider.closed)

    def test_worker_sanitizes_provider_error(self):
        from alpha_factory.data import worker
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory); write_json(output/'request.json',request())
            with patch.object(worker,'profile_for',return_value=PROFILE), patch.object(worker,'materialize',side_effect=RuntimeError('password=secret https://internal')),patch.object(sys,'argv',['worker',str(output),'unused']):
                self.assertEqual(worker.main(),1)
            text=(output/'manifest.json').read_text()
            self.assertNotIn('secret',text); self.assertNotIn('internal',text)
            self.assertIn('RuntimeError',text)

    def test_cli_dry_run_no_network_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            args=[sys.executable,str(ROOT/'scripts/af.py'),'data','fetch','--source','grpc',
                  '--profile-file',str(ROOT/'config/data.example.json'),'--symbols','CHMF',
                  '--start','2024-06-03T10:00:00+03:00','--end','2024-06-03T10:02:00+03:00',
                  '--output',directory]
            result=subprocess.run(args+['--dry-run'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)['source'],'grpc')
            self.assertEqual(list(Path(directory).iterdir()),[])
            result=subprocess.run(args,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(list(Path(directory).iterdir()),[])
            result=subprocess.run(args+['--start','2024-06-03T10:00:00','--dry-run'],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)

    def test_host_falls_back_to_profile_but_secrets_never_do(self):
        from alpha_factory.data.providers import env_value
        with patch.dict('os.environ',{},clear=True):
            self.assertEqual(env_value({'host_env':'TEST_HOST','host':'grpc:443'},'host_env'),'grpc:443')
            with self.assertRaises(DataError): env_value({'host_env':'TEST_HOST'},'host_env')
            with self.assertRaises(DataError):
                env_value({'username_env':'TEST_USER','username':'literal'},'username_env')
            with self.assertRaises(DataError):
                env_value({'password_env':'TEST_PASS','password':'literal'},'password_env')
        with patch.dict('os.environ',{'TEST_HOST':'env:443'},clear=True):
            self.assertEqual(env_value({'host_env':'TEST_HOST','host':'grpc:443'},'host_env'),'env:443')


if __name__=='__main__':
    unittest.main()
