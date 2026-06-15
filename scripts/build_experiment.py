"""Build an experiment archive from Redis into experiments/exp_<N>/.

Ported from evolve_strategies/scripts/build_experiment.py and adapted for factors: the
ranked buckets sort by rank_ic, ICIR, and IC-decay instead of pair PnL, and a
factor_library/ holds the orthogonal pool after the correlation gate. Idempotent: rerun
after each epoch. This script owns the experiments/ tree; nothing edits it by hand.
"""
from __future__ import annotations

import argparse
from pathlib import Path

EXPERIMENTS_DIR = Path("experiments")


def build(exp_id: int, *, redis_db: int, prefix: str = "alpha_factors") -> Path:
    """Read the experiment from Redis and write experiments/exp_<exp_id>/.

    Returns the path of the written archive directory.
    """
    raise NotImplementedError(
        "port from evolve_strategies/scripts/build_experiment.py; "
        "rank buckets by rank_ic / ICIR, add factor_library after the corr-gate"
    )


def main() -> None:
    """CLI: build_experiment.py --exp <N> --redis-db <db> --prefix alpha_factors."""
    parser = argparse.ArgumentParser(description="Build an alpha-factor experiment archive.")
    parser.add_argument("--exp", type=int, required=True, help="experiment id")
    parser.add_argument("--redis-db", type=int, default=40, help="Redis db holding the run")
    parser.add_argument("--prefix", default="alpha_factors", help="Redis key prefix")
    args = parser.parse_args()
    build(args.exp, redis_db=args.redis_db, prefix=args.prefix)


if __name__ == "__main__":
    main()
