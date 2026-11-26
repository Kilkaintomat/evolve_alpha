"""Assemble bounded OHLCV slices; a cache-only job never opens a connection."""
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import pandas as pd

from alpha_factory.cli import sha256
from .common import DataError, timestamp
from .local_bars import profile_scope
from .core import bars_1m, check_budget, chunks, empty_trades, over_budget

COLUMNS = ['symbol', 'board', 'bar_start', 'bar_end', 'open', 'high', 'low', 'close', 'volume']


def units(source, profile):
    if source == 'grpc':
        size = profile.get('aggregate_volume_unit') or 'unverified_value_in_units'
    elif profile.get('candles_table'):
        size = profile.get('candle_volume_unit') or 'unverified_candle_quantity'
    else:
        size = profile['size_unit']
    return profile['price_unit'], size


def collect(request, profile, factory):
    gaps = [p for p in request['slices'] if 'dataset' not in p]
    if gaps:
        scope = profile_scope(profile)
        if any(piece.get('profile_scope') != scope for piece in gaps):
            raise DataError('Candle source profile changed since planning; rebuild the fetch plan')
        remote_units = units(request['source'], profile)
        if any(tuple(piece['units']) != remote_units for piece in request['slices'] if 'dataset' in piece):
            raise DataError('Cached and remote volume units differ; check source profile')
    frames, remote, source, measure = [], None, None, None
    rows = memory = 0
    with ExitStack() as stack:
        for piece in request['slices']:
            symbol = piece['symbol']
            start, end = timestamp(piece['start']), timestamp(piece['end'])
            for lo, hi in chunks(start, end, request['chunk_minutes']):
                if 'dataset' in piece:
                    directory = Path(piece['dataset'])
                    path = directory / piece['artifact']
                    raw = piece['artifact'] == 'trades.parquet'
                    clock = 'time' if raw else 'bar_start'
                    frame = pd.read_parquet(path, columns=None if raw else COLUMNS, filters=[
                        ('symbol', '=', symbol), (clock, '>=', lo), (clock, '<', hi)])
                    if raw:
                        check_budget(frame, request['budget'])
                        frame = bars_1m(frame)
                    if hi == end and sha256(path) != piece['sha256']:
                        raise DataError('Cached bars changed since planning')
                    current = tuple(piece['units'])
                    source = source or piece['source']
                else:
                    if remote is None:
                        remote = factory(request['source'], profile, request['budget'])
                        stack.callback(remote.close)
                        remote.provenance.update(profile_scope=profile_scope(profile),
                                                 logical_scope=profile_scope(profile, include_endpoint=False))
                    current = units(request['source'], profile)
                    frame = remote.candles(symbol, request['board'], lo, hi)
                    source = remote.provenance
                if measure is not None and current != measure:
                    raise DataError('Candle units differ across inputs')
                measure = current
                if not frame.empty:
                    frame = frame[COLUMNS].copy()
                    prices = frame[['open', 'high', 'low', 'close']].astype(float)
                    volume = pd.to_numeric(frame.volume, errors='raise')
                    if (not frame.symbol.eq(symbol).all() or not frame.board.eq(request['board']).all()
                            or not frame.bar_start.between(lo, hi, inclusive='left').all()
                            or not frame.bar_start.eq(frame.bar_start.dt.floor('min')).all()
                            or not (frame.bar_end-frame.bar_start).eq(pd.Timedelta(minutes=1)).all()
                            or frame.bar_start.duplicated().any() or not np.isfinite(prices).all().all()
                            or not np.isfinite(volume).all() or volume.lt(0).any() or prices.le(0).any().any()
                            or not prices.high.eq(prices.max(axis=1)).all() or not prices.low.eq(prices.min(axis=1)).all()):
                        raise DataError('Invalid minute OHLCV slice')
                    frame[prices.columns] = prices
                    frame['volume'] = volume
                    rows += len(frame)
                    memory += int(frame.memory_usage(index=True, deep=True).sum())
                    exceeded = over_budget(rows, memory, request['budget'])
                    if exceeded:
                        raise DataError(exceeded)
                    frames.append(frame)
    bars = pd.concat(frames, ignore_index=True).sort_values(['symbol','bar_start']) if frames else bars_1m(empty_trades())[COLUMNS]
    check_budget(bars, request['budget'])
    qa = dict(coverage_verified=False, price_unit=measure[0], size_unit=measure[1], bars=len(bars),
              rows=len(bars), missing_minutes_policy='omit; no fill', time_interval='[start,end)')
    return bars, qa, source
