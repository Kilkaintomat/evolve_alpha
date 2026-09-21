"""Explicit CPCV plan/run/resume/status/report CLI; contract: AGENT_PLAN.md CPCV."""
from __future__ import annotations
import json
from math import comb
from . import grid, config as config_mod


def add_parser(sub):
    for command in ('cpcv-plan','cpcv-run','cpcv-resume','cpcv-status','cpcv-report'):
        p = sub.add_parser(command)
        p.add_argument('--run-id', required=command != 'cpcv-plan')
        if command in ('cpcv-plan','cpcv-run'):
            p.add_argument('--combiners', nargs='+', required=True, choices=['equal_rank','ic_blend'])
            p.add_argument('--scope', choices=['smoke','full'], required=True)
            p.add_argument('--confirm-full', action='store_true')
            p.add_argument('--n-groups', type=int)
            p.add_argument('--n-test-groups', type=int)


def cells_for(cfg,scope):
    cells = [c for c in grid.main_cells(cfg) if c['algorithm'] in cfg['execution_scope']['enabled_main_algorithms']]
    if scope == 'smoke':
        cells = [c for c in cells if c['algorithm']=='average' and c['representative']=='medoid' and c['k']==5]
    return cells


def plan(cfg,methods,cells):
    s=cfg['cpcv']; n,k=s['n_groups'],s['n_test_groups']
    if not 1 <= k < n:
        raise ValueError('require 1 <= k < N')
    splits=comb(n,k)
    partitions = {(c['algorithm'],c['k']) for c in cells}
    starts=sum(max(1,len(cfg['methods'][a]['seeds'])) for a,k in partitions)
    return dict(N=n,k=k,splits=splits,phi=comb(n-1,k-1),theta=1-k/n,
                combiners=list(methods),partition_configurations=len(partitions),
                representative_configurations=len(cells),expected_adapter_fits=splits*len(cells)*len(methods),
                expected_partition_ensembles=splits*len(partitions),expected_clustering_starts=splits*starts,
                embargo_bars=s['embargo_bars'],label_horizon_bars=s['label_horizon_bars'],
                start=s['start'],end=s['end'],grouping=s['grouping'])


def dispatch(args,cfg):
    if args.command in ('cpcv-plan','cpcv-run'):
        cfg=json.loads(json.dumps(cfg))
        for arg,key in [('n_groups','n_groups'),('n_test_groups','n_test_groups')]:
            if getattr(args,arg) is not None:
                cfg['cpcv'][key]=getattr(args,arg)
        errors=config_mod.validate_config(cfg)
        if errors:
            raise ValueError('; '.join(errors))
        cells=cells_for(cfg,args.scope)
        methods=args.combiners
        print(json.dumps(plan(cfg,methods,cells),indent=2))
        if args.command=='cpcv-plan':
            return 0
        if args.scope=='full' and not args.confirm_full:
            raise ValueError('full run requires explicit --confirm-full')
    from . import cpcv_runner as runner
    from .cpcv_adapters import register_builtins
    register_builtins()
    root=runner.run_root(args.run_id)
    if args.command=='cpcv-status':
        print(json.dumps(runner.status(root),indent=2)); return 0
    if args.command=='cpcv-report':
        print(json.dumps(runner.report(root),indent=2)); return 0
    if args.command=='cpcv-resume':
        old=runner.read_json(root/'run_manifest.json')
        # CLI geometry overrides are recoverable, unrelated config changes are not.
        current=json.loads(json.dumps(cfg))
        for key in ('n_groups','n_test_groups'):
            current['cpcv'][key]=old['config']['cpcv'][key]
        if current!=old['config']:
            raise ValueError('incompatible current config; resume refused')
        cfg=current; cells=old['cells']; methods=list(old['methods'])
    from .orchestrator import validate_environment
    validate_environment(cfg)
    from .cpcv_data import load_history
    fold,t1,hashes,panel=load_history(cfg)
    runner.run(cfg,fold,t1,methods=methods,cells=cells,run_id=args.run_id,input_hashes=hashes,panel=panel)
    print(json.dumps(runner.status(root),indent=2))
    return 0
