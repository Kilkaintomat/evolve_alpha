"""Identity control on the CPCV paths: all 263 strong factors, no clustering.

Inputs:  config.json (controls.strong_k263_identity), the same history loader,
         geometry and runner as `run.py cpcv-run`.
Outputs: artifacts/cpcv/<run-id>/ with exactly one cell `identity__strong__K263`
         per requested combiner; same atoms/paths/report layout as any CPCV run.
Contract: AGENT_PLAN.md CPCV; controls.strong_k263_identity invariant: at K = 263 on
          263 points every cluster is one factor, so medoid, best_fit and cluster_mean
          coincide and the equal_rank composite equals equal_rank over strong.

The cell is fitted by the deterministic `average` linkage cut at K = n, which is the
only way to obtain the identity partition through the frozen partition interface
without adding a new algorithm. The config_id says `identity`, not `average`, so the
row never masquerades as a clustering result (config: controls.strong_k263_identity.forbidden).

Usage (after `source clasters_research/env.sh`):
    python -m clasters.cpcv_identity --run-id cpcv_identity_01
    python -m clasters.cpcv_identity --run-id cpcv_identity_01 --combiners equal_rank
    python -m clasters.cpcv_identity --run-id cpcv_identity_01 --plan-only
"""
from __future__ import annotations

import argparse
import json

from . import config as config_mod


def identity_cell(cfg: dict) -> dict:
    """The single out-of-grid control cell (one row, never 15 duplicates)."""
    control = cfg["controls"]["strong_k263_identity"]
    k = int(control["k"])
    if k != int(control["n"]):
        raise ValueError(f"identity control requires K == n, got K={k}, n={control['n']}")
    return {
        "config_id": f"identity__strong__K{k}",
        "partition_id": f"identity__K{k}",
        # frozen partition interface: average linkage cut at K = n is the identity
        "algorithm": "average",
        "representative": "medoid",
        "k": k,
        "role": control["role"],
        "invariant": control["invariant"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--combiners", nargs="+", default=["equal_rank", "ic_blend"],
                        choices=["equal_rank", "ic_blend"])
    parser.add_argument("--plan-only", action="store_true",
                        help="print the plan and exit without computing")
    args = parser.parse_args(argv)

    cfg = config_mod.load()
    errors = config_mod.validate_config(cfg)
    if errors:
        raise ValueError("; ".join(errors))
    cell = identity_cell(cfg)

    from .cpcv_cli import plan
    print(json.dumps(dict(plan(cfg, args.combiners, [cell]), cell=cell["config_id"]), indent=2))
    if args.plan_only:
        return 0

    from . import cpcv_runner as runner
    from .cpcv_adapters import register_builtins
    register_builtins()
    from .orchestrator import validate_environment
    validate_environment(cfg)
    from .cpcv_data import load_history
    fold, t1, hashes, panel = load_history(cfg)
    runner.run(cfg, fold, t1, methods=list(args.combiners), cells=[cell],
               run_id=args.run_id, input_hashes=hashes, panel=panel)
    print(json.dumps(runner.status(runner.run_root(args.run_id)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
