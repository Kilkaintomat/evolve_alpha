"""Direct ClickHouse HTTP and quant_main generated MDH gRPC protocol adapters."""
import hashlib
import importlib
import json
import os
import re
import sys

import pandas as pd

from .core import DataError, check_budget
from alpha_factory.cli import ROOT, resolve, sha256


def env_value(profile, key):
    """Environment first; a profile literal is the fallback for non-secret endpoints.

    Secrets (user/password) never accept a literal, so a shipped example cannot leak one.
    """
    name = profile.get(key)
    if not isinstance(name, str) or not name:
        raise DataError('Missing environment variable for profile field: '+key)
    value = os.environ.get(name)
    if value:
        return value
    if key == 'host_env' and isinstance(profile.get('host'), str) and profile['host']:
        return profile['host']
    raise DataError('Missing environment variable for profile field: '+key)


def local_path(value):
    return resolve(value)


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?', value):
        raise DataError('Invalid ClickHouse table identifier')
    return '.'.join('`'+part+'`' for part in value.split('.'))


def candle_columns(profile):
    identifier(profile['candles_table'])
    mapping = profile.get('candle_columns', {})
    required = ('symbol','board','bar_start','minutes','open','high','low','close','volume')
    if not isinstance(mapping, dict) or not all(name in mapping for name in required):
        raise DataError('Specify verified candle_columns for the ready ClickHouse table')
    return {name:identifier(mapping[name]) for name in required}


def grpc_candle_clock(profile):
    label, endpoint = profile.get('bucket_time'), profile.get('volume_period_end')
    if profile['database'] != 'STOCKS':
        raise DataError('Aggregate gRPC candles require a STOCKS profile')
    if label not in ('start', 'end') or endpoint not in ('exclusive', 'inclusive-us'):
        raise DataError('Set verified bucket_time and volume_period_end for the aggregate gRPC profile')
    return label, endpoint


class ClickHouse:
    def __init__(self, profile, budget):
        import clickhouse_connect
        from clickhouse_connect import common
        common.set_setting("invalid_setting_action", "error")
        self.budget, self.profile = budget, profile
        self.price_multiplier = float(profile['price_multiplier'])
        self.provenance = {'provider':'clickhouse-http', 'price_multiplier':self.price_multiplier,
                           'database':profile['database'], 'table':profile.get('table'),
                           'snapshot':None, 'semantics':'mutable source; retain downloaded result'}
        self.settings = {
            'readonly':profile.get('readonly', 1), 'max_execution_time':budget['timeout_seconds'],
            'max_result_rows':budget['max_rows'], 'max_result_bytes':budget['max_bytes'],
            'result_overflow_mode':'throw', 'read_overflow_mode':'throw',
            'max_rows_to_read':budget['max_rows_to_read'], 'max_bytes_to_read':budget['max_bytes_to_read'],
            'max_memory_usage':budget['max_memory_bytes'],
        }
        kwargs = {key:profile[key] for key in ('port','database','secure')}
        for key in ('ca_cert','client_cert','client_cert_key'):
            if profile.get(key):
                kwargs[key] = str(local_path(profile[key]))
        self.client = clickhouse_connect.get_client(
            host=env_value(profile,'host_env'), username=env_value(profile,'username_env'),
            password=env_value(profile,'password_env'), verify=True, query_limit=0,
            connect_timeout=min(10,budget['timeout_seconds']), send_receive_timeout=budget['timeout_seconds'],
            query_retries=0, settings=self.settings, **kwargs)

    def sql(self, query, parameters):
        frame = self.client.query_df(query, parameters=parameters, settings=self.settings)
        check_budget(frame, self.budget)
        return frame

    def trades(self, symbol, board, start, end):
        table = identifier(self.profile['table'])
        query = (f'SELECT time,symbol,trade_id,price,size,trd_session_id,aggressor_side FROM {table} '
                 "WHERE symbol={symbol:String} AND trd_session_id={board:String} "
                 "AND time >= {start:DateTime64(6, 'UTC')} AND time < {end:DateTime64(6, 'UTC')} "
                 'ORDER BY time,trade_id')
        return self.sql(query, {'symbol':symbol,'board':board,
                               'start':start.strftime('%Y-%m-%d %H:%M:%S.%f'),
                               'end':end.strftime('%Y-%m-%d %H:%M:%S.%f')})

    def candles(self, symbol, board, start, end):
        if self.profile.get('candles_table'):
            return self.ready_candles(symbol, board, start, end)
        table = identifier(self.profile['table'])
        # Within a timestamp, the trade ID fixes the order just as in bars_1m.
        # Collapse identical re-deliveries and fail closed on conflicting IDs.
        query = f"""
            SELECT toStartOfMinute(event_time, 'UTC') AS bar_start,
                   argMin(px, tuple(event_time, trade_id)) AS open,
                   max(px) AS high, min(px) AS low,
                   argMax(px, tuple(event_time, trade_id)) AS close,
                   sum(toFloat64(qty)) AS volume,
                   max(versions) AS max_versions, min(qty) AS min_qty
            FROM (
                SELECT trade_id, any(time) AS event_time, any(price) AS px, any(size) AS qty,
                       uniqExact(tuple(time,price,size,aggressor_side)) AS versions
                FROM {table}
                WHERE symbol={{symbol:String}} AND trd_session_id={{board:String}}
                  AND time >= {{start:DateTime64(6, 'UTC')}} AND time < {{end:DateTime64(6, 'UTC')}}
                GROUP BY toDate(time, {{zone:String}}), trade_id
            ) GROUP BY bar_start ORDER BY bar_start
        """
        frame = self.sql(query, dict(symbol=symbol, board=board, start=start.strftime('%Y-%m-%d %H:%M:%S.%f'),
                                     end=end.strftime('%Y-%m-%d %H:%M:%S.%f'), zone=self.profile['source_timezone']))
        if frame.empty:
            return frame
        if not frame.max_versions.eq(1).all() or not frame.min_qty.gt(0).all():
            raise DataError('Invalid or conflicting source trades in candle aggregate')
        frame['bar_start'] = pd.to_datetime(frame.bar_start, utc=True)
        for col in ('open', 'high', 'low', 'close'):
            frame[col] = frame[col].astype(float) * self.price_multiplier
        return frame.assign(symbol=symbol, board=board, bar_end=frame.bar_start + pd.Timedelta(minutes=1))

    def ready_candles(self, symbol, board, start, end):
        from .bars import COLUMNS
        table = identifier(self.profile['candles_table'])
        cols = candle_columns(self.profile)
        select = ', '.join(f"{cols[c]} AS {c}" for c in ('open','high','low','close','volume'))
        query = (f"SELECT toTimeZone({cols['bar_start']}, 'UTC') AS utc_start, {select} FROM {table} "
                 f"WHERE {cols['symbol']}={{symbol:String}} AND {cols['board']}={{board:String}} "
                 f"AND {cols['minutes']}=1 AND {cols['bar_start']} >= {{start:DateTime64(6, 'UTC')}} "
                 f"AND {cols['bar_start']} < {{end:DateTime64(6, 'UTC')}} ORDER BY utc_start")
        frame = self.sql(query, dict(symbol=symbol, board=board, start=start.strftime('%Y-%m-%d %H:%M:%S.%f'),
                                     end=end.strftime('%Y-%m-%d %H:%M:%S.%f')))
        self.provenance['candles_table'] = self.profile['candles_table']
        if frame.empty:
            return frame
        at = pd.to_datetime(frame.utc_start, utc=True)
        for name in ('open','high','low','close'):
            frame[name] = frame[name].astype(float) * float(self.profile.get('candle_price_multiplier', 1))
        return frame.assign(bar_start=at, bar_end=at+pd.Timedelta(minutes=1), symbol=symbol, board=board)[COLUMNS]

    def close(self):
        self.client.close()


class GRPC:
    def __init__(self, profile, budget):
        import grpc
        self.budget, self.profile = budget, profile
        self.price_multiplier = 1e-6  # MDH int64 micro-price, per quant_main SDK.
        private_key = local_path(profile['client_cert_key']).read_bytes()
        if b'ENCRYPTED' in private_key:
            raise DataError('Encrypted private key is unsupported by the pinned gRPC client')
        credentials = grpc.ssl_channel_credentials(
            local_path(profile['ca_cert']).read_bytes(),
            private_key,
            local_path(profile['client_cert']).read_bytes())
        self.channel = grpc.secure_channel(env_value(profile,'host_env'), credentials,
            options=[('grpc.max_receive_message_length', min(budget['max_bytes'],16*1024*1024))])
        try:
            self._bind_protocol(profile)
        except Exception:
            self.channel.close()
            raise

    def _bind_protocol(self, profile):
        if 'sdk_root' in profile:
            root = local_path(profile['sdk_root'])/'mdh_sdk_py'/'generated'
            if not (root/'mdh_mds_api_pb2_grpc.py').is_file():
                raise DataError('sdk_root must contain mdh_sdk_py/generated from quant_main')
            files = {str(p.relative_to(root)):sha256(p) for p in sorted(root.rglob('*.py'))}
            digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
            self.provenance = {'protocol_source':'quant_main','protocol_sha256':digest,'protocol_file_count':len(files)}
            sys.path.insert(0, str(root))
            api = importlib.import_module('mdh_mds_api_pb2_grpc')
            self.request_type = importlib.import_module('mdh_mds.trades_request_pb2').TradesRequest
            self.span_type = importlib.import_module('mdh_mds.time_span_pb2').TimeSpan
            self.get_trades = api.MarketDataServiceStub(self.channel).GetTrades
        else:
            from . import get_trades
            schema = get_trades.SCHEMA.read_bytes()
            self.request_type, self.span_type, response_type = get_trades.message_types(schema)
            self.get_trades = self.channel.unary_stream(get_trades.METHOD, self.request_type.SerializeToString,
                                                       response_type.FromString)
            self.provenance = {'protocol_source':'bundled','protocol_sha256':hashlib.sha256(schema).hexdigest(),
                               'protocol_file_count':1}
        self.provenance.update(provider='mdh-grpc', database=profile['database'], snapshot=None,
                               semantics='raw gRPC streams; units are specific to each RPC')

    def trades(self, symbol, board, start, end):
        self.provenance.update(rpc_method='/mdh_mds.MarketDataService/GetTrades',
                               price_multiplier=self.price_multiplier)
        request = self.request_type(db=self.profile['database'],symbol=symbol,
            trd_session_id=board,time_span=self.span_type(start_time=start,end_time=end))
        return self._read_stream(self.get_trades, request)

    def candles(self, symbol, board, start, end):
        # STOCKS has a bucketed OHLC RPC. Quantity is a separate aggregate;
        # never use monetary value or order-book depth as share volume.
        if self.profile['database'] != 'STOCKS' or any(c in symbol + board for c in '%_'):
            raise DataError('This candle route requires exact STOCKS symbols and boards')
        sdk = local_path(self.profile.get('sdk_root', ROOT / 'integrations/market-data/sdk'))
        generated = str(sdk / 'mdh_sdk_py/generated')
        if generated not in sys.path:
            sys.path.insert(0, generated)
        def rpc(stem, name, lo, hi, **fields):
            request_mod = importlib.import_module('mdh_mds.' + stem + '_request_pb2')
            reply_mod = importlib.import_module('mdh_mds.' + stem + '_pb2')
            req = getattr(request_mod, name + 'Request')(db='STOCKS', symbol=symbol, trd_session_id=board, **fields)
            req.time_span.start_time.FromDatetime(lo)
            req.time_span.end_time.FromDatetime(hi)
            method = self.channel.unary_stream('/mdh_mds.MarketDataService/Get' + name,
                                               req.SerializeToString, getattr(reply_mod, name).FromString)
            return self._read_stream(method, req)

        self.provenance.update(rpc_methods=['GetAggregatedTradesInfo', 'GetTradeVolumeForPeriod'],
                               price_multiplier=self.price_multiplier)
        label, endpoint = grpc_candle_clock(self.profile)
        self.provenance.update(bucket_time=label, volume_period_end=endpoint)
        quotes = rpc('aggregated_trades_info', 'AggregatedTradesInfo', start, end, bucket_interval=60)
        rows = []
        for quote in quotes.itertuples():
            at = pd.Timestamp(quote.time)
            if label == 'end':
                at -= pd.Timedelta(minutes=1)
            if at == end or at == start - pd.Timedelta(minutes=1):
                continue
            if (quote.symbol != symbol or quote.trd_session_id != board or at < start or at > end
                    or at != at.floor('min')):
                raise DataError('Unexpected OHLC bucket identity or timestamp')
            stop = at + pd.Timedelta(minutes=1)
            # MDH stock trade timestamps have microsecond resolution. The volume
            # endpoint convention must be specified by the verified bank profile.
            until = stop if endpoint == 'exclusive' else stop - pd.Timedelta(microseconds=1)
            qty = rpc('trade_volume_for_period', 'TradeVolumeForPeriod', at.to_pydatetime(), until.to_pydatetime())
            if (len(qty) != 1 or 'value_in_units' not in qty or qty.iloc[0].symbol != symbol
                    or qty.iloc[0].trd_session_id != board or pd.isna(qty.iloc[0].value_in_units)):
                raise DataError('Missing or ambiguous minute quantity in GetTradeVolumeForPeriod')
            prices = [int(value) * self.price_multiplier for value in
                      (quote.first_price, quote.high_price, quote.low_price, quote.last_price)]
            rows.append([symbol, board, at, stop, *prices, int(qty.iloc[0].value_in_units)])
        from .bars import COLUMNS
        return pd.DataFrame(rows, columns=COLUMNS)

    def bind_obvwap(self):
        # The default GetTrades uses an isolated descriptor pool. OBVWAP uses
        # the selected full SDK and constructs its own nested time_span.
        root = local_path(self.profile.get('sdk_root', ROOT / 'integrations/market-data/sdk')) / 'mdh_sdk_py/generated'
        sys.path.insert(0, str(root))
        request_module = importlib.import_module('mdh_mds.obvwap_volume_request_pb2')
        reply_module = importlib.import_module('mdh_mds.obvwap_volume_pb2')
        self.depth_request = request_module.OBVWAPVolumeRequest
        self.depth_rpc = self.channel.unary_stream('/mdh_mds.MarketDataService/GetOBVWAPVolume',
            self.depth_request.SerializeToString, reply_module.OBVWAPVolume.FromString)
        self.provenance['obvwap_protocol_sha256'] = {
            m.DESCRIPTOR.name: hashlib.sha256(m.DESCRIPTOR.serialized_pb).hexdigest()
            for m in (request_module, reply_module)}
        self.provenance['obvwap_rpc'] = '/mdh_mds.MarketDataService/GetOBVWAPVolume'

    def obvwap(self, symbol, depth, start, end, request):
        msg = self.depth_request(db=self.profile['database'], trd_session_id=request['board'], symbol=symbol,
                                 units=request['units'], bucket_interval=request['bucket_interval'],
                                 max_depth_share=depth)
        msg.time_span.start_time.FromDatetime(start)
        msg.time_span.end_time.FromDatetime(end)
        return self._read_stream(self.depth_rpc, msg)

    def _read_stream(self, method, request):
        from google.protobuf.json_format import MessageToDict
        stream = method(request, timeout=self.budget['timeout_seconds'])
        records, wire_bytes = [], 0
        try:
            for message in stream:
                wire_bytes += message.ByteSize()
                if len(records) >= self.budget['max_rows']:
                    raise DataError('gRPC row budget exceeded (--max-rows); narrow the request')
                if wire_bytes > self.budget['max_bytes']:
                    raise DataError('gRPC stream byte budget exceeded (--max-bytes); narrow the request')
                record = MessageToDict(message, preserving_proto_field_name=True,
                                       always_print_fields_with_no_presence=True)
                records.append(record)
        finally:
            stream.cancel()
        frame = pd.DataFrame(records)
        check_budget(frame, self.budget)
        return frame

    def close(self):
        self.channel.close()


def provider_factory(source, profile, budget):
    return {'grpc':GRPC, 'clickhouse':ClickHouse}[source](profile, budget)
