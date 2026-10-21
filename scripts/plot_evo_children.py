#!/usr/bin/env python3
"""Per-child evolution figure in the evo_plots.jpg reference layout.

Left panel: each persisted child of the run as a dot (x = persisted child #,
y = fitness), invalid children as X markers on a floor line, and the monotone
best-so-far line over valid children. Right panel: the validity funnel
(mutation attempts -> persisted children -> valid children).

Read-only against the experiment redis; seeds (source=initial_program) are
excluded — the figure is about what the mutation loop produced.

Usage:
  PYTHONPATH=src .venv/bin/python scripts/plot_evo_children.py \
      --redis-db 11 --name exp15 --run-log experiments/logs/exp_15_run.log \
      --out experiments/exp_15/plots
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SENTINEL = -10.0
_ATTEMPT_RE = re.compile(r"\[RoleAwareLLMMutationOperator\] roles:")


def _fnum(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if np.isfinite(f) else None


def load_children(db: int, host: str, port: int, prefix: str) -> list[dict]:
    import redis
    client = redis.Redis(host=host, port=port, db=db, decode_responses=True)
    rows: list[dict] = []
    for key in client.scan_iter(f"{prefix}:program:*"):
        if client.type(key) != "string":
            continue
        raw = client.get(key)
        if not raw:
            continue
        try:
            pr = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue
        md = pr.get("metadata") or {}
        if md.get("source") == "initial_program":
            continue  # seeds are not children
        metrics = pr.get("metrics") or {}
        fit = _fnum(metrics.get("fitness"))
        valid = (fit is not None and fit > SENTINEL + 1e-9
                 and _fnum(metrics.get("is_valid")) == 1.0)
        try:
            epoch = int(float(md.get("iteration", 0) or 0))
        except (TypeError, ValueError):
            epoch = 0
        rows.append({"epoch": epoch, "order": str(pr.get("created_at") or pr.get("id") or key),
                     "fitness": fit, "valid": valid,
                     "m": {k: _fnum(metrics.get(k)) for k in
                           ("net_pnl", "sharpe", "calmar", "mdd", "tk_ulcer",
                            "tk_martin", "rank_ic", "coverage")}})
    rows.sort(key=lambda r: (r["epoch"], r["order"]))
    return rows


def count_attempts(run_log: Path) -> int:
    if not run_log.exists():
        return 0
    n = 0
    with run_log.open(errors="ignore") as fh:
        for line in fh:
            if _ATTEMPT_RE.search(line):
                n += 1
    return n


def render(name: str, rows: list[dict], attempts: int, outdir: Path) -> Path:
    xs = np.arange(1, len(rows) + 1)
    fit = np.array([r["fitness"] if r["fitness"] is not None else np.nan for r in rows])
    valid = np.array([r["valid"] for r in rows], dtype=bool)

    vfit = fit[valid]
    lo = float(np.nanmin(vfit)) if vfit.size else 0.0
    hi = float(np.nanmax(vfit)) if vfit.size else 1.0
    floor = lo - 0.06 * max(hi - lo, 1e-9)

    best = np.full(len(rows), np.nan)
    cur = -np.inf
    for i in range(len(rows)):
        if valid[i] and np.isfinite(fit[i]):
            cur = max(cur, fit[i])
        best[i] = cur if np.isfinite(cur) else np.nan

    fig, (ax, axf) = plt.subplots(
        1, 2, figsize=(12.8, 4.8), gridspec_kw={"width_ratios": [2, 1]})

    ax.scatter(xs[valid], fit[valid], s=14, alpha=0.55, color="#3b6ea5",
               label="валидный кандидат (целевая оценка)")
    ax.scatter(xs[~valid], np.full((~valid).sum(), floor), s=22, marker="x",
               color="#a33327", alpha=0.5, label="невалидный кандидат (условный уровень)")
    ax.plot(xs, best, drawstyle="steps-post", color="#16324f", lw=1.8,
            label="лучшая достигнутая целевая оценка")
    ax.axhline(floor, color="grey", lw=0.6, ls=":")
    ax.set_xlabel("порядковый номер кандидата в порядке появления")
    ax.set_ylabel("целевая оценка")
    ax.set_title(f"{name}: целевая оценка каждого кандидата эволюции", fontsize=11)
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.0), fontsize=8,
              framealpha=0.95, edgecolor="#d7dbdd")
    ax.margins(x=0.01)
    ax.grid(alpha=0.25)

    persisted = len(rows)
    n_valid = int(valid.sum())
    bars = [attempts, persisted, n_valid]
    labels = ["попытки\nмутаций", "сохранённые\nкандидаты", "валидные\nкандидаты"]
    bp = axf.bar(labels, bars, color=["#a33327", "#3b6ea5", "#2e7d32"], width=0.6)
    axf.set_ylim(0, max(bars) * 1.12 if bars else 1)
    for rect, v in zip(bp, bars):
        axf.annotate(f"{v}", (rect.get_x() + rect.get_width() / 2, rect.get_height()),
                     ha="center", va="bottom", fontsize=10)
    axf.set_title(f"Воронка валидности ({persisted} кандидатов)", fontsize=11)
    axf.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    out = outdir / "evo_children.png"
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


# (title, metrics key, scale, direction) — direction: max = higher is better
_METRIC_PANELS = [
    ("PnL fit, %", "net_pnl", 100.0, "max"),
    ("Sharpe (избыток над RUONIA)", "sharpe", 1.0, "max"),
    ("Calmar", "calmar", 1.0, "max"),
    ("MDD, %", "mdd", 100.0, "min"),
    ("Ulcer index", "tk_ulcer", 1.0, "min"),
    ("Martin ratio", "tk_martin", 1.0, "max"),
    ("RankIC", "rank_ic", 1.0, "max"),
    ("Покрытие вселенной (coverage)", "coverage", 1.0, "max"),
]


def render_metrics(name: str, rows: list[dict], outdir: Path) -> Path:
    xs = np.arange(1, len(rows) + 1)
    valid = np.array([r["valid"] for r in rows], dtype=bool)

    fig, axes = plt.subplots(3, 3, figsize=(15, 11))
    for ax, (title, key, scale, direction) in zip(axes.flat, _METRIC_PANELS):
        vals = np.array([(r["m"].get(key) if r["valid"] else None) for r in rows],
                        dtype=object)
        y = np.array([v * scale if v is not None else np.nan for v in vals])
        ok = np.isfinite(y)
        ax.scatter(xs[ok], y[ok], s=9, alpha=0.4, color="#3b6ea5")
        best = np.full(len(rows), np.nan)
        cur = -np.inf if direction == "max" else np.inf
        for i in range(len(rows)):
            if ok[i]:
                cur = max(cur, y[i]) if direction == "max" else min(cur, y[i])
            best[i] = cur if np.isfinite(cur) else np.nan
        lbl = ("лучший достигнутый уровень (минимум)" if direction == "min"
               else "лучший достигнутый уровень")
        ax.plot(xs, best, drawstyle="steps-post", color="#16324f", lw=1.6, label=lbl)
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7, loc="best", framealpha=0.9, edgecolor="#d7dbdd")
        ax.margins(x=0.01)

    ax9 = axes.flat[8]
    cum_share = np.cumsum(valid) / np.arange(1, len(rows) + 1)
    ax9.plot(xs, cum_share, color="#2e7d32", lw=1.6)
    ax9.set_ylim(0, 1.02)
    ax9.set_title("Накопленная доля валидных кандидатов", fontsize=10)
    ax9.grid(alpha=0.25)
    ax9.margins(x=0.01)

    for i, ax in enumerate(axes.flat):
        if i >= 6:   # подпись оси X только на нижнем ряду
            ax.set_xlabel("порядковый номер кандидата", fontsize=8)
    fig.suptitle(f"{name}: метрики каждого валидного кандидата (точки) "
                 "и лучший достигнутый уровень (линия); PnL и MDD в процентах", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    out = outdir / "metrics_children.png"
    fig.savefig(out, dpi=125)
    plt.close(fig)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redis-db", type=int, required=True)
    ap.add_argument("--redis-host", default=os.environ.get("ALPHA_REDIS_HOST", "127.0.0.1"))
    ap.add_argument("--redis-port", type=int, default=int(os.environ.get("ALPHA_REDIS_PORT", "6392")))
    ap.add_argument("--prefix", default="alpha_factors")
    ap.add_argument("--name", required=True)
    ap.add_argument("--run-log", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rows = load_children(a.redis_db, a.redis_host, a.redis_port, a.prefix)
    attempts = count_attempts(Path(a.run_log))
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    out = render(a.name, rows, attempts, outdir)
    out_m = render_metrics(a.name, rows, outdir)
    n_valid = sum(r["valid"] for r in rows)
    print(f"{a.name}: детей {len(rows)} (валидных {n_valid}, попыток {attempts}) -> {out}, {out_m}")


if __name__ == "__main__":
    main()
