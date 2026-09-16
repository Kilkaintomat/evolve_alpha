"""Evaluate one fixed seed on the complete frozen TRAIN partition."""
import json, os, time
from pathlib import Path
from foundation.panel_loader import load_panel
from foundation.quality_monitor import evaluate_code
from foundation.robust_evaluation import score_factor

root=Path(__file__).resolve().parents[1]
t=time.perf_counter()
panel=load_panel("train",include_warmup=True)
code=(root/"src/seed_pools/alpha_448_hourly/seed_a101_001.py").read_text()
factor=evaluate_code(code,panel,timeout_seconds=120)
result=[]
for mode in ("membership","signal"):
    os.environ["ALPHA_ROBUST_MANIFEST"]=str(root/f"configs/value_{mode}.json")
    started=time.perf_counter()
    m=score_factor(panel,factor,{})
    row={"mode":mode,"seconds":time.perf_counter()-started,
         "metrics":{k:v for k,v in m.items() if k in ("fitness","rank_ic","ic","turnover_ann","net_pnl","sharpe","is_valid","coverage")}}
    assert "fitness" in m, m
    result.append(row)
    print(json.dumps(row),flush=True)
out={"seed":"seed_a101_001.py","seconds_total":time.perf_counter()-t,"results":result}
(root/"reports/value_evolution/fitness_smoke.json").write_text(json.dumps(out,indent=2))
