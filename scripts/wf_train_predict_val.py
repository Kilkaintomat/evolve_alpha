#!/usr/bin/env python
"""Обучение комбайнера ПО ШАГАМ на трейне 2013-2022 и предсказание на 2023-2024.

Прямое сравнение с действующим подходом: окно чтения то же самое (2023-2024), книга та
же, библиотека та же — различается ТОЛЬКО то, как получены знаки и веса комбайнера.

Три режима обучения считаются в одном прогоне, потому что все три стоят копейки:

  single         один фит на всём трейне 2013-01-01..2022-12-31. Это воспроизведение
                 действующего подхода тем же кодом, что и остальные режимы, чтобы
                 сравнение не упиралось в разницу реализаций.
  stepwise_mean  трейн нарезается окнами train/tune со сдвигом step; в каждом окне
                 считаются свои знаки (equal_rank) или веса (ic_blend), затем они
                 усредняются по всем окнам. Для equal_rank это большинство голосов,
                 для ic_blend — среднее весов с перенормировкой sum|w| = 1.
  stepwise_last  фит последнего окна трейна. Диагностика: показывает, сколько даёт
                 усреднение по сравнению с «взять самое свежее».

Во всех трёх режимах модель после обучения ЗАМОРАЖИВАЕТСЯ и применяется ко всему окну
2023-2024 целиком, без дообучения внутри него. Правый край трейна подрезан на skip
баров протокола: их таргет лежит уже в окне предсказания.

Окно 2023-2024 — не отложенная выборка кампании: настоящий тест это 2025+
(foundation/splits.py TEST_START). Партиция test здесь не открывается.

    PYTHONPATH=src .venv/bin/python scripts/wf_train_predict_val.py \\
        --exp 909 --factors experiments/exp_909/selected_strong
"""
from __future__ import annotations

import argparse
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

ARMS = ("equal_rank", "ic_blend")
MODES = ("single", "stepwise_mean", "stepwise_last")
MIN_TRAIN_ROWS = 200


def tile_train(rows: np.ndarray, *, train_bars: int, tune_bars: int, step: int,
               skip: int) -> list[np.ndarray]:
    """Окна обучения по трейну со сдвигом step; возвращаются ряды бар-индексов train.

    tune в этих руках не используется (его читает только CatBoost), но шаг сетки
    сохранён тем же, что в действующем контуре, чтобы число окон совпадало с тем,
    которое привычно называть walk-forward.
    """
    out: list[np.ndarray] = []
    start = 0
    span = train_bars + tune_bars
    while start + span <= rows.size:
        block = rows[start:start + train_bars]
        out.append(block[:-skip] if skip and block.size > skip else block)
        start += step
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--factors", required=True, help="каталог библиотеки selected_<вариант>")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cache", default=None, help="кэш вайдов; по умолчанию общий с cutout_wf")
    ap.add_argument("--train-start", default="2013-01-01")
    ap.add_argument("--train-end", default="2022-12-31")
    ap.add_argument("--val-start", default=None)
    ap.add_argument("--val-end", default=None)
    ap.add_argument("--allow-train-overlap", action="store_true",
                    help="разрешить окну предсказания залезать на трейн. Нужно только "
                         "для показа всей истории одной кривой: отрезок до конца трейна "
                         "при этом in-sample, его метрики завышены")
    ap.add_argument("--holdout", action="store_true",
                    help="предсказывать на отложенной выборке 2025+ вместо 2023-2024. "
                         "Открывает партицию test: нужен ALPHA_HOLDOUT_OK=1, ставится "
                         "одноразовая метка exp_<N>/test/UNLOCKED_ONCE.flag, вывод идёт "
                         "в wf_test/ вместо wf_val/")
    ap.add_argument("--train-bars", type=int, default=100)
    ap.add_argument("--tune-bars", type=int, default=30)
    ap.add_argument("--step", type=int, default=30)
    ap.add_argument("--top-k", type=int, default=10)
    ap.add_argument("--n-drop", type=int, default=1)
    ap.add_argument("--fee-bps", type=float, default=3.0)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--modes", default="single",
                    help="режимы обучения через запятую. По умолчанию только single — "
                         "один фит на всём трейне, модель заморожена. stepwise_mean и "
                         "stepwise_last остаются диагностикой и по умолчанию не считаются")
    ap.add_argument("--book", choices=("b1", "b2"), default="b2",
                    help="b2 — бета-нейтральная книга (simulate_beta_neutral). "
                         "b1 — книга ТЗ top-k/drop-n по закрытию, тем же run_walkforward, "
                         "что строит daily_research[close].csv стадии 3: нужна, чтобы "
                         "кривые ложились на equity_validation_2023_2024.png")
    ap.add_argument("--composite", choices=("rank", "zscore"), default="rank",
                    help="как собирается композит из факторов. rank (по умолчанию) — тот "
                         "же код, что в стадии 3 (_composite_on_panel): кросс-секционные "
                         "процентильные ранги для equal_rank, z-скор для ic_blend. Это "
                         "делает сравнение с таблицей отчёта прямым. zscore — куб "
                         "wf_rankers (скользящий z-скор по протоколу), тот же, на котором "
                         "учатся знаки и веса")
    args = ap.parse_args()

    # Отложенная выборка кампании начинается там же, где TEST_START: 2025-01-01.
    if args.val_start is None:
        args.val_start = "2025-01-01" if args.holdout else "2023-01-01"
    if args.val_end is None:
        args.val_end = "2026-12-31" if args.holdout else "2024-12-31"

    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    exp_dir = ROOT / "experiments" / f"exp_{args.exp}"
    factors_dir = Path(args.factors)
    if not factors_dir.is_absolute():
        factors_dir = ROOT / factors_dir
    out_dir = Path(args.out) if args.out else \
        exp_dir / ("wf_test" if args.holdout else "wf_val") / factors_dir.name
    # Кэш вайдов зависит от партиции: ряды, посчитанные на панели train_val, кончаются
    # 2024-12-30 и на окне 2025+ дают композит из одних NaN — книга тогда одинакова у
    # любой библиотеки. Полная панель пишется в ОТДЕЛЬНЫЙ каталог, чтобы числа окна
    # 2023-2024 остались воспроизводимыми.
    needs_test = args.holdout or pd.Timestamp(args.val_end) >= pd.Timestamp("2025-01-01")
    default_cache = "wides_holdout" if needs_test else "wides"
    cache = Path(args.cache) if args.cache else exp_dir / "cutout_wf" / default_cache
    out_dir.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)

    meta_path = exp_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("panel_dir"):
        os.environ.setdefault("ALPHA_PANEL_DIR", str(meta["panel_dir"]))
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        sys.path.insert(0, contract)

    import factor_portfolio.wf_rankers as wf
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from foundation.annualization import ANNUAL_BARS
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from foundation.scoring import calmar_from_path
    import run_stage3 as s3

    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    catalog = {d.name: "" for d in sorted(factors_dir.iterdir())
               if d.is_dir() and (d / "factor.py").is_file()}
    if not catalog:
        raise SystemExit(f"в {factors_dir} нет подкаталогов с factor.py")

    if args.holdout:
        # Отложенная выборка одноразовая: явное намерение плюс метка на прогон, иначе
        # 2025+ читается нигде не учтённым способом (ТЗ п.8).
        from foundation.holdout_lock import is_unlocked, mark_unlocked, sanction_holdout_open
        sanction_holdout_open(f"wf_train_predict_val --exp {args.exp}")
        if not is_unlocked(args.exp):
            flag = mark_unlocked(args.exp, note=f"wf_train_predict_val {factors_dir.name}")
            print(f"[holdout] метка открытия поставлена: {flag.relative_to(ROOT)}")
        os.environ["ALPHA_PARTITION"] = "test"
        panel = load_panel("train_val_test", include_warmup=True)
    else:
        panel = load_panel("train_val", include_warmup=True)
    ret = panel["ret"].unstack("secid")
    dates, secids = ret.index, list(ret.columns)
    train_lo, train_hi = pd.Timestamp(args.train_start), pd.Timestamp(args.train_end)
    val_lo, val_hi = pd.Timestamp(args.val_start), pd.Timestamp(args.val_end)
    train_rows = np.flatnonzero((dates >= train_lo) & (dates <= train_hi)).astype(np.int64)
    val_rows = np.flatnonzero((dates >= val_lo) & (dates <= val_hi)).astype(np.int64)
    if val_rows.size <= skip:
        raise SystemExit("окно предсказания не пересекается с панелью")
    # правый край трейна: последние skip баров смотрят таргетом уже в окно предсказания
    train_rows = train_rows[:-skip] if train_rows.size > skip else train_rows

    print(f"[wf_val] библиотека {len(catalog)} факторов из {factors_dir.relative_to(ROOT)}")
    print(f"  трейн {dates[train_rows[0]].date()}..{dates[train_rows[-1]].date()}, "
          f"{train_rows.size} баров (пурж {skip})")
    print(f"  предсказание {dates[val_rows[0]].date()}..{dates[val_rows[-1]].date()}, "
          f"{val_rows.size} баров")
    overlap = np.intersect1d(train_rows, val_rows).size
    if overlap and not args.allow_train_overlap:
        raise SystemExit("трейн и окно предсказания пересекаются")
    if overlap:
        # Осознанный показ всей истории одной кривой: до конца трейна это ВЫБОРКА
        # ОБУЧЕНИЯ, метрики на ней завышены и сравнивать их с 2023+ нельзя.
        print(f"  ВНИМАНИЕ: {overlap} баров окна предсказания лежат в трейне — "
              f"этот отрезок in-sample")

    windows = tile_train(train_rows, train_bars=args.train_bars,
                         tune_bars=args.tune_bars, step=args.step, skip=skip)
    print(f"  окон обучения по шагам: {len(windows)} "
          f"(train {args.train_bars} / tune {args.tune_bars} / шаг {args.step})")
    book_line = (f"книга B1 ТЗ top-k/drop-n по закрытию (run_walkforward, FULL_GRID)"
                 if args.book == "b1" else
                 f"книга B2 top_k={args.top_k} n_drop={args.n_drop}, "
                 f"комиссия {args.fee_bps:g} бп")
    print(f"  {book_line}; руки {', '.join(arms)}")

    t0 = time.time()
    wides: dict[str, pd.DataFrame] = {}
    built = 0
    for i, fid in enumerate(sorted(catalog), 1):
        path = cache / f"{fid}.parquet"
        wide = None
        if path.is_file():
            wide = pd.read_parquet(path)
            wide.index = pd.DatetimeIndex(wide.index)
            if wide.index.max() < dates.max():
                # Кэш короче панели: досчитываем, иначе композит на правом хвосте окна
                # выродится в NaN молча.
                wide = None
        if wide is None:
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
    n_f = cube.cube.shape[2]
    if args.composite == "rank":
        # композит собирает стадия 3 из тех же вайдов; куб остаётся только под обучение
        code_by_id = {fid: (factors_dir / fid / "factor.py").read_text() for fid in cube.fids}
    else:
        code_by_id = {}
        del wides

    val_X, val_cells = wf.flatten_all_rows(cube.cube, val_rows)
    results: dict[str, dict] = {}
    heads: dict[str, dict] = {}

    for arm in arms:
        # --- обучение: один фит на всём трейне и набор пошаговых фитов --------------
        full = wf.flatten_valid_rows(cube.cube, cube.y, cube.valid, train_rows)
        if full[0].shape[0] < MIN_TRAIN_ROWS:
            raise SystemExit(f"{arm}: на трейне {full[0].shape[0]} строк, мало")
        if arm == "equal_rank":
            head_single = wf.factor_ic_signs(full[0], full[1], full[2])
        else:
            head_single = wf.ic_blend_weights(full[0], full[1], full[2])

        per_window = []
        for rows in windows:
            tr = wf.flatten_valid_rows(cube.cube, cube.y, cube.valid, rows)
            if tr[0].shape[0] < MIN_TRAIN_ROWS:
                continue
            per_window.append(wf.factor_ic_signs(tr[0], tr[1], tr[2]) if arm == "equal_rank"
                              else wf.ic_blend_weights(tr[0], tr[1], tr[2]))
        if not per_window:
            raise SystemExit(f"{arm}: ни одно окно обучения не набрало строк")
        stack = np.vstack(per_window)

        if arm == "equal_rank":
            vote = stack.mean(axis=0)                      # доля окон со знаком плюс
            head_mean = np.where(vote >= 0.0, 1.0, -1.0)
            agree = float(np.mean(np.abs(vote)))           # 1.0 = знак не менялся ни разу
        else:
            head_mean = stack.mean(axis=0)
            total = np.abs(head_mean).sum()
            head_mean = head_mean / total if total > 1e-12 else head_mean
            agree = float(np.mean(np.sign(stack).mean(axis=0) ** 2) ** 0.5)
        head_last = per_window[-1]

        norm = max(n_f, 1) if arm == "equal_rank" else 1.0
        heads[arm] = {"n_windows": len(per_window), "sign_stability": agree,
                      "single": head_single.tolist()}
        if args.modes != "single":
            heads[arm].update(stepwise_mean=head_mean.tolist(),
                              stepwise_last=head_last.tolist())
        print(f"{arm}: окон с фитом {len(per_window)}, устойчивость знака по окнам "
              f"{agree:.2f}")

        # --- предсказание одной замороженной моделью на всём окне -------------------
        results[arm] = {}
        all_heads = (("single", head_single), ("stepwise_mean", head_mean),
                     ("stepwise_last", head_last))
        wanted = {m.strip() for m in args.modes.split(",") if m.strip()}
        for mode, head in [h for h in all_heads if h[0] in wanted]:
            if args.composite == "rank":
                weights = {fid: float(v) for fid, v in zip(cube.fids, np.asarray(head))}
                frame = s3._composite_on_panel(arm, panel, code_by_id, weights, None,
                                               wides=wides)
            else:
                scores = np.full((len(dates), len(secids)), np.nan, dtype=np.float64)
                block = scores[val_rows]
                block[val_cells] = val_X @ head / norm
                scores[val_rows] = block
                frame = pd.DataFrame(np.where(cube.feat_any, scores, np.nan),
                                     index=dates, columns=secids)
            frame.index.name, frame.columns.name = "begin", "secid"
            window = frame.loc[val_lo:val_hi]
            if not window.notna().to_numpy().any():
                raise SystemExit(
                    f"композит пуст на окне {val_lo.date()}..{val_hi.date()}: ряды "
                    f"факторов не покрывают окно. Книга при этом всё равно торгует, "
                    f"и кривая выглядит как результат — считать нельзя")

            if args.book == "b1":
                # Та же функция и та же сетка, что строят daily_research[close].csv в
                # стадии 3, только окно симуляции начинается в 2023, а не в 2014.
                from foundation.tz_walkforward import FULL_GRID, run_walkforward
                res_wf = run_walkforward(panel, frame, sim_start=val_lo, sim_stop=val_hi,
                                         grid=FULL_GRID, price_basis="close")
                eq = res_wf.daily["equity"].astype(float)
                eq = eq / float(eq.iloc[0])
                net = eq.pct_change().fillna(0.0)
                realized_beta = float("nan")
            else:
                res = simulate_beta_neutral(frame, panel, sim_start=val_lo,
                                            sim_stop=val_hi, top_k=args.top_k,
                                            n_drop=args.n_drop, fee=args.fee_bps / 1e4)
                net = res.net
                eq = (1.0 + net).cumprod()
                realized_beta = float(res.realized_beta)
            arr = eq.to_numpy()
            sd = float(net.std(ddof=1))
            peak = np.maximum.accumulate(np.concatenate([[1.0], arr]))[1:]
            pd.DataFrame({"net": net, "equity": eq}).to_csv(
                out_dir / f"daily_{arm}_{mode}.csv")
            results[arm][mode] = {
                "n_days": int(len(net)),
                "net_pnl": float(arr[-1] - 1.0),
                "calmar": float(calmar_from_path(arr)),
                "sharpe": float(net.mean() / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12
                          else float("nan"),
                "sortino": float(net.mean() / np.sqrt((net[net < 0] ** 2).mean())
                                 * np.sqrt(ANNUAL_BARS)) if (net < 0).any() else float("nan"),
                "max_drawdown": float((1.0 - arr / peak).max()),
                "realized_beta": realized_beta,
                "n_negative": int((np.asarray(head) < 0).sum()),
            }
            r = results[arm][mode]
            print(f"  {arm:11s} {mode:14s} PnL {r['net_pnl']:+7.2%} "
                  f"Sharpe {r['sharpe']:+6.3f} Calmar {r['calmar']:+7.3f} "
                  f"MDD {r['max_drawdown']:.2%}")

    payload = {
        "exp": args.exp, "library": str(factors_dir.relative_to(ROOT)),
        "n_factors": n_f,
        "train": [str(dates[train_rows[0]].date()), str(dates[train_rows[-1]].date())],
        "predict": [str(dates[val_rows[0]].date()), str(dates[val_rows[-1]].date())],
        "geometry": {"train_bars": args.train_bars, "tune_bars": args.tune_bars,
                     "step": args.step, "skip": skip, "n_windows": len(windows)},
        "book": {"kind": args.book, "top_k": args.top_k,
                 "n_drop": args.n_drop, "fee_bps": args.fee_bps},
        "composite": args.composite,
        "protocol": EVAL_PROTOCOL.fingerprint(),
        "heads": heads, "results": results,
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    print(f"готово: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
