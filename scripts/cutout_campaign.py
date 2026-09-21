#!/usr/bin/env python
"""Кампания розыгрышей выреза: эволюция, отбор и три метода на каждом разбиении.

Один розыгрыш — это одно разбиение панели на видимую часть (train эволюции) и дыры
(тест). Кампания берёт подмножество готового пула (`scripts/cutout_draws.py`) и прогоняет
на каждом его элементе одну и ту же цепочку:

    evolve      эволюция с ALPHA_FIT_EXCLUDE: ни один бар дыры не доходит до кандидата
    archive     выкладка терминального архива redis в experiments/exp_<N>/all_elites
    check       доказательство постфактум, что дыры не были видны (В-1.3)
    stage2      гейты strong на окне допуска, собранном из дыр
    library     досье допущенных факторов -> experiments/exp_<N>/selected_strong
    redis_stop  снимок и гашение redis прогона: 20 поднятых redis не помещаются в память
    wf          equal_rank, ic_blend и YetiRank по walk-forward, метрики книги B2 на дырах

Порядок жёсткий, каждая стадия отмечается в состоянии кампании, повторный запуск
доделывает недоделанное и не переигрывает готовое. Состояние лежит в
`experiments/cutout/campaigns/<имя>/state.json` и содержит всё, что нужно для отчёта:
какие розыгрыши выбраны, каким семенем выбраны, какой номер эксперимента у каждого,
какие семена ушли в обучение методов.

**Семя обучения фиксируется.** `--wf-seed` задаёт базовое семя, из которого
`wf_rankers.seed_for` выводит семена Optuna и CatBoost для каждого блока. При одном
семени на все розыгрыши разброс результата между розыгрышами — это разброс ПО
РАЗБИЕНИЯМ, и доверительный интервал по нему читается однозначно. Ключ `--wf-repeats`
повторяет обучение на тех же розыгрышах с другими семенами (`--wf-seed` + 0, 1, 2, …) —
это отдельный источник разброса, разброс ПО СЕМЕНАМ, и в отчёте он не смешивается с
первым.

Эволюция запускается синхронно (ALPHA_RUN_IN_TMUX=1 у лончера), поэтому саму кампанию
надо запускать в tmux:

    tmux new-session -d -s cutout_c1 \\
      'PYTHONPATH=src .venv/bin/python scripts/cutout_campaign.py --name c1 \\
         --n-draws 20 --pick-seed 20260908 --exp-base 401 --epochs 100'

Сухой прогон печатает весь список команд и оценку бюджета, ничего не запуская:

    PYTHONPATH=src .venv/bin/python scripts/cutout_campaign.py --name c1 \\
        --n-draws 20 --pick-seed 20260908 --exp-base 401 --dry-run

TEST 2025+ не открывается ни на одной стадии: --open-holdout кампании нет намеренно.
Тестовое окно кампании (2023-2024) объявляется в конфигурации (`--campaign-test-window`,
переменная ALPHA_CAMPAIGN_TEST у всех офлайн-стадий): загрузчик панели вырезает его сам,
и ни стадия 2, ни обучение методов прочитать его случайно не могут. Разовое чтение —
стадия `wf_test` (ключ `--campaign-test`), последняя в цепочке, с ALPHA_CAMPAIGN_TEST_OK=1
и одноразовой меткой на розыгрыш; результат пишется, в отбор не идёт (п.12 постановки).
`--seeds-control` добавляет стадии `wf_seeds:*`: те же схемы и руки на одних сидах
(п.13, маржинальная ценность эволюции).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

PY = str(ROOT / ".venv" / "bin" / "python")
SCHEMES = ("holes", "continuous", "expanding")
STAGE_ORDER = ("evolve", "archive", "check", "stage2", "library", "redis_stop", "wf")
# Необязательные стадии, включаемые ключами кампании: --seeds-control, --campaign-test.
OPTIONAL_STAGES = ("wf_seeds", "wf_test")


@dataclass
class Job:
    """Один запуск: стадия, команда, добавка к окружению, файл лога."""

    stage: str
    argv: list[str]
    env: dict[str, str] = field(default_factory=dict)
    optional: bool = False

    @property
    def key(self) -> str:
        return self.stage


# --- выбор розыгрышей ---------------------------------------------------------------

def select_draws(catalog: dict, *, draws: str | None = None, n_draws: int | None = None,
                 pick_seed: int | None = None) -> tuple[list[dict], dict]:
    """Подмножество пула: либо явный список номеров, либо случайные n_draws по семени.

    Возвращает выбранные записи каталога и протокол выбора. Протокол пишется в состояние
    кампании, потому что «взяли двадцать случайных» без записанного семени и списка
    номеров нельзя ни проверить, ни повторить.
    """
    pool = catalog["draws"]
    by_id = {int(e["draw_id"]): e for e in pool}

    if draws:
        ids = [int(x) for x in str(draws).replace(" ", "").split(",") if x != ""]
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise SystemExit(f"в пуле нет розыгрышей {missing}; есть 0..{len(pool) - 1}")
        if len(set(ids)) != len(ids):
            raise SystemExit(f"список --draws содержит повторы: {draws}")
        how = {"mode": "explicit", "draws": ids}
    else:
        if not n_draws:
            raise SystemExit("задайте либо --draws, либо --n-draws")
        if n_draws > len(pool):
            raise SystemExit(f"--n-draws={n_draws}: в пуле только {len(pool)} розыгрышей")
        if pick_seed is None:
            raise SystemExit("--n-draws требует --pick-seed: без него выбор не повторить")
        rng = np.random.default_rng(int(pick_seed))
        ids = sorted(int(i) for i in rng.choice(len(pool), size=n_draws, replace=False))
        how = {"mode": "random", "pick_seed": int(pick_seed), "n_draws": int(n_draws),
               "pool_size": len(pool), "draws": ids}

    return [by_id[i] for i in ids], how


# --- команды стадий -----------------------------------------------------------------

def stage_env(cfg: dict, entry: dict, *, redis_port: int | None = None) -> dict[str, str]:
    """Окружение офлайн-стадий. Повторяет COMMON_ENV из scripts/postrun_alpha.sh.

    Вырез уходит в окружение обязательно: без ALPHA_FIT_EXCLUDE стадия 2 собрала бы
    окно допуска 2023-2024, то есть судила бы кандидата по барам, которые эволюция
    видела, и молча — отчёт бы не отличался по форме.
    """
    contract = str(ROOT / "src" / "alpha_factors_run" / f"exp{entry['exp']}")
    env = {
        "ALPHA_TARGET_MODE": "market",
        "ALPHA_MARKET_PROVIDER": "imoex",
        "ALPHA_BOOK": "long",
        "ALPHA_FITNESS_BOOK": cfg["fitness_book"],
        "ALPHA_FITNESS_METRIC": cfg["fitness"],
        "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
        "PYTHONPATH": f"src:{contract}",
        "ALPHA_HELPER_DIR": contract,
        "ALPHA_FIT_EXCLUDE": entry["alpha_fit_exclude"],
        "ALPHA_FIT_EXCLUDE_EMBARGO": str(cfg["embargo_bars"]),
    }
    if cfg.get("campaign_test"):
        # Замок на тест кампании: загрузчик вырежет окно из любой панели офлайн-стадий.
        env["ALPHA_CAMPAIGN_TEST"] = str(cfg["campaign_test"])
    if redis_port:
        env["ALPHA_REDIS_HOST"] = "127.0.0.1"
        env["ALPHA_REDIS_PORT"] = str(redis_port)
    return env


def wf_out_dir(exp: int, scheme: str, seed: int, base_seed: int, *,
               seeds_only: bool = False) -> Path:
    """Каталог результатов одного обучения: семя в имени только у повторов, «_seeds» —
    у контроля «только сиды»."""
    tail = scheme + ("_seeds" if seeds_only else "")
    if seed != base_seed:
        tail += f"_seed{seed}"
    return ROOT / "experiments" / f"exp_{exp}" / "cutout_wf" / tail


def build_jobs(entry: dict, cfg: dict, *, redis_port: int | None = None) -> list[Job]:
    """Полная цепочка стадий одного розыгрыша в порядке исполнения."""
    exp = int(entry["exp"])
    manifest = str(ROOT / entry["manifest"]) if not Path(entry["manifest"]).is_absolute() \
        else entry["manifest"]
    env = stage_env(cfg, entry)
    env_redis = stage_env(cfg, entry, redis_port=redis_port)

    jobs = [
        Job("evolve", [
            # Имя прогона — exp<N>, а не <N>: из него лончер выводит каталог контракта
            # src/alpha_factors_run/exp<N>, куда потом смотрят и стадии, и cutout_wf.
            "bash", "scripts/run_alpha.sh", "--name", f"exp{exp}",
            "--model", cfg["model"], "--epochs", str(cfg["epochs"]),
            "--candidates", str(cfg["candidates"]), "--parallel", str(cfg["parallel"]),
            "--dags", str(cfg["dags"]), "--fitness", cfg["fitness"],
            "--seeds", cfg["seeds"], "--fitness-book", cfg["fitness_book"],
            "--contour", cfg["contour"],
            "--fit-exclude", manifest,
            "--fit-exclude-embargo", str(cfg["embargo_bars"]),
            "--no-postrun",
        ], {"ALPHA_RUN_IN_TMUX": "1"}),
        Job("archive", [
            PY, "scripts/build_experiment.py", "--exp", str(exp),
            "--redis-db", "0", "--prefix", "alpha_factors",
        ], env_redis),
        Job("check", [
            PY, "scripts/check_fit_exclude.py", "--exp", str(exp),
        ], env),
        Job("stage2", [
            PY, "scripts/run_stage2.py", "--exp", str(exp),
            "--gates", cfg["gates"], "--book", "long_only",
        ], {**env, "ALPHA_STAGE2_BOOK": "topk", "ALPHA_STAGE2_B2": cfg["stage2_b2"]}),
        Job("library", [
            PY, "scripts/export_selected.py", "--exp", str(exp),
            "--variant", cfg["gates"], "--redis-db", "0", "--prefix", "alpha_factors",
        ] + (["--redis-port", str(redis_port)] if redis_port else []), env),
        # Гашение redis идёт ДО обучения методов: на маке 8 ГБ, и архив второго прогона
        # не поместится рядом с кубом признаков первого.
        Job("redis_stop", [
            "bash", "scripts/stop_alpha.sh", "--name", f"exp{exp}", "--shutdown",
        ], {}, optional=True),
    ]

    def _wf_argv(scheme: str, seed: int, out: Path, extra: list[str]) -> list[str]:
        return [
            PY, "scripts/cutout_wf_rankers.py", "--exp", str(exp),
            "--scheme", scheme, "--manifest", manifest,
            "--factors", str(ROOT / "experiments" / f"exp_{exp}" / f"selected_{cfg['gates']}"),
            "--arms", ",".join(cfg["arms"]),
            "--seed", str(seed), "--n-trials", str(cfg["n_trials"]),
            "--threads", str(cfg["threads"]),
            "--out", str(out),
        ] + extra

    for seed in cfg["wf_seeds"]:
        for scheme in cfg["schemes"]:
            out = wf_out_dir(exp, scheme, seed, cfg["wf_seeds"][0])
            jobs.append(Job(f"wf:{scheme}:seed{seed}", _wf_argv(scheme, seed, out, []), env))
    if cfg.get("seeds_control"):
        # Контроль «только сиды» (п.13): те же схемы, руки и блоки на пуле сидов без
        # эволюции; разница с основной библиотекой — маржинальная ценность эволюции.
        for seed in cfg["wf_seeds"]:
            for scheme in cfg["schemes"]:
                out = wf_out_dir(exp, scheme, seed, cfg["wf_seeds"][0], seeds_only=True)
                jobs.append(Job(f"wf_seeds:{scheme}:seed{seed}",
                                _wf_argv(scheme, seed, out, ["--only-source", "seed"]), env))
    if cfg.get("campaign_test_eval"):
        # Тест кампании (п.12): последняя стадия, один раз на розыгрыш, после того как
        # библиотека и все руки зафиксированы. Разрешение — только у этой стадии.
        out = ROOT / "experiments" / f"exp_{exp}" / "cutout_wf" / "campaign_test"
        jobs.append(Job("wf_test",
                        _wf_argv(cfg["schemes"][0], cfg["wf_seeds"][0], out,
                                 ["--campaign-test"]),
                        {**env, "ALPHA_CAMPAIGN_TEST_OK": "1"}))
    return jobs


# --- состояние кампании -------------------------------------------------------------

def new_state(*, name: str, cfg: dict, catalog_path: str, selection: list[dict],
              how: dict) -> dict:
    entries = []
    for i, e in enumerate(selection):
        entries.append({
            "draw_id": int(e["draw_id"]),
            "seed": int(e["seed"]),
            "manifest": e["manifest"],
            "alpha_fit_exclude": e["alpha_fit_exclude"],
            "gate_bars": int(e["gate_bars"]),
            "exp": int(cfg["exp_base"]) + i,
            "redis_port": None,
            "stages": {},
        })
    return {
        "schema_version": "1.0.0",
        "kind": "cutout_campaign",
        "name": name,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "catalog": catalog_path,
        "selection": how,
        "config": cfg,
        "draws": entries,
    }


def redis_port_of(exp: int) -> int | None:
    """Порт redis прогона из его паспорта; None, пока эволюция не стартовала."""
    meta = ROOT / "experiments" / f"exp_{exp}" / "run_meta.json"
    if not meta.is_file():
        return None
    try:
        return int(json.loads(meta.read_text()).get("redis_port") or 0) or None
    except (json.JSONDecodeError, ValueError):
        return None


def pending(entry: dict, jobs: list[Job], *, force: set[str]) -> list[Job]:
    """Стадии, которые ещё не отмечены успешными (или названы в --force-stage)."""
    done = entry.get("stages") or {}
    out = []
    for job in jobs:
        rec = done.get(job.key)
        stage_name = job.stage.split(":")[0]
        if rec and rec.get("status") == "ok" and stage_name not in force and \
                job.key not in force:
            continue
        out.append(job)
    return out


# --- исполнение ---------------------------------------------------------------------

def run_job(job: Job, *, log_dir: Path, exp: int, dry: bool, tag: str = "   ") -> dict:
    log_path = log_dir / f"exp{exp}_{job.key.replace(':', '_')}.log"
    if dry:
        printable = " ".join(job.argv)
        print(f"{tag} [{job.key}] {printable}")
        return {"status": "dry", "log": str(log_path.relative_to(ROOT))}

    env = {**os.environ, **job.env}
    log_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with log_path.open("a") as fh:
        fh.write(f"\n===== {job.key} {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        fh.write(" ".join(job.argv) + "\n")
        fh.flush()
        rc = subprocess.call(job.argv, cwd=str(ROOT), env=env, stdout=fh, stderr=fh)
    return {
        "status": "ok" if rc == 0 else ("warn" if job.optional else "fail"),
        "rc": int(rc),
        "seconds": round(time.time() - t0, 1),
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "log": str(log_path.relative_to(ROOT)),
    }


def run_one_draw(entry: dict, *, state: dict, state_path: Path, log_dir: Path,
                 dry: bool, force: set[str], lock: threading.Lock) -> bool:
    """Цепочка одного розыгрыша. Возвращает True при отказе.

    Розыгрыши независимы: свой номер эксперимента, свой redis, свой каталог. Поэтому
    несколько цепочек идут параллельно, а общий файл состояния пишется под замком.
    """
    cfg = state["config"]
    exp = int(entry["exp"])
    tag = f"[{entry['draw_id']:03d}/exp_{exp}]"
    port = entry.get("redis_port") or redis_port_of(exp)
    jobs = build_jobs(entry, cfg, redis_port=port)
    todo = pending(entry, jobs, force=force)
    if not todo:
        print(f"{tag} всё посчитано, пропускаю")
        return False

    for job in todo:
        # Паспорт прогона появляется на стадии evolve, порт из него нужен стадиям
        # archive и library: пересобираем команды, как только он стал известен.
        if job.stage in ("archive", "library") and not port:
            port = redis_port_of(exp)
            if port:
                entry["redis_port"] = port
                jobs = build_jobs(entry, cfg, redis_port=port)
                job = next(j for j in jobs if j.key == job.key)
        rec = run_job(job, log_dir=log_dir, exp=exp, dry=dry, tag=tag)
        if not dry:
            entry.setdefault("stages", {})[job.key] = rec
            with lock:
                state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        if rec["status"] == "fail":
            print(f"{tag} [{job.key}] ОТКАЗ rc={rec['rc']}, лог {rec['log']}")
            print(f"{tag} розыгрыш брошен, остальные продолжают")
            return True
        if not dry:
            mark = "ok" if rec["status"] == "ok" else f"warn rc={rec['rc']}"
            print(f"{tag} [{job.key}] {mark} за {rec['seconds']:.0f}с", flush=True)
        if job.stage == "evolve" and not dry:
            entry["redis_port"] = port = redis_port_of(exp)
    return False


def run_campaign(state: dict, *, state_path: Path, log_dir: Path, dry: bool,
                 force: set[str], jobs: int = 1) -> int:
    lock = threading.Lock()

    def one(entry: dict) -> bool:
        return run_one_draw(entry, state=state, state_path=state_path, log_dir=log_dir,
                            dry=dry, force=force, lock=lock)

    if jobs <= 1:
        return sum(one(e) for e in state["draws"])
    # Розыгрыши разложены по потокам, а не по процессам: поток здесь только ждёт
    # subprocess, вся работа идёт в дочерних процессах, и GIL ничему не мешает.
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return sum(pool.map(one, state["draws"]))


# --- бюджет -------------------------------------------------------------------------

def check_llm_egress() -> str:
    """Достаёт ли процесс до OpenRouter. Прокси берётся из окружения, как у эволюции.

    На сервере прямой выход закрыт по географии (403 от Cloudflare), и туда ходят через
    обратный SOCKS с мака. Туннель падает вместе с ноутбуком, поэтому проверка стоит до
    запуска: иначе кампания молча сожгла бы эпохи на неудавшихся мутациях.
    """
    try:
        import httpx

        r = httpx.get("https://openrouter.ai/api/v1/models", timeout=20)
        proxy = os.environ.get("ALL_PROXY") or os.environ.get("HTTPS_PROXY") or "прямо"
        if r.status_code == 200:
            return f"ok ({proxy}, {len(r.json().get('data', []))} моделей)"
        return f"ОТКАЗ: код {r.status_code} ({proxy})"
    except Exception as exc:  # noqa: BLE001 - причина важнее типа
        return f"ОТКАЗ: {type(exc).__name__}: {exc}"


def budget_lines(state: dict) -> list[str]:
    cfg = state["config"]
    n = len(state["draws"])
    n_wf = n * len(cfg["schemes"]) * len(cfg["wf_seeds"])
    return [
        f"розыгрышей: {n}, номера exp: "
        f"{', '.join(str(e['exp']) for e in state['draws'])}",
        f"эволюций: {n} × {cfg['epochs']} эпох × {cfg['candidates']} кандидатов "
        f"(модель {cfg['model']})",
        f"стадий 2: {n} на окне допуска из дыр (гейты {cfg['gates']}, "
        f"вторая книга ALPHA_STAGE2_B2={cfg['stage2_b2']})",
        f"обучений методов: {n_wf} прогонов "
        f"({len(cfg['arms'])} руки × {len(cfg['schemes'])} схем × "
        f"{len(cfg['wf_seeds'])} семян)",
        f"семена обучения: {cfg['wf_seeds']} (разброс по разбиениям читается при одном "
        f"семени; несколько семян дают отдельный разброс по семенам)",
        f"тестовое окно кампании: {cfg.get('campaign_test') or 'не объявлено'}"
        + (" — читается один раз на розыгрыш стадией wf_test"
           if cfg.get("campaign_test_eval") else " — не читается"),
        f"контроль «только сиды»: {'да' if cfg.get('seeds_control') else 'нет'}",
    ]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="кампания розыгрышей выреза: эволюция + отбор + три метода")
    ap.add_argument("--name", required=True, help="имя кампании (каталог состояния и логов)")
    ap.add_argument("--catalog", default=None,
                    help="пул розыгрышей (дефолт experiments/cutout/draws/catalog.json)")
    ap.add_argument("--draws", default=None,
                    help="явные номера розыгрышей через запятую, например 3,7,12")
    ap.add_argument("--n-draws", type=int, default=None,
                    help="сколько розыгрышей взять из пула случайно (нужен --pick-seed)")
    ap.add_argument("--pick-seed", type=int, default=None,
                    help="семя выбора розыгрышей; пишется в состояние кампании")
    ap.add_argument("--exp-base", type=int, default=None,
                    help="номер эксперимента первого розыгрыша; дальше подряд")

    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--candidates", type=int, default=40)
    ap.add_argument("--parallel", type=int, default=25)
    ap.add_argument("--dags", type=int, default=12)
    ap.add_argument("--model", default="google/gemini-3.1-flash-lite")
    ap.add_argument("--fitness", default="ic")
    ap.add_argument("--fitness-book", choices=("b1", "b2"), default="b1")
    ap.add_argument("--seeds", default="alpha_448")
    ap.add_argument("--contour", choices=("daily", "intraday_hour"), default="daily")
    ap.add_argument("--embargo-bars", type=int, default=0)

    ap.add_argument("--gates", choices=("strong", "ensemble", "research_relaxed",
                                        "paper_strict"), default="strong",
                    help="набор порогов стадии 2; strong пишет stage2_report_strong.json "
                         "и даёт библиотеку selected_strong")
    ap.add_argument("--stage2-b2", choices=("all", "admitted", "off"), default="all",
                    help="вторая книга стадии 2 (ALPHA_STAGE2_B2). all повторяет прежние "
                         "прогоны и стоит ~3 с на кандидата; admitted считает её только "
                         "допущенным и режет стадию 2 в разы")

    ap.add_argument("--schemes", default="holes",
                    help="схемы walk-forward через запятую: " + ", ".join(SCHEMES))
    ap.add_argument("--arms", default="equal_rank,ic_blend,catboost_yetirank")
    ap.add_argument("--wf-seed", type=int, default=42,
                    help="базовое семя обучения методов; одно и то же на всех розыгрышах")
    ap.add_argument("--wf-repeats", type=int, default=1,
                    help="сколько семян обучения на розыгрыш (--wf-seed, +1, +2, …); "
                         ">1 даёт отдельный разброс по семенам")
    ap.add_argument("--n-trials", type=int, default=8, help="трейлов Optuna у YetiRank")
    ap.add_argument("--threads", type=int, default=1)

    from foundation.splits import VAL_END, VAL_START
    ap.add_argument("--campaign-test-window",
                    default=f"{VAL_START.date()}:{VAL_END.date()}",
                    help="тестовое окно кампании (ALPHA_CAMPAIGN_TEST): загрузчик вырезает "
                         "его из панели всех офлайн-стадий; пустая строка = не объявлять")
    ap.add_argument("--campaign-test", action="store_true",
                    help="добавить последнюю стадию wf_test: разовая оценка библиотеки и "
                         "каждой руки на тестовом окне кампании (п.12); в отбор не идёт")
    ap.add_argument("--seeds-control", action="store_true",
                    help="добавить стадии wf_seeds: те же схемы и руки на одних сидах (п.13)")

    ap.add_argument("--jobs", type=int, default=1,
                    help="сколько розыгрышей считать одновременно. Каждый занимает "
                         "--dags ядер под кандидатов; на 56-ядерном сервере разумно "
                         "--jobs 4 --dags 12. На маке (8 ядер) оставить 1")
    ap.add_argument("--force-stage", default="",
                    help="переcчитать эти стадии, даже если они отмечены готовыми")
    ap.add_argument("--dry-run", action="store_true",
                    help="напечатать бюджет и все команды, ничего не запуская")
    ap.add_argument("--yes", action="store_true", help="не спрашивать подтверждения")
    args = ap.parse_args()

    camp_dir = ROOT / "experiments" / "cutout" / "campaigns" / args.name
    state_path = camp_dir / "state.json"
    log_dir = camp_dir / "logs"

    schemes = [s.strip() for s in args.schemes.split(",") if s.strip()]
    for s in schemes:
        if s not in SCHEMES:
            raise SystemExit(f"неизвестная схема {s!r}; есть: {', '.join(SCHEMES)}")

    if state_path.exists():
        state = json.loads(state_path.read_text())
        print(f"кампания {args.name}: продолжаю по {state_path}")
        if args.exp_base and int(args.exp_base) != int(state["config"]["exp_base"]):
            raise SystemExit(
                f"--exp-base={args.exp_base} расходится с состоянием "
                f"({state['config']['exp_base']}): номера эксперимента менять нельзя")
    else:
        if args.exp_base is None:
            raise SystemExit("новой кампании нужен --exp-base")
        catalog_path = Path(args.catalog) if args.catalog else \
            ROOT / "experiments" / "cutout" / "draws" / "catalog.json"
        if not catalog_path.is_absolute():
            catalog_path = ROOT / catalog_path
        if not catalog_path.is_file():
            raise SystemExit(f"нет пула розыгрышей {catalog_path}: "
                             f"сначала scripts/cutout_draws.py")
        catalog = json.loads(catalog_path.read_text())
        selection, how = select_draws(catalog, draws=args.draws, n_draws=args.n_draws,
                                      pick_seed=args.pick_seed)
        cfg = {
            "exp_base": int(args.exp_base),
            "epochs": int(args.epochs), "candidates": int(args.candidates),
            "parallel": int(args.parallel), "dags": int(args.dags),
            "model": args.model, "fitness": args.fitness,
            "fitness_book": args.fitness_book, "seeds": args.seeds,
            "contour": args.contour, "embargo_bars": int(args.embargo_bars),
            "gates": args.gates, "stage2_b2": args.stage2_b2,
            "schemes": schemes,
            "arms": [a.strip() for a in args.arms.split(",") if a.strip()],
            "wf_seeds": [int(args.wf_seed) + i for i in range(int(args.wf_repeats))],
            "n_trials": int(args.n_trials), "threads": int(args.threads),
            "variant": catalog.get("variant"),
            "weeks_per_year": catalog.get("weeks_per_year"),
            "campaign_test": (args.campaign_test_window or "").strip() or None,
            "campaign_test_eval": bool(args.campaign_test),
            "seeds_control": bool(args.seeds_control),
        }
        if args.campaign_test and not cfg["campaign_test"]:
            raise SystemExit("--campaign-test требует объявленного --campaign-test-window")
        state = new_state(name=args.name, cfg=cfg,
                          catalog_path=str(catalog_path.relative_to(ROOT))
                          if catalog_path.is_relative_to(ROOT) else str(catalog_path),
                          selection=selection, how=how)
        # Номер эксперимента переиспользовать нельзя: к нему привязаны архив и замок
        # холдаута. Проверка идёт до первой эволюции, а не после часа счёта.
        busy = [e["exp"] for e in state["draws"]
                if (ROOT / "experiments" / f"exp_{e['exp']}").exists()]
        if busy:
            raise SystemExit(f"номера экспериментов заняты: {busy}. Возьмите другой "
                             f"--exp-base")
        if not args.dry_run:
            camp_dir.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1))

    print(f"\nкампания {args.name}")
    for line in budget_lines(state):
        print(f"  {line}")
    if args.jobs > 1:
        print(f"  параллельно: {args.jobs} розыгрышей одновременно, "
              f"{args.jobs * state['config']['dags']} ядер под кандидатов")
    egress = check_llm_egress()
    print(f"  доступ к OpenRouter: {egress}")
    if egress.startswith("ОТКАЗ") and not args.dry_run:
        raise SystemExit(
            "эволюция без LLM не пойдёт. На сервере прямой выход закрыт по географии; "
            "поднимите обратный SOCKS с мака (ssh -f -N -R 1080 iana_advanced_cpu) и "
            "экспортируйте ALL_PROXY=socks5h://127.0.0.1:1080")

    if args.dry_run:
        print("\n[dry-run] команды:")
        for entry in state["draws"]:
            print(f"  розыгрыш {entry['draw_id']:03d} -> exp_{entry['exp']}")
            for job in build_jobs(entry, state["config"],
                                  redis_port=entry.get("redis_port")):
                print(f"    [{job.key}] {' '.join(job.argv)}")
        return 0

    if not args.yes:
        ans = input("\nЗапускать кампанию? [y/N] ").strip().lower()
        if ans not in ("y", "yes", "д", "да"):
            print("запуск отменён")
            return 1

    force = {s.strip() for s in args.force_stage.split(",") if s.strip()}
    failures = run_campaign(state, state_path=state_path, log_dir=log_dir,
                            dry=False, force=force, jobs=int(args.jobs))
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    print(f"\nсостояние: {state_path}")
    if failures:
        print(f"розыгрышей с отказом: {failures}. Перезапуск доделает недоделанное")
    else:
        print("все розыгрыши посчитаны; отчёт: scripts/cutout_campaign_report.py "
              f"--name {args.name}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
