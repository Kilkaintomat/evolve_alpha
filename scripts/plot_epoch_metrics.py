#!/usr/bin/env python
"""Поэпоховые графики эволюции контура top-k (exp_15 / exp_16, redis :6392).

Порт эталона evolve_strategies/scripts/plot_epoch_metrics.py в репозиторий
evolve_alpha. Конвенция рисования (зафиксирована 2026-07-06):
  - группировка по-кандидатно по НАСТОЯЩЕЙ эпохе: эпоха кандидата берётся из
    metadata.iteration — движок штампует её при создании мутации
    (gigaevo/evolution/engine/mutation.py:80, значение = metrics.total_generations,
    steady_state.py:277); у исходных факторов iteration = 0;
  - objective_by_epoch.png: две линии — лучший кандидат эпохи и средняя целевая оценка по
    валидным кандидатам эпохи; без подписей значений у точек;
  - metrics_by_epoch.png: 3x3 панелей, в каждой лучший и средний по эпохе;
    PnL и MDD в процентах; сетка alpha=0.3, dpi 110;
  - никаких кросс-программных максимумов из логов (не строить из лог-карты).

Зафиксированное отступление от эталона (05-07-PLAN, 2026-07-17): в контуре
top-k целевая оценка считается только на fit-спане 2014-2019, val-метрик по кандидату
нет, поэтому панель «компаунд train+val» эталона неприменима. Главная панель —
PnL fit в процентах. Дополнительные панели контура: Ulcer index, Martin ratio,
RankIC, покрытие вселенной и доля валидных кандидатов эпохи.

Кандидат валиден, если metrics.fitness существует, конечен, больше сентинела
(-10 + eps) и metrics.is_valid == 1. Невалидные кандидаты (носители сентинелов)
исключаются из лучшего и среднего, но учитываются в знаменателе панели
«доля валидных кандидатов эпохи».

Источники данных:
  1) redis живого контура (порт 6392; exp_15 -> db 11, exp_16 -> db 12):
       PYTHONPATH=src .venv/bin/python scripts/plot_epoch_metrics.py \
           --redis-db 11 --out experiments/exp_15/plots --name exp15
       PYTHONPATH=src .venv/bin/python scripts/plot_epoch_metrics.py \
           --redis-db 12 --out experiments/exp_16/plots --name exp16
  2) фолбэк: дисковый архив experiments/exp_N (выгрузка build_experiment.py) —
     допустим только если metadata.json кандидатов содержит ключ iteration;
     иначе скрипт завершается с ошибкой и требует redis-источник.
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SENTINEL = -10.0
_EPS = 1e-6

# Панели 1-8: (заголовок, ключ метрики, множитель). Девятая панель — доля
# валидных кандидатов эпохи — строится отдельно (у неё другой знаменатель).
PANELS = [
    ("PnL fit, %", "net_pnl", 100.0),
    ("Sharpe", "sharpe", 1.0),
    ("Calmar", "calmar", 1.0),
    ("MDD, %", "mdd", 100.0),
    ("Ulcer index", "ulcer", 1.0),
    ("Martin ratio", "martin_recency", 1.0),
    ("RankIC", "rank_ic", 1.0),
    ("Покрытие вселенной (coverage)", "coverage", 1.0),
]


def _fnum(v) -> float | None:
    """FetchMetrics может хранить значения строками — принудительное приведение."""
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def is_valid_candidate(metrics: dict) -> bool:
    """fitness существует, конечен, выше сентинела; is_valid == 1."""
    fit = _fnum(metrics.get("fitness"))
    if fit is None or fit <= SENTINEL + _EPS:
        return False
    return _fnum(metrics.get("is_valid")) == 1.0


def _epoch_of(metadata: dict) -> int | None:
    it = (metadata or {}).get("iteration")
    if it is None:
        return None
    try:
        return int(float(it))
    except (TypeError, ValueError):
        return None


def _record(metrics: dict, metadata: dict) -> dict:
    epoch = _epoch_of(metadata)
    return {
        "epoch": 0 if epoch is None else epoch,
        "epoch_explicit": epoch is not None,
        "valid": is_valid_candidate(metrics),
        "fitness": _fnum(metrics.get("fitness")),
        "m": metrics,
    }


def records_from_redis(db: int, *, port: int = 6392, host: str = "127.0.0.1",
                       prefix: str = "alpha_factors", client=None,
                       limit: int | None = None) -> list[dict]:
    """Чтение только на чтение по паттерну build_experiment.load_programs.

    client — инъекция готового клиента (тесты через fakeredis); limit — предел
    числа программ для смоук-прогонов рядом с живой эволюцией.
    """
    if client is None:
        import redis
        client = redis.Redis(host=host, port=port, db=db, decode_responses=True)
    records: list[dict] = []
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
        records.append(_record(pr.get("metrics") or {}, pr.get("metadata") or {}))
        if limit is not None and len(records) >= limit:
            break
    return records


def records_from_archive(archive_dir: str) -> list[dict]:
    """Фолбэк: experiments/exp_N/all_elites (выгрузка build_experiment.py).

    Требует явного ключа iteration хотя бы в одном metadata.json — иначе
    настоящие эпохи неизвестны и восстановить конвенцию нельзя.
    """
    records: list[dict] = []
    for d in sorted(glob.glob(os.path.join(archive_dir, "all_elites", "*/"))):
        try:
            metrics = json.load(open(os.path.join(d, "metrics.json")))
        except (OSError, json.JSONDecodeError):
            continue
        try:
            metadata = json.load(open(os.path.join(d, "metadata.json")))
        except (OSError, json.JSONDecodeError):
            metadata = {}
        records.append(_record(metrics, metadata))
    if records and not any(r["epoch_explicit"] for r in records):
        raise SystemExit(
            f"в {archive_dir} ни один metadata.json не содержит iteration — "
            "настоящие эпохи недоступны, нужен redis-источник (--redis-db)")
    return records


def group_records(records: list[dict]) -> dict[int, list[dict]]:
    groups: dict[int, list[dict]] = {}
    for r in records:
        groups.setdefault(r["epoch"], []).append(r)
    return groups


def _panel_series(groups: dict[int, list[dict]], gens: list[int],
                  key: str, scale: float) -> tuple[list, list]:
    """Лучший и средний по валидным кандидатам эпохи; сентинелы исключены."""
    bests, means = [], []
    for g in gens:
        vals = []
        for r in groups[g]:
            if not r["valid"]:
                continue
            v = _fnum(r["m"].get(key))
            if v is None or v <= SENTINEL + _EPS:
                continue
            vals.append(v * scale)
        bests.append(max(vals) if vals else None)
        means.append(sum(vals) / len(vals) if vals else None)
    return bests, means


def render(name: str, groups: dict[int, list[dict]], outdir: str,
           xlabel: str = "эпоха") -> None:
    """Две картинки конвенции: objective_by_epoch.png и metrics_by_epoch.png."""
    if not groups:
        raise SystemExit("нет кандидатов для группировки — источник пуст")
    os.makedirs(outdir, exist_ok=True)
    gens = sorted(groups)
    valid_by_gen = {g: [r for r in groups[g] if r["valid"]] for g in gens}
    fit_gens = [g for g in gens if valid_by_gen[g]]
    if not fit_gens:
        raise SystemExit("графики не построены: нет валидных кандидатов с метриками")
    mean_fit = [sum(r["fitness"] for r in valid_by_gen[g]) / len(valid_by_gen[g])
                for g in fit_gens]
    best_fit = [max(r["fitness"] for r in valid_by_gen[g]) for g in fit_gens]

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(fit_gens, best_fit, marker="o", lw=1.4, label="лучший кандидат")
    ax.plot(fit_gens, mean_fit, marker=".", lw=1.2, ls="--",
            label="средняя целевая оценка (валидные кандидаты)")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Целевая оценка")
    ax.legend(fontsize=8)
    ax.set_title(f"{name}: целевая оценка по {xlabel}м")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(f"{outdir}/objective_by_epoch.png", dpi=110)
    plt.close(fig)

    fig, axes = plt.subplots(3, 3, figsize=(14, 10))
    flat = list(axes.flat)
    for ax, (title, key, scale) in zip(flat, PANELS):
        bests, means = _panel_series(groups, gens, key, scale)
        ax.plot(gens, bests, marker=".", lw=1.1, label="лучший")
        ax.plot(gens, means, marker=".", lw=1, ls="--", label="средний")
        ax.set_title(title, fontsize=9)
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=7)
        ax.legend(fontsize=6)
    ax9 = flat[len(PANELS)]
    share = [len(valid_by_gen[g]) / len(groups[g]) for g in gens]
    ax9.plot(gens, share, marker=".", lw=1.1, color="#2E7D5B")
    ax9.set_title("Доля валидных кандидатов эпохи", fontsize=9)
    ax9.set_ylim(-0.05, 1.05)
    ax9.grid(alpha=0.3)
    ax9.tick_params(labelsize=7)
    fig.suptitle(f"{name}: метрики по {xlabel}м, PnL/MDD в % (валидные кандидаты)",
                 fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(f"{outdir}/metrics_by_epoch.png", dpi=110)
    plt.close(fig)

    n = sum(len(v) for v in groups.values())
    nv = sum(len(v) for v in valid_by_gen.values())
    print(f"{name}: точек {len(gens)} ({xlabel} {gens[0]}..{gens[-1]}), "
          f"кандидатов {n} (валидных {nv}) -> {outdir}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Поэпоховые графики эволюции контура top-k (конвенция 2026-07-06).")
    ap.add_argument("--redis-db", type=int, help="db живого контура (exp_15=11, exp_16=12)")
    ap.add_argument("--redis-port", type=int, default=6392)
    ap.add_argument("--redis-host", default="127.0.0.1",
                    help="хост redis (на поде IPv6-localhost не работает)")
    ap.add_argument("--prefix", default="alpha_factors", help="префикс ключей redis")
    ap.add_argument("--archive", help="фолбэк: experiments/exp_N (нужен iteration в metadata)")
    ap.add_argument("--out", help="куда класть png (дефолт: experiments/exp_<db>/plots)")
    ap.add_argument("--name", help="имя эксперимента в заголовках")
    ap.add_argument("--limit", type=int,
                    help="предел числа программ (смоук рядом с живой эволюцией)")
    a = ap.parse_args()
    if a.redis_db is not None:
        name = a.name or f"exp{a.redis_db}"
        out = a.out or f"experiments/exp_{a.redis_db}/plots"
        records = records_from_redis(a.redis_db, port=a.redis_port,
                                     host=a.redis_host, prefix=a.prefix,
                                     limit=a.limit)
        render(name, group_records(records), out)
    elif a.archive:
        name = a.name or os.path.basename(a.archive.rstrip("/")).replace("_", "")
        out = a.out or os.path.join(a.archive, "plots")
        render(name, group_records(records_from_archive(a.archive)), out)
    else:
        ap.error("нужен --redis-db (основной режим) либо --archive (фолбэк)")


if __name__ == "__main__":
    main()
