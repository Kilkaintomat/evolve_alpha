"""Recompute open_study signals and publish auditable Alpha View runs.

Uses the nine candidates already listed in open_study.md, without reselection.
The research weight-return engine is preserved; only weekdays are execution sessions.
Alpha View compounds daily returns, unlike the source's additive PnL statistics.
"""
from __future__ import annotations

import contextlib
import hashlib
import html
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "open_study"))
import open_study as source
from alpha_view.metrics import summarize
from alpha_view.sdk import RunWriter

OUT = ROOT / "reports/open_study_weekdays_alpha_view_20261103"
INPUT = Path(os.environ.get('OPEN_STUDY_SOURCES',ROOT / "data/open_study_sources_20261103"))
FINANCIAL = Path(os.environ.get('OPEN_STUDY_FINANCIAL',"/home/pam-rakhmankin/uploads/financial_reports_2026-11-02_prepared/data"))
SELECTED = ["F20_SN", "N_QV_SN@liq40", "E02@liq40", "F14", "N_QV", "F03_SN",
            "F19_SN", "F02_SN", "E01@liq40"]
BASELINES = ["P_MOM", "P_LVOL"]
PERIODS = {"train": source.TRAIN, "valid": source.VALID, "dev": source.DEV,
           "test2026": ("2026-01-01", "2026-10-30"), "full": ("2016-01-01", "2026-10-30")}
PERIOD_LABEL = {"train": "2016–2021", "valid": "2022–2025", "dev": "2016–2025",
                "test2026": "2026 по 30.10", "full": "2016–2026 по 30.10"}
SERIES = [{"key": k, "label": label, "unit": unit} for k, label, unit in [
    ("gross_exposure", "Валовая экспозиция", "percent"),
    ("net_exposure", "Чистая экспозиция", "percent"),
    ("cost", "Торговые издержки / капитал", "percent"),
    ("names", "Позиций", "integer")]]
LIMITATIONS = [
    "Дневная модель весов исходного исследования, не брокерский денежный журнал: издержки только на изменение целевых весов; дрейф весов не учитывается.",
    "Short borrow, финансирование и проценты на денежный остаток отсутствуют; доступность шорта не проверена.",
    "Снимок отчётности заканчивается в 2025 году. Событийные E01/E02 в 2026 не имеют новых событий.",
    "Число акций частично из снимка 2026 года; текущие секторы; доходности бумаг обрезаны исходным кодом до [-60%, +150%].",
    "Торговля только в будни: выходные исключены до построения сигналов; ценовое движение и дивиденды через выходные сохранены.",
    "Капитал и просадка геометрические, как в Alpha View. В исходном отчёте PnL и просадка аддитивные.",
    "252 наблюдения в год, Sharpe относительно нулевой ставки. Окна нормированы к капиталу 1 с унаследованными позициями, без дополнительного входа на границе окна.",
    "Список из девяти альф взят из уже опубликованного отчёта; 2026 — повтор ранее просмотренного теста, не новый независимый holdout.",
]


def dump(path, value):
    def clean(v):
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, (tuple, list)):
            return [clean(x) for x in v]
        if isinstance(v, (float, np.floating)) and not math.isfinite(v):
            return None
        return v
    Path(path).write_text(json.dumps(clean(value), ensure_ascii=False, indent=2, allow_nan=False,
                                    default=str) + "\n", encoding="utf-8")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def entity_id(key):
    return key.replace("@", "_")


def prepare_panel():
    """Build signals on an execution calendar that excludes Saturday/Sunday.

    Weekend price changes remain in the next opening-to-opening return.
    Cash dividends on an omitted session are included in the next observation.
    Dropping already calculated PnL would lose those returns and is not used.
    """
    original_loader = source.load_market
    calendar = {}

    def load_weekdays(*args, **kwargs):
        market = original_loader(*args, **kwargs)
        original_index = market['open'].index
        index = original_index[original_index.dayofweek < 5]
        omitted = original_index[original_index.dayofweek >= 5]
        result = {k: v.reindex(index) for k, v in market.items()}
        destination = index.searchsorted(original_index, side='left')
        assert (destination < len(index)).all(), 'Trailing omitted sessions require an explicit valuation date'
        dividends = market['div'].copy()
        dividends.index = index[destination]
        result['div'] = dividends.groupby(level=0,sort=True).sum().reindex(index,fill_value=0.)
        np.testing.assert_allclose(result['div'].sum(),market['div'].sum(),rtol=0,atol=1e-9)
        op = result['open']
        previous = op.ffill().shift(1)
        result['ret'] = ((op+result['div'])/previous-1).where(op.notna()).clip(-.6,1.5)
        assert (result['ret'].index.dayofweek < 5).all()
        calendar.update({'weekend_trading':False,'removed_sessions':[str(d.date()) for d in omitted],
                         'source_sessions':len(original_index),'execution_sessions':len(index),
                         'dividends_preserved_per_asset':True,
                         'returns_recomputed_between_adjacent_weekday_opens':True,
                         'signals_rebuilt_on_weekday_calendar':True})
        return result

    args = SimpleNamespace(ifrs=str(FINANCIAL/'msfo_structured'),rsbu=str(FINANCIAL/'rsbu'),
        momentum=str(INPUT/'moex-momentum'),moexutils=str(INPUT/'moexutils'),
        dash=str(INPUT/'imoex-dashboard'),foykes=str(INPUT/'moex-dataset'),min_value=3e6,n_liq=40)
    source.load_market = load_weekdays
    try:
        panel = source.build_panel(args)
    finally:
        source.load_market = original_loader
    assert (panel['open'].index.dayofweek<5).all()
    panel['_calendar_policy']='weekday_execution_with_weekend_price_changes_and_dividends'
    pd.to_pickle(panel,OUT/'panel.pkl')
    dump(OUT/'calendar_policy.json',calendar)


def normalized_rows(curve):
    assert (curve.index.dayofweek < 5).all(), "Weekend execution is forbidden"
    rows = []
    for stamp, v in curve.iterrows():
        row = {"time": stamp.isoformat(), "net_return": float(v.net),
               "turnover": float(v.turn), "gross_return": float(v.gross),
               "cost": float(v.cost), "gross_exposure": float(v.gmv)}
        for key in ("net_exposure", "names"):
            if key in v:
                row[key] = float(v[key])
        rows.append(row)
    return rows


def curve_checks(curve, rows):
    np.testing.assert_allclose(curve.net, curve.gross - curve.cost, rtol=0, atol=1e-12)
    assert curve.index.is_unique and curve.index.is_monotonic_increasing
    assert np.isfinite(curve[["net", "turn", "cost"]]).all().all()
    card = summarize(rows, initial_capital=1., periods_per_year=252)
    eq = (1 + curve.net).cumprod()
    previous = eq.shift(1, fill_value=1.)
    volume = float((previous * curve.turn).sum())
    peak = eq.cummax().clip(lower=1.)
    np.testing.assert_allclose(card["equity"], eq.iloc[-1], rtol=1e-12)
    np.testing.assert_allclose(card["turnover_total"], volume, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(card["max_drawdown"], (eq / peak - 1).min(), atol=1e-12)
    if volume:
        np.testing.assert_allclose(card["pnl_per_turnover_bps"], (eq.iloc[-1]-1)/volume*1e4, rtol=1e-11)
    if curve.net.std() > 0:
        np.testing.assert_allclose(card["sharpe"], curve.net.mean()/curve.net.std()*np.sqrt(252), atol=1e-12)
    return card


def specification():
    paths = [Path(__file__), ROOT/"open_study/open_study.py", ROOT/"open_study/fund_pit.py",
             ROOT/"open_study/open_study.md", INPUT/"manifest.json", OUT/"panel.pkl",
             OUT/"calendar_policy.json", ROOT/"alpha_view/metrics.py", ROOT/"alpha_view/sdk.py"]
    for folder in ("msfo_structured", "rsbu"):
        paths += [FINANCIAL/folder/name for name in
                  ("1_Реестр отчётов.csv", "2_Полученные отчёты.csv", "3_Показатели.csv")]
    config = {"initial_capital": 1., "periods_per_year": 252, "synthetic": False,
              "weekend_trading": False, "calendar_policy": json.loads((OUT/'calendar_policy.json').read_text()),
              "protocol_id": "open-study-weekdays-20261103/original-weight-engine/weekday-trading/v1",
              "selected_from_existing_report": SELECTED, "period": "test2026",
              "period_bounds": PERIODS["test2026"], "initial_positions": "inherited_continuous_history",
              "turnover_convention": "full_traded_notional_over_previous_nav",
              "cost_bps_by_liquidity": [5, 10, 20, 40], "short_borrow": 0.,
              "cash_interest": 0., "sharpe_risk_free_rate": 0., "limitations": LIMITATIONS,
              "source_sha256": {str(p): sha(p) for p in paths},
              "sources": [{k:v for k,v in r.items() if k != "files"}
                          for r in json.loads((INPUT/"manifest.json").read_text())]}
    return {"name": "Open Study · без сделок в выходные · 9 альф и пул · 2026 по 30.10",
            "entrypoint": "scripts.open_study_weekdays_alpha_view_20261103:run", "max_seconds": 1800,
            "config": config}


def reference_table():
    text = (ROOT/"open_study/open_study.md").read_text()
    rows = []
    for line in text.split("## Приложение: все 130 вариантов")[1].splitlines():
        cells = [x.strip() for x in line.split("|")[1:-1]]
        if len(cells) < 11 or cells[1] not in ("all", "liq40"):
            continue
        key = cells[0] + ("@liq40" if cells[1] == "liq40" else "")
        row = {"key": key}
        for name, col in (("train", 3), ("valid", 4), ("dev", 5), ("test2026", 9)):
            try:
                row[name] = float(cells[col])
            except ValueError:
                row[name] = None
        rows.append(row)
    return {r.pop("key"): r for r in rows}


def publish(writer, key, curve, period, summary, *, kind="alpha", variant="LS", label=None, extra=None):
    c = curve.loc[slice(*PERIODS[period])]
    if c.empty:
        return
    rows = normalized_rows(c)
    card = curve_checks(c, rows)
    sid, universe = source.split_key(key)
    name = label or source.SIG[sid]["name"]
    eid = entity_id(key) + ("_" + variant if variant != "LS" else "")
    metadata = {"signal": key, "universe": universe, "variant": variant,
                "period": period, "series": SERIES, "all_observed_sessions": False, "weekend_trading": False,
                "curve_file": str(OUT/"curves"/(entity_id(key)+"_"+variant+".parquet")),
                "selected": key in SELECTED, **(extra or {})}
    if sid in ("E01", "E02") and period == "test2026":
        name += " · нет новых отчётов 2026"
        metadata["test_interpretation"] = "No new events; remaining positions from 2025 only"
    writer.entity(eid, key + " · " + name, kind=kind, metadata=metadata)
    for start in range(0, len(rows), 256):
        writer.append(eid, rows[start:start+256])
    summary.append({"key": key, "variant": variant, "period": period, "name": name,
                    "selected": key in SELECTED, "run_id": writer.run_id,
                    "first_date": str(c.index.min().date()), "last_date": str(c.index.max().date()),
                    "active_days": int((c.gmv > 0).sum()),
                    "annual_volatility": float(c.net.std()*np.sqrt(252)),
                    "turnover_per_year": float(c.turn.sum()/len(c)*252),
                    "arithmetic_return": float(c.net.sum()),
                    "costs_total": float((c.cost*(1+c.net).cumprod().shift(1,fill_value=1.)).sum()),
                    **card})


def run(writer, config):
    OUT.mkdir(exist_ok=True)
    (OUT/"curves").mkdir(exist_ok=True)
    writer.progress(0, 130, "Проверка зафиксированных данных")
    for path, expected in config["source_sha256"].items():
        if sha(path) != expected:
            raise ValueError(f"Input changed: {path}")
    manifest = json.loads((INPUT/"manifest.json").read_text())
    for repo in manifest:
        for f in repo["files"]:
            if sha(ROOT/f["path"]) != f["sha256"]:
                raise ValueError(f"Market file changed: {f['path']}")
    D = pd.read_pickle(OUT/"panel.pkl")
    assert (D['open'].index.dayofweek < 5).all()
    dump(OUT/"protocol.json", config)
    summaries, checks, references, calendars = [], [], [], []
    expected = reference_table()
    curves, weights, selected_results = {}, {}, {}
    caches = {uk: {} for uk in source.UNIVERSES}
    runs = {"test2026": writer}
    with contextlib.ExitStack() as stack:
        for period in ("train", "valid", "dev", "full"):
            c = dict(config, period=period, period_bounds=PERIODS[period])
            runs[period] = stack.enter_context(RunWriter.create(writer.store.root,
                "Open Study · без сделок в выходные · 9 альф и пул · " + PERIOD_LABEL[period], c,
                run_id="open-study-weekdays-"+period+"-20261103"))
        catalogues = {}
        for period in ("dev", "test2026"):
            catalogues[period] = stack.enter_context(RunWriter.create(writer.store.root,
                "Open Study · без сделок в выходные · все 130 вариантов · " + PERIOD_LABEL[period],
                dict(config, period=period, period_bounds=PERIODS[period], catalogue=True),
                run_id="open-study-weekdays-catalogue-"+period+"-20261103"))
        stress = stack.enter_context(RunWriter.create(writer.store.root,
            "Open Study · без сделок в выходные · 9 альф · издержки ×2 и задержка · 2026",
            dict(config, stress_variants=["LS2x", "LSd1"]),
            run_id="open-study-weekdays-stress-2026-20261103"))
        i = 0
        for uk, ukey in source.UNIVERSES.items():
            for sid, spec in source.SIG.items():
                key = sid + ("@" + uk if uk != "all" else "")
                writer.progress(i, 130, "Пересчёт " + key)
                result = source.run_signal(spec, D, D[ukey], caches[uk])
                curve = result["LS"]
                held = source._shift(result["W"], 2)
                curve["net_exposure"] = held.sum(axis=1)
                curve["names"] = (held != 0).sum(axis=1)
                np.testing.assert_allclose(curve.turn, np.abs(source._shift(result["W"],1)-held).sum(axis=1), atol=1e-12)
                curve.to_parquet(OUT/"curves"/(entity_id(key)+"_LS.parquet"))
                for period in ("train", "valid", "dev", "test2026"):
                    actual = source.metrics(curve, *PERIODS[period]).get("sharpe")
                    exp = expected.get(key, {}).get(period)
                    delta = float(actual-exp) if actual is not None and exp is not None else None
                    references.append({"key": key, "period": period, "reported_sharpe": exp,
                                       "recomputed_source_sharpe": actual, "difference": delta,
                                       "matches_rounding": abs(delta) <= .00501 if delta is not None else None})
                for period, cat in catalogues.items():
                    publish(cat, key, curve, period, summaries)
                    cat.progress(i+1,130,"Готово " + key)
                if key in SELECTED + BASELINES:
                    curves[key] = curve
                    for period, w in runs.items():
                        publish(w, key, curve, period, summaries)
                        w.progress(i+1,130,"Готово " + key)
                    for period, bounds in PERIODS.items():
                        c = curve.loc[slice(*bounds)]
                        wk = c[c.index.dayofweek >= 5]
                        calendars.append({"key":key,"period":period,"weekend_sessions":len(wk),
                                          "weekend_net_sum":float(wk.net.sum()),"weekend_turnover":float(wk.turn.sum())})
                if key in SELECTED:
                    weights[key] = result["W"]
                    selected_results[key] = result
                    for variant in ("LS2x", "LSd1", "LO"):
                        if variant not in result:
                            continue
                        result[variant].to_parquet(OUT/"curves"/(entity_id(key)+"_"+variant+".parquet"))
                        if variant != "LO":
                            publish(stress, key, result[variant], "test2026", summaries,
                                    variant=variant, label=spec["name"]+(" · издержки ×2" if variant=="LS2x" else " · задержка +1 сессия"))
                checks.append({"key": key, "net_equals_gross_minus_cost": True, "full_turnover_verified": True})
                i += 1
                print(f"{i}/130 {key}", flush=True)
        # Frozen risk weights use only observations before 2026, as in test_stage.
        dev_vol = {k: float(curves[k].net.loc[slice(*source.DEV)].std()*np.sqrt(252)) for k in SELECTED}
        allocation = {k: .10/dev_vol[k]/len(SELECTED) for k in SELECTED}
        W = sum(weights[k]*allocation[k] for k in SELECTED)
        pool = source.pnl(W, D)
        held = source._shift(W,2)
        pool["net_exposure"] = held.sum(axis=1)
        pool["names"] = (np.abs(held)>1e-12).sum(axis=1)
        gross_sum = sum(curves[k].gross*allocation[k] for k in SELECTED)
        component_cost = sum(curves[k].cost*allocation[k] for k in SELECTED)
        np.testing.assert_allclose(pool.gross, gross_sum, atol=1e-12)
        assert (pool.cost <= component_cost+1e-12).all()
        pool.to_parquet(OUT/"curves/POOL_LS.parquet")
        reference_combo = sum(curves[k].net*allocation[k] for k in SELECTED)
        reference_combo.to_frame("net").to_parquet(OUT/"original_combo_recomputed.parquet")
        combo_summary = {p:source.metrics(pd.DataFrame({"net":reference_combo,"gross":reference_combo,
                                                      "turn":0.,"gmv":1.}),*bounds)
                         for p,bounds in PERIODS.items()}
        dump(OUT/"pool_allocation.json", {"allocation": allocation, "dev_vol": dev_vol,
             "rule": "0.10 / component development volatility / 9; no additional ex-post scaling",
             "original_combo_metrics": combo_summary,
             "netting_cost_savings_2026": float((component_cost-pool.cost).loc[slice(*PERIODS['test2026'])].sum())})
        for p,w in runs.items():
            publish(w,"POOL",pool,p,summaries,kind="pool",label="Совмещённые позиции · исходные риск-веса",
                    extra={"allocation":allocation,"execution":"aggregate weights before source.pnl"})
            w.progress(130,130,"Все альфы и общий портфель рассчитаны")
        stress.progress(18,18,"Стресс-сценарии готовы")
        pd.DataFrame(summaries).to_csv(OUT/"metrics.csv",index=False)
        pd.DataFrame(references).to_csv(OUT/"reference_reconciliation.csv",index=False)
        pd.DataFrame(calendars).to_csv(OUT/"calendar_audit.csv",index=False)
        # Causality checks on the selected actual universes at two historical cutoffs.
        causal = []
        for uk in ("all","liq40"):
            ids = [source.split_key(k)[0] for k in SELECTED if source.split_key(k)[1]==uk]
            local = dict(D,U=D[source.UNIVERSES[uk]])
            for cut in ("2021-06-30","2024-09-30"):
                writer.progress(130,130,"Проверка причинности " + uk + " " + cut)
                c = source.causality_check(local,ids,cut)
                c["universe"],c["cut"] = uk,cut
                causal.append(c)
        causality = pd.concat(causal,ignore_index=True)
        causality.to_csv(OUT/"causality.csv",index=False)
        assert causality.causal.all()
        dump(OUT/"verification.json", {"passed": True,"all_130_curves_checked":checks,
             "selected_causality_checks":len(causality),"selected_causality_passed":True,
             "reference_matches":int(pd.DataFrame(references).matches_rounding.eq(True).sum()),
             "reference_mismatches":int(pd.DataFrame(references).matches_rounding.eq(False).sum()),
             "source_files_unchanged":all(sha(p)==h for p,h in config['source_sha256'].items()),
             "pool_gross_reconciled":True,"pool_cost_not_above_separate_cost":True})
        dump(OUT/"runs.json", {**{p:w.run_id for p,w in runs.items()},
             **{"catalogue_"+p:w.run_id for p,w in catalogues.items()},"stress":stress.run_id})
        make_report(pd.DataFrame(summaries),curves,pool)
        writer.log("Metrics, reconciliation, causality, and report: " + str(OUT))


def make_report(metrics, curves, pool):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    charts = {}
    for period in ("dev","test2026"):
        fig, axes = plt.subplots(2,1,figsize=(13,8),sharex=True,gridspec_kw={"height_ratios":[2,1]})
        for key,c in {**{k:curves[k] for k in SELECTED},"POOL":pool}.items():
            r=c.net.loc[slice(*PERIODS[period])]
            eq=(1+r).cumprod()
            color = "black" if key=="POOL" else None
            axes[0].plot(eq.index,(eq-1)*100,label=key,lw=2.5 if key=="POOL" else 1.2,color=color)
            axes[1].plot(eq.index,(eq/eq.cummax().clip(lower=1)-1)*100,lw=2.5 if key=="POOL" else 1,color=color)
        axes[0].set_ylabel("Return, %");axes[1].set_ylabel("Drawdown, %")
        axes[0].set_title("Open Study | "+PERIOD_LABEL[period]+" | net, compounded")
        axes[0].legend(ncol=3,fontsize=9)
        for ax in axes: ax.grid(alpha=.2)
        fig.tight_layout();fig.savefig(OUT/(period+".png"),dpi=160);plt.close(fig)
        charts[period]=period+".png"
    view=metrics[(metrics.run_id.str.startswith('open-study-weekdays-')) & ~metrics.run_id.str.contains('catalogue|stress')].copy()
    tables=[]
    for period in ("test2026","dev","train","valid"):
        df=view[view.period==period][["key","total_return","cagr","sharpe","max_drawdown",
               "turnover_per_year","pnl_per_turnover_bps","active_days"]].copy()
        for col in ("total_return","cagr","max_drawdown"):df[col]*=100
        df.columns=["Альфа","Доходность, %","CAGR, %","Sharpe","Макс. просадка, %",
                    "Оборот/год","PnL/оборот, bp","Дней с позицией"]
        tables.append("<h2>"+PERIOD_LABEL[period]+"</h2>"+df.to_html(index=False,float_format=lambda x:f"{x:.2f}"))
    content='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Open Study — Alpha View</title>
<style>body{font:16px system-ui;max-width:1320px;margin:40px auto;padding:0 24px;color:#192638}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:8px;border-bottom:1px solid #ddd;text-align:right}th:first-child,td:first-child{text-align:left}img{width:100%}li{margin:8px 0}a{color:#1768aa}</style>
<h1>Open Study — пересчёт через Alpha View</h1>
<p>Зафиксированные девять альф из исходного отчёта; все 130 вариантов пересчитаны без нового отбора.
Капитал нормирован к 1. Дневные доходности реинвестируются; полный оборот — покупки плюс продажи.
Сделки только с понедельника по пятницу; доходность удерживаемых позиций через выходные сохранена. Sharpe: 252 наблюдения в год, ставка 0.</p>
<p>Общий портфель: сначала объединены веса бумаг, затем пересчитаны доходность, оборот и издержки.
Вес каждой альфы = 0,10 / волатильность 2016–2025 / 9. Это исходное правило кода;
оно само по себе не гарантирует 10% волатильности объединённого портфеля.</p>
<p>Метрики 2026 для E01/E02 отражают только закрытие старых позиций; свежих событий нет.</p>'''
    content+='<p><a href="http://127.0.0.1:8766/?run=open-study-weekdays-2026-20261103">Открыть 2026 в Alpha View</a> · <a href="metrics.csv">Все метрики CSV</a> · <a href="reference_reconciliation.csv">Сверка с исходным отчётом</a> · <a href="verification.json">Проверки</a></p>'
    content+=''.join(tables[:1])+'<img src="test2026.png">'+''.join(tables[1:])+'<img src="dev.png">'
    content+='<h2>Границы интерпретации</h2><ul>'+''.join('<li>'+html.escape(x)+'</li>' for x in LIMITATIONS)+'</ul></html>'
    (OUT/"report.html").write_text(content,encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if not (OUT/'panel.pkl').exists():
        prepare_panel()
    dump(OUT/"run_spec.json",specification())
    print(OUT/"run_spec.json")
