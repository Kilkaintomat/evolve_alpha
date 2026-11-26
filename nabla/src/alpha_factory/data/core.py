"""Canonical trades, bounded collection, and auditable local datasets."""
from datetime import datetime, timedelta, timezone
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

import numpy as np
import pandas as pd

from alpha_factory.cli import ROOT, sha256


from .common import DataError, timestamp, write_json


def chunks(start, end, minutes):
    while start < end:
        stop = min(start + timedelta(minutes=minutes), end)
        yield start, stop
        start = stop


def check_budget(frame, budget):
    if len(frame) > budget['max_rows']:
        raise DataError(f"Row budget exceeded: {len(frame)} rows > --max-rows {budget['max_rows']}")
    if int(frame.memory_usage(index=True, deep=True).sum()) > budget['max_bytes']:
        raise DataError('Local dataframe byte budget exceeded; narrow the request')


def _mib(value):
    return f'{value / 1048576:.1f} MiB'


def over_budget(rows, byte_total, budget):
    """Name the limit that actually tripped: rows and bytes bind independently."""
    if rows > budget['max_rows']:
        return (f"Row budget exceeded: {rows} rows > --max-rows {budget['max_rows']}; "
                'narrow the range')
    if byte_total > budget['max_bytes']:
        return (f"Byte budget exceeded: {_mib(byte_total)} > --max-bytes "
                f"{_mib(budget['max_bytes'])} ({budget['max_bytes']} bytes) at {rows} rows; "
                'narrow the range')
    return None


def empty_trades():
    return pd.DataFrame({
        'time': pd.Series(dtype='datetime64[ns, UTC]'),
        'symbol': pd.Series(dtype='string'), 'board': pd.Series(dtype='string'),
        'trade_id': pd.Series(dtype='uint64'), 'price': pd.Series(dtype='float64'),
        'size': pd.Series(dtype='float64'), 'aggressor_side': pd.Series(dtype='string'),
    })


def normalize(raw, symbol, board, start, end, source_timezone, price_multiplier, *, signed_price=False):
    """Fail on bad values; trim inclusive upstream right endpoints, never price-filter."""
    if raw.empty:
        return empty_trades(), 0
    required = {'time', 'trade_id', 'price', 'size'}
    if not required.issubset(raw.columns):
        raise DataError('Source lacks required trade columns: time/trade_id/price/size')
    df = raw.reset_index(drop=True).copy()
    times = pd.to_datetime(df['time'], format='mixed', errors='raise')
    if times.dt.tz is None:
        times = times.dt.tz_localize(source_timezone, ambiguous='raise', nonexistent='raise')
    df['time'] = times.dt.tz_convert('UTC')
    if df['time'].isna().any():
        raise DataError('Source returned null timestamps')
    inside = (df['time'] >= start) & (df['time'] < end)
    trimmed = int((~inside).sum())
    df = df.loc[inside].copy()
    if df.empty:
        return empty_trades(), trimmed
    for column, expected in [('symbol', symbol), ('trd_session_id', board)]:
        if expected and column in df and not df[column].fillna(expected).eq(expected).all():
            raise DataError('Source returned a different instrument or trading board')
    df['symbol'] = symbol
    df['board'] = board or df.get('trd_session_id', pd.Series('', index=df.index)).fillna('')
    # Python int preserves uint64 IDs; reject fractional, null, negative identifiers.
    def trade_id(value):
        if pd.isna(value) or isinstance(value, (float, np.floating)):
            raise DataError('trade_id must be an exact integer/string, not a float')
        result = int(value)
        if not 0 <= result <= 2**64 - 1:
            raise DataError('trade_id outside uint64 range')
        return result
    df['trade_id'] = pd.Series([trade_id(v) for v in df['trade_id']], index=df.index, dtype='uint64')
    for column, multiplier in [('price', price_multiplier), ('size', 1.0)]:
        df[column] = pd.to_numeric(df[column], errors='raise').astype(float) * multiplier
        positive_required = column == 'size' or not signed_price
        if not np.isfinite(df[column]).all() or (positive_required and (df[column] <= 0).any()):
            raise DataError(f'Invalid {column} for this market; no data silently dropped')
    side = df.get('aggressor_side', pd.Series(index=df.index, dtype='object'))
    df['aggressor_side'] = side.map({0:'BUY', 1:'SELL', '0':'BUY', '1':'SELL', 'BUY':'BUY', 'SELL':'SELL'}).fillna('UNKNOWN')
    df = df.astype({'symbol':'string','board':'string','aggressor_side':'string'})
    return df[list(empty_trades().columns)].reset_index(drop=True), trimmed


def deduplicate(df):
    # The ID is scoped by instrument, board and source-local trading date.
    keys = ['symbol', 'board', '_trade_date', 'trade_id']
    unique = df.drop_duplicates()
    if unique.duplicated(keys).any():
        raise DataError('Conflicting duplicate trade IDs; source must be reconciled')
    return unique.sort_values(['symbol','time','trade_id'], kind='stable').drop(columns='_trade_date').reset_index(drop=True), len(df)-len(unique)


def bars_1m(df):
    if df.empty:
        return pd.DataFrame({k: pd.Series(dtype=t) for k,t in {
            'symbol':'string','board':'string','bar_start':'datetime64[ns, UTC]',
            'open':'float64','high':'float64','low':'float64','close':'float64',
            'volume':'float64','trade_count':'int64','vwap':'float64',
            'bar_end':'datetime64[ns, UTC]'}.items()})
    data = df.assign(bar_start=df.time.dt.floor('min'), _weighted=df.price*df['size'])
    result = data.groupby(['symbol','board','bar_start'], sort=True).agg(
        open=('price','first'),high=('price','max'),low=('price','min'),close=('price','last'),
        volume=('size','sum'),trade_count=('trade_id','size'),_weighted=('_weighted','sum')).reset_index()
    result['vwap'] = result.pop('_weighted') / result.volume
    if not np.isfinite(result[['open','high','low','close','volume','vwap']]).all().all():
        raise DataError('Non-finite bar aggregate; check source units and values')
    result['bar_end'] = result.bar_start + pd.Timedelta(minutes=1)
    return result


def quote_chunk(raw, symbol, board, depth, start, end, bucket_minutes=1):
    if len(raw) and 'time' not in raw:
        raise DataError('Source lacks OBVWAP bucket start')
    frame = raw.reindex(columns=['time', 'bid_value', 'ask_value']).rename(columns={'time': 'bucket_start'})
    frame['bucket_start'] = pd.to_datetime(frame.bucket_start, utc=True, format='mixed')
    if frame.bucket_start.isna().any():
        raise DataError('Missing OBVWAP bucket start')
    inside = (frame.bucket_start >= start) & (frame.bucket_start < end)
    frame = frame.loc[inside].copy()
    times = frame.bucket_start
    if times.duplicated().any() or (times.dt.floor(f'{bucket_minutes}min') != times).any():
        raise DataError('Duplicate or unaligned OBVWAP bucket for instrument and depth')
    for side in ('bid_value', 'ask_value'):
        frame[side] = pd.to_numeric(frame[side], errors='raise').astype('float64')
        if not np.isfinite(frame[side].dropna()).all():
            raise DataError('Non-finite OBVWAP value')
    frame = frame.assign(symbol=symbol, board=board, max_depth_share=depth).astype(
        {'symbol':'string', 'board':'string', 'max_depth_share':'int32', 'bucket_start':'datetime64[ns, UTC]'})
    return frame, int((~inside).sum())


def collect_quotes(provider, request, qa, seen_rows, seen_bytes):
    bucket_minutes = request['bucket_interval'] if request['units'] == 'minute' else 1
    provider.bind_obvwap()
    frames = []
    qa['obvwap_empty_intervals'] = []
    qa['obvwap_trimmed_boundary_rows'] = 0
    for start, end in chunks(timestamp(request['start']), timestamp(request['end']), request['chunk_minutes']):
        for symbol in request['symbols']:
            for depth in request['depths']:
                raw = provider.obvwap(symbol, depth, start, end, request)
                seen_rows += len(raw)
                seen_bytes += int(raw.memory_usage(index=True, deep=True).sum())
                exceeded = over_budget(seen_rows, seen_bytes, request['budget'])
                if exceeded:
                    raise DataError(exceeded)
                frame, trimmed = quote_chunk(raw, symbol, request['board'], depth, start, end, bucket_minutes)
                qa['obvwap_trimmed_boundary_rows'] += trimmed
                if frame.empty:
                    qa['obvwap_empty_intervals'].append({'symbol':symbol, 'depth':depth,
                                                         'start':start.isoformat(), 'end':end.isoformat()})
                frames.append(frame)
    quotes = pd.concat(frames, ignore_index=True).sort_values(['symbol', 'max_depth_share', 'bucket_start'])
    qa.update(obvwap_rows=len(quotes), obvwap_null_sides=quotes[['bid_value','ask_value']].isna().sum().to_dict(),
              obvwap_value_unit='raw RPC double; scale unverified', depth_unit='source max_depth_share; lot basis unverified')
    return quotes


def provenance():
    packages = {}
    for name in ('pandas','pyarrow','clickhouse-connect','grpcio','protobuf'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            pass
    return {'packages': packages, 'adapter_sha256': {
        str(p.relative_to(ROOT)): sha256(p) for p in sorted((ROOT/'src/alpha_factory/data').glob('*.py'))}}


def materialize(request, profile, output, provider_factory):
    """Only complete requests publish Parquet. Failure manifests are written by worker."""
    output = Path(output)
    budget = request['budget']
    manifest = {'schema_version':1, 'status':'running', 'started_at':datetime.now(timezone.utc).isoformat(),
                'request_sha256':sha256(output/'request.json'), **provenance()}
    write_json(output/'manifest.json', manifest)
    if 'database' in request and profile['database'] != request['database']:
        raise DataError('Profile database changed since request validation')
    provider = provider_factory(request['source'], profile, budget)
    from .local_bars import profile_scope
    provider.provenance.update(profile_scope=profile_scope(profile),
                               logical_scope=profile_scope(profile, include_endpoint=False))
    try:
        manifest['source'] = provider.provenance
        write_json(output/'manifest.json', manifest)
        qa = {'coverage_verified':False, 'empty_intervals':[], 'trimmed_boundary_rows':0}
        if request['kind'] == 'sql':
            frame = provider.sql(request['sql'], request['parameters'])
            check_budget(frame, budget)
            outputs = {'result.parquet':frame}
            qa['rows'] = len(frame)
            qa['null_counts'] = {str(k):int(v) for k,v in frame.isna().sum().items()}
        elif request['kind'] == 'fx-depth':
            quotes = collect_quotes(provider, request, qa, 0, 0)
            outputs = {'obvwap.parquet': quotes}
            qa.update(rows=len(quotes), time_interval='[start,end)', canonical_timezone='UTC')
        else:
            frames, seen_rows, seen_bytes = [], 0, 0
            for symbol in request['symbols']:
                for start, end in chunks(timestamp(request['start']),timestamp(request['end']),request['chunk_minutes']):
                    raw = provider.trades(symbol, request['board'], start, end)
                    seen_rows += len(raw)
                    seen_bytes += int(raw.memory_usage(index=True, deep=True).sum())
                    exceeded = over_budget(seen_rows, seen_bytes, budget)
                    if exceeded:
                        raise DataError(exceeded)
                    frame, trimmed = normalize(raw, symbol, request['board'], start, end,
                                               profile['source_timezone'], provider.price_multiplier,
                                               signed_price=request['kind'] == 'futures-depth')
                    qa['trimmed_boundary_rows'] += trimmed
                    if frame.empty:
                        qa['empty_intervals'].append({'symbol':symbol,'start':start.isoformat(),'end':end.isoformat()})
                    frames.append(frame)
            frame = pd.concat(frames, ignore_index=True)
            check_budget(frame, budget)
            frame['_trade_date'] = frame.time.dt.tz_convert(profile['source_timezone']).dt.strftime('%Y-%m-%d')
            frame, qa['duplicate_rows_removed'] = deduplicate(frame)
            qa.update(rows=len(frame), raw_rows=seen_rows,
                      unknown_aggressor_rows=int(frame.aggressor_side.eq('UNKNOWN').sum()),
                      first_time=None if frame.empty else frame.time.min().isoformat(),
                      last_time=None if frame.empty else frame.time.max().isoformat(),
                      missing_minutes_policy='omit; no fill', time_interval='[start,end)',
                      trade_id_scope='symbol + board + source-local calendar date',
                      size_unit=profile['size_unit'], price_unit=profile['price_unit'],
                      source_timezone=profile['source_timezone'], canonical_timezone='UTC')
            outputs = {'trades.parquet':frame}
            if request['kind'] in ('pair-depth', 'futures-depth'):
                outputs['obvwap.parquet'] = collect_quotes(provider, request, qa, seen_rows, seen_bytes)
            if request['kind'] == 'bars-1m':
                outputs['bars.parquet'] = bars_1m(frame)
                qa['bars'] = len(outputs['bars.parquet'])
        return publish(output, outputs, qa, manifest, budget)
    finally:
        provider.close()


def publish(output, outputs, qa, manifest, budget):
    # Stage all files before marking a dataset complete. Consumers require complete manifest.
    artifacts = {}
    for name, frame in outputs.items():
        temp = output/(name+'.tmp')
        frame.to_parquet(temp, index=False)
        artifacts[name] = {'sha256':sha256(temp),'bytes':temp.stat().st_size,
                           'rows':len(frame),'columns':{k:str(v) for k,v in frame.dtypes.items()}}
    if sum(v['bytes'] for v in artifacts.values()) > budget['max_bytes']:
        raise DataError('Parquet output byte budget exceeded')
    for name in artifacts:
        (output/(name+'.tmp')).replace(output/name)
    write_json(output/'quality.json', qa)
    manifest.update(status='complete', finished_at=datetime.now(timezone.utc).isoformat(),
                    artifacts=artifacts, quality_sha256=sha256(output/'quality.json'))
    write_json(output/'manifest.json', manifest)
    return manifest
