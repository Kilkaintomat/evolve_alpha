"""Plan disjoint half-open candle slices from completed local requests."""
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from alpha_factory.cli import ROOT, read_json, resolve
from .common import DataError, timestamp

BAR_KINDS = ('bars-1m', 'candles-1m')


def profile_scope(profile, *, include_endpoint=True):
    """Logical origin and candle semantics. Keep credentials and addresses out of manifests."""
    keys = ('source','database','table','source_timezone','host_env','host','port','secure',
            'price_multiplier','price_unit','size_unit','aggregate_volume_unit','volume_period_end','bucket_time',
            'candles_table','candle_columns','candle_price_multiplier','candle_volume_unit')
    binding = {key:profile.get(key) for key in keys}
    if include_endpoint:
        binding['endpoint'] = os.environ.get(profile.get('host_env') or '') or profile.get('host')
    value = json.dumps(binding, sort_keys=True)
    return hashlib.sha256(value.encode()).hexdigest()


def configured_roots():
    path = ROOT / 'config/local.json'
    config = read_json(path) if path.is_file() else {}
    roots = list(config.get('data_roots', []))
    research = config.get('sources', {}).get('alpha_research', {}).get('path')
    if research:
        roots.append(resolve(research) / 'data/prepared_1m_contract_v3')
    return roots


def inventory(roots):
    """List data files without reading market rows or contacting a provider."""
    files = []
    for root in sorted(set(map(resolve, roots))):
        if not root.is_dir():
            continue
        for p in sorted(root.rglob('*')):
            if p.suffix.lower() in {'.csv', '.parquet', '.xlsx', '.feather', '.arrow', '.npz'} and p.is_file():
                files.append(str(p))
    return sorted(set(files))


@dataclass
class CachedInterval:
    start: datetime
    end: datetime
    dataset: str
    symbols: list
    sha256: str
    units: tuple
    origin: tuple
    artifact: str
    source: dict


def plan(request, roots, profile=None, *, trust_legacy=False):
    from .cli import verify_dataset
    from .bars import units

    candidates = []
    start, end = map(timestamp, (request['start'], request['end']))
    for root in set(map(resolve, roots)):
        if not root.is_dir():
            continue
        for request_path in root.rglob('request.json'):
            directory = request_path.parent
            if not all((directory / f).is_file() for f in ('request.json', 'manifest.json', 'quality.json')):
                continue
            old = read_json(directory / 'request.json')
            if (old.get('kind') not in (*BAR_KINDS, 'trades') or old.get('source') != request['source']
                    or old.get('profile') != request['profile'] or old.get('board') != request['board']
                    or not set(old['symbols']).intersection(request['symbols'])):
                continue
            lo, hi = max(start, timestamp(old['start'])), min(end, timestamp(old['end']))
            artifact = 'trades.parquet' if old['kind'] == 'trades' else 'bars.parquet'
            if lo.second or lo.microsecond:
                lo = lo.replace(second=0, microsecond=0) + timedelta(minutes=1)
            hi = hi.replace(second=0, microsecond=0)
            if lo >= hi:
                continue
            manifest = read_json(directory / 'manifest.json')
            if manifest.get('status') != 'complete':
                continue
            source = manifest['source']
            scope = source.get('profile_scope')
            if not scope and not trust_legacy:
                continue
            if profile and scope and profile_scope(profile) != scope:
                endpoint = os.environ.get(profile.get('host_env') or '') or profile.get('host')
                if endpoint or source.get('logical_scope') != profile_scope(profile, include_endpoint=False):
                    continue
            if profile and (source.get('database') != profile['database']
                            or (request['source'] == 'clickhouse' and
                                (source.get('table') != profile['table'] or
                                 source.get('price_multiplier') != float(profile['price_multiplier'])))):
                continue
            qa = verify_dataset(directory)['quality']
            pair = (qa['price_unit'], qa['size_unit'])
            if profile and pair != units(request['source'], profile):
                # Older trade-derived samples carry the unit from GetTrades, independently
                # of whether units for the separate volume aggregate have been established.
                if old['kind'] == 'candles-1m' or pair != (profile['price_unit'], profile['size_unit']):
                    continue
            candidates.append(CachedInterval(lo, hi, str(directory), old['symbols'], manifest['artifacts'][artifact]['sha256'],
                               pair, (scope, source.get('database'), source.get('table'), source.get('price_multiplier')), artifact, source))
    # Consider every intersecting interval, including ones nested in a longer hit.
    if len({(item.units, item.origin) for item in candidates}) > 1:
        raise DataError('Incompatible cached sources or units; select a single --cache-root or profile')
    slices = []
    for symbol in request['symbols']:
        cursor = start
        matches = [x for x in candidates if symbol in x.symbols]
        while cursor < end:
            choices = [x for x in matches if x.start <= cursor < x.end]
            if choices:
                item = max(choices, key=lambda x: (x.artifact == 'bars.parquet', x.end, x.dataset))
                stop = item.end
                entry = dict(dataset=item.dataset, artifact=item.artifact, sha256=item.sha256,
                             units=item.units, source=item.source)
            else:
                stop = min((x.start for x in matches if cursor < x.start), default=end)
                entry = {'profile_scope': profile_scope(profile)} if profile is not None else {}
            slices.append(dict(symbol=symbol, start=cursor.isoformat(), end=stop.isoformat(), **entry))
            cursor = stop
    return slices


def show_inventory(args):
    import pandas as pd
    import pyarrow.parquet as pq

    roots = args.root or [ROOT/'data', ROOT/'workspaces', *configured_roots()]
    if args.limit < 1:
        raise DataError('--limit must be positive')
    if bool(args.start) != bool(args.end):
        raise DataError('Specify both --start and --end')
    start, end = (timestamp(args.start), timestamp(args.end)) if args.start else (None, None)
    if start and start >= end:
        raise DataError('Expected start < end')
    if args.export_bars and not (start and args.symbol):
        raise DataError('--export-bars requires --symbol, --start and --end')
    files = inventory(roots)
    datasets = []
    for directory in sorted({Path(f).parent for f in files}):
        if not (directory/'request.json').is_file() or not (directory/'manifest.json').is_file():
            continue
        request = read_json(directory/'request.json')
        if 'kind' not in request or (args.symbol and args.symbol not in request.get('symbols', [])):
            continue
        datasets.append(dict(path=str(directory), status=read_json(directory/'manifest.json').get('status'),
                             **{k:request.get(k) for k in ('kind','source','symbols','board','start','end')}))
    layers = []
    for filename in files:
        path = Path(filename)
        if not path.name.endswith('_1m_bars.parquet') or not (path.parent/'dataset_metadata.json').is_file():
            continue
        symbol = path.name.removesuffix('_1m_bars.parquet')
        if args.symbol and symbol != args.symbol:
            continue
        meta = read_json(path.parent/'dataset_metadata.json')
        if (meta.get('dataset_name') != 'moex_50_tqbr_observed_1m_contract_v3'
                or meta.get('timestamp_policy') != 'exchange_local_timezone_naive'):
            continue
        info = dict(path=filename, symbol=symbol, timezone=meta['timezone'], board=meta['source_session_filter'],
                    grain=meta['interval'], columns=pq.ParquetFile(path).schema_arrow.names)
        if start:
            lo, hi = [pd.Timestamp(t).tz_convert(meta['timezone']).tz_localize(None) for t in (start,end)]
            data = pd.read_parquet(path, columns=['bar_start'], filters=[('symbol','=',symbol),
                ('trd_session_id','=',info['board']), ('bar_start','>=',lo), ('bar_start','<',hi)])
            seen = pd.DatetimeIndex(data.bar_start)
            info.update(observed_bars=len(seen), duplicate_starts=int(seen.duplicated().sum()),
                        first_observed=str(seen.min()) if len(seen) else None,
                        last_observed=str(seen.max()) if len(seen) else None,
                        absent_calendar_minutes=len(pd.date_range(lo,hi,freq='min',inclusive='left').difference(seen)))
        layers.append(info)
    standalone = []
    if args.symbol and start:
        for filename in files:
            path = Path(filename)
            if path.suffix != '.parquet' or (path.parent/'manifest.json').exists():
                continue
            try:
                schema = pq.ParquetFile(path).schema_arrow
            except (OSError, ValueError):
                continue
            if not {'symbol','board','bar_start','bar_end','close','volume'} <= set(schema.names):
                continue
            dtype = schema.field('bar_start').type
            if not getattr(dtype, 'tz', None):
                continue
            lo, hi = [pd.Timestamp(t).tz_convert(dtype.tz).as_unit(dtype.unit) for t in (start, end)]
            seen = pd.read_parquet(path, columns=['board','bar_start'],
                                   filters=[('symbol','=',args.symbol),('bar_start','>=',lo),('bar_start','<',hi)])
            if not seen.empty:
                standalone.append(dict(path=filename, observed_rows=len(seen), boards=sorted(set(seen.board)),
                                       first_observed=seen.bar_start.min().isoformat(),
                                       last_observed=seen.bar_start.max().isoformat(), units='unverified'))
    if args.export_bars:
        if len(layers) != 1 or not layers[0].get('observed_bars'):
            raise DataError('Select one prepared layer with observed bars using --root')
        export_layer(layers[0], args, start, end)
    selected = [f for f in files if not args.symbol or args.symbol.casefold() in f.casefold()]
    print(json.dumps(dict(file_count=len(selected), files=selected[:args.limit], datasets=datasets[:args.limit],
                          dataset_count=len(datasets), prepared_layers=layers, standalone_bars=standalone[:args.limit]), ensure_ascii=False, indent=2))
    return 0

def export_layer(layer, args, start, end):
    import pandas as pd
    from alpha_factory.cli import sha256
    from .cli import mark_failed
    from .common import write_json
    from .core import publish, provenance
    from .bars import COLUMNS

    if layer['duplicate_starts'] or layer['board'] != 'TQBR' or layer['grain'] != '1m':
        raise DataError('Incompatible prepared minute layer')
    if (end-start).total_seconds() > 86400 or any(t.second or t.microsecond for t in (start,end)):
        raise DataError('Local export expects minute boundaries within one day')
    path = Path(layer['path'])
    output = resolve(args.export_bars)
    if output.is_relative_to(ROOT) and not any(output.is_relative_to(ROOT/name) for name in ('data','.local','artifacts','workspaces')):
        raise DataError('Use an ignored directory for local data')
    output.mkdir(parents=True, exist_ok=False)
    try:
        metadata = path.parent / 'dataset_metadata.json'
        inputs = {str(p): sha256(p) for p in (path, metadata)}
        lo, hi = [pd.Timestamp(t).tz_convert(layer['timezone']).tz_localize(None) for t in (start, end)]
        bars = pd.read_parquet(path, columns=[c if c != 'board' else 'trd_session_id' for c in COLUMNS],
                               filters=[('symbol','=',args.symbol), ('trd_session_id','=','TQBR'),
                                        ('bar_start','>=',lo), ('bar_start','<',hi)]).rename(columns={'trd_session_id':'board'})
        for col in ('bar_start','bar_end'):
            bars[col] = bars[col].dt.tz_localize(layer['timezone']).dt.tz_convert('UTC')
        if not (bars.bar_end-bars.bar_start).eq(pd.Timedelta(minutes=1)).all():
            raise DataError('Expected one-minute bars')
        if inputs != {str(p): sha256(p) for p in (path, metadata)}:
            raise DataError('Prepared layer changed during export')
        req = dict(kind='candles-1m', source='prepared-v3', profile='local', board='TQBR', symbols=[args.symbol],
                   start=start.isoformat(), end=end.isoformat(), inputs=inputs)
        write_json(output/'request.json',req)
        manifest = dict(source={'provider':'prepared-v3'}, request_sha256=sha256(output/'request.json'), **provenance())
        quality = dict(bars=len(bars), observed_only=True, coverage_verified=False,
                       price_unit='RUB', size_unit=args.volume_unit or 'unverified_source_quantity')
        publish(output, {'bars.parquet':bars}, quality, manifest, {'max_bytes':64*1024*1024})
    except Exception:
        mark_failed(output, 'Local candle export failed')
        raise
