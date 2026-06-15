"""Per-generation rolling z-normalization statistics for R(τ) fitness.

Self-calibrating layer over `foundation.metrics.compute_r_tau`:
each successful validation appends its val metrics to a Redis list;
subsequent validators load the full history and compute live μ, σ for
each fitness component. Behaviour properties:

  • Metrics with σ → 0 (population convergence) automatically zero out
    their z-contribution — i.e. uninformative metrics self-prune.
  • μ tracks population drift as evolution progresses (no stale stats).
  • No external worker or gigaevo hook needed — validators communicate
    via the shared Redis list.

Fallbacks to legacy `DEFAULT_STATS` if Redis is unavailable or the
recorded population is below `_MIN_POPULATION_FOR_ZNORM`.
"""
from __future__ import annotations

import json
import os

import numpy as np
from loguru import logger

try:
    import redis
except ImportError:
    redis = None  # type: ignore

from foundation.metrics import DEFAULT_STATS, FITNESS_CAPS_UPPER

# The pop_stats key prefix is experiment-specific so that each experiment
# can normalize fitness against its OWN candidate population, not a joint
# one. The launcher scripts export ALPHA_PAIRS_METRICS_HISTORY_KEY to
# override the default for that experiment's tag/db.
_REDIS_KEY = os.environ.get("ALPHA_PAIRS_METRICS_HISTORY_KEY",
                            "alpha_pairs_final:metrics_history")
_MIN_POPULATION_FOR_ZNORM = 5

# Fitness components z-normalized in compute_r_tau (must mirror keys
# used inside metrics.compute_r_tau).
_TRACKED_RAW_KEYS: tuple[str, ...] = (
    "net_pnl_portfolio", "sharpe_ruonia", "calmar", "alpha",
    "win_rate_mean_22", "beta", "pw_f1",
)


def _redis_client():
    if redis is None:
        return None
    try:
        host = os.environ.get("REDIS_HOST", "localhost")
        port = int(os.environ.get("REDIS_PORT", "6379"))
        db = int(os.environ.get("REDIS_DB", "0"))
        return redis.Redis(host=host, port=port, db=db, decode_responses=True)
    except Exception as e:
        logger.warning("[pop_stats] redis unavailable: {}", e)
        return None


def record_metrics(metrics: dict) -> None:
    """Append a successful candidate's val metrics to the rolling Redis list.

    Caps each metric to FITNESS_CAPS_UPPER before recording — this prevents
    a single look-ahead-bias outlier (e.g. NetPnL=300) from poisoning the
    pop_stats σ for every subsequent candidate (would collapse their
    fitness toward zero via inflated denominator).
    """
    cl = _redis_client()
    if cl is None:
        return
    payload: dict[str, float] = {}
    for k in _TRACKED_RAW_KEYS:
        try:
            v = float(metrics.get(k, float("nan")))
        except (TypeError, ValueError):
            continue
        if not np.isfinite(v):
            continue
        # Apply anti-outlier cap (matches what compute_r_tau uses).
        cap = FITNESS_CAPS_UPPER.get(k)
        if cap is not None and v > cap:
            v = cap
        payload[k] = v
    if not payload:
        return
    try:
        cl.rpush(_REDIS_KEY, json.dumps(payload))
    except Exception as e:
        logger.warning("[pop_stats] record_metrics failed: {}", e)


def load_pop_stats() -> dict[str, tuple[float, float]]:
    """Compute live (μ, σ) for each tracked metric over all valid
    candidates seen so far. Falls back to DEFAULT_STATS while population
    is below `_MIN_POPULATION_FOR_ZNORM`.
    """
    cl = _redis_client()
    if cl is None:
        return dict(DEFAULT_STATS)
    try:
        raw = cl.lrange(_REDIS_KEY, 0, -1)
    except Exception as e:
        logger.warning("[pop_stats] lrange failed: {}", e)
        return dict(DEFAULT_STATS)

    records: list[dict] = []
    for entry in raw:
        try:
            records.append(json.loads(entry))
        except Exception:
            continue

    n = len(records)
    if n < _MIN_POPULATION_FOR_ZNORM:
        logger.debug(
            "[pop_stats] population N={} below threshold {}; using bootstrap",
            n, _MIN_POPULATION_FOR_ZNORM,
        )
        return dict(DEFAULT_STATS)

    stats: dict[str, tuple[float, float]] = {}
    # Raw metrics z-normed directly in compute_r_tau.
    for key in ("net_pnl_portfolio", "sharpe_ruonia", "calmar", "alpha",
                "win_rate_mean_22", "pw_f1"):
        vals = np.array([r.get(key, np.nan) for r in records], dtype=float)
        vals = vals[np.isfinite(vals)]
        if len(vals) < _MIN_POPULATION_FOR_ZNORM:
            stats[key] = DEFAULT_STATS.get(key, (0.0, 1.0))
        else:
            stats[key] = (float(vals.mean()), float(vals.std(ddof=0)))

    # Derived metric: neg_abs_beta = -|beta|, used in compute_r_tau as
    # `z(-|β|, "neg_abs_beta")`. Derive stats from stored beta values.
    betas = np.array([r.get("beta", np.nan) for r in records], dtype=float)
    betas = betas[np.isfinite(betas)]
    if len(betas) < _MIN_POPULATION_FOR_ZNORM:
        stats["neg_abs_beta"] = DEFAULT_STATS["neg_abs_beta"]
    else:
        neg_abs = -np.abs(betas)
        stats["neg_abs_beta"] = (float(neg_abs.mean()), float(neg_abs.std(ddof=0)))

    logger.info(
        "[pop_stats] N={} valid candidates; live stats: "
        "NetPnL μ={:.3f} σ={:.3f} | Sharpe μ={:.2f} σ={:.2f} | "
        "Calmar μ={:.2f} σ={:.2f} | |β| μ={:.2f} σ={:.2f}",
        n,
        stats["net_pnl_portfolio"][0], stats["net_pnl_portfolio"][1],
        stats["sharpe_ruonia"][0],     stats["sharpe_ruonia"][1],
        stats["calmar"][0],            stats["calmar"][1],
        -stats["neg_abs_beta"][0],     stats["neg_abs_beta"][1],
    )
    return stats


def reset_history() -> None:
    """Delete the Redis history list. Called by launch_evolution.sh during
    fresh runs (mirrors the FLUSHDB done before relaunch).
    """
    cl = _redis_client()
    if cl is None:
        return
    try:
        cl.delete(_REDIS_KEY)
    except Exception as e:
        logger.warning("[pop_stats] reset_history failed: {}", e)
