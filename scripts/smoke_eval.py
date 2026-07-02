"""No-LLM smoke test: run every seed factor through entrypoint + validate and print the metrics.

Proves the fitness seam end to end (context -> factor -> residual IC -> long-short Sharpe) on the
real panel without spending any LLM budget. Run with the project venv and PYTHONPATH=src.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

# resolve `from helper import *` like the engine does (problem.dir on sys.path)
sys.path.insert(0, str(Path("src/alpha_factors").resolve()))

from alpha_factors.context import build_context
from alpha_factors.validate import validate

SEED_DIR = Path("src/alpha_factors/initial_programs")


def _entrypoint(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint


def main() -> None:
    from factor_research.leakcheck import prefix_consistency, scan_source

    panel = build_context()
    print(f"panel {panel.shape}, names {panel.index.get_level_values('secid').nunique()}\n")
    seeds = sorted(SEED_DIR.glob("seed_*.py"),
                   key=lambda p: int(p.stem.split("_")[1]))
    n_valid, failures = 0, []
    for path in seeds:
        try:
            entry = _entrypoint(path)
            metrics = validate(panel, entry(panel))
            static_hits = scan_source(path.read_text())
            replay = prefix_consistency(entry, panel)
            leak_ok = replay["ok"] and not static_hits
        except Exception as exc:  # noqa: BLE001 - a seed must never raise
            failures.append((path.stem, repr(exc)))
            print(f"{path.stem:24s} ERROR {exc!r:.100}")
            continue
        n_valid += int(metrics["is_valid"])
        if not metrics["is_valid"]:
            failures.append((path.stem, "is_valid=0"))
        if not leak_ok:
            why = (static_hits[0]["reason"] if static_hits
                   else f"replay mismatch {replay['n_mismatch']}+{replay['n_nan_mismatch']} "
                        f"(max diff {replay['max_abs_diff']:.2e}, err={replay['error']})")
            failures.append((path.stem, f"leak: {why}"))
        print(f"{path.stem:24s} fit={metrics['fitness']:+.3f} pnl={metrics.get('net_pnl', 0):+7.1%} "
              f"sharpe={metrics['sharpe']:+.3f} calmar={metrics['calmar']:+.3f} "
              f"mdd={metrics['mdd']:.3f} sortino={metrics.get('sortino', 0):+.2f} "
              f"rank_ic={metrics['rank_ic']:+.4f} tstat={metrics['ic_tstat']:5.2f} "
              f"decay={metrics['ic_decay_horizon']:4.1f} autoc={metrics['factor_autocorr']:.3f} "
              f"cov={metrics['coverage']:.2f} valid={metrics['is_valid']:.0f} "
              f"leak={'ok' if leak_ok else 'FAIL'}")
    print(f"\n{n_valid}/{len(seeds)} seeds valid")
    if failures:
        print("\nFAILURES (each seed must execute and be valid):")
        for name, why in failures:
            print(f"  {name}: {why}")
        sys.exit(1)


if __name__ == "__main__":
    main()
