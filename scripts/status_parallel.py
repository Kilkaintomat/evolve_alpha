#!/usr/bin/env python3
"""Read-only status and current actual LLM charges for the parallel experiment."""
import argparse
import json
import os
from pathlib import Path

import psutil
import redis

from alpha_pipeline.llm_cost import summarize

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--exp', type=int, required=True)
args = parser.parse_args()
exp = root/'experiments'/f'exp_{args.exp}'
meta_path = exp/'run_meta.json'
report = {'project': str(root), 'experiment': args.exp, 'launched': meta_path.exists()}
if meta_path.exists():
    meta = json.loads(meta_path.read_text())
    report['configuration'] = {k: meta.get(k) for k in [
        'epochs', 'model', 'executor_workers', 'max_in_flight', 'max_concurrent_dags',
        'cpu_affinity', 'factor_timeout_seconds', 'factor_memory_mb', 'started_at']}
    r = redis.Redis(host='127.0.0.1', port=meta['redis_port'], decode_responses=True,
                    socket_timeout=3, socket_connect_timeout=3)
    try:
        report['epoch_state'] = r.hgetall('alpha_factors:run_state')
        report['program_states'] = {state: r.scard('alpha_factors:status:'+state)
                                    for state in ['queued', 'running', 'done', 'discarded']}
    except redis.RedisError as exc:
        report['redis_error'] = type(exc).__name__
    pid_path = root/'experiments/logs'/f'exp{args.exp}_run.pid'
    if pid_path.exists():
        pid = int(pid_path.read_text())
        report['pid'] = pid
        report['process_alive'] = psutil.pid_exists(pid)
        if report['process_alive']:
            process = psutil.Process(pid)
            report['actual_cwd'] = process.cwd()
            report['actual_cpu_affinity'] = process.cpu_affinity()
            report['executor_processes'] = sum('--worker' in child.cmdline()
                for child in process.children(recursive=True) if child.is_running())
    report['checkpoints'] = [p.name for p in sorted((exp/'checkpoints').glob('epoch_*.json'))]
    finish = exp/'checkpoints/engine_finished.json'
    if finish.exists():
        report['engine_finished'] = json.loads(finish.read_text())
ledger = os.environ.get('ALPHA_LLM_COST_LEDGER', str(root/'reports/parallel'/f'exp{args.exp}_llm_usage.jsonl'))
report['cost'] = summarize(ledger)
print(json.dumps(report, indent=2))
