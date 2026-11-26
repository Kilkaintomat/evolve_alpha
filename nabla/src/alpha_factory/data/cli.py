"""CLI request validation and isolated execution of data providers."""
from datetime import datetime, timezone
import json
import math
import os
import contextlib
from pathlib import Path
import subprocess
import sys
import uuid
from zoneinfo import ZoneInfo

from alpha_factory.cli import ROOT, read_json, resolve, sha256
from .common import DataError, timestamp, write_json

# Market section and OBVWAP bucket size from the three source recipes.
DEPTH_MARKETS = {'pair-depth': ('STOCKS', 1), 'fx-depth': ('FX', 5),
                 'futures-depth': ('DERIVATIVES', 30)}


def register(sub):
    data = sub.add_parser('data', help='Download and inspect local hypothesis datasets')
    commands = data.add_subparsers(dest='data_command', required=True)
    fetch = commands.add_parser('fetch', help='Reuse cached candles or fetch missing aggregates; raw trades on explicit request')
    fetch.add_argument('--source', required=True, choices=['grpc','clickhouse'])
    fetch.add_argument('--kind', choices=['trades', 'bars-1m', *DEPTH_MARKETS], default='bars-1m')
    fetch.add_argument('--with-trades', action='store_true', help='Explicitly fetch raw trades as well as minute bars')
    fetch.add_argument('--cache-root', action='append', help='Trusted directory of downloaded samples; repeatable')
    inventory = commands.add_parser('inventory', help='List data files and inspect prepared minute layers offline')
    inventory.add_argument('--root', action='append', help='Data directory; repeatable')
    inventory.add_argument('--limit', type=int, default=60, help='Maximum listed files and sample summaries')
    inventory.add_argument('--symbol', help='Inspect a symbol in prepared_1m_contract_v3')
    inventory.add_argument('--start')
    inventory.add_argument('--end')
    inventory.add_argument('--export-bars', help='New output for the observed slice of one prepared v3 layer')
    inventory.add_argument('--volume-unit', choices=['shares', 'lots'], help='Unit verified for this local layer')
    fetch.add_argument('--depths', nargs='+', type=int, help='Requested max_depth_share values for OBVWAP')
    fetch.add_argument('--symbols', nargs='+', required=True)
    fetch.add_argument('--board', help='Trading board (default TQBR for equity recipes)')
    fetch.add_argument('--start', required=True, help='Inclusive ISO time with UTC offset')
    fetch.add_argument('--end', required=True, help='Exclusive ISO time with UTC offset')
    fetch.add_argument('--chunk-minutes', type=int, default=30)
    fetch.add_argument('--max-days', type=float, default=1)
    sql = commands.add_parser('sql', help='Materialize a parameterized ClickHouse query')
    sql.set_defaults(source='clickhouse',kind='sql')
    sql.add_argument('--query', required=True, help='Local UTF-8 SQL file')
    sql.add_argument('--parameters', help='Local JSON object of query parameters')
    for command in (fetch, sql):
        command.add_argument('--profile-file', default='config/data.local.json')
        command.add_argument('--profile', help='Profile name; defaults to source')
        command.add_argument('--output', help='New dataset directory; default data/samples/<id>')
        command.add_argument('--dry-run', action='store_true', help='Validate and print request, no network')
        command.add_argument('--max-rows', type=int, default=100_000)
        command.add_argument('--max-bytes', type=int, default=64*1024*1024)
        command.add_argument('--max-rows-to-read', type=int, default=10_000_000)
        command.add_argument('--max-bytes-to-read', type=int, default=1024*1024*1024)
        command.add_argument('--max-memory-bytes', type=int, default=512*1024*1024)
        command.add_argument('--timeout-seconds', type=int, default=30, help='Per query/RPC timeout')
        command.add_argument('--job-timeout-seconds', type=int, default=120)
    inspect = commands.add_parser('inspect', help='Verify dataset files and show schema/QA')
    inspect.add_argument('dataset')


def profile_for(path, name, source):
    profiles = read_json(path)
    if name not in profiles:
        raise DataError('Profile not found; copy config/data.example.json to config/data.local.json')
    profile = profiles[name]
    if profile.get('source') != source:
        raise DataError('Profile source does not match requested provider')
    required = ['source_timezone','size_unit','price_unit','database','host_env']
    required += (['ca_cert','client_cert','client_cert_key'] if source == 'grpc' else
                 ['username_env','password_env','port','secure','price_multiplier'])
    if any(key not in profile or profile[key] is None or profile[key] == '' for key in required):
        raise DataError('Profile lacks required fields; see config/data.example.json')
    ZoneInfo(profile['source_timezone'])
    if source == 'grpc' and 'sdk_root' in profile and (
            not isinstance(profile['sdk_root'], str) or not profile['sdk_root'].strip()):
        raise DataError('sdk_root must be a path; omit the field to use the bundled GetTrades protocol')
    if source == 'grpc' and profile['database'] not in ('STOCKS','FX','DERIVATIVES'):
        raise DataError('Unsupported MDH database')
    if source == 'clickhouse':
        if type(profile['secure']) is not bool or type(profile['port']) is not int:
            raise DataError('secure must be a boolean and port an integer')
        mode = profile.get('readonly', 1)
        if type(mode) is not int or mode not in (1, 2):
            raise DataError('ClickHouse readonly must be 1 or 2')
        multiplier = float(profile['price_multiplier'])
        if not math.isfinite(multiplier) or multiplier <= 0:
            raise DataError('price_multiplier must be positive and finite')
    return profile


def make_request(args):
    budget = {key:getattr(args,key) for key in (
        'max_rows','max_bytes','max_rows_to_read','max_bytes_to_read','max_memory_bytes',
        'timeout_seconds','job_timeout_seconds')}
    if any(value <= 0 for value in budget.values()):
        raise DataError('All resource budgets must be positive')
    request = {'schema_version':1, 'source':args.source,'kind':args.kind,
               'profile':args.profile or args.source,'budget':budget}
    if args.kind == 'sql':
        request['sql'] = resolve(args.query).read_text(encoding='utf-8')
        request['parameters'] = read_json(resolve(args.parameters)) if args.parameters else {}
        if not request['sql'].strip() or not isinstance(request['parameters'], dict):
            raise DataError('SQL must be nonempty and parameters must be a JSON object')
    else:
        start, end = timestamp(args.start), timestamp(args.end)
        if not math.isfinite(args.max_days) or args.max_days <= 0 or not 0 < (end-start).total_seconds() <= args.max_days*86400:
            raise DataError('Request must have start < end and fit --max-days')
        if not 1 <= args.chunk_minutes <= 1440:
            raise DataError('chunk-minutes must be in 1..1440')
        if (args.kind == 'bars-1m' or args.kind in DEPTH_MARKETS) and any(t.second or t.microsecond for t in (start,end)):
            raise DataError('Minute-bar requests must start/end at full minute boundaries')
        if not 1 <= len(args.symbols) <= 20 or len(set(args.symbols)) != len(args.symbols):
            raise DataError('Request must contain 1..20 distinct symbols')
        board = args.board
        if args.kind == 'futures-depth':
            if board:
                raise DataError('DERIVATIVES uses the contract symbol; omit --board')
            board = ''
        elif board is None and args.kind != 'fx-depth':
            board = 'TQBR'
        if (not board and args.kind != 'futures-depth') or any(not s or len(s)>64 for s in args.symbols):
            raise DataError('Provide instrument symbols and a trading board')
        if args.kind in DEPTH_MARKETS:
            market, minutes = DEPTH_MARKETS[args.kind]
            if args.source != 'grpc':
                raise DataError('OBVWAP requires --source grpc')
            if args.kind == 'pair-depth':
                if board != 'TQBR' or len(args.symbols) != 2:
                    raise DataError('pair-depth requires two distinct TQBR symbols')
            elif len(args.symbols) != 1:
                raise DataError('Specify exactly one FX instrument or futures contract')
            if not args.depths or len(set(args.depths)) != len(args.depths) or any(
                    d < 1 or d > 2**31 - 1 for d in args.depths):
                raise DataError('Provide distinct positive int32 --depths for OBVWAP')
            if start.minute % minutes or end.minute % minutes or args.chunk_minutes % minutes:
                raise DataError(f'UTC boundaries and --chunk-minutes must align to {minutes}-minute buckets')
            request.update(depths=args.depths, database=market,
                           bucket_interval=60 if minutes == 1 else minutes,
                           units='second' if minutes == 1 else 'minute')
        elif getattr(args, 'depths', None):
            raise DataError('--depths applies to OBVWAP requests only')
        request.update(symbols=args.symbols,board=board,start=start.isoformat(),end=end.isoformat(),
                       chunk_minutes=args.chunk_minutes,max_days=args.max_days)
    return request


def mark_failed(output, message, category='failed'):
    output = Path(output)
    manifest = {}
    with contextlib.suppress(OSError, ValueError):
        manifest = read_json(output/'manifest.json')
    manifest.update(status='failed',error=message,error_category=category,
                    finished_at=datetime.now(timezone.utc).isoformat())
    manifest.pop('artifacts',None)
    # These names belong to this newly created request directory only.
    for name in ('result.parquet','trades.parquet','bars.parquet','obvwap.parquet'):
        for suffix in ('','.tmp'):
            (output/(name+suffix)).unlink(missing_ok=True)
    write_json(output/'manifest.json',manifest)


def verify_dataset(directory):
    directory = resolve(directory)
    manifest = read_json(directory/'manifest.json')
    if manifest.get('status') != 'complete':
        raise DataError('Dataset is not complete; inspect manifest.json for failure details')
    for name, item in manifest['artifacts'].items():
        if Path(name).name != name or sha256(directory/name) != item['sha256']:
            raise DataError('Dataset hash mismatch')
    if sha256(directory/'request.json') != manifest['request_sha256'] or sha256(directory/'quality.json') != manifest['quality_sha256']:
        raise DataError('Dataset metadata hash mismatch')
    kind = read_json(directory/'request.json').get('kind')
    expected = {'candles-1m':{'bars.parquet'}, 'trades':{'trades.parquet'}, 'bars-1m':{'trades.parquet','bars.parquet'}, 'sql':{'result.parquet'},
                'pair-depth':{'trades.parquet','obvwap.parquet'},
                'fx-depth':{'obvwap.parquet'}, 'futures-depth':{'trades.parquet','obvwap.parquet'}}
    if kind not in expected or not expected[kind] <= set(manifest['artifacts']):
        raise DataError('Dataset manifest lacks required artifacts for request kind')
    return {'artifacts':manifest['artifacts'],'quality':read_json(directory/'quality.json')}


def inspect_dataset(directory):
    print(json.dumps(verify_dataset(directory),ensure_ascii=False,indent=2))
    return 0


def estimate_scope(request):
    """Describe the requested window without predicting row or byte counts."""
    if request['kind'] == 'sql':
        return None
    start, end = timestamp(request['start']), timestamp(request['end'])
    days = (end - start).total_seconds() / 86400
    return {'calendar_days': round(days, 2), 'symbols': len(request['symbols']),
            'note': ('cost depends on traded volume; chunk size does not change the total budget')}


def run(args):
    if args.data_command == 'inspect':
        return inspect_dataset(args.dataset)
    if args.data_command == 'inventory':
        from .local_bars import show_inventory
        return show_inventory(args)
    request = make_request(args)
    if getattr(args, 'with_trades', False) and args.kind != 'bars-1m':
        raise DataError('--with-trades applies only to bars-1m')
    compact = args.kind == 'bars-1m' and not args.with_trades
    profile_path = resolve(args.profile_file)
    profile = None
    if not compact or profile_path.is_file():
        profile = profile_for(profile_path,request['profile'],request['source'])
    if compact:
        from .local_bars import configured_roots, plan
        request['kind'] = 'candles-1m'
        roots = args.cache_root or [ROOT/'data', ROOT/'workspaces', *configured_roots()]
        request['slices'] = plan(request, roots, profile, trust_legacy=bool(args.cache_root))
        gaps = any('dataset' not in p for p in request['slices'])
        if gaps and profile is None and not args.dry_run:
            raise DataError('Missing candle intervals require a configured source profile; see --dry-run')
    if args.kind in DEPTH_MARKETS and profile['database'] != request['database']:
        raise DataError(f"{args.kind} requires a {request['database']} profile")
    if profile and args.source == 'clickhouse' and args.kind != 'sql':
        from .providers import identifier
        identifier(profile.get('table'))
    if args.dry_run:
        print(json.dumps(request,ensure_ascii=False,indent=2))
        scope = estimate_scope(request)
        if scope:
            print(f"\nScope: {scope['calendar_days']} calendar day(s) x {scope['symbols']} symbol(s); "
                  f"{scope['note']}. Budget: --max-rows {request['budget']['max_rows']}, "
                  f"--max-bytes {request['budget']['max_bytes']}.", file=sys.stderr)
        return 0
    now = datetime.now(timezone.utc)
    output = resolve(args.output or f'data/samples/{args.source}-{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}')
    if output.is_relative_to(ROOT) and not any(output.is_relative_to(ROOT/name) for name in ('data','.local','artifacts','workspaces')):
        raise DataError('Use an ignored data/, artifacts/, workspaces/ or .local/ output directory')
    output.mkdir(parents=True,exist_ok=False)
    write_json(output/'request.json',request)
    write_json(output/'manifest.json',{'status':'running','request_sha256':sha256(output/'request.json')})
    print(f'Downloading {args.source}; dataset: {output}',flush=True)
    env = dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONDONTWRITEBYTECODE='1')
    try:
        result = subprocess.run([sys.executable,'-m','alpha_factory.data.worker',str(output),str(profile_path)],
            cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            timeout=request['budget']['job_timeout_seconds'])
    except subprocess.TimeoutExpired:
        mark_failed(output,'Job timeout; narrow request or increase explicit time budget','timeout')
        result = None
    except KeyboardInterrupt:
        mark_failed(output,'Interrupted by user','cancelled')
        print('Cancelled; dataset marked failed',file=sys.stderr)
        return 130
    if result is None or result.returncode:
        manifest = read_json(output/'manifest.json')
        if manifest.get('status') != 'failed':
            mark_failed(output,'Worker exited unexpectedly','worker_exit')
        print('FAILED: '+read_json(output/'manifest.json')['error'],file=sys.stderr)
        return 1
    return inspect_dataset(output)
