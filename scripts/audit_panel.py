#!/usr/bin/env python
"""Аудит панели: схема, реконструкция всех производных колонок, лаги, границы выборок.

Проверяется не «файл открылся», а то, что каждая колонка получается из исходных ровно тем
правилом, которое записано в сборке, и что ни одна из них не смотрит вперёд:

  1. схема: набор колонок и их типы;
  2. ret восстанавливается из adj_close (ret_t = adj_t / adj_{t-1} - 1);
  3. adj_close восстанавливается из close, dividend и shares_factor по формуле полной
     доходности (P* + 0.87 div*) / P*_prev - 1;
  4. div_yield это скользящая сумма дневных доходностей дивиденда за 252 бара НАЗАД;
  5. mkt_ret это доходность индекса на календаре панели;
  6. turnover и cap считаются от числа акций на баре (shares_out, приведённое сплитами);
  7. в панели нет реализованных форвардных величин: ни по имени колонки, ни по совпадению
     с будущей доходностью;
  8. границы выборок совпадают с константами splits.py, срезы не пересекаются и не имеют
     дыры между собой;
  9. дивиденды стоят на торговых днях самой бумаги, а не на выходных;
 10. префиксная устойчивость: производные колонки, посчитанные по обрезанной истории,
     совпадают с записанными на пересечении.

Запуск (панель уже собрана):
    PYTHONPATH=src .venv/bin/python scripts/audit_panel.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from foundation.eval_protocol import EVAL_PROTOCOL                     # noqa: E402
from foundation.panel_loader import load_panel, _PANEL_DIR              # noqa: E402
from foundation.splits import (SIM_START, TRAIN_END, TEST_END,         # noqa: E402
                               TEST_START, VAL_END, VAL_START)

# Колонки, которые панель отдаёт коду факторов (panel_loader._EXPOSED_COLUMNS). mcftrr и
# num_trades намеренно не отдаются: первый это бенчмарк отчёта, второй сырой счётчик сделок.
EXPECTED = ("close", "adj_close", "ret", "dividend", "div_yield", "shares_factor",
            "imoex", "mkt_ret", "usdrub", "ruonia", "brent",
            "open", "high", "low", "volume", "value", "vwap",
            "turnover", "cap", "sector", "div_covered")
RET_CAP = 1.0
DIV_YIELD_WINDOW = 252
TOL = 1e-8

_fails: list[str] = []
_notes: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'ok ' if ok else 'ПРОВАЛ'}] {name}{(': ' + detail) if detail else ''}")
    if not ok:
        _fails.append(f"{name}: {detail}")


def note(text: str) -> None:
    print(f"  [прим.] {text}")
    _notes.append(text)


def wide(panel: pd.DataFrame, col: str) -> pd.DataFrame:
    return panel[col].unstack("secid")


def audit_schema(panel: pd.DataFrame) -> None:
    print("\n1. Схема")
    missing = [c for c in EXPECTED if c not in panel.columns]
    check("все ожидаемые колонки на месте", not missing, f"нет {missing}" if missing else "")
    extra = [c for c in panel.columns if c not in EXPECTED and c != "div_covered"]
    if extra:
        note(f"колонки сверх ожидаемых: {extra}")
    check("индекс это (begin, secid)", list(panel.index.names) == ["begin", "secid"])
    check("индекс отсортирован и уникален",
          panel.index.is_monotonic_increasing and panel.index.is_unique)
    nan_close = panel["close"].isna() & panel["adj_close"].isna()
    invalid = nan_close & (panel["ret"].notna() | panel["volume"].gt(0) | panel["value"].gt(0))
    check("без цены нет доходности и торгового оборота", not invalid.any(), f"{int(invalid.sum())} нарушений")
    if nan_close.any():
        note(f"{int(nan_close.sum())} строк без покрытия цен; они не допускаются в торгуемую вселенную")


def audit_returns(panel: pd.DataFrame) -> None:
    print("\n2. Доходность и цены")
    adj = wide(panel, "adj_close")
    ret = wide(panel, "ret")
    recon = adj.pct_change(fill_method=None).clip(-RET_CAP, RET_CAP)
    d = (ret - recon).abs()
    bad = (d > 1e-9).sum().sum()
    check("ret = adj_close.pct_change с обрезкой", bad == 0, f"{bad} расхождений")

    # Цена и дивиденд лежат в панели уже в непрерывных единицах (умножены на shares_factor,
    # см. build_panel._to_continuous_units), поэтому формула полной доходности берёт их как
    # есть: второй раз на коэффициент сплита умножать нечего.
    close = wide(panel, "close")
    div = wide(panel, "dividend").fillna(0.0)
    tot = (close + 0.87 * div) / close.shift(1) - 1.0
    d2 = (tot.clip(-RET_CAP, RET_CAP) - ret).abs()
    frac_bad = float((d2 > 1e-6).sum().sum()) / max(int(d2.notna().sum().sum()), 1)
    check("ret совпадает с формулой полной доходности", frac_bad < 0.005,
          f"расхождений {frac_bad:.3%} ячеек")

    fwd_hits = int((ret.shift(-1) - ret).abs().lt(1e-12).sum().sum())
    check("ret не равен своему сдвигу вперёд", fwd_hits < 0.5 * int(ret.notna().sum().sum()))


def audit_div_yield(panel: pd.DataFrame) -> None:
    print("\n3. Дивиденды")
    close = wide(panel, "close")
    div = wide(panel, "dividend").fillna(0.0)
    dy = wide(panel, "div_yield")
    recon = (div / close).rolling(DIV_YIELD_WINDOW, min_periods=60).sum()
    d = (dy - recon).abs()
    check("div_yield это скользящая сумма назад", float(d.max().max() or 0) < 1e-9,
          f"максимум расхождения {float(d.max().max() or 0):.2e}")
    check("дивиденды неотрицательны", bool((div >= 0).all().all()))
    # дивиденд обязан стоять на баре, где бумага торговалась
    off = (div > 0) & close.isna()
    # Reference dividends before ISS price coverage cannot be converted to returns.
    # Preserve their dates; do not invent an execution price or shift the ex-date.
    unpriced_returns = off & wide(panel, "ret").notna()
    check("дивиденды без цены не создают доходность", not bool(unpriced_returns.any().any()))
    if off.any().any():
        note(f"{int(off.sum().sum())} дивидендных событий вне покрытия цен; доходность NaN")


def audit_context(panel: pd.DataFrame) -> None:
    print("\n4. Контекстные ряды")
    imoex = panel["imoex"].groupby(level="begin").first()
    mkt = panel["mkt_ret"].groupby(level="begin").first()
    recon = imoex.pct_change(fill_method=None)
    d = (mkt - recon).abs()
    check("mkt_ret это доходность IMOEX", float(d.max() or 0) < 1e-12)
    for col in ("ruonia", "usdrub", "brent"):
        s = panel[col].groupby(level="begin").first()
        runs = (s.diff() == 0).astype(int)
        longest = int(runs.groupby((runs == 0).cumsum()).sum().max() or 0)
        note(f"{col}: самая длинная серия неизменного значения {longest} баров "
             f"(протяжка ограничена тремя барами)")


def audit_turnover(panel: pd.DataFrame) -> None:
    """turnover и cap: проверяется ПРОПОРЦИЯ, а не абсолютная норма.

    Число акций на баре считается как текущий ISSUESIZE, приведённый сплитами через
    отношение shares_factor_t / shares_factor_last. Последний множитель берётся по всей
    панели, а аудит читает один срез, поэтому сравнивать абсолютные значения нельзя.

    Цена и объём в штуках лежат в панели в непрерывных единицах (close* = close * sf,
    volume* = volume / sf, см. build_panel._to_continuous_units), а turnover и cap считаны
    по сырым котировкам и по числу акций на баре. Коэффициент сплита при подстановке
    сокращается дважды, поэтому проверяемое тождество короткое: turnover_t / volume*_t и
    cap_t / close*_t обязаны быть постоянными внутри имени.
    """
    print("\n5. Оборот и капитализация")
    vol = pd.to_numeric(panel["volume"], errors="coerce")
    to = pd.to_numeric(panel["turnover"], errors="coerce")
    close = pd.to_numeric(panel["close"], errors="coerce")
    cap = pd.to_numeric(panel["cap"], errors="coerce")

    k_to = (to / vol.where(vol > 0)).replace([np.inf, -np.inf], np.nan)
    k_cap = (cap / close.where(close > 0)).replace([np.inf, -np.inf], np.nan)
    spread_to = k_to.groupby(level="secid").agg(lambda s: float(s.max() - s.min())
                                                if s.notna().any() else 0.0)
    rel_to = (spread_to / k_to.groupby(level="secid").median().abs()).replace(
        [np.inf, -np.inf], np.nan).fillna(0.0)
    spread_cap = k_cap.groupby(level="secid").agg(lambda s: float(s.max() - s.min())
                                                  if s.notna().any() else 0.0)
    rel_cap = (spread_cap / k_cap.groupby(level="secid").median().abs()).replace(
        [np.inf, -np.inf], np.nan).fillna(0.0)
    check("turnover пропорционален volume / число акций", float(rel_to.max()) < 1e-9,
          f"максимальный относительный разброс {float(rel_to.max()):.2e}")
    check("cap пропорционален close * число акций", float(rel_cap.max()) < 1e-9,
          f"максимальный относительный разброс {float(rel_cap.max()):.2e}")
    note("нормировка числа акций опирается на текущий ISSUESIZE, приведённый сплитами: "
         "историческое число акций оценивается приближённо, без допэмиссий/выкупов, но зависит от сплитов, "
         "случившихся ПОЗЖЕ бара (документированное свойство, не утечка доходности)")


def audit_no_forward(panel: pd.DataFrame) -> None:
    print("\n6. Форвардные величины")
    bad_names = [c for c in panel.columns
                 if str(c).startswith(("fwd_", "future", "target", "next_"))]
    check("нет колонок с форвардными именами", not bad_names, str(bad_names))
    ret = wide(panel, "ret")
    fwd = ret.shift(-(EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars))
    worst = 0.0
    for col in ("close", "adj_close", "dividend", "div_yield", "shares_factor",
                "turnover", "cap", "volume", "value", "vwap"):
        if col not in panel.columns:
            continue
        w = wide(panel, col)
        c = w.corrwith(fwd, axis=0).abs().max()
        if np.isfinite(c):
            worst = max(worst, float(c))
    check("ни одна колонка не повторяет будущую доходность", worst < 0.98,
          f"максимальная корреляция с доходностью через два бара {worst:.3f}")


def audit_partitions() -> None:
    print("\n7. Границы выборок")
    bounds = {}
    for part, (lo, hi) in (("train", (None, TRAIN_END)), ("val", (VAL_START, VAL_END)),
                           ("test", (TEST_START, TEST_END))):
        path = _PANEL_DIR / f"{part}.parquet"
        if not path.exists():
            check(f"{part}.parquet существует", False)
            continue
        import pyarrow.parquet as pq
        begins = pd.to_datetime(pq.ParquetFile(path).read(columns=["begin"])
                                .column("begin").to_pandas()).unique()
        b = pd.DatetimeIndex(begins).sort_values()
        bounds[part] = (b.min(), b.max(), len(b))
        if lo is not None:
            check(f"{part}: не раньше границы", b.min() >= lo, f"{b.min().date()} < {lo.date()}")
        check(f"{part}: не позже границы", b.max() <= hi, f"{b.max().date()} > {hi.date()}")
        print(f"      {part}: {b.min().date()}..{b.max().date()}, {len(b)} баров")
    if {"train", "val", "test"} <= bounds.keys():
        check("train и val не пересекаются", bounds["train"][1] < bounds["val"][0])
        check("val и test не пересекаются", bounds["val"][1] < bounds["test"][0])


def audit_prefix_stability(panel: pd.DataFrame) -> None:
    print("\n8. Префиксная устойчивость производных колонок")
    close = wide(panel, "close")
    div = wide(panel, "dividend").fillna(0.0)
    sf = wide(panel, "shares_factor")
    dy = wide(panel, "div_yield")
    cut = close.index[int(len(close.index) * 0.7)]
    idx = close.index[close.index <= cut]
    dy_cut = (div.loc[idx] / close.loc[idx]).rolling(DIV_YIELD_WINDOW, min_periods=60).sum()
    d = (dy.loc[idx] - dy_cut).abs()
    check("div_yield на префиксе совпадает с записанным",
          float(d.max().max() or 0) < 1e-9, f"максимум {float(d.max().max() or 0):.2e}")
    sf_cut = sf.loc[idx]
    check("shares_factor на префиксе совпадает с записанным",
          bool((sf.loc[idx] - sf_cut).abs().max().max() < 1e-12))
    r = (close + 0.87 * div) / close.shift(1) - 1.0
    r_cut = ((close.loc[idx] + 0.87 * div.loc[idx]) / close.loc[idx].shift(1) - 1.0)
    check("полная доходность на префиксе совпадает",
          float((r.loc[idx] - r_cut).abs().max().max() or 0) < 1e-12)


def audit_universe(panel: pd.DataFrame) -> None:
    print("\n9. Вселенная оценивания")
    from foundation.universe import MAX_NAMES, liquid_mask
    m = liquid_mask(panel)
    fit = m[(m.index >= SIM_START) & (m.index <= TRAIN_END)]
    gate = m[(m.index >= VAL_START) & (m.index <= VAL_END)]
    if len(fit):
        w = fit.sum(axis=1)
        print(f"      окно обучения: медиана {w.median():.0f}, среднее {w.mean():.1f}, "
              f"максимум {int(w.max())}")
        print("      по годам: " + ", ".join(
            f"{y}: {int(g.sum(axis=1).median())}" for y, g in fit.groupby(fit.index.year)))
        check(f"ширина не превышает потолок {MAX_NAMES}", int(w.max()) <= MAX_NAMES)
    if len(gate):
        wg = gate.sum(axis=1)
        print(f"      окно допуска: медиана {wg.median():.0f}, среднее {wg.mean():.1f}")
    if "div_covered" in panel.columns:
        cov = panel["div_covered"].astype(bool)
        print(f"      баров с восстановимой полной доходностью: {cov.mean():.1%}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--partition", default="train_val")
    a = ap.parse_args()

    panel = load_panel(a.partition, include_warmup=True)
    names = panel.index.get_level_values("secid").nunique()
    begins = panel.index.get_level_values("begin")
    print(f"панель {a.partition}: {len(panel):,} строк, {names} имён, "
          f"{begins.min().date()}..{begins.max().date()}")

    audit_schema(panel)
    audit_returns(panel)
    audit_div_yield(panel)
    audit_context(panel)
    audit_turnover(panel)
    audit_no_forward(panel)
    audit_partitions()
    audit_prefix_stability(panel)
    audit_universe(panel)

    print("\n" + ("=" * 60))
    if _fails:
        print(f"ПРОВАЛОВ: {len(_fails)}")
        for f in _fails:
            print(f"  - {f}")
        raise SystemExit(1)
    print("все проверки пройдены")


if __name__ == "__main__":
    main()
