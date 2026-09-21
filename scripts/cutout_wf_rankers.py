#!/usr/bin/env python
"""Стадии 4 и 5 задачи В-1: три метода по walk-forward на вырезанных окнах и книга B2.

Три метода (§4 реестра: equal_rank, ic_blend, YetiRank CatBoost) считают вневыборочный
скор ТОЛЬКО на барах дыр — тех, которых не видела ни эволюция, ни стадия 2 в смысле
обучения. Ни один фит, ни ранняя остановка, ни подбор гиперпараметров не касаются баров
той дыры, на которой потом читается результат.

Три схемы walk-forward (--scheme), различие между ними — что считается осью обучения:

  holes       ось оценки — дыры. Для каждой дыры обучение берётся из ПОСЛЕДНИХ
              train+tune ВИДИМЫХ баров слева от неё; внутри дыры модель не меняется.
              13 фитов на метод. Дешевле и чище всего, дообучения внутри дыры нет.
  continuous  ось — вся панель, окна тайлятся как в exp30 (train-100/tune-30/OOS-30,
              шаг 30). Из train и tune бары дыр вычёркиваются маской, OOS пересекается
              с дырами; окна, чей OOS дыр не касается, не считаются вовсе. Внутри дыры
              модель дообучается каждые step баров — это единственная схема, где
              «регулярное дообучение» (В-11) попадает внутрь оцениваемого отрезка.
  expanding   ось оценки — дыры, но обучение расширяющееся: ВСЕ видимые бары слева от
              дыры (последние tune_bars из них идут на подбор). 13 фитов, каждый
              следующий дороже. Ответ на Н-4 «длиннее train».

Книга — B2 бета-нейтральная, top_k=3 / n_drop=2, комиссия 3 бп за сторону, исполнение
по закрытию t+1 (параметры прогона, раздел 2 docs/protocol/cv_cutout_windows_design.md).
Пишутся ОБА способа склейки 13 дыр: посегментный (каждая дыра со своим капиталом 1) и
склеенный (доходности дыр идут подряд одним путём). Выбор между ними не делается здесь.

Книга каждой дыры считается на ПОЛНОЙ панели с sim_start/sim_stop по границам дыры:
окно беты 250 баров и требование 250 баров истории вселенной длиннее дыры, поэтому
состояние на входе в дыру строится из баров, которые эволюция видела. Причинность не
нарушена (обе величины считаются только по барам до t), но полностью независимой от
видимой истории дыра от этого не является — это записано в дизайне, вопрос 5.9.

TEST 2025+ не открывается: панель train_val, ALPHA_PARTITION не трогается. Тестовое окно
кампании (2023-2024, ALPHA_CAMPAIGN_TEST) загрузчик вырезает из панели сам; читается оно
только ключом --campaign-test — разово, с ALPHA_CAMPAIGN_TEST_OK=1 и одноразовой меткой
experiments/exp_N/campaign_test/OPENED_ONCE.flag (п.12 постановки: тест один раз на
розыгрыш, для библиотеки и каждого комбайнера; считается, пишется, в отбор не идёт).
Ключ --only-source seed прогоняет через те же схемы только сиды (контроль «только сиды»,
п.13). Каждый прогон оставляет строку в experiments/exp_N/hole_views.jsonl (п.16).

    PYTHONPATH=src .venv/bin/python scripts/cutout_wf_rankers.py \\
        --exp 40 --scheme holes --factors experiments/exp_40/selected_strong
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

ARMS = ("equal_rank", "ic_blend", "catboost_yetirank")
SCHEMES = ("holes", "continuous", "expanding")
MIN_TRAIN_ROWS = 200
MIN_TUNE_ROWS = 60


# --------------------------------------------------------------------------------------
# геометрия схем: каждая возвращает список блоков (train_rows, tune_rows, oos_rows)
# --------------------------------------------------------------------------------------

def _tail_trim(rows: np.ndarray, skip: int) -> np.ndarray:
    """Убрать последние skip баров блока: их таргет лежит уже за его правой границей."""
    return rows[:-skip] if skip > 0 and rows.size > skip else rows


def blocks_holes(hole_rows: list[np.ndarray], visible: np.ndarray, *,
                 train_bars: int, tune_bars: int, skip: int) -> list[dict]:
    """Схема holes: обучение — последние train+tune видимых баров слева от дыры."""
    lookback = train_bars + tune_bars
    out: list[dict] = []
    for i, oos in enumerate(hole_rows):
        left = visible[visible < oos[0]]
        block = left[-lookback:]
        if block.size < lookback:
            out.append({"hole": i, "skipped": "not_enough_visible_bars_left",
                        "train": np.empty(0, dtype=np.int64),
                        "tune": np.empty(0, dtype=np.int64), "oos": _tail_trim(oos, skip)})
            continue
        train, tune = block[:train_bars], block[train_bars:]
        out.append({"hole": i, "train": _tail_trim(train, skip),
                    "tune": _tail_trim(tune, skip), "oos": _tail_trim(oos, skip)})
    return out


def blocks_expanding(hole_rows: list[np.ndarray], visible: np.ndarray, *,
                     tune_bars: int, skip: int) -> list[dict]:
    """Схема expanding: обучение — ВСЕ видимые бары слева, последние tune_bars на подбор."""
    out: list[dict] = []
    for i, oos in enumerate(hole_rows):
        left = visible[visible < oos[0]]
        if left.size < tune_bars + MIN_TUNE_ROWS // 10:
            out.append({"hole": i, "skipped": "not_enough_visible_bars_left",
                        "train": np.empty(0, dtype=np.int64),
                        "tune": np.empty(0, dtype=np.int64), "oos": _tail_trim(oos, skip)})
            continue
        train, tune = left[:-tune_bars], left[-tune_bars:]
        out.append({"hole": i, "train": _tail_trim(train, skip),
                    "tune": _tail_trim(tune, skip), "oos": _tail_trim(oos, skip)})
    return out


def blocks_continuous(n_dates: int, first_oos: int, hole_mask: np.ndarray, *,
                      geom) -> list[dict]:
    """Схема continuous: тайлинг exp30, дыры вычеркнуты из train/tune, OOS пересечён с ними.

    Окна, чей OOS не задевает ни одной дыры, отбрасываются: скор на видимых барах в этой
    задаче не читается, а фит стоит денег.
    """
    import factor_portfolio.wf_rankers as wf

    out: list[dict] = []
    for w in wf.build_windows(n_dates, first_oos, geom):
        oos = np.arange(*w.oos_slice, dtype=np.int64)
        oos = oos[hole_mask[oos]]
        if oos.size == 0:
            continue
        train = np.arange(*w.train_slice, dtype=np.int64)
        tune = np.arange(*w.tune_slice, dtype=np.int64)
        out.append({"hole": None, "window": w.index,
                    "train": train[~hole_mask[train]],
                    "tune": tune[~hole_mask[tune]],
                    "oos": oos})
    return out


# --------------------------------------------------------------------------------------
# вспомогательное
# --------------------------------------------------------------------------------------

def filter_by_source(factors_dir: Path, fids, source: str) -> list[str]:
    """Сиды (без родителей по lineage.json) / мутации / все — контроль «только сиды» (п.13).

    Фактор без lineage.json источника не имеет и при фильтре отбрасывается: подставить
    «сид» по умолчанию значило бы посчитать мутацию контролем.
    """
    if source == "any":
        return list(fids)
    out = []
    for fid in fids:
        lin = Path(factors_dir) / fid / "lineage.json"
        try:
            parents = json.loads(lin.read_text()).get("parents") or []
        except (OSError, ValueError):
            continue
        is_seed = not parents
        if (source == "seed") == is_seed:
            out.append(fid)
    return out


def campaign_test_block(test_rows: np.ndarray, visible: np.ndarray, *, scheme: str,
                        train_bars: int, tune_bars: int, skip: int) -> dict:
    """Один блок теста кампании: обучение слева от тестового окна, оценка — всё окно.

    Видимые бары справа от начала теста в обучение не попадают ни при какой схеме:
    тест кампании оценивается так, как оценивался бы холдаут — только прошлым.
    """
    test_rows = np.asarray(test_rows, dtype=np.int64)
    left = np.asarray(visible, dtype=np.int64)
    left = left[left < test_rows.min()]
    if scheme == "expanding":
        blk = blocks_expanding([test_rows], left, tune_bars=tune_bars, skip=skip)[0]
    else:
        blk = blocks_holes([test_rows], left, train_bars=train_bars, tune_bars=tune_bars,
                           skip=skip)[0]
    blk["hole"] = "campaign_test"
    return blk


def block_seed_index(key, n_holes: int) -> int:
    """Индекс блока для wf.seed_for: номер дыры, а для теста кампании — сразу за ними.

    Блок теста кампании помечен строкой "campaign_test" (campaign_test_block выше), и
    int(key) на нём падал: `--campaign-test` с рукой catboost_yetirank ронял прогон
    после всех дыр. Строковый ключ уходит на индекс n_holes — детерминированно и без
    совпадения семени с любой из дыр.
    """
    return int(n_holes) if isinstance(key, str) else int(key)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def factor_catalog(base: Path) -> dict[str, str]:
    """id -> sha256(factor.py), в отсортированном порядке."""
    catalog = {d.name: _sha256_file(d / "factor.py")
               for d in sorted(base.iterdir()) if d.is_dir() and (d / "factor.py").is_file()}
    if not catalog:
        raise SystemExit(f"в {base} нет подкаталогов с factor.py")
    return catalog


def library_fingerprint(catalog: dict[str, str]) -> str:
    h = hashlib.sha256()
    for fid in sorted(catalog):
        h.update(f"{fid}:{catalog[fid]}".encode())
    return h.hexdigest()


def load_windows(args) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Окна выреза: из манифеста, из строки или из паспорта прогона."""
    from foundation.splits import parse_exclude_windows

    if args.manifest:
        spec = json.loads(Path(args.manifest).read_text())["alpha_fit_exclude"]
    elif args.fit_exclude:
        spec = args.fit_exclude
    else:
        meta_path = ROOT / "experiments" / f"exp_{args.exp}" / "run_meta.json"
        cutout = (json.loads(meta_path.read_text()).get("fit_exclude") or {})
        spec = cutout.get("spec") or ""
        if not spec:
            raise SystemExit(
                f"{meta_path}: в паспорте нет выреза; задайте --manifest или --fit-exclude")
    return parse_exclude_windows(spec)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="три метода по walk-forward на вырезанных окнах (В-11) и книга B2")
    ap.add_argument("--exp", type=int, required=True, help="номер прогона эволюции")
    ap.add_argument("--factors", default=None,
                    help="каталог библиотеки (дефолт experiments/exp_<N>/selected_strong)")
    ap.add_argument("--manifest", default=None, help="манифест розыгрыша окон")
    ap.add_argument("--fit-exclude", default=None, help="строка окон вместо манифеста")
    ap.add_argument("--scheme", choices=SCHEMES, default="holes")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--out", default=None,
                    help="дефолт experiments/exp_<N>/cutout_wf/<scheme>")
    ap.add_argument("--cache", default=None,
                    help="кэш вайдов (дефолт experiments/exp_<N>/cutout_wf/wides)")
    ap.add_argument("--train-bars", type=int, default=100)
    ap.add_argument("--tune-bars", type=int, default=30)
    ap.add_argument("--oos-bars", type=int, default=30, help="только для схемы continuous")
    ap.add_argument("--step", type=int, default=30, help="только для схемы continuous")
    ap.add_argument("--top-k", type=int, default=3, help="имён на ногу книги B2")
    ap.add_argument("--n-drop", type=int, default=2, help="замен за бар на ногу")
    ap.add_argument("--fee-bps", type=float, default=3.0)
    ap.add_argument("--n-trials", type=int, default=8,
                    help="детерминированных трейлов Optuna на окно (только YetiRank)")
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--only-source", choices=("any", "seed", "evolved"), default="any",
                    help="контроль «только сиды» (п.13): прогнать те же схемы на сидах "
                         "(без родителей по lineage.json) или только на мутациях")
    ap.add_argument("--campaign-test", action="store_true",
                    help="разово оценить библиотеку и каждую руку на тестовом окне кампании "
                         "(ALPHA_CAMPAIGN_TEST, п.12): нужен ALPHA_CAMPAIGN_TEST_OK=1, "
                         "ставится одноразовая метка campaign_test/OPENED_ONCE.flag; "
                         "результат пишется, в отбор не идёт")
    ap.add_argument("--dry-run", action="store_true",
                    help="напечатать план блоков и выйти, ничего не обучая")
    args = ap.parse_args()

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    for a in arms:
        if a not in ARMS:
            raise SystemExit(f"неизвестная рука {a!r}; есть: {', '.join(ARMS)}")

    exp_dir = ROOT / "experiments" / f"exp_{args.exp}"
    factors_dir = Path(args.factors) if args.factors else exp_dir / "selected_strong"
    if not factors_dir.is_absolute():
        factors_dir = ROOT / factors_dir
    out_dir = Path(args.out) if args.out else exp_dir / "cutout_wf" / args.scheme
    cache = Path(args.cache) if args.cache else exp_dir / "cutout_wf" / "wides"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)

    # окружение прогона до импорта foundation: константы читаются на импорте
    meta_path = exp_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("panel_dir"):
        os.environ.setdefault("ALPHA_PANEL_DIR", str(meta["panel_dir"]))
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{args.exp}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        sys.path.insert(0, contract)

    import factor_portfolio.wf_rankers as wf
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from foundation.annualization import ANNUAL_BARS
    from foundation.block_geometry import record_block_view
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from foundation.scoring import calmar_from_path
    from foundation.splits import SIM_START, campaign_test_from_env, in_windows
    import run_stage3 as s3

    windows_spec = load_windows(args)
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    geom = wf.WFGeometry(train_bars=args.train_bars, tune_bars=args.tune_bars,
                         oos_bars=args.oos_bars, step=args.step, skip=skip)

    catalog = factor_catalog(factors_dir)
    if args.only_source != "any":
        keep = set(filter_by_source(factors_dir, catalog, args.only_source))
        catalog = {fid: sha for fid, sha in catalog.items() if fid in keep}
        if not catalog:
            raise SystemExit(f"в {factors_dir} нет факторов источника {args.only_source!r}")

    test_window = None
    if args.campaign_test:
        from foundation.holdout_lock import (mark_campaign_test_opened,
                                             sanction_campaign_test_open)
        test_window = campaign_test_from_env()
        if test_window is None:
            raise SystemExit("--campaign-test требует объявленного окна ALPHA_CAMPAIGN_TEST")
        sanction_campaign_test_open(f"cutout_wf_rankers --campaign-test exp_{args.exp}")
        if not args.dry_run:
            mark_campaign_test_opened(
                args.exp, note=f"exp_{args.exp} campaign test {test_window[0].date()}.."
                               f"{test_window[1].date()} opened once by cutout_wf_rankers "
                               f"(scheme {args.scheme}, seed {args.seed}, arms {arms})\n")
    panel = load_panel("train_val", include_warmup=True, campaign_test=args.campaign_test)
    ret = panel["ret"].unstack("secid")
    dates, secids = ret.index, list(ret.columns)

    hole_mask = in_windows(dates, windows_spec)
    visible = np.flatnonzero(~hole_mask).astype(np.int64)
    test_rows = np.empty(0, dtype=np.int64)
    if test_window is not None:
        test_rows = np.flatnonzero((dates >= test_window[0])
                                   & (dates <= test_window[1])).astype(np.int64)
        if test_rows.size <= skip:
            raise SystemExit("тестовое окно кампании не пересекается с панелью")
        # бары теста видимыми не считаются: ни одна дыра не учится на них
        visible = visible[~np.isin(visible, test_rows)]
    hole_rows = [np.flatnonzero((dates >= lo) & (dates <= hi)).astype(np.int64)
                 for lo, hi in windows_spec]
    hole_rows = [h for h in hole_rows if h.size > skip]
    if not hole_rows:
        raise SystemExit("вырез не пересекается с панелью: ни одной дыры с барами")

    if args.scheme == "holes":
        blocks = blocks_holes(hole_rows, visible, train_bars=args.train_bars,
                              tune_bars=args.tune_bars, skip=skip)
    elif args.scheme == "expanding":
        blocks = blocks_expanding(hole_rows, visible, tune_bars=args.tune_bars, skip=skip)
    else:
        blocks = blocks_continuous(len(dates), int(dates.searchsorted(SIM_START)),
                                   hole_mask, geom=geom)
    if test_window is not None:
        blocks.append(campaign_test_block(
            test_rows, visible, scheme=args.scheme, train_bars=args.train_bars,
            tune_bars=args.tune_bars, skip=skip))

    fingerprint = library_fingerprint(catalog)
    print(f"[cutout_wf] схема {args.scheme}, библиотека {len(catalog)} факторов "
          f"({fingerprint[:16]}) из {factors_dir.relative_to(ROOT)}")
    print(f"  панель {dates[0].date()}..{dates[-1].date()}, {len(dates)} баров, "
          f"{len(secids)} бумаг")
    print(f"  вырез: {len(windows_spec)} окон, {int(hole_mask.sum())} баров в дырах, "
          f"видимых {visible.size}")
    print(f"  блоков: {len(blocks)}; контур train {geom.train_bars} / tune "
          f"{geom.tune_bars} / пурж {geom.skip}")
    print(f"  книга B2 top_k={args.top_k} n_drop={args.n_drop}, комиссия {args.fee_bps:g} бп")
    print(f"  руки: {', '.join(arms)}; EVAL_PROTOCOL {EVAL_PROTOCOL.fingerprint()}")

    # Контракт схемы: ни один оцениваемый бар не встречается в обучении своего блока,
    # обучение не содержит ни баров дыр, ни баров теста кампании.
    forbidden = hole_mask.copy()
    if test_rows.size:
        forbidden[test_rows] = True
    for b in blocks:
        overlap = np.intersect1d(b["oos"], np.concatenate([b["train"], b["tune"]])
                                 if b["train"].size or b["tune"].size
                                 else np.empty(0, dtype=np.int64))
        if overlap.size:
            raise SystemExit(f"блок {b}: {overlap.size} оцениваемых баров попали в обучение")
        if b.get("train").size and forbidden[b["train"]].any():
            raise SystemExit(f"блок {b}: в train есть бар из дыры или теста кампании")
        if b.get("tune").size and forbidden[b["tune"]].any():
            raise SystemExit(f"блок {b}: в tune есть бар из дыры или теста кампании")
    oos_all = np.concatenate([b["oos"] for b in blocks]) if blocks else np.empty(0, int)
    if oos_all.size != np.unique(oos_all).size:
        raise SystemExit("OOS-блоки пересекаются: бар прочитан бы дважды")
    print(f"  контракт схемы пройден: OOS без пересечений, обучение без баров дыр")
    if not args.dry_run:
        # Ведомость просмотров блоков (п.16): комбайнер читает бары дыр второй раз.
        record_block_view(exp_dir, consumer="cutout_wf_rankers",
                          purpose=f"combiner_oos:{args.scheme}:seed{args.seed}"
                                  + (":campaign_test" if args.campaign_test else ""),
                          n_blocks=len(hole_rows),
                          n_bars=int(sum(b["oos"].size for b in blocks
                                         if b.get("hole") != "campaign_test")),
                          extra={"arms": arms, "only_source": args.only_source})

    plan = {
        "scheme": args.scheme, "exp": args.exp,
        "library": str(factors_dir.relative_to(ROOT)), "n_factors": len(catalog),
        "library_fingerprint": fingerprint,
        "geometry": geom.as_dict(), "top_k": args.top_k, "n_drop": args.n_drop,
        "fee_bps": args.fee_bps, "seed": args.seed, "n_trials": args.n_trials,
        "protocol": EVAL_PROTOCOL.fingerprint(),
        "windows": [[str(lo.date()), str(hi.date())] for lo, hi in windows_spec],
        "hole_bars": int(hole_mask.sum()), "visible_bars": int(visible.size),
        "oos_bars_read": int(oos_all.size),
        "only_source": args.only_source,
        "campaign_test": ([str(test_window[0].date()), str(test_window[1].date())]
                          if test_window is not None else None),
        "blocks": [{"hole": b.get("hole"), "window": b.get("window"),
                    "skipped": b.get("skipped"),
                    "train_bars": int(b["train"].size), "tune_bars": int(b["tune"].size),
                    "oos_bars": int(b["oos"].size),
                    "train_range": ([str(dates[b["train"][0]].date()),
                                     str(dates[b["train"][-1]].date())]
                                    if b["train"].size else None),
                    "oos_range": [str(dates[b["oos"][0]].date()),
                                  str(dates[b["oos"][-1]].date())]}
                   for b in blocks],
    }
    (out_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    if args.dry_run:
        print(f"[dry-run] план записан: {out_dir / 'plan.json'}; модели не обучались")
        return 0

    # --- вайды и куб признаков -------------------------------------------------------
    t0 = time.time()
    wides: dict[str, pd.DataFrame] = {}
    built = 0
    for i, fid in enumerate(sorted(catalog), 1):
        path = cache / f"{fid}.parquet"
        if path.is_file():
            wide = pd.read_parquet(path)
            wide.index = pd.DatetimeIndex(wide.index)
        else:
            wide = s3._factor_wide((factors_dir / fid / "factor.py").read_text(), panel)
            wide.to_parquet(path)
            built += 1
        wide.index.name, wide.columns.name = "begin", "secid"
        wides[fid] = wide
        if i % 50 == 0 or i == len(catalog):
            print(f"  вайды: {i}/{len(catalog)}", flush=True)
    print(f"вайдов {len(wides)} ({built} посчитано заново) за {time.time() - t0:.0f}с")

    target = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars)
    cube = wf.build_feature_cube(wides, target.shift(-skip), dates, secids)
    del wides
    print(f"куб {cube.shape}; строк с таргетом {cube.diagnostics['target_valid_rows']}")

    # --- прогон рук ------------------------------------------------------------------
    results: dict[str, dict] = {}
    for arm in arms:
        t_arm = time.time()
        scores = np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
        journal: list[dict] = []
        for b in blocks:
            tag = f"hole {b['hole']}" if b.get("hole") is not None else f"окно {b['window']}"
            rec = {"block": tag, "oos": [str(dates[b["oos"][0]].date()),
                                         str(dates[b["oos"][-1]].date())]}
            train = wf.flatten_valid_rows(cube.cube, cube.y, cube.valid, b["train"])
            tune = wf.flatten_valid_rows(cube.cube, cube.y, cube.valid, b["tune"])
            oos_X, oos_cells = wf.flatten_all_rows(cube.cube, b["oos"])
            rec.update(train_rows=int(train[0].shape[0]), tune_rows=int(tune[0].shape[0]))
            if train[0].shape[0] < MIN_TRAIN_ROWS or tune[0].shape[0] < MIN_TUNE_ROWS:
                rec["skipped"] = b.get("skipped") or "insufficient_rows"
                journal.append(rec)
                continue

            if arm == "equal_rank":
                vals, signs = wf.equal_rank_scores(train[0], train[1], train[2], oos_X)
                rec["n_negative_signs"] = int((signs < 0).sum())
            elif arm == "ic_blend":
                vals, weights = wf.ic_blend_scores(train[0], train[1], train[2], oos_X)
                rec["weight_abs_sum"] = float(np.abs(weights).sum())
            else:
                import optuna

                optuna.logging.set_verbosity(optuna.logging.WARNING)

                def _fit(params, predict_X, seed):
                    return wf.fit_predict_catboost_yetirank(
                        params, train, tune, predict_X, seed=seed, top_k=args.top_k,
                        threads=args.threads, side=1.0)

                key = b.get("hole") if b.get("hole") is not None else b.get("window", 0)
                key_idx = block_seed_index(key, len(windows_spec))
                tune_seed = wf.seed_for(args.seed, "single_tune", key_idx)
                study = optuna.create_study(
                    direction="maximize",
                    sampler=optuna.samplers.TPESampler(seed=tune_seed))
                study.optimize(
                    lambda tr: float(wf.top_bottom_spread(
                        _fit(wf.catboost_yetirank_space(tr), tune[0], tune_seed).scores,
                        tune[1], tune[2], args.top_k)),
                    n_trials=args.n_trials, show_progress_bar=False)
                fit = _fit(dict(study.best_params), oos_X,
                           wf.seed_for(args.seed, "single_fit", key_idx))
                vals = fit.scores
                rec.update(params=dict(study.best_params),
                           tune_objective=float(study.best_value),
                           n_iter=int(fit.best_iteration))

            block_scores = scores[b["oos"]]
            block_scores[oos_cells] = vals
            scores[b["oos"]] = block_scores
            journal.append(rec)
            print(f"  {arm}: {tag} готов ({rec['oos'][0]}..{rec['oos'][1]})", flush=True)

        frame = pd.DataFrame(np.where(cube.feat_any, scores, np.nan),
                             index=dates, columns=secids)
        frame.index.name, frame.columns.name = "begin", "secid"
        frame.to_parquet(out_dir / f"scores_{arm}.parquet")
        (out_dir / f"journal_{arm}.json").write_text(
            json.dumps(journal, ensure_ascii=False, indent=1, default=float))

        # --- стадия 5: книга B2 по каждой дыре и обе склейки -------------------------
        nets: list[pd.Series] = []
        segments: dict[str, dict] = {}
        for i, (lo, hi) in enumerate(windows_spec):
            rows = np.flatnonzero((dates >= lo) & (dates <= hi))
            if rows.size <= skip or not np.isfinite(scores[rows]).any():
                continue
            res = simulate_beta_neutral(frame, panel, sim_start=lo, sim_stop=hi,
                                        top_k=args.top_k, n_drop=args.n_drop,
                                        fee=args.fee_bps / 1e4)
            net = res.net
            nets.append(net)
            equity = (1.0 + net).cumprod().to_numpy()
            name = f"{lo.date()}_{hi.date()}"
            pd.DataFrame({"net": net, "equity": (1.0 + net).cumprod()}).to_csv(
                out_dir / f"daily_{arm}_{name}.csv")
            segments[name] = {
                "n_days": int(len(net)),
                "net_pnl": float(equity[-1] - 1.0) if equity.size else 0.0,
                "calmar": float(calmar_from_path(equity)) if equity.size else float("nan"),
                "realized_beta": float(res.realized_beta),
                "realized_beta_tstat": float(res.realized_beta_tstat),
                "unconverged_bars": int(res.unconverged_bars),
                **{k: float(v) for k, v in res.metrics.items()
                   if isinstance(v, (int, float, np.floating))},
            }

        # Склеенный путь: доходности дыр идут подряд, пропущенное между дырами время в
        # аннуализацию не входит. Посегментные величины лежат рядом; выбор между двумя
        # способами склейки не сделан (вопрос 13 дизайна), поэтому пишутся оба.
        glued: dict = {}
        if nets:
            joined = pd.concat(nets).sort_index()
            eq = (1.0 + joined).cumprod()
            eq.to_frame("equity").assign(net=joined).to_csv(out_dir / f"glued_{arm}.csv")
            arr = eq.to_numpy()
            sd = float(joined.std(ddof=1))
            glued = {
                "n_days": int(len(joined)),
                "net_pnl": float(arr[-1] - 1.0),
                "calmar": float(calmar_from_path(arr)),
                "sharpe": float(joined.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12
                          else float("nan"),
                "max_drawdown": float((1.0 - arr / np.maximum.accumulate(
                    np.concatenate([[1.0], arr]))[1:]).max()),
            }
        # Тест кампании (п.12): книга B2 по всему тестовому окну, один раз. Считается и
        # пишется рядом; ни в один отбор не идёт.
        campaign_test = None
        if test_window is not None and np.isfinite(scores[test_rows]).any():
            res = simulate_beta_neutral(frame, panel, sim_start=test_window[0],
                                        sim_stop=test_window[1], top_k=args.top_k,
                                        n_drop=args.n_drop, fee=args.fee_bps / 1e4)
            net = res.net
            eq = (1.0 + net).cumprod()
            arr = eq.to_numpy()
            sd = float(net.std(ddof=1))
            pd.DataFrame({"net": net, "equity": eq}).to_csv(
                out_dir / f"campaign_test_{arm}.csv")
            campaign_test = {
                "window": [str(test_window[0].date()), str(test_window[1].date())],
                "n_days": int(len(net)),
                "net_pnl": float(arr[-1] - 1.0) if arr.size else 0.0,
                "calmar": float(calmar_from_path(arr)) if arr.size else float("nan"),
                "sharpe": (float(net.mean() / sd * np.sqrt(ANNUAL_BARS))
                           if sd > 1e-12 else float("nan")),
                "max_drawdown": (float((1.0 - arr / np.maximum.accumulate(
                    np.concatenate([[1.0], arr]))[1:]).max()) if arr.size else float("nan")),
                "realized_beta": float(res.realized_beta),
            }
        results[arm] = {"segments": segments, "glued": glued,
                        "campaign_test": campaign_test,
                        "seconds": round(time.time() - t_arm, 1)}
        print(f"{arm}: {len(segments)} дыр, склейка {glued.get('n_days', 0)} баров, "
              f"{results[arm]['seconds']:.0f}с")

    (out_dir / "metrics.json").write_text(json.dumps(
        {"plan": plan, "results": results}, ensure_ascii=False, indent=1, default=float))
    print(f"готово: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
