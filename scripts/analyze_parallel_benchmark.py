"""Require exact factor/metric equality before reporting a scaling improvement."""
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root/'reports/parallel'
labels = ['baseline_12_80', 'local_12_80', 'local_24_80', 'local_40_80', 'local_35_80']
if (out/'local_35_final_80.json').exists():
    labels.append('local_35_final_80')
reports = {label: json.loads((out/(label+'.json')).read_text()) for label in labels}
base = reports[labels[0]]


def equal(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return a == b


rows = []
for label, report in reports.items():
    assert len(report['results']) == 80, label
    assert not report['profiled'], label
    for a, b in zip(base['results'], report['results']):
        assert 'error' not in b, (label, b)
        for key in ['case', 'index', 'factor_sha256', 'metrics']:
            assert equal(a[key], b[key]), (label, b['index'], key)
    rows.append({'label': label, **{k: report[k] for k in [
        'dags', 'workers', 'seconds', 'cases_per_hour', 'mean_cpu_cores',
        'sampled_peak_rss_gb', 'parent_cpu_seconds', 'worker_cpu_seconds']},
        'speedup_vs_original_12': base['seconds']/report['seconds']})
result = {'exact_factor_and_metric_equality': True, 'cases_per_configuration': 80,
          'unique_formulas': 8, 'llm_included': False, 'partition': 'TRAIN',
          'background_workload': 'Existing exp34 remains running throughout',
          'measurements': rows}
(out/'scaling_equivalence.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
