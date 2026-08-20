#!/usr/bin/env python
"""Таблица сделок книги B2 exp_22 (k=3, n_drop=2) за окно 2026-01-01..2026-07-31.

Повторяет ровно тот прогон, что записан в experiments/holdout26_b2/sweep_fit/exp_22/
(колонка k3n2 файла equity_w202601.csv): панель data/panel_holdout_202603_202607,
композит composite_p21fit.parquet (знаки с FIT 2014-2022), книга
factor_portfolio.beta_neutral.simulate_beta_neutral. Паритет equity проверяется
жёстко: расхождение с сохранённым рядом останавливает скрипт.

Сделки восстанавливаются из СОСТАВА книги, а не из знака веса: бета-проекция
может дать маленькому имени длинного хвоста отрицательный вес, и знак веса
тогда не совпадает со стороной ставки. Состав (held_l/held_s) воспроизводится
детерминированным реплеем той же логики, что в simulate_beta_neutral
(top-k/bottom-k, не более n_drop плановых выходов за бар, принудительный выход
при потере оценки беты), и сверяется с матрицей весов книги.

Пофакторная атрибуция сигнала на дату сигнала: вклад фактора j в композит
тикера s равен (rank_pct_j - mean_row_j) * sign_j / 347; топ-5 вкладчиков в
сторону позиции попадают в таблицу сделок, полный разрез в отдельный CSV.

Выходы в experiments/holdout26_b2/trades_2026/:
  trades.csv                  эпизоды позиций с сигналом и топ-5 факторов
  positions_daily.csv         длинный формат (дата, тикер, сторона, вес)
  factor_values_at_trades.csv значения и вклады всех 347 факторов на датах сигналов
  equity_daily.csv            дневные net и equity окна
  summary.json                метрики окна, санити-проверки, паритет

Запуск (правило проекта: через tmux):
    PYTHONPATH=src .venv/bin/python scripts/holdout26_b2_trades.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
SWEEP_DIR = ROOT / "experiments" / "holdout26_b2" / "sweep_fit" / "exp_22"
WIDES_DIR = ROOT / "experiments" / "holdout26_combiners" / "wides" / "exp_22"
SIGNS_PATH = ROOT / "experiments" / "holdout26_combiners" / "exp_22" / "signs_fit.json"
OUT_DIR = ROOT / "experiments" / "holdout26_b2" / "trades_2026"
EXP = 22
TOP_K = 3
N_DROP = 2
SIM_START = "2026-01-01"
SIM_STOP = "2026-07-31"
TOP_CONTRIB = 5


def _bootstrap_env() -> dict:
    """ALPHA_* прогона до импорта foundation (копия контура holdout26_b2_sweep.py)."""
    meta = json.loads((ROOT / "experiments" / f"exp_{EXP}" / "run_meta.json").read_text())
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ[key] = str(val)
    if meta.get("fitness_book"):
        os.environ["ALPHA_FITNESS_BOOK"] = str(meta["fitness_book"])
    contract = meta.get("contract_dir")
    if contract and Path(contract).is_dir():
        os.environ["ALPHA_HELPER_DIR"] = contract
    os.environ["ALPHA_PANEL_DIR"] = str(PANEL_DIR)
    os.environ["ALPHA_PARTITION"] = "test"
    return meta


def main() -> None:
    _bootstrap_env()
    sys.path.insert(0, str(ROOT / "src"))

    import numpy as np
    import pandas as pd
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.holdout_lock import require_unlocked
    from foundation.market_series import market_return
    from foundation.panel_loader import load_panel
    from foundation.universe import liquid_mask
    from factor_portfolio.beta_neutral import FEE, shrink_beta, simulate_beta_neutral

    require_unlocked(EXP)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    panel = load_panel("train_val_test")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)
    panel = panel[cut]
    comp = pd.read_parquet(SWEEP_DIR / "composite_p21fit.parquet")
    comp.index = pd.to_datetime(comp.index)
    print(f"панель до {SIM_STOP}, композит {comp.shape}", flush=True)

    res = simulate_beta_neutral(comp, panel, sim_start=SIM_START, sim_stop=SIM_STOP,
                                top_k=TOP_K, n_drop=N_DROP)
    path = (1.0 + res.net).cumprod()

    # --- паритет с сохранённым свипом -------------------------------------
    ref = pd.read_csv(SWEEP_DIR / "equity_w202601.csv", index_col=0,
                      parse_dates=True)[f"k{TOP_K}n{N_DROP}"]
    diff = float(np.abs(path.reindex(ref.index).to_numpy() - ref.to_numpy()).max())
    print(f"паритет equity против sweep_fit k{TOP_K}n{N_DROP}: max|diff|={diff:.3e}",
          flush=True)
    if not (diff < 1e-9):
        raise SystemExit("РАСХОЖДЕНИЕ с equity_w202601.csv, стоп")

    # --- входы книги, идентичные simulate_beta_neutral ----------------------
    ret_w = panel["ret"].unstack("secid")
    mkt = market_return(panel).reindex(ret_w.index).fillna(0.0)
    universe = liquid_mask(panel).reindex(index=ret_w.index, columns=ret_w.columns,
                                          fill_value=False)
    factor_al = comp.reindex(index=ret_w.index, columns=ret_w.columns).where(universe)
    beta = shrink_beta(ret_w, mkt).where(universe)
    f_a = factor_al.to_numpy(dtype=float)
    b_a = beta.to_numpy(dtype=float)
    lag = max(EVAL_PROTOCOL.exec_lag_bars - 1, 1)

    w_full = res.weights
    close_w = panel["close"].unstack("secid").reindex(index=ret_w.index,
                                                      columns=ret_w.columns)
    r_a = np.nan_to_num(ret_w.to_numpy(dtype=float), nan=0.0)
    w_a = w_full.to_numpy(dtype=float)
    n_bars, n_names = w_a.shape
    names = list(ret_w.columns)
    dates = ret_w.index

    # --- реплей состава книги (те же строки логики, что beta_neutral 266-306)
    held_l: set[int] = set()
    held_s: set[int] = set()
    member = np.zeros((n_bars, n_names), dtype=np.int8)   # +1 long, -1 short
    events: list[dict] = []                               # entry/exit по имени
    rank_at_entry: dict[tuple[int, int], tuple[int, int]] = {}
    for i in range(n_bars):
        j = i - lag
        if j >= 0:
            s = f_a[j]
            live = np.isfinite(s) & np.isfinite(b_a[i])
            forced = [x for x in (held_l | held_s) if not np.isfinite(b_a[i][x])]
            if forced:
                for x in forced:
                    side = "long" if x in held_l else "short"
                    events.append({"row": i, "col": x, "kind": "exit",
                                   "side": side, "reason": "forced_no_beta"})
                held_l.difference_update(forced)
                held_s.difference_update(forced)
            cand = np.flatnonzero(live)
            if cand.size >= 2 * TOP_K + 2:
                order = cand[np.argsort(-s[cand])]
                top = set(order[:TOP_K].tolist())
                bot = set(order[-TOP_K:].tolist())
                out_l = sorted((x for x in held_l if x not in top),
                               key=lambda x: s[x])[:N_DROP]
                out_s = sorted((x for x in held_s if x not in bot),
                               key=lambda x: -s[x])[:N_DROP]
                for x in out_l:
                    events.append({"row": i, "col": x, "kind": "exit",
                                   "side": "long", "reason": "left_top"})
                for x in out_s:
                    events.append({"row": i, "col": x, "kind": "exit",
                                   "side": "short", "reason": "left_bottom"})
                held_l.difference_update(out_l)
                held_s.difference_update(out_s)
                rank_of = {int(x): r + 1 for r, x in enumerate(order)}
                for x in order:
                    if len(held_l) >= TOP_K:
                        break
                    if x in top and x not in held_l and x not in held_s:
                        held_l.add(int(x))
                        events.append({"row": i, "col": int(x), "kind": "entry",
                                       "side": "long", "reason": "enter_top"})
                        rank_at_entry[(i, int(x))] = (rank_of[int(x)], int(cand.size))
                for x in order[::-1]:
                    if len(held_s) >= TOP_K:
                        break
                    if x in bot and x not in held_s and x not in held_l:
                        held_s.add(int(x))
                        events.append({"row": i, "col": int(x), "kind": "entry",
                                       "side": "short", "reason": "enter_bottom"})
                        rank_at_entry[(i, int(x))] = (rank_of[int(x)], int(cand.size))
        for x in held_l:
            member[i, x] = 1
        for x in held_s:
            member[i, x] = -1

    # сверка реплея с весами книги: каждый ненулевой вес принадлежит составу
    mismatch_bars = 0
    for i in range(n_bars):
        wn = set(np.flatnonzero(np.abs(w_a[i]) > 1e-12).tolist())
        mn = set(np.flatnonzero(member[i] != 0).tolist())
        if not wn <= mn:
            mismatch_bars += 1
    print(f"реплей состава: баров с весом вне состава {mismatch_bars}/{n_bars}",
          flush=True)
    if mismatch_bars:
        raise SystemExit("реплей состава разошёлся с весами книги, стоп")

    # --- посделочная механика из весов --------------------------------------
    pnl_name = np.zeros_like(w_a)              # вклад имени в PnL книги на баре
    trade_name = np.zeros_like(w_a)            # исполненная перестановка веса
    for i in range(1, n_bars):
        pnl_name[i] = w_a[i - 1] * r_a[i]
        bar_pnl = pnl_name[i].sum()
        drift = w_a[i - 1] * (1.0 + r_a[i])
        if abs(1.0 + bar_pnl) > 1e-9:
            drift = drift / (1.0 + bar_pnl)
        trade_name[i] = w_a[i] - drift
    fee_name = FEE * np.abs(trade_name)

    idx_win = res.net.index
    pos = {d: k for k, d in enumerate(dates)}
    win_rows = np.array([pos[d] for d in idx_win])
    start_row, stop_row = int(win_rows[0]), int(win_rows[-1])
    net_rebuilt = pnl_name[win_rows].sum(axis=1) - fee_name[win_rows].sum(axis=1)
    net_diff = float(np.abs(net_rebuilt - res.net.to_numpy()).max())
    print(f"паритет net из весов: max|diff|={net_diff:.3e}", flush=True)
    if not (net_diff < 1e-9):
        raise SystemExit("net из весов не совпал с net книги, стоп")

    # --- эпизоды по составу ---------------------------------------------------
    episodes = []
    for c in range(n_names):
        m = member[:, c]
        i = start_row
        prev_exit_row = None
        while i <= stop_row:
            if m[i] == 0:
                i += 1
                continue
            ent = i
            while ent > 0 and m[ent - 1] == m[i]:
                ent -= 1
            ex = i
            while ex + 1 < n_bars and m[ex + 1] == m[i]:
                ex += 1
            exit_row = ex + 1 if ex + 1 < n_bars else None   # бар исполнения выхода
            pnl_end = exit_row if exit_row is not None else n_bars - 1
            gross = float(pnl_name[ent + 1:pnl_end + 1, c].sum())
            # Комиссия бара переворота long<->short без нулевого бара уже входит
            # в комиссию выхода предыдущего эпизода; не считать её дважды.
            fee_start = ent + 1 if prev_exit_row == ent else ent
            fees = float(fee_name[fee_start:pnl_end + 1, c].sum())
            reason = "open_at_window_end"
            if exit_row is not None:
                evs = [e for e in events if e["row"] == exit_row and e["col"] == c
                       and e["kind"] == "exit"]
                reason = evs[0]["reason"] if evs else "flip"
            episodes.append({
                "col": c, "side": "long" if m[i] > 0 else "short",
                "entry_row": ent, "exit_row": exit_row, "exit_reason": reason,
                "gross_pnl": gross, "fees": fees, "net_pnl": gross - fees,
            })
            prev_exit_row = exit_row
            i = ex + 1

    def _sig_row(row: int) -> int:
        return max(row - lag, 0)               # состав бара t выбран по сигналу t-lag

    def _comp_at(row: int, col: int):
        """Композит и ранг среди кандидатов бара исполнения (жив сигнал и бета)."""
        s = f_a[row]
        exec_row = row + lag
        live = np.isfinite(s) & (np.isfinite(b_a[exec_row])
                                 if exec_row < n_bars else np.isfinite(s))
        v = s[col]
        if not np.isfinite(v):
            return float("nan"), None, int(live.sum())
        rank = int((s[live] > v).sum()) + 1     # 1 = самый высокий композит
        return float(v), rank, int(live.sum())

    recs = []
    for ep in episodes:
        c, ent, ex = ep["col"], ep["entry_row"], ep["exit_row"]
        name = names[c]
        sig_ent = _sig_row(ent)
        c_ent, rk_ent, n_live = _comp_at(sig_ent, c)
        rec = {
            "ticker": name,
            "side": ep["side"],
            "signal_date_entry": dates[sig_ent].date().isoformat(),
            "entry_date": dates[ent].date().isoformat(),
            "entry_price": float(close_w.iat[ent, c]),
            "weight_entry": float(w_a[ent, c]),
            "comp_entry": c_ent,
            "comp_rank_entry": rk_ent,
            "n_live_entry": n_live,
            "entered_before_window": bool(ent < start_row),
        }
        if ex is not None:
            sig_ex = _sig_row(ex)
            c_ex, rk_ex, _ = _comp_at(sig_ex, c)
            rec.update({
                "signal_date_exit": dates[sig_ex].date().isoformat(),
                "exit_date": dates[ex].date().isoformat(),
                "exit_price": float(close_w.iat[ex, c]),
                "exit_reason": ep["exit_reason"],
                "comp_exit": c_ex,
                "comp_rank_exit": rk_ex,
                "bars_held": int(ex - ent),
            })
        else:
            rec.update({
                "signal_date_exit": None, "exit_date": None, "exit_price": None,
                "exit_reason": "open_at_window_end",
                "comp_exit": None, "comp_rank_exit": None,
                "bars_held": int(stop_row - ent + 1),
            })
        rec.update({
            "gross_pnl_pct": 100.0 * ep["gross_pnl"],
            "fees_pct": 100.0 * ep["fees"],
            "net_pnl_pct": 100.0 * ep["net_pnl"],
        })
        recs.append(rec)
    trades = pd.DataFrame(recs).sort_values(["entry_date", "ticker"]).reset_index(drop=True)
    print(f"эпизодов: {len(trades)} (long {int((trades.side == 'long').sum())}, "
          f"short {int((trades.side == 'short').sum())})", flush=True)

    # --- пофакторная атрибуция на датах сигналов ---------------------------
    signs = json.loads(SIGNS_PATH.read_text())
    n_fac = len(signs)
    need: dict[str, set] = {}
    for t in trades.itertuples():
        need.setdefault(t.signal_date_entry, set()).add((t.ticker, "entry"))
        if t.signal_date_exit:
            need.setdefault(t.signal_date_exit, set()).add((t.ticker, "exit"))
    need_dates = pd.to_datetime(sorted(need))
    print(f"дат сигналов: {len(need_dates)}, факторов: {n_fac}", flush=True)

    rows_attr = []
    comp_check: dict[tuple[str, str], float] = {}
    for k, (fid, sgn) in enumerate(sorted(signs.items()), 1):
        F = pd.read_parquet(WIDES_DIR / f"{fid}.parquet")
        F.index = pd.to_datetime(F.index)
        sub = F.reindex(need_dates)
        r = sub.rank(axis=1, pct=True)
        contrib = r.sub(r.mean(axis=1), axis=0) * (float(sgn) / n_fac)
        for d in need_dates:
            dkey = d.date().isoformat()
            for ticker, kind in need[dkey]:
                val = sub.at[d, ticker] if ticker in sub.columns else float("nan")
                con = contrib.at[d, ticker] if ticker in contrib.columns else float("nan")
                rows_attr.append((fid, dkey, ticker, kind,
                                  float(val) if val == val else float("nan"),
                                  float(con) if con == con else 0.0))
                if kind == "entry":
                    key = (dkey, ticker)
                    comp_check[key] = comp_check.get(key, 0.0) + (con if con == con else 0.0)
        if k % 50 == 0 or k == n_fac:
            print(f"  факторы: {k}/{n_fac}", flush=True)
    attr = pd.DataFrame(rows_attr, columns=["fid", "signal_date", "ticker", "kind",
                                            "factor_value", "contribution"])

    # сверка суммы вкладов с композитом из файла (без универс-маски, как в билдере)
    comp_raw = comp.reindex(index=dates, columns=ret_w.columns)
    max_dev = 0.0
    for (dkey, ticker), ssum in comp_check.items():
        v = comp_raw.at[pd.Timestamp(dkey), ticker]
        if v == v:
            max_dev = max(max_dev, abs(ssum - float(v)))
    print(f"сверка суммы вкладов с композитом: max|diff|={max_dev:.3e}", flush=True)

    ent_attr = attr[attr["kind"] == "entry"]
    top_map = {}
    for (dkey, ticker), g in ent_attr.groupby(["signal_date", "ticker"]):
        rows_t = trades[(trades["signal_date_entry"] == dkey)
                        & (trades["ticker"] == ticker)]
        side = rows_t["side"].iloc[0]
        gg = g.sort_values("contribution", ascending=(side == "short"))
        top_map[(dkey, ticker)] = "; ".join(
            f"{r.fid[:8]}:{r.contribution * 1e4:+.1f}" for r in
            gg.head(TOP_CONTRIB).itertuples())
    trades["top5_factors_entry"] = [
        top_map.get((t.signal_date_entry, t.ticker), "") for t in trades.itertuples()]

    # --- санити -------------------------------------------------------------
    mem_win = member[start_row:stop_row + 1]
    n_long = (mem_win > 0).sum(axis=1)
    n_short = (mem_win < 0).sum(axis=1)
    w_win = w_full.iloc[start_row:stop_row + 1]
    dollar = float(w_win.sum(axis=1).abs().max())
    ex_win = [e for e in events if start_row <= e["row"] <= stop_row
              and e["kind"] == "exit"]
    planned = {}
    for e in ex_win:
        if e["reason"] in ("left_top", "left_bottom"):
            planned.setdefault((e["row"], e["side"]), 0)
            planned[(e["row"], e["side"])] += 1
    exits_ok = all(v <= N_DROP for v in planned.values())
    fresh = trades[~trades["entered_before_window"]]
    tail_ok = True
    for t in fresh.itertuples():
        if t.comp_rank_entry is None:
            continue
        if t.side == "long" and t.comp_rank_entry > TOP_K:
            tail_ok = False
        if t.side == "short" and t.comp_rank_entry < t.n_live_entry - TOP_K + 1:
            tail_ok = False
    sanity = {
        "bars_in_window": int(len(mem_win)),
        "names_long_minmax": [int(n_long.min()), int(n_long.max())],
        "names_short_minmax": [int(n_short.min()), int(n_short.max())],
        "dollar_neutrality_max_abs": dollar,
        "planned_exits_within_ndrop": bool(exits_ok),
        "forced_exits_in_window": int(sum(1 for e in ex_win
                                          if e["reason"] == "forced_no_beta")),
        "fresh_entries_in_tail": bool(tail_ok),
        "attr_vs_composite_max_diff": float(max_dev),
        "equity_parity_max_diff": diff,
        "net_rebuild_max_diff": net_diff,
        "replay_mismatch_bars": int(mismatch_bars),
    }
    print("санити:", json.dumps(sanity, ensure_ascii=False), flush=True)

    # --- запись ---------------------------------------------------------------
    trades.to_csv(OUT_DIR / "trades.csv", index=False)
    mem_df = pd.DataFrame(mem_win, index=idx_win, columns=names)
    stacked_w = w_win.stack()
    stacked_m = mem_df.stack()
    long_pos = pd.DataFrame({"weight": stacked_w, "member": stacked_m})
    long_pos = long_pos[long_pos["member"] != 0].reset_index()
    long_pos.columns = ["date", "ticker", "weight", "side"]
    long_pos["side"] = np.where(long_pos["side"] > 0, "long", "short")
    long_pos.to_csv(OUT_DIR / "positions_daily.csv", index=False)
    attr.to_csv(OUT_DIR / "factor_values_at_trades.csv", index=False)
    pd.DataFrame({"net": res.net, "equity": path}).to_csv(OUT_DIR / "equity_daily.csv")
    # дневное разложение по ногам (та же конвенция, что в книге: веса бара t-1)
    legs = []
    for i in win_rows:
        wp = w_a[i - 1] if i > 0 else np.zeros(n_names)
        legs.append({
            "date": dates[i].date().isoformat(),
            "long_pnl": float(np.where(wp > 0, wp, 0.0) @ r_a[i]),
            "short_pnl": float(np.where(wp < 0, wp, 0.0) @ r_a[i]),
            "gross_long": float(np.where(wp > 0, wp, 0.0).sum()),
            "gross_short": float(-np.where(wp < 0, wp, 0.0).sum()),
            "fee": float(fee_name[i].sum()),
        })
    pd.DataFrame(legs).to_csv(OUT_DIR / "legs_daily.csv", index=False)
    # цены тикеров книги за окно (для пофишечных графиков)
    traded = sorted(trades["ticker"].unique())
    close_w.iloc[start_row:stop_row + 1][traded].to_csv(OUT_DIR / "prices_2026.csv")
    # прогнозные беты тикеров книги за окно (для схемы механики весов)
    beta.iloc[start_row:stop_row + 1][traded].to_csv(OUT_DIR / "betas_2026.csv")
    summary = {
        "exp": EXP, "book": "B2 beta-neutral", "top_k": TOP_K, "n_drop": N_DROP,
        "window": f"{SIM_START}..{SIM_STOP}",
        "signal": "композит fit: центрированный pct-ранг x sign(rank_icir FIT 2014-2022)/347",
        "metrics": {k: (float(v) if isinstance(v, (int, float)) else v)
                    for k, v in res.metrics.items()},
        "net_pnl_window": float(path.iloc[-1] - 1.0),
        "n_episodes": int(len(trades)),
        "sanity": sanity,
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print("OK: записано в", OUT_DIR, flush=True)


if __name__ == "__main__":
    main()
