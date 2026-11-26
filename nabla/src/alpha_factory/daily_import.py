"""Explicit demo price adapter; does not claim an official daily close or complete feed."""
from datetime import datetime, timezone
from pathlib import Path
import shutil

import numpy as np
import pandas as pd

from .cli import read_json, resolve, sha256
from .daily_data import names, load, local_output, verify_version
from .data.cli import verify_dataset
from .data.common import write_json


def import_prices(sample, supplements, output, pairs, date, convention):
    sample, supplements, output = map(resolve, (sample, supplements, output))
    local_output(output)
    if output.exists():
        raise ValueError('Incoming dataset already exists')
    if convention != 'last-trade-calendar-day':
        raise ValueError('Unsupported price convention')
    filenames = names(pairs)
    verify_version(supplements,filenames)
    quality = verify_dataset(sample)['quality']
    request = read_json(sample/'request.json')
    if request['kind'] not in ('trades', 'bars-1m') or request['source'] not in ('grpc', 'clickhouse'):
        raise ValueError('Use normalized data fetch trades; arbitrary SQL needs its own adapter')
    if request['board'] != 'TQBR' or quality.get('price_unit') != 'RUB' or quality.get('source_timezone') != 'Europe/Moscow':
        raise ValueError('Demo daily adapter requires TQBR, RUB and Europe/Moscow')
    day = pd.Timestamp(date)
    if day.tzinfo is not None or day != day.normalize():
        raise ValueError('Supply a plain calendar date')
    start = day.tz_localize('Europe/Moscow')
    end = start + pd.DateOffset(days=1)
    if pd.Timestamp(request['start']) > start or pd.Timestamp(request['end']) < end:
        raise ValueError('Daily close requires a request covering the entire Moscow calendar day')
    if end > pd.Timestamp.now(tz='UTC'):
        raise ValueError('Cannot import an unfinished calendar day')
    source_files = [sample/name for name in ('request.json', 'manifest.json', 'quality.json', 'trades.parquet')]
    source_files += [supplements/name for name in filenames]
    if (supplements/'dataset.manifest.json').exists():
        source_files.append(supplements/'dataset.manifest.json')
    hashes = {str(p): sha256(p) for p in source_files}
    trades = pd.read_parquet(sample/'trades.parquet')
    times = pd.to_datetime(trades.time, utc=True)
    trades = trades.loc[(times >= start) & (times < end)].copy()
    if trades.empty or trades.board.ne('TQBR').any() or not np.isfinite(trades.price).all() or trades.price.le(0).any():
        raise ValueError('Missing or invalid daily trades')
    if trades.duplicated(['symbol', 'trade_id']).any():
        raise ValueError('Duplicate daily trade IDs')
    trades = trades.sort_values(['time', 'trade_id'], kind='stable')
    frames = {}; observations = []
    for symbol in sorted({s for pair in pairs for s in pair}):
        part = trades.loc[trades.symbol == symbol]
        if part.empty:
            raise ValueError('Missing trades for '+symbol)
        name = symbol.lower()+'.xlsx'
        reference, _ = load(supplements/name)
        row = reference.loc[reference.date == day].copy()
        if len(row) != 1:
            raise ValueError('Prepared split metadata missing for '+symbol+' on '+date)
        last = part.iloc[-1]
        row['price'] = float(last.price)
        frames[name] = row
        observations.append({'symbol':symbol,'date':date,'price':float(last.price),
                             'last_trade_time':str(last.time),'last_trade_id':int(last.trade_id),
                             'trades':len(part),'split_ratio':float(row.split_ratio.iloc[0])})
    for name in ('mcftrr.xlsx', 'ruonia-3.xlsx', 'dividends.feather'):
        frame, _ = load(supplements/name)
        if name == 'mcftrr.xlsx' and not frame.date.eq(day).any():
            raise ValueError('Prepared MCFTRR missing on requested date')
        if name == 'ruonia-3.xlsx' and (frame.date.min() >= day or frame.date.max() < day):
            raise ValueError('Prepared RUONIA does not bracket the requested date')
    if hashes != {p:sha256(p) for p in hashes}:
        raise ValueError('Inputs changed during price import')
    output.mkdir(parents=True, exist_ok=False)
    manifest = {'status':'running','schema':'paris-price-import-v1',
                'created_at':datetime.now(timezone.utc).isoformat(),'input_hashes':hashes,
                'sample_request':request,'source_quality':quality,'observations':observations,
                'price_convention':convention,'coverage_verified':False,
                'limitations':['Last observed trade is not an official close; entire-day request does not prove feed completeness',
                               'Prepared dividends/macros/split metadata are supplied separately; completeness not established'],
                'network_download_performed':False}
    write_json(output/'dataset.manifest.json',manifest)
    try:
        for name,frame in frames.items():
            frame.to_excel(output/name,index=False)
        for name in ('mcftrr.xlsx','ruonia-3.xlsx','dividends.feather'):
            shutil.copyfile(supplements/name,output/name)
        if hashes != {p:sha256(p) for p in hashes}:
            raise ValueError('Inputs changed during price import')
        manifest.update(status='complete',files={n:sha256(output/n) for n in filenames})
    except Exception as error:
        manifest.update(status='failed',error=str(error))
        write_json(output/'dataset.manifest.json',manifest)
        raise
    write_json(output/'dataset.manifest.json',manifest)
    return manifest
