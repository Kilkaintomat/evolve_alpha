"""Daily input management and sequential, comparable local candidate experiments."""
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
import uuid
from urllib.parse import quote

from .cli import ROOT,read_json,write_json,resolve,sha256


def register(sub):
    data=sub.add_parser('dataset',help='Inspect/update the original Paris Alpha daily input contract')
    commands=data.add_subparsers(dest='dataset_command',required=True)
    inspect=commands.add_parser('inspect'); update=commands.add_parser('update')
    for p in (inspect,update):
        p.add_argument('--data-root',default='data/paris-alpha')
        p.add_argument('--pairs',nargs='+',default=['CHMF:NLMK'])
    inspect.add_argument('--start');inspect.add_argument('--end')
    update.add_argument('--incoming',required=True,help='Complete compatible file set; no inferred missing events')
    update.add_argument('--output',required=True);update.add_argument('--allow-revisions',action='store_true')
    update.add_argument('--revision-note',default='')
    volume=commands.add_parser('volume-from-minutes')
    volume.add_argument('--candle-root',default='data/pairs-minute/candles')
    volume.add_argument('--pairs',nargs='+',default=['CHMF:NLMK'])
    volume.add_argument('--years',nargs='+',type=int,default=[2014,2015])
    volume.add_argument('--output',required=True)
    prices=commands.add_parser('import-prices',help='Create a daily incoming set from a complete calendar-day trade sample')
    prices.add_argument('--sample',required=True)
    prices.add_argument('--supplements',default='data/paris-alpha',help='Prepared macros/dividends and stock rows with explicit split ratios')
    prices.add_argument('--date',required=True)
    prices.add_argument('--pairs',nargs='+',default=['CHMF:NLMK'])
    prices.add_argument('--price-convention',required=True,choices=['last-trade-calendar-day'])
    prices.add_argument('--output',required=True)
    series=sub.add_parser('series',help='Run baseline and daily candidates sequentially with fixed evaluator/inputs')
    series.add_argument('--config',required=True);series.add_argument('--output')


def compare(directory,runs):
    """Reject incompatible inputs, evaluator/settings or timestamps before ranking."""
    import pandas as pd
    directory=Path(directory).resolve()
    runs=[Path(path).resolve() for path in runs]
    if len(runs)<2 or len(set(runs))!=len(runs):
        raise ValueError('Comparison requires at least two distinct runs, baseline first')
    manifests=[read_json(path/'manifest.json') for path in runs]
    first=manifests[0]
    if first['request']['config'].get('candidate'):
        raise ValueError('First comparison run must be an unmodified baseline')
    for path,manifest in zip(runs,manifests):
        if manifest.get('status')!='complete':
            raise ValueError('Cannot compare failed or incomplete runs')
        for name in ('portfolio.csv','summary.json','performance.json'):
            if manifest.get('artifacts',{}).get(name)!=sha256(path/name):
                raise ValueError('Comparison artifact missing from manifest or modified: '+name)
    summaries=[read_json(path/'summary.json') for path in runs]
    reference_dates=pd.read_csv(runs[0]/'portfolio.csv',usecols=['date']).date.tolist()
    for path,m,s in zip(runs,manifests,summaries):
        if (m['status']!='complete' or m['inputs']!=first['inputs']
                or m['source_manifest']!=first['source_manifest']
                or m['adapter_hashes']!=first['adapter_hashes']
                or m['dependencies']!=first['dependencies']
                or m['request']['strategy_type']!=first['request']['strategy_type']):
            raise ValueError('Cannot compare different inputs/evaluator versions or failed runs')
        if s['settings']!=summaries[0]['settings'] or pd.read_csv(path/'portfolio.csv',usecols=['date']).date.tolist()!=reference_dates:
            raise ValueError('Cannot compare different execution settings or dates')
        for key in ('pairs','start_date','end_date','trials'):
            if m['request']['config'][key]!=first['request']['config'][key]:raise ValueError('Comparison config mismatch')
    rows=[]
    for path in runs:
        p=read_json(path/'performance.json')
        rows.append({'variant':p['variant'],'capital_return':p['capital_return'],'cagr':p['cagr'],
                     'max_drawdown':p['max_drawdown'],'calmar':p['calmar'],'sharpe':p['sharpe_excess_ruonia'],
                     'commission_total':p['commission_total'],
                     'run':Path(os.path.relpath(path,directory)).as_posix()})
    for row in rows:row['return_delta_vs_baseline']=row['capital_return']-rows[0]['capital_return']
    pd.DataFrame(rows).to_csv(directory/'comparison.csv',index=False)
    write_json(directory/'comparison.json',rows)
    table=['# Сравнение локальных вариантов','',
           'Одинаковые входы, даты, trials и исходный evaluator. Исследовательская серия, не holdout.',
           'Все исходы сохранены; отсутствие улучшения — допустимый результат.','',
           '| Вариант | Capital return | Δ baseline | Max DD | Sharpe | Отчёт |','|---|---:|---:|---:|---:|---|']
    def fmt(v):return 'N/A' if v is None else f'{v:.6f}'
    for row in rows:
        report_url=quote(row['run']+'/report.md',safe='/')
        table.append(f"| {row['variant']} | {fmt(row['capital_return'])} | {fmt(row['return_delta_vs_baseline'])} | {fmt(row['max_drawdown'])} | {fmt(row['sharpe'])} | [report]({report_url}) |")
    (directory/'report.md').write_text('\n'.join(table)+'\n')
    return rows


def run_series(args):
    config=read_json(resolve(args.config));base=read_json(resolve(config['base_config']))
    variants=config['variants']
    if not variants or variants[0].get('candidate') or variants[0]['id']!='baseline':raise ValueError('First variant must be the unmodified baseline')
    ids=[v['id'] for v in variants]
    if len(set(ids))!=len(ids) or any(not i or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in i) for i in ids):raise ValueError('Invalid/duplicate variant IDs')
    now=datetime.now(timezone.utc)
    output=resolve(args.output or f'artifacts/series/{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}')
    output.mkdir(parents=True,exist_ok=False)
    manifest={'status':'running','base_config':base,'series_config':config,'runs':[]}
    write_json(output/'manifest.json',manifest)
    runs=[];failed=False
    for variant in variants:
        settings=dict(base,variant_id=variant['id'])
        settings.pop('candidate',None);settings.pop('candidate_parameters',None)
        if variant.get('candidate'):
            settings.update(candidate=variant['candidate'],candidate_parameters=variant.get('parameters',{}))
        local_config=output/(variant['id']+'.json');write_json(local_config,settings)
        path=output/variant['id']
        result=subprocess.run([sys.executable,str(ROOT/'scripts/af.py'),'run','paris-baseline','--config',str(local_config),'--output',str(path)],cwd=ROOT)
        manifest['runs'].append({'variant':variant['id'],'returncode':result.returncode,'path':path.name})
        failed=failed or bool(result.returncode);runs.append(path)
        write_json(output/'manifest.json',manifest)
    try:
        if failed:raise ValueError('At least one run failed; all run artifacts preserved, comparison not produced')
        compare(output,runs)
        manifest['status']='complete'
    except Exception as error:
        manifest.update(status='failed',error=str(error))
    write_json(output/'manifest.json',manifest)
    print(f"Series {manifest['status']}: {output}")
    return 0 if manifest['status']=='complete' else 1


def run(args):
    if args.command=='series':return run_series(args)
    from . import daily_data
    pairs=[p.split(':') for p in args.pairs]
    if args.dataset_command=='inspect':result=daily_data.inspect(args.data_root,pairs,args.start,args.end)
    elif args.dataset_command=='update':result=daily_data.update(args.data_root,args.incoming,args.output,pairs,args.allow_revisions,args.revision_note)
    elif args.dataset_command=='import-prices':
        from .daily_import import import_prices
        result=import_prices(args.sample,args.supplements,args.output,pairs,args.date,args.price_convention)
    else:result=daily_data.build_volume(args.candle_root,args.output,pairs,args.years)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0
