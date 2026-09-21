#!/usr/bin/env python
"""Свод кампании розыгрышей: распределение метрик трёх методов по разбиениям.

Одна цифра с одного разбиения ничего не говорит: разброс между случайными вырезами того
же размера сравним с разницей между методами. Поэтому кампания считает один и тот же
контур на многих разбиениях, а этот скрипт собирает результат в три таблицы:

  1. **по методам** — описание распределения метрики между разбиениями: сколько
     разбиений, медиана, среднее, разброс, минимум и максимум. Интервала здесь нет
     намеренно: это распределение уровня метрики, а уровень между разбиениями скошен, и
     интервал вокруг его среднего читался бы как утверждение, которым он не является;
  2. **парные разницы** — на каждом разбиении считается разница «метод минус базовый
     метод» (по умолчанию equal_rank) на ТОМ ЖЕ разбиении. Парное сравнение снимает
     общий для всех методов вклад разбиения. По этим разницам идут две величины:
     t-интервал среднего и точный знаковый тест (на скольких разбиениях из скольких
     метод выиграл). Знаковый тест свободен от распределения и на двух десятках
     разбиений честнее интервала, поэтому решение принимается по нему;
  3. **разброс по семенам** — только если кампания шла с `--wf-repeats > 1`: на каждом
     разбиении считается разброс между семенами обучения. Это отдельный источник шума,
     и с разбросом по разбиениям он не складывается в одну цифру.

Единица наблюдения — розыгрыш, а не бар: разбиений два десятка, и всё считается по ним.
Ничего случайного в самом своде нет, семени у него нет: те же артефакты дают тот же
отчёт.

Что читается: `experiments/exp_<N>/cutout_wf/<схема>/metrics.json`, поле `results[рука]`.
Берутся склеенные величины (`glued`, доходности всех дыр подряд одним путём) и, отдельно,
медиана по дырам из `segments`. Выбор между двумя способами склейки в дизайне не сделан
(вопрос 13), поэтому печатаются оба. Контроль «только сиды» (`--seeds-control` кампании)
читается из `cutout_wf/<схема>_seeds/` и идёт в те же таблицы под схемой `<схема>_seeds`.

Межрозыгрышевые величины (п.14-16 постановки о статистике для любой блочной CV):

  4. **пересечение библиотек** — библиотеки разных розыгрышей сравниваются по sha256
     кода фактора (идентификаторы программ у каждого прогона свои, общий у розыгрышей
     только код сидов): попарный Жаккар и число факторов, отобранных в >= k розыгрышах;
     отдельно по сидам;
  5. **ранговая корреляция IC** между розыгрышами по общим факторам (Спирмен по
     `rank_ic_val` из stage2_report_<gates>.json);
  6. **просмотры блоков** — счётчик строк `experiments/exp_<N>/hole_views.jsonl`: стадия 2
     читает блоки один раз, комбайнер второй, кластеризация третий;
  7. **тест кампании 2023-2024** — из `cutout_wf/campaign_test/metrics.json`, если стадия
     `wf_test` была включена; считается и печатается, в отбор не идёт.

    PYTHONPATH=src .venv/bin/python scripts/cutout_campaign_report.py --name c1
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

METRICS = ("net_pnl", "calmar", "sharpe", "max_drawdown")
BASELINE = "equal_rank"


def binom_two_sided(k: int, n: int) -> float:
    """Точный двусторонний биномиальный p при p0=0.5 (знаковый тест по разбиениям)."""
    if n == 0:
        return float("nan")
    probs = [math.comb(n, i) for i in range(n + 1)]
    total = float(sum(probs))
    obs = probs[k]
    return float(sum(p for p in probs if p <= obs + 1e-12) / total)


def t_interval(values: np.ndarray, *, alpha: float = 0.05) -> tuple[float, float]:
    """t-интервал среднего парных разниц по разбиениям.

    Считается только для РАЗНИЦ, а не для уровня метрики: разница двух методов на одном
    разбиении симметричнее самого уровня, потому что общий вклад разбиения из неё уходит.
    Допущение о примерной нормальности среднего остаётся, поэтому решение принимается по
    знаковому тесту рядом, а интервал показывает величину эффекта.
    """
    from scipy import stats

    vals = np.asarray([v for v in values if np.isfinite(v)], dtype=float)
    if vals.size < 2:
        return float("nan"), float("nan")
    half = stats.t.ppf(1 - alpha / 2, vals.size - 1) * \
        vals.std(ddof=1) / np.sqrt(vals.size)
    return float(vals.mean() - half), float(vals.mean() + half)


def wf_dir(exp: int, scheme: str, seed: int, base_seed: int) -> Path:
    tail = scheme if seed == base_seed else f"{scheme}_seed{seed}"
    return ROOT / "experiments" / f"exp_{exp}" / "cutout_wf" / tail


def _rebase(path: Path, root: Path) -> Path:
    return path if root == ROOT else root / path.relative_to(ROOT)


def collect_rows(state: dict, *, root: Path = ROOT) -> tuple[list[dict], list[str]]:
    """Длинная таблица: строка на (розыгрыш, схема, семя, рука, метрика).

    Отсутствующие прогоны не подставляются нулями и не молчат: они возвращаются
    отдельным списком пропусков, который печатается в отчёте. Иначе распределение
    считалось бы по тем разбиениям, где счёт дошёл до конца, а это отбор по результату.
    """
    cfg = state["config"]
    base_seed = cfg["wf_seeds"][0]
    rows: list[dict] = []
    missing: list[str] = []
    schemes = list(cfg["schemes"])
    if cfg.get("seeds_control"):
        # контроль «только сиды»: те же таблицы, своя метка схемы
        schemes += [f"{sch}_seeds" for sch in cfg["schemes"]]

    for entry in state["draws"]:
        exp = int(entry["exp"])
        for scheme in schemes:
            for seed in cfg["wf_seeds"]:
                path = _rebase(wf_dir(exp, scheme, seed, base_seed) / "metrics.json", root)
                if not path.is_file():
                    missing.append(f"exp_{exp} {scheme} seed{seed}: нет {path.name}")
                    continue
                payload = json.loads(path.read_text())
                results = payload.get("results") or {}
                for arm in cfg["arms"]:
                    res = results.get(arm)
                    if not res:
                        missing.append(f"exp_{exp} {scheme} seed{seed}: нет руки {arm}")
                        continue
                    glued = res.get("glued") or {}
                    segs = res.get("segments") or {}
                    row = {
                        "draw_id": int(entry["draw_id"]),
                        "draw_seed": int(entry["seed"]),
                        "exp": exp, "scheme": scheme, "wf_seed": int(seed), "arm": arm,
                        "n_holes": len(segs),
                        "n_days": int(glued.get("n_days") or 0),
                    }
                    for m in METRICS:
                        row[f"glued_{m}"] = float(glued.get(m, float("nan")))
                    for m in ("calmar", "net_pnl"):
                        vals = [float(s.get(m, float("nan"))) for s in segs.values()]
                        vals = [v for v in vals if np.isfinite(v)]
                        row[f"holes_median_{m}"] = float(np.median(vals)) if vals \
                            else float("nan")
                    rows.append(row)
    return rows, missing


def per_arm_table(rows: list[dict], *, field: str) -> list[dict]:
    """Распределение метрики между разбиениями, отдельно по схеме и руке."""
    out = []
    keys = sorted({(r["scheme"], r["arm"]) for r in rows})
    for scheme, arm in keys:
        # На разброс по разбиениям берётся ОДНО семя обучения (первое): смешать в одну
        # выборку разные семена значило бы посчитать один розыгрыш несколько раз.
        seeds = sorted({r["wf_seed"] for r in rows})
        base_seed = seeds[0] if seeds else None
        vals = np.array([r[field] for r in rows
                         if r["scheme"] == scheme and r["arm"] == arm
                         and r["wf_seed"] == base_seed], dtype=float)
        finite = vals[np.isfinite(vals)]
        out.append({
            "scheme": scheme, "arm": arm, "metric": field,
            "n_draws": int(finite.size),
            "mean": float(finite.mean()) if finite.size else float("nan"),
            "median": float(np.median(finite)) if finite.size else float("nan"),
            "std": float(finite.std(ddof=1)) if finite.size > 1 else float("nan"),
            "min": float(finite.min()) if finite.size else float("nan"),
            "max": float(finite.max()) if finite.size else float("nan"),
        })
    return out


def paired_table(rows: list[dict], *, field: str, baseline: str,
                 alpha: float = 0.05) -> list[dict]:
    """Парные разницы «рука минус базовая рука» на одном и том же разбиении."""
    out = []
    seeds = sorted({r["wf_seed"] for r in rows})
    base_seed = seeds[0] if seeds else None
    by_key = {(r["scheme"], r["arm"], r["draw_id"]): r[field] for r in rows
              if r["wf_seed"] == base_seed}
    schemes = sorted({r["scheme"] for r in rows})
    arms = sorted({r["arm"] for r in rows})
    draws = sorted({r["draw_id"] for r in rows})

    for scheme in schemes:
        for arm in arms:
            if arm == baseline:
                continue
            deltas = []
            for d in draws:
                a = by_key.get((scheme, arm, d))
                b = by_key.get((scheme, baseline, d))
                if a is None or b is None or not (np.isfinite(a) and np.isfinite(b)):
                    continue
                deltas.append(a - b)
            arr = np.array(deltas, dtype=float)
            lo, hi = t_interval(arr, alpha=alpha)
            wins = int((arr > 0).sum())
            out.append({
                "scheme": scheme, "arm": arm, "baseline": baseline, "metric": field,
                "n_draws": int(arr.size),
                "mean_delta": float(arr.mean()) if arr.size else float("nan"),
                "median_delta": float(np.median(arr)) if arr.size else float("nan"),
                "ci_lo": lo, "ci_hi": hi,
                "win_rate": float(wins / arr.size) if arr.size else float("nan"),
                "sign_test_p": binom_two_sided(wins, int(arr.size)),
            })
    return out


def seed_spread_table(rows: list[dict], *, field: str) -> list[dict]:
    """Разброс по семенам обучения внутри розыгрыша (только при --wf-repeats > 1)."""
    seeds = sorted({r["wf_seed"] for r in rows})
    if len(seeds) < 2:
        return []
    out = []
    for scheme in sorted({r["scheme"] for r in rows}):
        for arm in sorted({r["arm"] for r in rows}):
            per_draw = []
            for d in sorted({r["draw_id"] for r in rows}):
                vals = [r[field] for r in rows if r["scheme"] == scheme
                        and r["arm"] == arm and r["draw_id"] == d
                        and np.isfinite(r[field])]
                if len(vals) > 1:
                    per_draw.append(float(np.std(vals, ddof=1)))
            if per_draw:
                out.append({
                    "scheme": scheme, "arm": arm, "metric": field,
                    "n_draws": len(per_draw), "n_seeds": len(seeds),
                    "median_seed_std": float(np.median(per_draw)),
                    "max_seed_std": float(max(per_draw)),
                })
    return out


# --- межрозыгрышевые величины (п.14-16) ---------------------------------------------

def library_overlap(libs: dict[int, set[str]]) -> dict:
    """Пересечение библиотек между розыгрышами: попарный Жаккар и «в >= k розыгрышах»."""
    ids = sorted(libs)
    sizes = [len(libs[i]) for i in ids]
    jac = []
    for a, b in combinations(ids, 2):
        union = libs[a] | libs[b]
        jac.append(len(libs[a] & libs[b]) / len(union) if union else 0.0)
    arr = np.asarray(jac, dtype=float)
    counts: dict[str, int] = {}
    for lib in libs.values():
        for f in lib:
            counts[f] = counts.get(f, 0) + 1
    in_ge_k = {str(k): int(sum(1 for c in counts.values() if c >= k))
               for k in range(2, len(ids) + 1)}
    return {
        "n_draws": len(ids),
        "union_size": len(counts),
        "median_size": float(np.median(sizes)) if sizes else float("nan"),
        "pairwise_jaccard": {
            "n_pairs": int(arr.size),
            "median": float(np.median(arr)) if arr.size else float("nan"),
            "mean": float(arr.mean()) if arr.size else float("nan"),
            "min": float(arr.min()) if arr.size else float("nan"),
            "max": float(arr.max()) if arr.size else float("nan"),
        },
        "in_ge_k": in_ge_k,
    }


def ic_rank_corr(ic_by_draw: dict[int, dict[str, float]], *, min_common: int = 5) -> dict:
    """Ранговая корреляция IC факторов между розыгрышами по общим факторам (Спирмен)."""
    from scipy.stats import spearmanr

    ids = sorted(ic_by_draw)
    rhos, commons = [], []
    for a, b in combinations(ids, 2):
        common = [f for f in ic_by_draw[a] if f in ic_by_draw[b]
                  and np.isfinite(ic_by_draw[a][f]) and np.isfinite(ic_by_draw[b][f])]
        if len(common) < min_common:
            continue
        x = [ic_by_draw[a][f] for f in common]
        y = [ic_by_draw[b][f] for f in common]
        rho = float(spearmanr(x, y).statistic)
        if np.isfinite(rho):
            rhos.append(rho)
            commons.append(len(common))
    arr = np.asarray(rhos, dtype=float)
    return {
        "n_draws": len(ids), "n_pairs": int(arr.size), "min_common": int(min_common),
        "median": float(np.median(arr)) if arr.size else float("nan"),
        "mean": float(arr.mean()) if arr.size else float("nan"),
        "min": float(arr.min()) if arr.size else float("nan"),
        "max": float(arr.max()) if arr.size else float("nan"),
        "median_common": float(np.median(commons)) if commons else float("nan"),
    }


def _code_sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def collect_libraries(state: dict, *, root: Path = ROOT, gates: str | None = None
                      ) -> tuple[dict, dict, dict, list[str]]:
    """Библиотеки розыгрышей по sha256 кода: все допущенные, только сиды, IC всех
    оценённых. Идентификаторы программ у каждого прогона свои, поэтому общая валюта
    между розыгрышами — код фактора (all_elites/<id>/strategy.py)."""
    gates = gates or state["config"].get("gates", "strong")
    stem = "stage2_report_strong" if gates == "strong" else "stage2_report"
    libs: dict[int, set[str]] = {}
    seeds: dict[int, set[str]] = {}
    ics: dict[int, dict[str, float]] = {}
    missing: list[str] = []
    for entry in state["draws"]:
        exp = int(entry["exp"])
        did = int(entry["draw_id"])
        base = _rebase(ROOT / "experiments" / f"exp_{exp}", root)
        rpath = base / f"{stem}.json"
        if not rpath.is_file():
            missing.append(f"exp_{exp}: нет {rpath.name}")
            continue
        payload = json.loads(rpath.read_text())
        factors = payload.get("factors") or {}
        sha_of: dict[str, str] = {}
        for fid in factors:
            sha = _code_sha(base / "all_elites" / fid / "strategy.py")
            if sha:
                sha_of[fid] = sha
        admitted = [f for f in (payload.get("admitted") or []) if f in sha_of]
        libs[did] = {sha_of[f] for f in admitted}
        seeds[did] = {sha_of[f] for f in admitted
                      if (factors.get(f) or {}).get("source") == "seed"}
        ics[did] = {sha_of[f]: float((factors[f] or {}).get("rank_ic_val", float("nan")))
                    for f in factors if f in sha_of and not (factors[f] or {}).get("error")}
    return libs, seeds, ics, missing


def collect_block_views(state: dict, *, root: Path = ROOT) -> list[dict]:
    """Счётчик просмотров блоков по розыгрышам (experiments/exp_N/hole_views.jsonl)."""
    from foundation.block_geometry import read_block_views

    out = []
    for entry in state["draws"]:
        exp = int(entry["exp"])
        views = read_block_views(_rebase(ROOT / "experiments" / f"exp_{exp}", root))
        by: dict[str, int] = {}
        for v in views:
            by[v["consumer"]] = by.get(v["consumer"], 0) + 1
        out.append({"draw_id": int(entry["draw_id"]), "exp": exp,
                    "views_total": len(views), "by_consumer": by})
    return out


def collect_campaign_test(state: dict, *, root: Path = ROOT) -> tuple[list[dict], list[str]]:
    """Тест кампании 2023-2024 по розыгрышам и рукам (стадия wf_test). В отбор не идёт."""
    rows: list[dict] = []
    missing: list[str] = []
    for entry in state["draws"]:
        exp = int(entry["exp"])
        path = _rebase(ROOT / "experiments" / f"exp_{exp}" / "cutout_wf" / "campaign_test"
                       / "metrics.json", root)
        if not path.is_file():
            missing.append(f"exp_{exp}: нет теста кампании ({path.name})")
            continue
        results = json.loads(path.read_text()).get("results") or {}
        for arm in state["config"]["arms"]:
            ct = (results.get(arm) or {}).get("campaign_test")
            if not ct:
                missing.append(f"exp_{exp}: нет теста кампании для руки {arm}")
                continue
            rows.append({"draw_id": int(entry["draw_id"]), "exp": exp, "arm": arm,
                         "n_days": int(ct.get("n_days") or 0),
                         **{m: float(ct.get(m, float("nan"))) for m in METRICS}})
    return rows, missing


def _fmt(x: float, digits: int = 4) -> str:
    return "—" if x is None or not np.isfinite(x) else f"{x:.{digits}f}"


def render_md(state: dict, report: dict) -> str:
    cfg = state["config"]
    L = [f"# Кампания {state['name']}: свод по розыгрышам выреза", ""]
    L += [f"- разбиений в счёте: {report['n_draws']} "
          f"(пул {state['selection'].get('pool_size', '—')}, "
          f"выбор {state['selection']['mode']}"
          + (f", семя {state['selection']['pick_seed']}"
             if state["selection"].get("pick_seed") is not None else "") + ")",
          f"- номера разбиений: {state['selection']['draws']}",
          f"- схемы walk-forward: {', '.join(cfg['schemes'])}; руки: {', '.join(cfg['arms'])}",
          f"- семена обучения: {cfg['wf_seeds']} (базовое {cfg['wf_seeds'][0]})",
          f"- эволюция: {cfg['epochs']} эпох × {cfg['candidates']} кандидатов, "
          f"фитнес {cfg['fitness']} на книге {cfg['fitness_book']}, гейты {cfg['gates']}",
          f"- интервал парных разниц: t, уровень {int((1 - report['alpha']) * 100)}%; "
          f"знаковый тест точный, двусторонний",
          ""]
    if report["missing"]:
        L += ["## Пропуски", "",
              "Ниже перечислено то, что не досчиталось. Эти разбиения в таблицы не вошли:",
              ""]
        L += [f"- {m}" for m in report["missing"]] + [""]

    L += ["## Метрика по методам (разброс по разбиениям)", "",
          "| схема | метод | метрика | n | медиана | среднее | ст.откл. | мин | макс |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["per_arm"]:
        L.append(f"| {r['scheme']} | {r['arm']} | {r['metric']} | {r['n_draws']} | "
                 f"{_fmt(r['median'])} | {_fmt(r['mean'])} | {_fmt(r['std'])} | "
                 f"{_fmt(r['min'])} | {_fmt(r['max'])} |")

    L += ["", f"## Парные разницы против {BASELINE} (на одном и том же разбиении)", "",
          "| схема | метод | метрика | n | медиана Δ | среднее Δ | t-интервал Δ | доля побед | p знак. |",
          "|---|---|---|---:|---:|---:|---|---:|---:|"]
    for r in report["paired"]:
        L.append(f"| {r['scheme']} | {r['arm']} | {r['metric']} | {r['n_draws']} | "
                 f"{_fmt(r['median_delta'])} | {_fmt(r['mean_delta'])} | "
                 f"[{_fmt(r['ci_lo'])}, {_fmt(r['ci_hi'])}] | "
                 f"{_fmt(r['win_rate'], 2)} | {_fmt(r['sign_test_p'], 3)} |")

    if report["seed_spread"]:
        L += ["", "## Разброс по семенам обучения (внутри разбиения)", "",
              "| схема | метод | метрика | разбиений | семян | медиана ст.откл. | макс |",
              "|---|---|---|---:|---:|---:|---:|"]
        for r in report["seed_spread"]:
            L.append(f"| {r['scheme']} | {r['arm']} | {r['metric']} | {r['n_draws']} | "
                     f"{r['n_seeds']} | {_fmt(r['median_seed_std'])} | "
                     f"{_fmt(r['max_seed_std'])} |")

    lo = report.get("library_overlap")
    if lo:
        L += ["", "## Пересечение библиотек между розыгрышами (по sha256 кода фактора)", "",
              "| библиотека | розыгрышей | объединение | медиана размера | Жаккар медиана | "
              "Жаккар мин | Жаккар макс | в >=2 | в >=3 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name, key in (("все допущенные", "library_overlap"),
                          ("только сиды", "library_overlap_seeds")):
            r = report.get(key)
            if not r:
                continue
            pj = r["pairwise_jaccard"]
            L.append(f"| {name} | {r['n_draws']} | {r['union_size']} | "
                     f"{_fmt(r['median_size'], 1)} | {_fmt(pj['median'], 3)} | "
                     f"{_fmt(pj['min'], 3)} | {_fmt(pj['max'], 3)} | "
                     f"{r['in_ge_k'].get('2', '—')} | {r['in_ge_k'].get('3', '—')} |")
        L += ["", "Идентификаторы программ у каждого прогона свои; общий между розыгрышами "
              "только код (сиды входят в каждый архив). Низкий Жаккар по всем допущенным — "
              "свойство схемы, а не дефект; по сидам он читается как устойчивость гейтов "
              "к смене разбиения."]
    rc = report.get("ic_rank_corr")
    if rc:
        L += ["", "## Ранговая корреляция IC факторов между розыгрышами", "",
              f"- пар розыгрышей с >= {rc['min_common']} общими факторами: {rc['n_pairs']}; "
              f"общих факторов в паре, медиана: {_fmt(rc['median_common'], 0)}",
              f"- Спирмен по rank_ic_val: медиана {_fmt(rc['median'], 3)}, "
              f"мин {_fmt(rc['min'], 3)}, макс {_fmt(rc['max'], 3)}"]
    bv = report.get("block_views")
    if bv:
        L += ["", "## Просмотры блоков (hole_views.jsonl)", "",
              "| розыгрыш | exp | всего | по потребителям |", "|---:|---:|---:|---|"]
        for v in bv:
            by = ", ".join(f"{k}: {n}" for k, n in sorted(v["by_consumer"].items())) or "—"
            L.append(f"| {v['draw_id']:03d} | {v['exp']} | {v['views_total']} | {by} |")
        L += ["", "Стадия 2 читает блоки один раз, комбайнер второй (по схеме и семени), "
              "кластеризация третий. Число больше ожидаемого означает повторный счёт."]
    ct = report.get("campaign_test")
    if ct:
        L += ["", "## Тест кампании 2023–2024 (считается, в отбор не идёт)", "",
              "| розыгрыш | exp | рука | дней | net_pnl | calmar | sharpe | mdd |",
              "|---:|---:|---|---:|---:|---:|---:|---:|"]
        for r in ct:
            L.append(f"| {r['draw_id']:03d} | {r['exp']} | {r['arm']} | {r['n_days']} | "
                     f"{_fmt(r['net_pnl'])} | {_fmt(r['calmar'])} | {_fmt(r['sharpe'])} | "
                     f"{_fmt(r['max_drawdown'])} |")
        L += ["", "Окно 2023–2024 прочитано один раз на розыгрыш стадией wf_test после "
              "фиксации библиотеки и рук; ни один порог по нему не выбирался."]

    L += ["", "## Как читать", "",
          "Первая таблица — распределение уровня метрики МЕЖДУ разбиениями. Разброс в ней "
          "широкий по построению: каждое разбиение это своя выборка баров теста. "
          "Интервала там нет намеренно: сравнивать методы по перекрытию их разбросов "
          "нельзя, разбиение одно и то же для всех.",
          "",
          "Вторая таблица отвечает на вопрос «выигрывает ли метод у базового». Разница "
          "берётся на одном разбиении, поэтому общий вклад разбиения из неё уходит. "
          "Решает знаковый тест: он не предполагает ничего о распределении разниц. "
          "t-интервал стоит рядом, чтобы была видна величина эффекта, и опирается на "
          "примерную нормальность среднего — при двух десятках разбиений это допущение, "
          "а не факт.",
          ""]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="свод кампании розыгрышей выреза")
    ap.add_argument("--name", required=True, help="имя кампании")
    ap.add_argument("--state", default=None, help="путь к state.json (вместо --name)")
    ap.add_argument("--field", default="glued_calmar",
                    help="какое поле сводить: glued_<метрика> или holes_median_<метрика>")
    ap.add_argument("--fields", default=None,
                    help="несколько полей через запятую; перебивает --field")
    ap.add_argument("--baseline", default=BASELINE, help="базовая рука парных разниц")
    ap.add_argument("--alpha", type=float, default=0.05,
                    help="уровень t-интервала парных разниц")
    ap.add_argument("--out", default=None, help="каталог отчёта (дефолт рядом с state.json)")
    ap.add_argument("--gates", default=None,
                    help="пресет стадии 2 для чтения библиотек (дефолт из состояния)")
    args = ap.parse_args()

    state_path = Path(args.state) if args.state else \
        ROOT / "experiments" / "cutout" / "campaigns" / args.name / "state.json"
    if not state_path.is_absolute():
        state_path = ROOT / state_path
    if not state_path.is_file():
        raise SystemExit(f"нет состояния кампании {state_path}")
    state = json.loads(state_path.read_text())

    rows, missing = collect_rows(state)
    if not rows:
        raise SystemExit(f"кампания {state['name']}: ни одного посчитанного прогона "
                         f"({len(missing)} пропусков)")

    fields = [f.strip() for f in (args.fields or args.field).split(",") if f.strip()]
    per_arm, paired, spread = [], [], []
    for field in fields:
        per_arm += per_arm_table(rows, field=field)
        paired += paired_table(rows, field=field, baseline=args.baseline,
                               alpha=args.alpha)
        spread += seed_spread_table(rows, field=field)

    libs, seeds, ics, lib_missing = collect_libraries(state, gates=args.gates)
    ct_rows, ct_missing = collect_campaign_test(state)
    report = {
        "campaign": state["name"],
        "state": str(state_path.relative_to(ROOT)),
        "fields": fields,
        "baseline": args.baseline,
        "alpha": float(args.alpha),
        "n_draws": len({r["draw_id"] for r in rows}),
        "missing": missing + lib_missing
                   + (ct_missing if state["config"].get("campaign_test_eval") else []),
        "per_arm": per_arm, "paired": paired, "seed_spread": spread,
        "library_overlap": library_overlap(libs) if libs else None,
        "library_overlap_seeds": library_overlap(seeds) if seeds else None,
        "ic_rank_corr": ic_rank_corr(ics) if ics else None,
        "block_views": collect_block_views(state),
        "campaign_test": ct_rows,
    }

    out_dir = Path(args.out) if args.out else state_path.parent
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1,
                                                    default=float))
    (out_dir / "report.md").write_text(render_md(state, report))
    with (out_dir / "metrics_long.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(render_md(state, report))
    print(f"отчёт: {out_dir / 'report.md'}, {out_dir / 'metrics_long.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
