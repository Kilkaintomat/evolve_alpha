#!/usr/bin/env python
"""Профиль горячего пути одного кандидата: где на самом деле уходит время эволюции.

Зачем. На 56-ядерном сервере прогон эволюции упирается не в ядра (load average 2.78 из 56),
а в единственный процесс `run.py`, который занимает 94% одного ядра. Логи дают только
wall-clock стадий, а он в DAG на 24 параллельных кандидата смешан с ожиданием очереди.
Этот скрипт меряет тот же путь напрямую и без LLM, поэтому его числа — чистая стоимость
работы, а не стоимость плюс очередь.

Что меряется, по стадиям DAG:

  AddContext                build_context()        — чтение панели и вырез окон;
  AddPrefixContext          build_prefix_context() — она же, обрезанная (проверка причинности);
  CallProgramFunction       entrypoint(panel)      — сам фактор;
  CallValidatorFunction     validate(panel, F)     — walk-forward и симулятор книги;
  граница подпроцесса       cloudpickle панели туда и обратно + запись в pipe.

Последнее — главное подозрение. Панель (десятки МБ) сериализуется в РОДИТЕЛЬСКОМ процессе
и уезжает по stdin в каждый подпроцесс-потребитель (wrapper.py:329, :217-220), а результат
стадии контекста приезжает обратно по stdout (wrapper.py:257). Всё это происходит в том
самом event loop, который упёрт в одно ядро, поэтому секунды здесь — это секунды потолка
пропускной способности всего прогона, а не одного кандидата.

Скрипт ничего не пишет в experiments/ и не трогает Redis. Окружение (ALPHA_FIT_EXCLUDE,
ALPHA_FITNESS_END, ALPHA_PARTITION и прочее) читается как есть, поэтому профилировать
контур с вырезанными окнами надо под тем же окружением, под которым идёт прогон.

    PYTHONPATH=src .venv/bin/python scripts/profile_hotpath.py --seeds 5
    PYTHONPATH=src .venv/bin/python scripts/profile_hotpath.py --cprofile validate --top 25
    ALPHA_FIT_EXCLUDE=2015-05-25:2015-08-02 PYTHONPATH=src .venv/bin/python \
        scripts/profile_hotpath.py --seeds 3 --json prof.json
"""
from __future__ import annotations

import argparse
import cProfile
import importlib.util
import io
import json
import os
import pstats
import struct
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]

# Сколько раз родительский процесс сериализует/десериализует панель на одного кандидата.
# Считано по разводке пайплайна (config/pipeline/custom.yaml, default_pipelines.py):
# обратно приезжают две панели (AddContext, AddPrefixContext), туда уезжают три
# (CallProgramFunction и CallValidatorFunction получают полную, CallProgramFunctionPrefix —
# префиксную). Разводку можно поменять, поэтому числа вынесены во флаги.
PARENT_LOADS_PER_CANDIDATE = 2
PARENT_DUMPS_PER_CANDIDATE = 3


def _timed(fn, *args, **kwargs) -> tuple[float, object]:
    """Одно измерение: (секунды, результат)."""
    t0 = time.perf_counter()
    out = fn(*args, **kwargs)
    return time.perf_counter() - t0, out


def _load_module(path: Path, name: str):
    """Загрузить модуль из файла так же, как это делает загрузчик проблем."""
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"не удалось загрузить {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _panel_facts(panel) -> dict:
    """Размер панели в тех единицах, которые объясняют стоимость сериализации."""
    return {
        "rows": int(len(panel)),
        "cols": int(panel.shape[1]),
        "memory_mb": round(float(panel.memory_usage(deep=True).sum()) / 2**20, 2),
        "dates": int(panel.index.get_level_values("begin").nunique()),
        "secids": int(panel.index.get_level_values("secid").nunique()),
    }


def _pipe_roundtrip(payload_bytes: bytes, python: str) -> float:
    """Полный круг через подпроцесс: запись в stdin с префиксом длины и разбор на той стороне.

    Повторяет протокол wrapper.py (struct '>I' + cloudpickle) и меряет то, чего не видно
    ни в cProfile родителя, ни в логах: стоимость прокачки десятков МБ через pipe.
    """
    child = (
        "import struct,sys,cloudpickle;"
        "n=struct.unpack('>I',sys.stdin.buffer.read(4))[0];"
        "b=sys.stdin.buffer.read(n);"
        "obj=cloudpickle.loads(b);"
        "sys.stdout.write(str(len(obj)))"
    )
    t0 = time.perf_counter()
    proc = subprocess.run(
        [python, "-c", child],
        input=struct.pack(">I", len(payload_bytes)) + payload_bytes,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(f"подпроцесс упал: {proc.stderr.decode()[:400]}")
    return dt


def _cprofile(fn, *args, top: int = 25) -> str:
    """cProfile одного вызова, топ по cumtime."""
    prof = cProfile.Profile()
    prof.enable()
    fn(*args)
    prof.disable()
    buf = io.StringIO()
    pstats.Stats(prof, stream=buf).sort_stats("cumulative").print_stats(top)
    return buf.getvalue()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--problem-dir", default=str(ROOT / "src" / "alpha_factors"),
                    help="каталог проблемы: context.py, validate.py, initial_programs/")
    ap.add_argument("--seeds", type=int, default=5,
                    help="сколько сид-факторов прогнать через entrypoint и validate")
    ap.add_argument("--repeat", type=int, default=3,
                    help="повторов на построение панели (берётся медиана)")
    ap.add_argument("--cprofile", choices=("none", "context", "entrypoint", "validate"),
                    default="none", help="снять cProfile с этой стадии")
    ap.add_argument("--top", type=int, default=25, help="строк в выводе cProfile")
    ap.add_argument("--no-subprocess", action="store_true",
                    help="не мерить круг через pipe (быстрее, но без главного числа)")
    ap.add_argument("--loads-per-candidate", type=int, default=PARENT_LOADS_PER_CANDIDATE)
    ap.add_argument("--dumps-per-candidate", type=int, default=PARENT_DUMPS_PER_CANDIDATE)
    ap.add_argument("--json", default="", help="куда сложить числа (по умолчанию никуда)")
    args = ap.parse_args()

    problem = Path(args.problem_dir).resolve()
    for p in (str(ROOT / "src"), str(problem)):  # helper.py сидов лежит в каталоге проблемы
        if p not in sys.path:
            sys.path.insert(0, p)

    import cloudpickle

    print(f"каталог проблемы : {problem}")
    print(f"ALPHA_FIT_EXCLUDE: {os.environ.get('ALPHA_FIT_EXCLUDE', '(пусто)')}")
    print(f"ALPHA_FITNESS_END: {os.environ.get('ALPHA_FITNESS_END', '(по умолчанию)')}")
    print()

    ctx_mod = _load_module(problem / "context.py", "prof_context")
    val_mod = _load_module(problem / "validate.py", "prof_validate")
    out: dict = {"problem_dir": str(problem),
                 "fit_exclude": os.environ.get("ALPHA_FIT_EXCLUDE", "")}

    # --- 1. Панель -------------------------------------------------------------------
    ctx_times = [_timed(ctx_mod.build_context)[0] for _ in range(args.repeat)]
    dt, panel = _timed(ctx_mod.build_context)
    ctx_times.append(dt)
    pre_times = [_timed(ctx_mod.build_prefix_context)[0] for _ in range(args.repeat)]
    _, prefix = _timed(ctx_mod.build_prefix_context)

    out["context"] = {"median_s": round(median(ctx_times), 3), **_panel_facts(panel)}
    out["prefix_context"] = {"median_s": round(median(pre_times), 3), **_panel_facts(prefix)}
    print(f"build_context()        {out['context']['median_s']:7.3f} с   "
          f"{out['context']['rows']} строк x {out['context']['cols']} колонок, "
          f"{out['context']['memory_mb']} МБ в памяти")
    print(f"build_prefix_context() {out['prefix_context']['median_s']:7.3f} с   "
          f"{out['prefix_context']['memory_mb']} МБ")

    # --- 2. Граница подпроцесса ------------------------------------------------------
    dumps_t, blob = _timed(cloudpickle.dumps, panel)
    loads_t, _ = _timed(cloudpickle.loads, blob)
    out["serialize"] = {"dumps_s": round(dumps_t, 3), "loads_s": round(loads_t, 3),
                        "bytes_mb": round(len(blob) / 2**20, 2)}
    print(f"\ncloudpickle.dumps      {dumps_t:7.3f} с   {out['serialize']['bytes_mb']} МБ")
    print(f"cloudpickle.loads      {loads_t:7.3f} с")

    if not args.no_subprocess:
        pipe_t = _pipe_roundtrip(blob, sys.executable)
        out["serialize"]["pipe_roundtrip_s"] = round(pipe_t, 3)
        print(f"круг через pipe        {pipe_t:7.3f} с   "
              f"(запуск подпроцесса + запись {out['serialize']['bytes_mb']} МБ + разбор)")

    # --- 3. Фактор и валидатор -------------------------------------------------------
    seed_dir = problem / "initial_programs"
    seeds = sorted(seed_dir.glob("seed_*.py"))[: args.seeds]
    rows = []
    for i, seed in enumerate(seeds):
        try:
            mod = _load_module(seed, f"prof_seed_{i}")
            ep_t, factor = _timed(mod.entrypoint, panel)
            va_t, metrics = _timed(val_mod.validate, panel, factor)
            fit = float(metrics.get("fitness", float("nan"))) if isinstance(metrics, dict) else float("nan")
            rows.append({"seed": seed.name, "entrypoint_s": round(ep_t, 3),
                         "validate_s": round(va_t, 3), "fitness": round(fit, 4)})
        except Exception as e:  # сид может быть сломан — это не повод ронять профиль
            rows.append({"seed": seed.name, "error": f"{type(e).__name__}: {e}"[:200]})
    out["seeds"] = rows

    print(f"\n{'сид':<32}{'entrypoint':>12}{'validate':>12}{'fitness':>12}")
    for r in rows:
        if "error" in r:
            print(f"{r['seed']:<32}{r['error']}")
        else:
            print(f"{r['seed']:<32}{r['entrypoint_s']:>11.3f}с{r['validate_s']:>11.3f}с"
                  f"{r['fitness']:>12.4f}")

    ok = [r for r in rows if "error" not in r]
    if not ok:
        print("\nни один сид не посчитался — итог не считаю")
        return 1
    ep_med = median(r["entrypoint_s"] for r in ok)
    va_med = median(r["validate_s"] for r in ok)

    # --- 4. Итог: что из этого лежит на упёртом ядре ---------------------------------
    parent_s = args.loads_per_candidate * loads_t + args.dumps_per_candidate * dumps_t
    worker_s = out["context"]["median_s"] + out["prefix_context"]["median_s"] + 2 * ep_med + va_med
    out["summary"] = {
        "entrypoint_median_s": round(ep_med, 3),
        "validate_median_s": round(va_med, 3),
        "parent_serialization_s": round(parent_s, 3),
        "worker_s": round(worker_s, 3),
        "parent_bound_candidates_per_hour": round(3600 / parent_s, 1) if parent_s > 0 else None,
    }

    print(f"\n{'—' * 64}")
    print(f"в подпроцессах, параллелится по ядрам : {worker_s:7.2f} с на кандидата")
    print(f"в родителе, НЕ параллелится           : {parent_s:7.2f} с на кандидата"
          f"  ({args.loads_per_candidate} x loads + {args.dumps_per_candidate} x dumps)")
    if parent_s > 0:
        print(f"потолок из-за родителя                : {3600 / parent_s:7.0f} кандидатов в час")
    print("Потолок — верхняя оценка: в родителе крутится ещё Redis, логи и обход архива,")
    print("поэтому реальная пропускная способность ниже. Если потолок близок к тому, что")
    print("видно в логах прогона, узкое место найдено и лечится границей подпроцесса,")
    print("а не ядрами и не --parallel.")

    # --- 5. cProfile по требованию ---------------------------------------------------
    if args.cprofile != "none":
        print(f"\n{'—' * 64}\ncProfile: {args.cprofile}\n")
        if args.cprofile == "context":
            print(_cprofile(ctx_mod.build_context, top=args.top))
        else:
            mod = _load_module(seeds[0], "prof_seed_cp")
            factor = mod.entrypoint(panel)
            if args.cprofile == "entrypoint":
                print(_cprofile(mod.entrypoint, panel, top=args.top))
            else:
                print(_cprofile(val_mod.validate, panel, factor, top=args.top))

    if args.json:
        Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
        print(f"числа записаны в {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
