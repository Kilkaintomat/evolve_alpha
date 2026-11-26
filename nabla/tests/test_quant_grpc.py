"""Local mTLS checks. QUANT_MAIN_ROOT also enables cross-checks with the original SDK."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
SDK=os.environ.get('QUANT_MAIN_ROOT')
VENDORED_SDK = ROOT / 'integrations/market-data/sdk'


@unittest.skipUnless(importlib.util.find_spec('grpc'), 'Install requirements-data.lock.txt for gRPC integration')
class GRPCIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import grpc
        cls.temp=tempfile.TemporaryDirectory()
        cls.directory=Path(cls.temp.name)
        if SDK:
            sys.path.insert(0,str(Path(SDK).resolve()/'mdh_sdk_py/generated'))
            api=importlib.import_module('mdh_mds_api_pb2_grpc')
            trade_type=importlib.import_module('mdh_mds.trades_pb2').Trades
        else:
            from alpha_factory.data.get_trades import SCHEMA, message_types
            request_type, _, trade_type = message_types(SCHEMA.read_bytes())
        generated = str((Path(SDK) if SDK else VENDORED_SDK) / 'mdh_sdk_py/generated')
        sys.path.insert(0, generated)
        cls.addClassCleanup(sys.path.remove, generated)
        depth_request = importlib.import_module('mdh_mds.obvwap_volume_request_pb2').OBVWAPVolumeRequest
        depth_reply = importlib.import_module('mdh_mds.obvwap_volume_pb2').OBVWAPVolume
        ohlc_request = importlib.import_module('mdh_mds.aggregated_trades_info_request_pb2').AggregatedTradesInfoRequest
        ohlc_reply = importlib.import_module('mdh_mds.aggregated_trades_info_pb2').AggregatedTradesInfo
        volume_request = importlib.import_module('mdh_mds.trade_volume_for_period_request_pb2').TradeVolumeForPeriodRequest
        volume_reply = importlib.import_module('mdh_mds.trade_volume_for_period_pb2').TradeVolumeForPeriod
        cls.candle_calls = []
        cls.requests=[]
        cls.depth_requests=[]
        class Service:
            def GetTrades(self,request,context):
                cls.requests.append(request)
                if request.symbol=='SLOW':
                    time.sleep(2)
                # Reverse numeric IDs verifies ordering at identical timestamps.
                for trade_id,price,second in [(10,12_000_000,0),(2,10_000_000,0),(11,13_000_000,60)]:
                    instant=datetime(2024,6,3,7,second//60,0,tzinfo=timezone.utc)
                    yield trade_type(time=instant,symbol=request.symbol,trade_id=trade_id,
                                        price=-price if request.symbol == 'MIX-3.25' else price,
                                        size=2,aggressor_side=0)
            def GetAggregatedTradesInfo(self, request, context):
                lo = request.time_span.start_time.ToDatetime(tzinfo=timezone.utc)
                hi = request.time_span.end_time.ToDatetime(tzinfo=timezone.utc)
                cls.candle_calls.append((lo, hi))
                while lo < hi:
                    yield ohlc_reply(time=lo, symbol=request.symbol, trd_session_id='TQBR',
                                     first_price=10_000_000, last_price=11_000_000,
                                     low_price=9_000_000, high_price=12_000_000)
                    lo += timedelta(minutes=1)

            def GetTradeVolumeForPeriod(self, request, context):
                yield volume_reply(symbol=request.symbol, trd_session_id=request.trd_session_id,
                                   value=999_000_000, value_in_units=200)
            def GetOBVWAPVolume(self, request, context):
                cls.depth_requests.append(request)
                if request.symbol == 'FAIL':
                    context.abort(grpc.StatusCode.UNAVAILABLE, 'fixture')
                if request.symbol == 'EMPTY':
                    return
                for stamp in (request.time_span.start_time, request.time_span.end_time):
                    at = stamp.ToDatetime(tzinfo=timezone.utc)
                    quote = depth_reply(time=at, ask_value=120 + request.max_depth_share / 100)
                    if request.symbol == 'CHMF':
                        quote.bid_value = 118
                    yield quote
        key=cls.directory/'test.key'; cert=cls.directory/'test.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                        '-keyout',str(key),'-out',str(cert),'-subj','/CN=localhost',
                        '-addext','subjectAltName=DNS:localhost'],check=True,capture_output=True)
        cls.server=grpc.server(ThreadPoolExecutor(max_workers=4))
        if SDK:
            # The SDK dispatcher also binds the inherited, unimplemented methods.
            class SDKService(Service, api.MarketDataServiceServicer):
                pass
            api.add_MarketDataServiceServicer_to_server(SDKService(),cls.server)
        else:
            handler = grpc.unary_stream_rpc_method_handler(Service().GetTrades,
                request_deserializer=request_type.FromString, response_serializer=trade_type.SerializeToString)
            cls.server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler(
                'mdh_mds.MarketDataService', {'GetTrades':handler,
                 'GetAggregatedTradesInfo':grpc.unary_stream_rpc_method_handler(Service().GetAggregatedTradesInfo,
                     request_deserializer=ohlc_request.FromString, response_serializer=ohlc_reply.SerializeToString),
                 'GetTradeVolumeForPeriod':grpc.unary_stream_rpc_method_handler(Service().GetTradeVolumeForPeriod,
                     request_deserializer=volume_request.FromString, response_serializer=volume_reply.SerializeToString),
                 'GetOBVWAPVolume':grpc.unary_stream_rpc_method_handler(Service().GetOBVWAPVolume,
                     request_deserializer=depth_request.FromString, response_serializer=depth_reply.SerializeToString)}),))
        creds=grpc.ssl_server_credentials([(key.read_bytes(),cert.read_bytes())],root_certificates=cert.read_bytes(),require_client_auth=True)
        cls.port=cls.server.add_secure_port('localhost:0',creds)
        cls.server.start()
        profile={'grpc':{'source':'grpc','host_env':'TEST_GRPC_ENDPOINT',
                        'ca_cert':str(cert),'client_cert':str(cert),'client_cert_key':str(key),'database':'STOCKS',
                        'source_timezone':'Europe/Moscow','price_unit':'RUB','size_unit':'fixture_quantity','aggregate_volume_unit':'shares',
                        'bucket_time':'start','volume_period_end':'exclusive'}}
        for market in ('FX', 'DERIVATIVES'):
            profile[market] = dict(profile['grpc'], database=market)
        cls.profile=cls.directory/'profile.json'; cls.profile.write_text(json.dumps(profile))

    @classmethod
    def tearDownClass(cls):
        cls.server.stop(0).wait(); cls.temp.cleanup()

    def cli(self,output,symbol='CHMF',extra=(), *, compact=False):
        command=[sys.executable,str(ROOT/'scripts/af.py'),'data','fetch','--source','grpc',
                 '--profile-file',str(self.profile),'--symbols',symbol,
                 '--start','2024-06-03T10:00:00+03:00','--end','2024-06-03T10:01:00+03:00',
                 '--output',str(output),*extra]
        if not compact and '--kind' not in extra:
            command.append('--with-trades')
        return subprocess.run(command,env=dict(os.environ,TEST_GRPC_ENDPOINT=f'localhost:{self.port}'),
                              text=True,capture_output=True,timeout=15)

    def test_candles_only_reuse_and_fetch_just_missing_minutes(self):
        import pandas as pd
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_calls, calls = len(self.requests), len(self.candle_calls)
            args = ['--cache-root', str(root)]
            for name, opts in [('first', []), ('again', []), ('extend', ['--end','2024-06-03T10:02:00+03:00'])]:
                result = self.cli(root/name, extra=args+opts, compact=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((root/name/'trades.parquet').exists())
            self.assertEqual(len(self.requests), raw_calls)
            self.assertEqual(len(self.candle_calls), calls+2)
            self.assertEqual(self.candle_calls[-1][0].minute, 1)
            bars = pd.read_parquet(root/'extend/bars.parquet')
            self.assertEqual(bars.volume.tolist(), [200,200])
            self.assertEqual(bars.close.tolist(), [11.,11.])
            missing = self.cli(root/'offline', extra=args+['--profile-file',str(root/'absent')], compact=True)
            self.assertEqual(missing.returncode, 0, missing.stderr)
            self.assertEqual(len(self.candle_calls), calls+2)

    def test_real_protocol_mtls_materializes_and_trims(self):
        import pandas as pd
        output=self.directory/'complete'
        result=self.cli(output)
        self.assertEqual(result.returncode,0,result.stderr)
        df=pd.read_parquet(output/'bars.parquet')
        self.assertEqual(len(df),1)
        self.assertEqual(df.open.iloc[0],10)
        self.assertEqual(df.close.iloc[0],12)
        self.assertEqual(df.volume.iloc[0],4)
        manifest=json.loads((output/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'complete')
        self.assertEqual(manifest['source']['protocol_source'],'bundled')
        self.assertEqual(len(manifest['source']['protocol_sha256']),64)
        self.assertEqual(self.requests[-1].trd_session_id,'TQBR')
        self.assertNotIn('localhost',(output/'manifest.json').read_text())

    def test_pair_depth_separates_symbols_sizes_and_nulls(self):
        import pandas as pd
        from alpha_factory.data.cli import verify_dataset
        out = self.directory / 'pair-depth'
        result = self.cli(out, extra=['--symbols','CHMF','NLMK','--kind','pair-depth','--depths','100','500'])
        self.assertEqual(result.returncode, 0, result.stderr)
        qa = verify_dataset(out)['quality']
        self.assertEqual((qa['obvwap_trimmed_boundary_rows'], qa['obvwap_rows']), (4, 4))
        self.assertEqual(len(pd.read_parquet(out / 'trades.parquet')), 4)
        book = pd.read_parquet(out / 'obvwap.parquet').set_index(['symbol','max_depth_share'])
        self.assertEqual(book.loc[('CHMF',100),'ask_value'], 121)
        self.assertEqual(book.loc[('CHMF',500),'ask_value'], 125)
        self.assertTrue(pd.isna(book.loc[('NLMK',100),'bid_value']))
        out = self.directory / 'pair-chunks'
        result = self.cli(out, extra=['--symbols','CHMF','NLMK','--kind','pair-depth','--depths','100',
                                      '--end','2024-06-03T10:02:00+03:00','--chunk-minutes','1'])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(pd.read_parquet(out / 'obvwap.parquet')), 4)
        self.assertEqual({r.time_span.end_time.seconds-r.time_span.start_time.seconds
                          for r in self.depth_requests[-4:]}, {60})
        self.assertEqual({(r.units,r.bucket_interval,r.trd_session_id) for r in self.depth_requests[-4:]},
                         {('second',60,'TQBR')})

    def test_pair_depth_empty_leg_failure_and_shared_budget(self):
        for symbol, extra, ok in [('EMPTY', [], True), ('FAIL', [], False), ('NLMK', ['--max-rows','7'], False)]:
            with self.subTest(symbol=symbol):
                out = self.directory / ('pair-' + symbol)
                result = self.cli(out, extra=['--symbols','CHMF',symbol,'--kind','pair-depth','--depths','100',*extra])
                self.assertEqual(result.returncode == 0, ok, result.stderr)
                if ok:
                    qa = json.loads((out / 'quality.json').read_text())
                    self.assertEqual([(r['symbol'],r['depth']) for r in qa['obvwap_empty_intervals']], [(symbol,100)])
                else:
                    self.assertEqual(json.loads((out / 'manifest.json').read_text())['status'], 'failed')
                    self.assertFalse(list(out.glob('*.parquet*')))

    def test_fx_and_futures_depth_contracts(self):
        import pandas as pd
        from alpha_factory.data.cli import verify_dataset
        for kind, market, symbol, board, minutes, depth in (
                ('fx-depth', 'FX', 'CNYRUB_TOM', 'CETS', 5, 100),
                ('futures-depth', 'DERIVATIVES', 'MIX-3.25', '', 30, 1)):
            with self.subTest(kind=kind):
                out = self.directory / kind
                args = ['--kind', kind, '--profile', market,
                        '--depths', str(depth), '--end', f'2024-06-03T10:{minutes:02d}:00+03:00']
                if board:
                    args += ['--board', board]
                trades_before = len(self.requests)
                result = self.cli(out, symbol, args)
                self.assertEqual(result.returncode, 0, result.stderr)
                result_data = verify_dataset(out)
                self.assertEqual(result_data['quality']['obvwap_rows'], 1)
                rpc = self.depth_requests[-1]
                market_id = rpc.DESCRIPTOR.fields_by_name['db'].enum_type.values_by_name[market].number
                self.assertEqual((rpc.db, rpc.trd_session_id, rpc.symbol, rpc.units,
                                  rpc.bucket_interval, rpc.max_depth_share),
                                 (market_id, board, symbol, 'minute', minutes, depth))
                book = pd.read_parquet(out / 'obvwap.parquet')
                self.assertEqual(book.symbol.tolist(), [symbol])
                if kind == 'futures-depth':
                    self.assertEqual(self.requests[-1].db, market_id)
                    self.assertEqual(book.board.tolist(), [''])
                    self.assertEqual(self.requests[-1].trd_session_id, board)
                    self.assertLess(pd.read_parquet(out / 'trades.parquet').price.max(), 0)
                else:
                    self.assertEqual(len(self.requests), trades_before)
                    source = json.loads((out / 'manifest.json').read_text())['source']
                    self.assertTrue(source['obvwap_rpc'].endswith('/GetOBVWAPVolume'))
                    self.assertNotIn('rpc_method', source)
                    self.assertNotIn('price_multiplier', source)
                    self.assertFalse((out / 'trades.parquet').exists())
                for invalid in (['--profile', 'grpc'], ['--chunk-minutes', '1'],
                                ['--end', '2024-06-03T10:01:00+03:00']):
                    self.assertNotEqual(self.cli(out, symbol, [*args, *invalid, '--dry-run']).returncode, 0)
                empty = self.directory / (kind + '-empty')
                self.assertEqual(self.cli(empty, 'EMPTY', args).returncode, 0)
                self.assertEqual(verify_dataset(empty)['quality']['obvwap_rows'], 0)
                failed = self.directory / (kind + '-failure')
                self.assertNotEqual(self.cli(failed, 'FAIL', args).returncode, 0)
                self.assertFalse(list(failed.glob('*.parquet*')))

    def test_full_sdk_and_bundled_client_match(self):
        sdk_root = Path(SDK).resolve() if SDK else VENDORED_SDK
        if not SDK:
            generated = str(sdk_root / 'mdh_sdk_py/generated')
            sys.path.insert(0, generated)
            self.addCleanup(sys.path.remove, generated)
        import pandas as pd
        from alpha_factory.data.get_trades import SCHEMA, message_types
        request, span, trade = message_types(SCHEMA.read_bytes())
        for cls, module in ((request, 'trades_request'), (span, 'time_span'), (trade, 'trades')):
            expected = importlib.import_module(f'mdh_mds.{module}_pb2').DESCRIPTOR
            self.assertEqual(cls.DESCRIPTOR.file.serialized_pb, expected.serialized_pb)
        enum_file = request.DESCRIPTOR.fields_by_name['db'].enum_type.file
        self.assertEqual(enum_file.serialized_pb, importlib.import_module('mdh_mds.database_pb2').DESCRIPTOR.serialized_pb)
        legacy = self.directory/'legacy-profile.json'
        cfg = json.loads(self.profile.read_text())
        cfg['grpc']['sdk_root'] = str(sdk_root)
        legacy.write_text(json.dumps(cfg))
        first, second = (self.directory/name for name in ('bundled-comparison','sdk-comparison'))
        for dest, profile in ((first,self.profile),(second,legacy)):
            result = self.cli(dest, extra=['--profile-file', str(profile)])
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.requests[-2].SerializeToString(), self.requests[-1].SerializeToString())
        for name in ('trades.parquet','bars.parquet'):
            pd.testing.assert_frame_equal(pd.read_parquet(first/name), pd.read_parquet(second/name))
        self.assertEqual(json.loads((second/'manifest.json').read_text())['source']['protocol_source'], 'quant_main')

    def test_doctor_accepts_matching_tls_material(self):
        cmd = [sys.executable, str(ROOT/'scripts/af.py'), 'doctor',
               '--profile-file', str(self.profile)]
        result = subprocess.run(cmd, env=dict(os.environ, TEST_GRPC_ENDPOINT='private-endpoint'),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn('private-endpoint', result.stdout + result.stderr)
        self.assertIn('local TLS material', result.stdout)

    def test_doctor_validates_candle_settings_only_for_requested_route(self):
        cmd = [sys.executable, str(ROOT/'scripts/af.py'), 'doctor', '--source', 'grpc',
               '--kind', 'bars-1m', '--profile-file']
        env = dict(os.environ, TEST_GRPC_ENDPOINT='localhost')
        result = subprocess.run(cmd+[str(self.profile)], env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        profile = json.loads(self.profile.read_text())
        del profile['grpc']['volume_period_end']
        with tempfile.TemporaryDirectory() as tmp:
            incomplete = Path(tmp)/'profile.json'
            incomplete.write_text(json.dumps(profile))
            result = subprocess.run(cmd+[str(incomplete)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('volume_period_end', result.stdout)

    def test_full_day_fetch_import_and_version_update(self):
        import shutil
        import pandas as pd
        output=self.directory/'full-day'
        result=self.cli(output,extra=['--symbols','CHMF','NLMK','--kind','trades',
            '--start','2024-06-03T00:00:00+03:00','--end','2024-06-04T00:00:00+03:00',
            '--chunk-minutes','1440'])
        self.assertEqual(result.returncode,0,result.stderr)
        supplements=self.directory/'supplements';supplements.mkdir()
        before=self.directory/'before';before.mkdir()
        dates=pd.date_range('2024-06-02',periods=3)
        for symbol in ['chmf','nlmk']:
            frame=pd.DataFrame({'date':dates,'price':99.,'dividend':0.,'split_ratio':1.})
            frame.to_excel(supplements/(symbol+'.xlsx'),index=False)
            frame.iloc[:1].to_excel(before/(symbol+'.xlsx'),index=False)
        for name in ['mcftrr.xlsx','ruonia-3.xlsx']:
            pd.DataFrame({'date':dates,'value':10.}).to_excel(supplements/name,index=False)
        pd.DataFrame({'ticker':['CHMF'],'ex_date':[dates[0]],'dividend_amount':[1.]}).to_feather(supplements/'dividends.feather')
        for name in ['mcftrr.xlsx','ruonia-3.xlsx','dividends.feather']:
            shutil.copyfile(supplements/name,before/name)
        incoming=self.directory/'incoming';updated=self.directory/'updated'
        commands=[['dataset','import-prices','--sample',str(output),'--supplements',str(supplements),
                   '--date','2024-06-03','--price-convention','last-trade-calendar-day','--output',str(incoming)],
                  ['dataset','update','--data-root',str(before),'--incoming',str(incoming),'--output',str(updated)],
                  ['dataset','inspect','--data-root',str(updated)]]
        for args in commands:
            result=subprocess.run([sys.executable,str(ROOT/'scripts/af.py'),*args],capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,0,result.stderr)
        for symbol in ['chmf','nlmk']:
            self.assertEqual(pd.read_excel(updated/(symbol+'.xlsx')).price.tolist(),[99,13])
            self.assertEqual(pd.read_excel(before/(symbol+'.xlsx')).price.tolist(),[99])
        manifest=json.loads((updated/'dataset.manifest.json').read_text())
        self.assertEqual(manifest['changes']['chmf.xlsx']['added'],1)
        self.assertFalse(manifest['parents'][0]['metadata']['coverage_verified'])

    def test_stream_budget_never_publishes_partial_result(self):
        output=self.directory/'budget'
        result=self.cli(output,extra=['--max-rows','1'])
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertIn('budget exceeded',result.stderr)
        self.assertFalse((output/'trades.parquet').exists())
        self.assertEqual(json.loads((output/'manifest.json').read_text())['status'],'failed')

    def test_rpc_deadline(self):
        output=self.directory/'deadline'
        result=self.cli(output,'SLOW',['--timeout-seconds','1'])
        self.assertEqual(result.returncode,1)
        self.assertFalse((output/'bars.parquet').exists())
        self.assertEqual(json.loads((output/'manifest.json').read_text())['status'],'failed')

    def test_job_timeout(self):
        output=self.directory/'timeout'
        result=self.cli(output,'SLOW',['--job-timeout-seconds','1','--timeout-seconds','10'])
        self.assertEqual(result.returncode,1)
        manifest=json.loads((output/'manifest.json').read_text())
        self.assertEqual(manifest['error_category'],'timeout')
        self.assertFalse((output/'bars.parquet').exists())


if __name__=='__main__':
    unittest.main()
