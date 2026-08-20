#!/usr/bin/env python
"""exp30_extended_rankers: walk-forward ранжирующие руки поверх гонки комбайнеров B2 k3n2.

Расширение сохранённой гонки Яны от 19 августа (experiments/holdout26_combiners/b2_k3n2
и b2_k3n2_strong) шестью НОВЫМИ walk-forward руками. Старые результаты не
пересчитываются и не трогаются: этот скрипт пишет только в свой корень
experiments/holdout26_combiners/exp30_extended_rankers/, а каталоги Яны закрыты
жёстким предохранителем (_assert_writable).

Что общего с гонкой Яны (замороженные условия):
  панель data/panel_holdout_202603_202607, контракт src/alpha_factors_run/exp22,
  паспорт experiments/exp_22/run_meta.json, замок отложенной выборки
  experiments/exp_22/test/UNLOCKED_ONCE.flag; книга B2 top_k=3 / n_drop=2,
  комиссия 3 бп за сторону, та же вселенная, лаг исполнения, резидуальный таргет,
  бета-нейтрализация, гросс/потолок и правила удержания
  (simulate_beta_neutral / simulate_dual_rank_beta_neutral);
  те же пять окон отчёта fit / val / w202501 / w202601 / w202603 и та же механика
  карт, что в scripts/combiners_b2_k3n2.py (композит на всю панель, правый край
  окна режется по индексу, левый край панели не трогается).

Что нового: скор не фитится один раз на TRAIN, а собирается скользящим контуром
train-100 / tune-30 / OOS-30, шаг 30 (протокол ноутбуков 05/06), поэтому КАЖДЫЙ
прогноз вневыборочный, включая окно fit. Хвосты train и tune обрезаются на skip
баров (лаг таргета), OOS-блоки не пересекаются и склеиваются без дублей.

Руки:
  equal_rank_wf                  знаки факторов по mean daily RankIC на train-100,
                                 веса по модулю равны (обучения нет);
  ic_blend_wf                    веса ICIR по train-100 (обучения нет);
  lambdarank_wf                  LightGBM LambdaRank, тот же контур и та же
                                 целевая функция подбора, что у single YetiRank;
  catboost_yetirank_wf           один CatBoostRanker/YetiRank, общий скор;
  dual_catboost_yetirank_wf      два независимых CatBoostRanker: long-голова учится
                                 на percentile rank(+резидуал), short на rank(-резидуал);
  dual_catboost_yetirank_eq50_wf 50/50 percentile-rank смесь каждой головы с
                                 rolling EqualRank (+EQ у long, -EQ у short).

Целевая функция подбора (top-3, а не top-10 ноутбуков: книга торгует k=3):
  single-score:  mean(y в предсказанном top-3) - mean(y в предсказанном bottom-3);
  long-голова:   mean(y в top-3);  short-голова:  mean(-y в top-3).
Портфельных метрик OOS/TEST в целевой функции нет. Optuna: 8 детерминированных
трейлов на модель/голову, ранний стоп только по tune-30, фиксированные сиды.
Тихого фолбэка в ic_blend нет: несостоявшееся обучение это явная ошибка.

Запуск (долгий, только tmux):
    PYTHONPATH=src .venv/bin/python scripts/exp30_extended_rankers.py \\
        --exp 22 --factors experiments/exp_22/selected --library-tag base \\
        --anchor experiments/exp_22/backtest \\
        --out experiments/holdout26_combiners/exp30_extended_rankers \\
        --cache experiments/holdout26_combiners/wides/exp_22 --seed 42
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_ID = "exp30_extended_rankers"
REFERENCE_COMMIT = "main@8fd586681"
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
COMB_ROOT = ROOT / "experiments" / "holdout26_combiners"

ARMS = (
    "equal_rank_wf",
    "ic_blend_wf",
    "lambdarank_wf",
    "catboost_yetirank_wf",
    "dual_catboost_yetirank_wf",
    "dual_catboost_yetirank_eq50_wf",
)
DUAL_ARMS = frozenset({"dual_catboost_yetirank_wf", "dual_catboost_yetirank_eq50_wf"})
# arm -> руки, чьи кэши скорингов ему нужны
ARM_DEPENDENCIES: dict[str, tuple[str, ...]] = {
    "dual_catboost_yetirank_eq50_wf": ("dual_catboost_yetirank_wf", "equal_rank_wf"),
}

# окна отчёта как в scripts/combiners_b2_k3n2.py: None = конец панели
WINDOW_DEFS: dict[str, tuple[str, str | None]] = {
    "fit": ("2014-01-01", "2022-12-31"),
    "val": ("2023-01-01", "2024-12-31"),
    "w202501": ("2025-01-01", None),
    "w202601": ("2026-01-01", None),
    "w202603": ("2026-03-01", None),
}

# Каталоги, в которые этот скрипт не пишет НИКОГДА: сохранённые результаты гонки
# Яны и удалённые временные прогоны, которые нельзя брать входами исследования.
FROZEN_DIRS = (
    COMB_ROOT / "b2_k3n2",
    COMB_ROOT / "b2_k3n2_strong",
    COMB_ROOT / "b2_k3n2_exp30_extended_base",
    COMB_ROOT / "b2_k3n2_exp30_extended_strong",
)

MIN_TRAIN_ROWS = 200
MIN_TUNE_ROWS = 60
CHECKPOINT_EVERY = 10
FEE_BPS_EXPECTED = 3.0


# ---------------------------------------------------------------------------
# Предохранители и окружение
# ---------------------------------------------------------------------------

def _rel(path: Path) -> str:
    """Путь относительно корня репозитория, если он внутри него."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _assert_writable(path: Path) -> Path:
    """Отказ записывать в сохранённые каталоги гонки Яны (и в удалённые временные)."""
    resolved = Path(path).resolve()
    for frozen in FROZEN_DIRS:
        frozen = frozen.resolve()
        if resolved == frozen or frozen in resolved.parents:
            raise SystemExit(
                f"отказ писать в замороженный каталог {frozen}: результаты гонки "
                f"19 августа только читаются (попытка записи в {resolved})")
    return path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _git_state() -> dict:
    def _run(*args: str) -> str:
        try:
            return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                  check=False).stdout.strip()
        except OSError:  # pragma: no cover - git отсутствует
            return ""

    status = _run("git", "status", "--porcelain")
    return {
        "commit": _run("git", "rev-parse", "HEAD"),
        "branch": _run("git", "rev-parse", "--abbrev-ref", "HEAD"),
        "dirty": bool(status),
        "dirty_files": len([ln for ln in status.splitlines() if ln.strip()]),
    }


def _bootstrap_env(exp: int) -> dict:
    """Паспорт прогона в переменные окружения (тот же код, что в гонке Яны)."""
    meta_path = ROOT / "experiments" / f"exp_{exp}" / "run_meta.json"
    meta = json.loads(meta_path.read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{exp}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"
    meta["_path"] = str(meta_path)
    meta["_sha256"] = _sha256_file(meta_path)
    meta["_contract_dir"] = contract
    return meta


def _factor_catalog(base: Path) -> dict[str, dict]:
    """Отсортированный каталог факторов: id -> {dir, sha256 factor.py}."""
    if not base.is_dir():
        raise SystemExit(f"каталог факторов не найден: {base}")
    catalog: dict[str, dict] = {}
    for d in sorted(base.iterdir()):
        code = d / "factor.py"
        if d.is_dir() and code.is_file():
            catalog[d.name] = {"dir": _rel(d), "sha256": _sha256_file(code)}
    if not catalog:
        raise SystemExit(f"в {base} нет подкаталогов с factor.py")
    return catalog


def _library_fingerprint(catalog: dict[str, dict]) -> str:
    h = hashlib.sha256()
    for fid in sorted(catalog):
        h.update(f"{fid}:{catalog[fid]['sha256']}".encode())
    return h.hexdigest()


def _versions() -> dict:
    out = {"python": platform.python_version()}
    for name, mod in (("numpy", "numpy"), ("pandas", "pandas"), ("scipy", "scipy"),
                      ("catboost", "catboost"), ("lightgbm", "lightgbm"),
                      ("optuna", "optuna"), ("scikit-learn", "sklearn"),
                      ("pyarrow", "pyarrow")):
        try:
            out[name] = __import__(mod).__version__
        except Exception:  # noqa: BLE001 - отсутствие пакета это тоже факт паспорта
            out[name] = None
    return out


def _write_json(path: Path, payload: dict) -> None:
    _assert_writable(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=float))
    os.replace(tmp, path)


def _merge_manifest(out_root: Path, tag: str, entry: dict, shared: dict) -> Path:
    """Слить запись библиотеки в общий manifest.json (base и strong пишутся раздельно)."""
    path = _assert_writable(out_root / "manifest.json")
    manifest: dict = {}
    if path.is_file():
        try:
            manifest = json.loads(path.read_text())
        except json.JSONDecodeError:
            manifest = {}
    manifest.update(shared)
    libraries = manifest.setdefault("libraries", {})
    previous = libraries.get(tag) or {}
    # прогон одной руки не должен стирать из паспорта статус посчитанных раньше:
    # состояния рук накапливаются, всё остальное берётся из последнего прогона
    entry["arm_status"] = {**(previous.get("arm_status") or {}),
                           **(entry.get("arm_status") or {})}
    libraries[tag] = entry
    _write_json(path, manifest)
    return path


# ---------------------------------------------------------------------------
# План прогона (общая часть боевого запуска и --dry-run)
# ---------------------------------------------------------------------------

def describe_plan(*, dates, geom, windows, catalog: dict[str, dict],
                  arms: list[str], win_names: list[str], args) -> dict:
    """Всё, что можно сказать о прогоне, не обучив ни одной модели."""
    first_oos = windows[0].oos_slice[0]
    last_oos = windows[-1].oos_slice[1]
    covered = sum(hi - lo for lo, hi in (w.oos_slice for w in windows))
    return {
        "presentation_id": PRESENTATION_ID,
        "library_tag": args.library_tag,
        "n_factors": len(catalog),
        "library_fingerprint": _library_fingerprint(catalog),
        "panel_dir": _rel(PANEL_DIR),
        "panel_bars": len(dates),
        "panel_range": [str(dates[0].date()), str(dates[-1].date())],
        "wf_geometry": geom.as_dict(),
        "n_wf_blocks": len(windows),
        "oos_first_bar": str(dates[first_oos].date()),
        "oos_last_bar": str(dates[last_oos - 1].date()),
        "oos_bars_covered": covered,
        "arms": arms,
        "report_windows": win_names,
        "top_k": args.top_k,
        "n_drop": args.n_drop,
        "n_trials": args.n_trials,
        "seed": args.seed,
        "threads": args.threads,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="walk-forward ранжирующие руки поверх гонки комбайнеров B2 k3n2")
    ap.add_argument("--exp", type=int, default=22,
                    help="номер эксперимента-источника: паспорт, контракт и замок "
                         "отложенной выборки (это НЕ presentation ID)")
    ap.add_argument("--factors", default=None,
                    help="каталог факторов (дефолт experiments/exp_<N>/selected)")
    ap.add_argument("--library-tag", default="base", choices=("base", "strong"),
                    help="имя набора: base (selected) или strong (selected_strong)")
    ap.add_argument("--anchor", default=None,
                    help="корень прогона backtest.py того же набора: паритетный "
                         "ориентир equal_rank_fit (дефолт experiments/exp_<N>/backtest)")
    ap.add_argument("--out", default=str(COMB_ROOT / PRESENTATION_ID),
                    help="корень выхода исследования")
    ap.add_argument("--cache", default=str(COMB_ROOT / "wides" / "exp_22"),
                    help="кэш вайдов факторов (<fid>.parquet), общий с гонкой Яны")
    ap.add_argument("--arms", default=",".join(ARMS),
                    help="руки через запятую (дефолт все шесть)")
    ap.add_argument("--windows", default=",".join(WINDOW_DEFS),
                    help="окна отчёта через запятую (дефолт все пять)")
    ap.add_argument("--train-bars", type=int, default=100)
    ap.add_argument("--tune-bars", type=int, default=30)
    ap.add_argument("--oos-bars", type=int, default=30)
    ap.add_argument("--step", type=int, default=30)
    ap.add_argument("--top-k", type=int, default=3, help="имён на ногу книги B2")
    ap.add_argument("--n-drop", type=int, default=2, help="замен за бар на ногу")
    ap.add_argument("--n-trials", type=int, default=8,
                    help="детерминированных трейлов Optuna на модель/голову")
    ap.add_argument("--threads", type=int, default=1,
                    help="потоков бустингов (дефолт 1 ради воспроизводимости)")
    ap.add_argument("--seed", type=int, default=42,
                    help="базовый сид: из него выводятся сиды моделей и Optuna")
    ap.add_argument("--dry-run", action="store_true",
                    help="проверить входы и напечатать план, ничего не обучая")
    ap.add_argument("--force", action="store_true",
                    help="пересчитать ЯВНО выбранные руки (только в своём каталоге)")
    return ap


def main(argv: list[str] | None = None) -> int:  # noqa: PLR0915 - один связный конвейер
    args = build_parser().parse_args(argv)
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for arm in arms:
        if arm not in ARMS:
            raise SystemExit(f"неизвестная рука '{arm}' (есть: {','.join(ARMS)})")
    win_names = [w.strip() for w in args.windows.split(",") if w.strip()]
    for w in win_names:
        if w not in WINDOW_DEFS:
            raise SystemExit(f"неизвестное окно '{w}' (есть: {','.join(WINDOW_DEFS)})")

    out_root = _assert_writable(Path(args.out) if Path(args.out).is_absolute()
                                else ROOT / args.out)
    lib_dir = _assert_writable(out_root / args.library_tag)
    journals = lib_dir / "journals"

    meta = _bootstrap_env(args.exp)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "NUMEXPR_NUM_THREADS"):
        os.environ[var] = str(args.threads)
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import optuna
    import pandas as pd
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    # один перефит на окно печатает одно и то же предупреждение: при 106 окнах х 8
    # трейлов лог перестаёт читаться, поэтому категория глушится до одного раза
    warnings.filterwarnings("once", category=DeprecationWarning)
    warnings.filterwarnings("once", category=FutureWarning)
    import run_stage3 as s3
    from panel_fingerprint import panel_fingerprint

    from foundation.annualization import ANNUAL_BARS
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.holdout_lock import require_unlocked, unlock_flag_path
    from foundation.market_series import ic_target, ruonia_daily_rate
    from foundation.panel_loader import load_benchmark, load_panel
    from foundation.scoring import calmar_from_path
    from foundation.splits import SIM_START
    from factor_portfolio.beta_neutral import FEE, simulate_beta_neutral
    from factor_portfolio.dual_rank import simulate_dual_rank_beta_neutral
    from factor_portfolio.topk_sim import _ulcer_index
    from factor_portfolio import wf_rankers as wf

    require_unlocked(args.exp)
    fee_bps = float(FEE * 1e4)
    if abs(fee_bps - FEE_BPS_EXPECTED) > 1e-6:
        raise SystemExit(
            f"комиссия книги {fee_bps:g} бп вместо замороженных {FEE_BPS_EXPECTED:g} "
            f"(env ALPHA_TK_FEE_BPS={os.environ.get('ALPHA_TK_FEE_BPS')})")

    set_name = f"exp_{args.exp}"
    default_factors = {"base": "selected", "strong": "selected_strong"}[args.library_tag]
    base_dir = (Path(args.factors) if args.factors
                else ROOT / "experiments" / set_name / default_factors)
    if not base_dir.is_absolute():
        base_dir = ROOT / base_dir
    default_anchor = {"base": "backtest", "strong": "backtest_strong"}[args.library_tag]
    anchor = (Path(args.anchor) if args.anchor
              else ROOT / "experiments" / set_name / default_anchor)
    if not anchor.is_absolute():
        anchor = ROOT / anchor
    cache = Path(args.cache) if Path(args.cache).is_absolute() else ROOT / args.cache

    catalog = _factor_catalog(base_dir)
    geom = wf.WFGeometry(train_bars=args.train_bars, tune_bars=args.tune_bars,
                         oos_bars=args.oos_bars, step=args.step,
                         skip=EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars)

    t_start = time.time()
    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    bars = begin_lv.unique().sort_values()
    sim_stop = bars[-1]
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    secids = list(ret.columns)
    windows = wf.build_windows(len(dates), int(dates.searchsorted(SIM_START)), geom)

    plan = describe_plan(dates=dates, geom=geom, windows=windows, catalog=catalog,
                         arms=arms, win_names=win_names, args=args)
    print(f"[{PRESENTATION_ID}] набор {args.library_tag}: {plan['n_factors']} факторов "
          f"из {_rel(base_dir)}", flush=True)
    print(f"  панель {PANEL_DIR.name}: {plan['panel_range'][0]}..{plan['panel_range'][1]}, "
          f"{plan['panel_bars']} баров, {len(secids)} бумаг", flush=True)
    print(f"  контур train {geom.train_bars} / tune {geom.tune_bars} / OOS "
          f"{geom.oos_bars}, шаг {geom.step}, пурж {geom.skip}: "
          f"{plan['n_wf_blocks']} блоков, OOS {plan['oos_first_bar']}.."
          f"{plan['oos_last_bar']} ({plan['oos_bars_covered']} баров)", flush=True)
    print(f"  книга B2 top_k={args.top_k} n_drop={args.n_drop}, комиссия {fee_bps:g} бп, "
          f"сид {args.seed}, трейлов {args.n_trials}, потоков {args.threads}", flush=True)
    print(f"  отпечаток библиотеки {plan['library_fingerprint'][:16]}, "
          f"run_meta {meta['_sha256'][:16]}, "
          f"EVAL_PROTOCOL {EVAL_PROTOCOL.fingerprint()}", flush=True)
    print(f"  замок отложенной выборки: {_rel(unlock_flag_path(args.exp))} (вскрыт)",
          flush=True)
    print(f"  якорь: {_rel(anchor)}, кэш вайдов: {_rel(cache)}", flush=True)
    print(f"  руки: {', '.join(arms)}", flush=True)
    print(f"  окна отчёта: {', '.join(win_names)}", flush=True)

    if args.dry_run:
        print(f"[{PRESENTATION_ID}] --dry-run: модели не обучаются, "
              f"результаты не пишутся, выход был бы в {_rel(out_root)}/"
              f"{args.library_tag}/", flush=True)
        return 0

    lib_dir.mkdir(parents=True, exist_ok=True)
    journals.mkdir(parents=True, exist_ok=True)

    # --force относится ТОЛЬКО к явно выбранным рукам своего набора
    if args.force:
        for arm in arms:
            for path in sorted(lib_dir.glob(f"daily_{arm}_*.csv")):
                _assert_writable(path).unlink()
            for pattern in (f"{arm}.json", f"scores_{arm}.parquet",
                            f"scores_{arm}__long.parquet", f"scores_{arm}__short.parquet"):
                path = lib_dir / pattern
                if path.is_file():
                    _assert_writable(path).unlink()
            for path in sorted(journals.glob(f"{arm}.*")):
                _assert_writable(path).unlink()
            print(f"  --force: прежние артефакты {arm} удалены", flush=True)

    # --- вайды факторов из общего кэша --------------------------------------
    t0 = time.time()
    cache.mkdir(parents=True, exist_ok=True)
    wides: dict[str, pd.DataFrame] = {}
    built = 0
    for i, fid in enumerate(sorted(catalog), 1):
        path = cache / f"{fid}.parquet"
        if path.is_file():
            wide = pd.read_parquet(path)
            wide.index = pd.DatetimeIndex(wide.index)
        else:
            code = (ROOT / catalog[fid]["dir"] / "factor.py").read_text()
            wide = s3._factor_wide(code, panel)
            wide.to_parquet(path)
            built += 1
        wide.index.name, wide.columns.name = "begin", "secid"
        wides[fid] = wide
        if i % 50 == 0 or i == len(catalog):
            print(f"  вайды: {i}/{len(catalog)}", flush=True)
    print(f"вайдов: {len(wides)} ({built} посчитано заново) за {time.time() - t0:.0f}с",
          flush=True)

    # --- куб признаков и таргет ---------------------------------------------
    t0 = time.time()
    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    fwd = target.shift(-geom.skip)
    cube = wf.build_feature_cube(wides, fwd, dates, secids)
    diag = cube.diagnostics
    print(f"куб {cube.shape} за {time.time() - t0:.0f}с; неfinite: сырых "
          f"+inf={diag['raw_posinf']} -inf={diag['raw_neginf']} nan={diag['raw_nan']}, "
          f"после нормировки обнулено {diag['nonfinite_forced_to_zero']}, "
          f"строк с таргетом {diag['target_valid_rows']}", flush=True)
    del wides

    ruo_full = ruonia_daily_rate(panel)
    mcftrr_full = load_benchmark("train_val_test")
    imoex_full = panel["imoex"].groupby(level="begin").first()
    report_windows = {}
    for name in win_names:
        start, stop = WINDOW_DEFS[name]
        stop_ts = sim_stop if stop is None else min(pd.Timestamp(stop), sim_stop)
        report_windows[name] = (pd.Timestamp(start), stop_ts)

    # ------------------------------------------------------------------
    # Карты окон: та же механика, что в scripts/combiners_b2_k3n2.py
    # ------------------------------------------------------------------
    def _write_benchmarks(win: str, idx) -> None:
        path = lib_dir / f"benchmarks_{win}.csv"
        if path.is_file():
            return
        mcftrr = mcftrr_full.reindex(idx).ffill()
        imoex = imoex_full.reindex(idx).ffill()
        ruo = ruo_full.reindex(idx).fillna(0.0).copy()
        if len(ruo):
            ruo.iloc[0] = 0.0
        pd.DataFrame({"mcftrr_ret": mcftrr.pct_change().fillna(0.0),
                      "imoex_ret": imoex.pct_change().fillna(0.0),
                      "ruonia_ret": ruo}).to_csv(_assert_writable(path))

    def _card(res, win: str, start, stop, arm: str) -> dict:
        net = res.net
        equity = (1.0 + net).cumprod()
        path_arr = equity.to_numpy()
        ruo_win = ruo_full.reindex(net.index).fillna(0.0).copy()
        if len(ruo_win):
            ruo_win.iloc[0] = 0.0
        n_days = max(len(path_arr), 1)
        cagr = float(path_arr[-1] ** (ANNUAL_BARS / n_days) - 1.0) if len(path_arr) else 0.0
        ruo_cagr = float(np.prod(1.0 + ruo_win.to_numpy()) ** (ANNUAL_BARS / n_days) - 1.0)
        ulcer = float(_ulcer_index(path_arr))
        raw = net.to_numpy()
        downside = raw[raw < 0]
        sortino = (float(raw.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
                   if downside.size > 2 and float(downside.std(ddof=1)) > 1e-12
                   else float("nan"))
        card = {k: float(v) for k, v in res.metrics.items()
                if isinstance(v, (int, float, np.floating))}
        card["net_pnl"] = float(path_arr[-1] - 1.0)
        card.update({"cagr": cagr, "ruonia_cagr": ruo_cagr, "ulcer": ulcer,
                     "martin": float((cagr - ruo_cagr) / max(ulcer, 1e-3)),
                     "sortino": sortino, "calmar": float(calmar_from_path(path_arr))})
        pd.DataFrame({"net": net, "equity": equity}).to_csv(
            _assert_writable(lib_dir / f"daily_{arm}_{win}.csv"))
        _write_benchmarks(win, net.index)
        return {"start": str(start.date()), "stop": str(stop.date()),
                "n_days": int(len(net.index)), **card}

    def _cards(arm: str, scores) -> dict:
        out: dict = {}
        for win, (start, stop) in report_windows.items():
            panel_win = panel if stop >= sim_stop else panel[begin_lv <= stop]
            if isinstance(scores, tuple):
                long_score, short_score = scores
                res = simulate_dual_rank_beta_neutral(
                    long_score, short_score, panel_win, sim_start=start, sim_stop=stop,
                    top_k=args.top_k, n_drop=args.n_drop)
            else:
                res = simulate_beta_neutral(scores, panel_win, sim_start=start,
                                            sim_stop=stop, top_k=args.top_k,
                                            n_drop=args.n_drop)
            out[win] = _card(res, win, start, stop, arm)
        return out

    # ------------------------------------------------------------------
    # Walk-forward: скоринги рук
    # ------------------------------------------------------------------
    def _score_frame(values: np.ndarray) -> pd.DataFrame:
        """Скор публикуется только там, где хотя бы один фактор был определён."""
        frame = pd.DataFrame(np.where(cube.feat_any, values, np.nan),
                             index=dates, columns=secids)
        frame.index.name, frame.columns.name = "begin", "secid"
        return frame

    def _checkpoint_path(arm: str) -> Path:
        return journals / f"{arm}.checkpoint.npz"

    def _load_checkpoint(arm: str, n_heads: int):
        heads, done, reason = wf.load_wf_checkpoint(
            _checkpoint_path(arm), n_heads, geom)
        if heads is None:
            if reason != "no_checkpoint":
                print(f"  {arm}: чекпойнт не принят ({reason}), считаем заново",
                      flush=True)
            return None, 0
        # окна, посчитанные ПОСЛЕ последнего чекпойнта, будут пересчитаны: их записи
        # из журнала убираются, иначе окно попало бы в hp_journal дважды
        wf.prune_journal(_assert_writable(journals / f"{arm}.jsonl"), done)
        print(f"  {arm}: продолжение с окна {done}/{len(windows)} по чекпойнту",
              flush=True)
        return heads, done

    def _save_checkpoint(arm: str, heads: list[np.ndarray], n_done: int) -> None:
        wf.save_wf_checkpoint(_assert_writable(_checkpoint_path(arm)), heads,
                              n_done, geom)

    def _journal_append(arm: str, record: dict) -> None:
        path = _assert_writable(journals / f"{arm}.jsonl")
        with path.open("a") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, default=float) + "\n")

    def _tune(space, fit_fn, tune_block, objective_fn, *, sampler_seed: int,
              model_seed: int) -> tuple[dict, float]:
        """8 детерминированных трейлов Optuna; оценка ТОЛЬКО на tune-30."""
        X_va, y_va, t_va = tune_block

        def objective(trial) -> float:
            fit = fit_fn(space(trial), X_va, model_seed)
            value = objective_fn(fit.scores)
            return float(value) if np.isfinite(value) else -1e9

        study = optuna.create_study(
            direction="maximize",
            sampler=optuna.samplers.TPESampler(seed=sampler_seed))
        study.optimize(objective, n_trials=args.n_trials, show_progress_bar=False)
        return dict(study.best_params), float(study.best_value)

    def _run_wf(arm: str) -> list[np.ndarray]:
        """Один проход walk-forward: список OOS-матриц (1 голова или 2)."""
        n_heads = 2 if arm in DUAL_ARMS else 1
        heads, done = _load_checkpoint(arm, n_heads)
        if heads is None:
            heads = [np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
                     for _ in range(n_heads)]
            done = 0
            path = journals / f"{arm}.jsonl"
            if path.is_file():
                _assert_writable(path).unlink()

        t_arm = time.time()
        for w in windows[done:]:
            started = time.time()
            tr_lo, tr_hi = w.train_slice
            tu_lo, tu_hi = w.tune_slice
            oos_lo, oos_hi = w.oos_slice
            train = wf.flatten_valid(cube.cube, cube.y, cube.valid, tr_lo, tr_hi)
            tune = wf.flatten_valid(cube.cube, cube.y, cube.valid, tu_lo, tu_hi)
            oos_X, oos_mask = wf.flatten_all(cube.cube, oos_lo, oos_hi)
            record = {"window": w.index,
                      "train": [str(dates[tr_lo].date()), str(dates[tr_hi - 1].date())],
                      "tune": [str(dates[tu_lo].date()), str(dates[tu_hi - 1].date())],
                      "oos": [str(dates[oos_lo].date()), str(dates[oos_hi - 1].date())],
                      "train_rows": int(len(train[0])), "tune_rows": int(len(tune[0]))}

            if len(train[0]) < MIN_TRAIN_ROWS or len(tune[0]) < MIN_TUNE_ROWS:
                # начало панели: таргет ещё не набрал окно беты. Это НЕ отказ обучения,
                # блок остаётся без прогноза и книга на нём не торгует.
                record["skipped"] = "insufficient_rows"
                _journal_append(arm, record)
                done = w.index + 1
                continue

            if arm == "equal_rank_wf":
                scores, signs = wf.equal_rank_scores(train[0], train[1], train[2], oos_X)
                heads[0][oos_lo:oos_hi][oos_mask] = scores
                record["n_negative_signs"] = int((signs < 0).sum())
            elif arm == "ic_blend_wf":
                scores, weights = wf.ic_blend_scores(train[0], train[1], train[2], oos_X)
                heads[0][oos_lo:oos_hi][oos_mask] = scores
                record["weight_abs_sum"] = float(np.abs(weights).sum())
                record["n_negative_weights"] = int((weights < 0).sum())
            elif arm == "lambdarank_wf":
                def _fit(params, predict_X, seed):
                    return wf.fit_predict_lambdarank(
                        params, train, tune, predict_X, seed=seed, top_k=args.top_k,
                        threads=args.threads)

                best, best_value = _tune(
                    wf.lambdarank_space, _fit, tune,
                    lambda pred: wf.top_bottom_spread(pred, tune[1], tune[2], args.top_k),
                    sampler_seed=wf.seed_for(args.seed, "lambdarank_tune", w.index),
                    model_seed=wf.seed_for(args.seed, "lambdarank_tune", w.index))
                fit = _fit(best, oos_X, wf.seed_for(args.seed, "lambdarank_fit", w.index))
                heads[0][oos_lo:oos_hi][oos_mask] = fit.scores
                record.update({"params": best, "tune_objective": best_value,
                               "n_iter": fit.best_iteration})
            elif arm == "catboost_yetirank_wf":
                def _fit(params, predict_X, seed):
                    return wf.fit_predict_catboost_yetirank(
                        params, train, tune, predict_X, seed=seed, top_k=args.top_k,
                        threads=args.threads, side=1.0)

                best, best_value = _tune(
                    wf.catboost_yetirank_space, _fit, tune,
                    lambda pred: wf.top_bottom_spread(pred, tune[1], tune[2], args.top_k),
                    sampler_seed=wf.seed_for(args.seed, "single_tune", w.index),
                    model_seed=wf.seed_for(args.seed, "single_tune", w.index))
                fit = _fit(best, oos_X, wf.seed_for(args.seed, "single_fit", w.index))
                heads[0][oos_lo:oos_hi][oos_mask] = fit.scores
                record.update({"params": best, "tune_objective": best_value,
                               "n_iter": fit.best_iteration})
            elif arm == "dual_catboost_yetirank_wf":
                for head, side, kinds in ((0, +1.0, ("long_tune", "long_fit")),
                                          (1, -1.0, ("short_tune", "short_fit"))):
                    def _fit(params, predict_X, seed, _side=side):
                        return wf.fit_predict_catboost_yetirank(
                            params, train, tune, predict_X, seed=seed,
                            top_k=args.top_k, threads=args.threads, side=_side)

                    tune_seed = wf.seed_for(args.seed, kinds[0], w.index)
                    best, best_value = _tune(
                        wf.catboost_yetirank_space, _fit, tune,
                        lambda pred, _side=side: wf.top_tail_utility(
                            pred, _side * tune[1], tune[2], args.top_k),
                        sampler_seed=tune_seed, model_seed=tune_seed)
                    fit = _fit(best, oos_X, wf.seed_for(args.seed, kinds[1], w.index))
                    heads[head][oos_lo:oos_hi][oos_mask] = fit.scores
                    side_tag = "long" if head == 0 else "short"
                    record.update({f"{side_tag}_params": best,
                                   f"{side_tag}_tune_objective": best_value,
                                   f"{side_tag}_n_iter": fit.best_iteration})
            else:  # pragma: no cover - защищено проверкой в main
                raise SystemExit(f"рука {arm} не умеет считать скоринг самостоятельно")

            record["seconds"] = round(time.time() - started, 2)
            _journal_append(arm, record)
            done = w.index + 1
            if done % CHECKPOINT_EVERY == 0 or done == len(windows):
                _save_checkpoint(arm, heads, done)
            if w.index % 10 == 0 or done == len(windows):
                print(f"  {arm}: окно {done}/{len(windows)} OOS {record['oos'][0]}.."
                      f"{record['oos'][1]}, {time.time() - t_arm:.0f}с", flush=True)
        _save_checkpoint(arm, heads, done)
        return heads

    def ensure_scores(arm: str):
        """Кэш скорингов руки: одна матрица или пара (long, short)."""
        if arm == "dual_catboost_yetirank_eq50_wf":
            dual_long, dual_short = ensure_scores("dual_catboost_yetirank_wf")
            equal = ensure_scores("equal_rank_wf")
            long_score = wf.rank_blend(dual_long, equal, 0.5)
            short_score = wf.rank_blend(dual_short, -equal, 0.5)
            long_score.to_parquet(_assert_writable(
                lib_dir / f"scores_{arm}__long.parquet"))
            short_score.to_parquet(_assert_writable(
                lib_dir / f"scores_{arm}__short.parquet"))
            return long_score, short_score

        if arm in DUAL_ARMS:
            paths = [lib_dir / f"scores_{arm}__long.parquet",
                     lib_dir / f"scores_{arm}__short.parquet"]
        else:
            paths = [lib_dir / f"scores_{arm}.parquet"]
        if all(p.is_file() for p in paths):
            frames = []
            for p in paths:
                frame = pd.read_parquet(p)
                frame.index = pd.DatetimeIndex(frame.index)
                frame.index.name, frame.columns.name = "begin", "secid"
                frames.append(frame)
            print(f"  {arm}: скоринг из кэша {paths[0].name}", flush=True)
            return tuple(frames) if len(frames) > 1 else frames[0]

        heads = _run_wf(arm)
        frames = [_score_frame(h) for h in heads]
        for frame, path in zip(frames, paths):
            frame.to_parquet(_assert_writable(path))
        checkpoint = _checkpoint_path(arm)
        if checkpoint.is_file():
            _assert_writable(checkpoint).unlink()
        return tuple(frames) if len(frames) > 1 else frames[0]

    # ------------------------------------------------------------------
    # Прогон рук
    # ------------------------------------------------------------------
    arm_status: dict[str, dict] = {}
    for arm in arms:
        res_path = lib_dir / f"{arm}.json"
        if res_path.is_file():
            print(f"{arm}: уже посчитан ({res_path.name}), пропуск", flush=True)
            arm_status[arm] = {"state": "skipped_existing"}
            continue
        t_arm = time.time()
        try:
            scores = ensure_scores(arm)
        except wf.RankerTrainingError as exc:
            diag_path = _assert_writable(journals / f"{arm}.error.json")
            _write_json(diag_path, {"arm": arm, "library_tag": args.library_tag,
                                    "error": str(exc),
                                    "at": datetime.now(timezone.utc).isoformat()})
            print(f"{arm}: ОБУЧЕНИЕ НЕ СОСТОЯЛОСЬ, диагностика в {diag_path}", flush=True)
            raise

        deps = ARM_DEPENDENCIES.get(arm, ())
        # у производной руки собственных окон нет: журнал берётся у той, из которой
        # она выведена, чтобы гиперпараметры и best iteration не потерялись
        journal_arm = deps[0] if deps else arm
        journal_path = journals / f"{journal_arm}.jsonl"
        journal = [json.loads(ln) for ln in journal_path.read_text().splitlines()
                   if ln.strip()] if journal_path.is_file() else []
        cards = _cards(arm, scores)
        row = {
            "presentation_id": PRESENTATION_ID,
            "set": set_name,
            "library_tag": args.library_tag,
            "arm": arm,
            "book": "b2",
            "k": args.top_k,
            "n_drop": args.n_drop,
            "fee_bps": fee_bps,
            "protocol": (f"walk-forward {geom.train_bars}/{geom.tune_bars}/"
                         f"{geom.oos_bars} шаг {geom.step}, пурж {geom.skip}, "
                         f"{args.n_trials} трейлов Optuna на модель/голову, "
                         f"целевая функция подбора top-{args.top_k} на tune"),
            "n_windows": len(windows),
            "n_windows_skipped": sum(1 for r in journal if r.get("skipped")),
            "wf": geom.as_dict(),
            "derived_from": list(deps),
            "hp_journal_source": journal_arm,
            "hp_journal": journal,
            "windows": cards,
            "seconds": round(time.time() - t_arm, 1),
        }
        _write_json(res_path, row)
        arm_status[arm] = {"state": "computed", "seconds": row["seconds"],
                           "n_windows_skipped": row["n_windows_skipped"]}
        brief = " ".join(f"{w}={c['net_pnl']:+.1%}" for w, c in cards.items())
        print(f"{arm}: {brief} ({row['seconds']:.0f}с)", flush=True)

    # ------------------------------------------------------------------
    # Паспорт прогона
    # ------------------------------------------------------------------
    anchor_ref: dict = {"dir": _rel(anchor) if anchor.is_dir() else None}
    for name in ("composite_fit.parquet", "signs_fit.json"):
        path = anchor / name
        if path.is_file():
            anchor_ref[name] = {"sha256": _sha256_file(path),
                                "bytes": path.stat().st_size}
    metrics_csv = anchor / "b2" / "metrics.csv"
    if metrics_csv.is_file():
        ref = pd.read_csv(metrics_csv, index_col=0)
        anchor_ref["b2_metrics"] = {
            win: {"n_days": int(ref.loc[win, "n_days"]),
                  "net_pnl": float(ref.loc[win, "net_pnl"])}
            for win in ref.index if win in report_windows or win == "full"}

    entry = {
        **plan,
        "factors_dir": _rel(base_dir),
        "factor_ids": sorted(catalog),
        "factor_sha256": {fid: catalog[fid]["sha256"] for fid in sorted(catalog)},
        "wides_cache": _rel(cache),
        "anchor": anchor_ref,
        "cli_args": vars(args),
        "seeds": {"base": args.seed, "kinds": wf.SEED_KINDS,
                  "rule": "seed*1000003 + kind*100003 + window (mod 2**31-1)"},
        "fee_bps": fee_bps,
        "eval_protocol": EVAL_PROTOCOL.fingerprint(),
        "run_meta": {"path": meta["_path"], "sha256": meta["_sha256"],
                     "fitness": meta.get("fitness"),
                     "fitness_book": meta.get("fitness_book"),
                     "panel_digest": (meta.get("panel") or {}).get("digest"),
                     "contract_dir": meta.get("_contract_dir")},
        "panel_fingerprint": panel_fingerprint(PANEL_DIR),
        "nonfinite": diag,
        "versions": _versions(),
        "arm_status": arm_status,
        "started_at": datetime.fromtimestamp(t_start, timezone.utc).isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "runtime_seconds": round(time.time() - t_start, 1),
    }
    shared = {
        "presentation_id": PRESENTATION_ID,
        "source_exp": args.exp,
        "reference_commit": REFERENCE_COMMIT,
        "git": _git_state(),
        "holdout": {"flag": _rel(unlock_flag_path(args.exp)),
                    "status": "retrospective_extension",
                    "note": "2025+ вскрыт ранее; TEST-окна это ретроспективное "
                            "расширение, а не новый холдаут"},
        "baseline_read_only": [_rel(p) for p in FROZEN_DIRS[:2]],
    }
    manifest = _merge_manifest(out_root, args.library_tag, entry, shared)
    print(f"паспорт: {manifest}", flush=True)
    print(f"выход: {lib_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
