#!/usr/bin/env python
"""B2 бета-нейтральный бэктест смесей selected-факторов экспа на окне март-июль 2026.

Зеркало scripts/holdout26_b1_selected.py для книги B2 (beta_neutral.simulate_beta_neutral):
хвосты top-10/bottom-10 с drop-1, долларовая и бета-нейтральность совместной проекцией,
комиссия 3 бп за сторону и больше ничего (решение пользователя 2026-07-29: заём короткой
ноги и дивиденд кредитору из издержек убраны, поэтому результат оптимистичен против
реального шорта). Панель: data/panel_holdout_202603_202607, та же, что у B1-холдоута.

Смеси те же, что в B1-отчёте, плюс третья конструкция:

- p21: композит стадии 3 (П-21), центрированный pct-ранг x sign(rank_icir_val)/n,
  знаки заморожены из selected/<fid>/metrics.json;
- nosign: rank_blend, средний pct-ранг без знаков и центрирования;
- ls: долларо-нейтральное наложение run_long_short на композите p21, basis=raw
  плюс фрикции ls_frictions (конвенция LS-карты series_partition_cards). В отличие
  от B2 несёт заём шорта и дивиденд кредитору, бета НЕ нейтрализована.

КРИТИЧНО про прогрев: панель НЕ резать. Гейт вселенной MIN_HISTORY_BARS=250 считает
историю имени внутри переданной панели (universe.py: listed.cumsum()), а shrink_beta
требует 250 баров окна беты (min 125) со сдвигом на бар. Симуляция идёт по полной
панели 2013..2026, окно задаётся sim_start/sim_stop самой книги.

Окружение прогона восстанавливается из run_meta.json жёстко, по одному эксперименту
на процесс:

    PYTHONPATH=src .venv/bin/python scripts/holdout26_b2_selected.py --exp 22
    PYTHONPATH=src .venv/bin/python scripts/holdout26_b2_selected.py --exp 26 --parity

--parity: тот же гейт воспроизводимости, что у B1-холдоута. Для первых N=3 факторов
selected вызывается validate() контракта на фитнес-панели нового каталога и
сравнивается с замороженным selected/<fid>/metrics.json (net_pnl, calmar, mdd — это
B1-величины паспорта, книге фитнеса они не принадлежат, поэтому гейт одинаков для
экспериментов обеих книг). Для exp_26/27 панельный паритет этим гейтом ещё не
проверялся (B1-холдоут их не включал).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL_DIR = ROOT / "data" / "panel_holdout_202603_202607"
OUT_ROOT = ROOT / "experiments" / "holdout26_b2"
SIM_START = "2026-03-01"
SIM_STOP = "2026-07-31"
B2 = dict(top_k=10, n_drop=1)


def _bootstrap_env(exp: int) -> dict:
    """ALPHA_* прогона до импорта foundation; панель принудительно holdout-каталог.

    Жёсткое присваивание: переменная шелла не может тихо перебить паспорт прогона
    (universe.py читает ALPHA_* на импорте, подмена не оставила бы следа в выходе).
    """
    meta = json.loads((ROOT / "experiments" / f"exp_{exp}" / "run_meta.json").read_text())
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


def _sign(rec: dict) -> float:
    """Знак фактора как в run_stage3: rank_icir_val, фолбэк rank_ic."""
    for key in ("rank_icir_val", "rank_ic"):
        v = rec.get(key)
        if v is not None and v == v:
            return 1.0 if float(v) >= 0 else -1.0
    return 1.0


def _load_selected(exp: int) -> dict[str, dict]:
    base = ROOT / "experiments" / f"exp_{exp}" / "selected"
    out = {}
    for d in sorted(base.iterdir()):
        if not d.is_dir() or not (d / "factor.py").exists():
            continue
        out[d.name] = {
            "code": (d / "factor.py").read_text(),
            "metrics": json.loads((d / "metrics.json").read_text()),
        }
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--parity-n", type=int, default=3)
    args = ap.parse_args()

    meta = _bootstrap_env(args.exp)
    sys.path.insert(0, str(ROOT / "src"))
    helper_dir = os.environ.get("ALPHA_HELPER_DIR")
    if helper_dir:
        sys.path.insert(0, helper_dir)

    import numpy as np
    import pandas as pd
    from foundation.holdout_lock import require_unlocked
    from foundation.panel_loader import load_panel, load_benchmark
    from foundation.market_series import ruonia_daily_rate
    from foundation.scoring import sharpe_from_returns, calmar_from_path
    from factor_portfolio.beta_neutral import simulate_beta_neutral
    from factor_portfolio.backtest import run_long_short
    from factor_portfolio import ls_frictions as fr

    require_unlocked(args.exp)
    selected = _load_selected(args.exp)
    print(f"exp_{args.exp}: {len(selected)} selected-факторов, "
          f"панель {os.environ['ALPHA_PANEL_DIR']}", flush=True)

    def _entrypoint(code: str):
        ns: dict = {}
        exec(compile(code, "<factor>", "exec"), ns)
        return ns["entrypoint"]

    def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:
        F = _entrypoint(code)(panel)
        F = F.unstack("secid") if isinstance(F, pd.Series) else F
        return F.astype(float)

    if args.parity:
        # validate() контракта на фитнес-панели нового каталога против замороженных метрик
        import importlib
        val_mod = importlib.import_module("validate")
        fit_part = os.environ.get("ALPHA_FITNESS_PARTITION", "train")
        panel = load_panel(fit_part, include_warmup=True)
        fitness_end = os.environ.get("ALPHA_FITNESS_END", "").strip()
        if fitness_end:
            panel = panel[panel.index.get_level_values("begin")
                          <= pd.Timestamp(fitness_end)]
        keys = ("net_pnl", "calmar", "mdd")   # sharpe/sortino в замороженных метриках
        # считались до правки 07-30 (с вычетом RUONIA), сравнивать нельзя
        bad = 0
        for fid in list(selected)[: args.parity_n]:
            F = _factor_wide(selected[fid]["code"], panel)
            got = val_mod.validate(panel, F)
            ref = selected[fid]["metrics"]
            row = []
            for k in keys:
                a, b = float(got.get(k, np.nan)), float(ref.get(k, np.nan))
                ok = np.isclose(a, b, rtol=1e-6, atol=1e-9)
                bad += not ok
                row.append(f"{k}: {a:+.6f} vs {b:+.6f} {'OK' if ok else 'РАСХОЖДЕНИЕ'}")
            print(f"  {fid}: " + "; ".join(row))
        raise SystemExit(1 if bad else 0)

    panel = load_panel("train_val_test")
    cut = panel.index.get_level_values("begin") <= pd.Timestamp(SIM_STOP)
    panel = panel[cut]
    bars = panel.index.get_level_values("begin").unique().sort_values()
    print(f"панель: {bars[0].date()}..{bars[-1].date()}, {len(bars)} баров", flush=True)

    comp_p21 = None
    comp_nosign = None
    n = len(selected)
    for i, (fid, rec) in enumerate(selected.items(), 1):
        F = _factor_wide(rec["code"], panel)
        r = F.rank(axis=1, pct=True)
        # П-21 (run_stage3._composite_on_panel): центрированный ранг со знаком
        term = (r.sub(r.mean(axis=1), axis=0)) * (_sign(rec["metrics"]) / n)
        comp_p21 = term if comp_p21 is None else comp_p21.add(term, fill_value=0.0)
        # rank_blend (plot_tk_mix): средний ранг без знака и центрирования
        term_ns = r / n
        comp_nosign = term_ns if comp_nosign is None else comp_nosign.add(term_ns, fill_value=0.0)
        if i % 25 == 0 or i == n:
            print(f"  факторы: {i}/{n}", flush=True)

    out_dir = OUT_ROOT / f"exp_{args.exp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    ruo_full = ruonia_daily_rate(panel)

    def _ulcer(path: pd.Series) -> float:
        peak = path.cummax()
        dd = path / peak - 1.0
        return float(np.sqrt((dd * dd).mean()))

    def _card(net: pd.Series) -> dict:
        """Метрики поверх ряда доходностей теми же формулами, что у B1-холдоута."""
        path = (1.0 + net).cumprod()
        peak = path.cummax()
        n_days = len(path)
        neg = net[net < 0.0]
        sortino = (float(net.mean() / neg.std(ddof=1) * np.sqrt(252.0))
                   if len(neg) > 2 and float(neg.std(ddof=1)) > 0 else float("nan"))
        cagr = float(path.iloc[-1] ** (252.0 / n_days) - 1.0)
        ulcer = _ulcer(path)
        ruo_win = ruo_full.reindex(net.index).fillna(0.0).copy()
        ruo_win.iloc[0] = 0.0
        ruonia_cagr = float(np.prod(1.0 + ruo_win.to_numpy()) ** (252.0 / n_days) - 1.0)
        return {
            "net_pnl": float(path.iloc[-1] - 1.0),
            "cagr": cagr,
            "max_drawdown": float((1.0 - path / peak).max()),
            "sharpe": float(sharpe_from_returns(net.to_numpy())),
            "sortino": sortino,
            "calmar": float(calmar_from_path(path.to_numpy())),
            "ulcer": ulcer,
            "ruonia_cagr": ruonia_cagr,
            "martin": float((cagr - ruonia_cagr) / max(ulcer, 1e-3)),
            "days": float(n_days),
        }

    def _mix_result_b2(comp: pd.DataFrame, tag: str) -> tuple[pd.DataFrame, dict]:
        res = simulate_beta_neutral(comp, panel, sim_start=SIM_START,
                                    sim_stop=SIM_STOP, **B2)
        net = res.net
        daily = pd.DataFrame({"net": net, "equity": (1.0 + net).cumprod()})
        daily.to_csv(out_dir / f"daily_{tag}.csv")
        metrics = _card(net)
        # карта книги поверх общих метрик: нейтральность, оборот, разложение по ногам
        for k, v in res.metrics.items():
            if k not in metrics and isinstance(v, (int, float, np.floating)):
                metrics[f"b2_{k}" if not k.startswith("b2_") else k] = float(v)
        return daily, metrics

    daily_p21, metrics_p21 = _mix_result_b2(comp_p21, "p21")
    daily_nosign, metrics_nosign = _mix_result_b2(comp_nosign, "nosign")

    # ls: долларо-нейтральное наложение без бета-нейтрализации, конвенция LS-карты
    # series_partition_cards: basis=raw + фрикции (заём шорта, дивиденд кредитору)
    from foundation.market_series import market_return
    bt = run_long_short(comp_p21, panel, basis="raw")
    net_ls = fr.apply_frictions(bt.net_returns, bt.weights, panel)
    keep = (net_ls.index >= pd.Timestamp(SIM_START)) & (net_ls.index <= pd.Timestamp(SIM_STOP))
    net_ls = net_ls[keep].fillna(0.0)
    daily_ls = pd.DataFrame({"net": net_ls, "equity": (1.0 + net_ls).cumprod()})
    daily_ls.to_csv(out_dir / "daily_ls.csv")
    metrics_ls = _card(net_ls)
    mkt = market_return(panel).reindex(net_ls.index).fillna(0.0)
    metrics_ls["realized_beta"] = (
        float(np.cov(net_ls.values, mkt.values, ddof=1)[0, 1] / mkt.values.var())
        if len(net_ls) > 5 and mkt.values.var() > 0 else float("nan"))
    metrics_ls["turnover_mean"] = float(bt.turnover.reindex(net_ls.index).mean())

    # Бенчмарки того же окна: MCFTRR (полная доходность), IMOEX (ценовой), RUONIA
    win = daily_p21.index
    mcftrr = load_benchmark("train_val_test").reindex(win)
    mcftrr_ret = mcftrr.pct_change().fillna(0.0)
    imoex = panel["imoex"].groupby(level="begin").first().reindex(win)
    imoex_ret = imoex.pct_change().fillna(0.0)
    ruo = ruo_full.reindex(win).fillna(0.0).copy()
    ruo.iloc[0] = 0.0   # книга и индексы в первый бар ещё ничего не заработали
    bench = pd.DataFrame({"mcftrr_ret": mcftrr_ret, "imoex_ret": imoex_ret,
                          "ruonia_ret": ruo})
    bench.to_csv(out_dir / "benchmarks_daily.csv")

    def _bench_metrics(ret: pd.Series) -> dict:
        """Метрики бенчмарка теми же формулами, что у книги (scoring)."""
        path = (1.0 + ret).cumprod()
        peak = path.cummax()
        n_days = len(path)
        neg = ret[ret < 0.0]
        sortino = (float(ret.mean() / neg.std(ddof=1) * np.sqrt(252.0))
                   if len(neg) > 2 and float(neg.std(ddof=1)) > 0 else float("nan"))
        return {
            "net_pnl": float(path.iloc[-1] - 1.0),
            "cagr": float(path.iloc[-1] ** (252.0 / n_days) - 1.0),
            "max_drawdown": float((1.0 - path / peak).max()),
            "sharpe": float(sharpe_from_returns(ret.to_numpy())),
            "sortino": sortino,
            "calmar": float(calmar_from_path(path.to_numpy())),
        }

    bench_metrics = {
        "mcftrr": _bench_metrics(mcftrr_ret),
        "imoex": _bench_metrics(imoex_ret),
        "ruonia": _bench_metrics(ruo),
        "note": "MCFTRR полная доходность (сопоставим с книгой, дивиденды в panel['ret']);"
                " IMOEX ценовой, без дивидендов, справочно; RUONIA без начисления"
                " первого бара окна. Формулы те же, что у B1-холдоута.",
        "window": f"{SIM_START}..{SIM_STOP}",
    }
    (out_dir / "benchmarks_metrics.json").write_text(
        json.dumps(bench_metrics, ensure_ascii=False, indent=1))

    payload = {
        "exp": args.exp,
        "fitness": meta.get("fitness"),
        "fitness_book": meta.get("fitness_book"),
        "book": "B2 бета-нейтральная (beta_neutral.simulate_beta_neutral): хвосты "
                "top-10/bottom-10 с drop-1, гросс 1, потолок 20%, комиссия 3 бп за "
                "сторону и больше ничего (без займа шорта и дивиденда кредитору), "
                "исполнение close t+1",
        "window": f"{SIM_START}..{SIM_STOP}",
        "n_factors": n,
        "panel_dir": str(PANEL_DIR),
        "warmup_note": "панель передаётся целиком (2013..окно): гейт вселенной "
                       "MIN_HISTORY_BARS=250 и окно беты 250 баров считаются внутри "
                       "переданной панели, срез обнулил бы обе",
        "mixes": {
            "p21": {
                "signal": "композит стадии 3 (П-21): центрированный pct-ранг x "
                          "sign(rank_icir_val)/n",
                "signs_source": "selected/<fid>/metrics.json (rank_icir_val, "
                                "фолбэк rank_ic), заморожены",
                "metrics": metrics_p21,
                "signs": {fid: _sign(rec["metrics"]) for fid, rec in selected.items()},
            },
            "nosign": {
                "signal": "rank_blend: средний pct-ранг без знаков",
                "metrics": metrics_nosign,
            },
            "ls": {
                "signal": "тот же композит p21, книга run_long_short: долларо-"
                          "нейтральное непрерывное наложение БЕЗ бета-нейтрализации, "
                          "basis=raw, фрикции ls_frictions (заём шорта RUONIA+спред, "
                          "дивиденд кредитору) — конвенция LS-карты "
                          "series_partition_cards; издержки НЕ совпадают с B2",
                "metrics": metrics_ls,
            },
        },
    }
    (out_dir / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1))

    for tag, m in (("p21", metrics_p21), ("nosign", metrics_nosign), ("ls", metrics_ls)):
        beta = m.get("b2_realized_beta", m.get("realized_beta", float("nan")))
        print(f"exp_{args.exp} {tag} {SIM_START}..{SIM_STOP}: pnl={m['net_pnl']:+.2%} "
              f"sharpe={m['sharpe']:+.2f} mdd={m['max_drawdown']:.2%} "
              f"sortino={m['sortino']:+.2f} beta={beta:+.3f} "
              f"martin={m['martin']:+.2f}", flush=True)
    p = metrics_p21
    print(f"  p21 ноги: long_ann={p['b2_long_ann']:+.2%} short_ann={p['b2_short_ann']:+.2%} "
          f"long_excess={p['b2_long_excess_ann']:+.2%} "
          f"short_excess={p['b2_short_excess_ann']:+.2%} "
          f"turn={p['b2_turnover_ann']:.1f} beta_t={p['b2_realized_beta_tstat']:+.2f} "
          f"forced={p['b2_forced_exits']:.0f} unconv={p['b2_unconverged_bars']:.0f}",
          flush=True)
    for name in ("mcftrr", "imoex", "ruonia"):
        b = bench_metrics[name]
        print(f"  {name}: pnl={b['net_pnl']:+.2%} mdd={b['max_drawdown']:.2%} "
              f"sharpe={b['sharpe']:+.2f}", flush=True)


if __name__ == "__main__":
    main()
