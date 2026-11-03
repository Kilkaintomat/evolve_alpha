"""Compare fixed, predeclared signal-driven execution rules on the frozen nine alphas."""
from __future__ import annotations

import contextlib
import html
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import open_study_weekdays_alpha_view_20261103 as base
from alpha_view.sdk import RunWriter

source = base.source
SELECTED = base.SELECTED
OUT = ROOT / 'reports/open_study_strength_20261103'
PERIODS = {'2014-2023': ('2014-01-01', '2023-12-31'),
           '2023-2024': ('2023-01-01', '2024-12-31'),
           '2025-2026': ('2025-01-01', '2026-10-30')}
MODES = {'weekly': 'Недельная база', 'rank_trigger': 'Порог ранга · 30% / 50%',
         'signal_trigger': 'Порог силы · z=1 / 0,5'}
SCENARIOS = {'base': 'База', 'cost2x': 'Издержки ×2', 'delay1': 'Задержка +1 сессия'}
ENTRY_Z, EXIT_Z = 1., .5  # Fixed before observing the results; no parameter search.


def trigger_book(zscore, universe, tradable, entry=ENTRY_Z, exit=EXIT_Z):
    """Trade only on threshold events; equal weights, +1 long / -1 short.

    Cross-sectional z is observed at the close. New longs require z >= entry;
    existing longs survive while z >= exit (shorts use symmetric thresholds).
    A name with missing inputs or no longer eligible is closed. As in the
    baseline, at least ten eligible scores and three names per side are needed.
    The target only changes if membership changes; there is no scheduled trade.
    """
    if not 0 <= exit < entry:
        raise ValueError('Require 0 <= exit threshold < entry threshold')
    values = zscore.to_numpy(dtype=float)
    eligible = universe.to_numpy() & tradable.to_numpy() & np.isfinite(values)
    output = np.zeros_like(values)
    previous = np.zeros(values.shape[1])
    for t, z in enumerate(values):
        ok = eligible[t]
        longs = ok & ((z >= entry) | ((previous > 0) & (z >= exit)))
        shorts = ok & ((z <= -entry) | ((previous < 0) & (z <= -exit)))
        target = np.zeros_like(previous)
        if ok.sum() >= 10 and longs.sum() >= 3 and shorts.sum() >= 3:
            target[longs] = 1./longs.sum()
            target[shorts] = -1./shorts.sum()
        output[t] = target
        previous = target
    return output


def weights_for(key, D):
    sid, uk = source.split_key(key)
    spec = source.SIG[sid]
    universe = D[source.UNIVERSES[uk]]
    original = source.run_signal(spec, D, universe, {})
    signal = source.SIG[spec.get('base', sid)]['fn'](D, universe)
    if spec.get('sector_neutral'):
        signal = source.sector_neutral(signal, D, universe)
    if spec['kind'] == 'cs':
        ranked, _ = source.cs_book(signal, universe, np.ones(len(signal), dtype=bool))
        z = source.cs_z(signal, universe, minn=10)
        triggered = trigger_book(z, universe, D['close'].notna())
    elif spec['kind'] == 'event':
        # E01/E02 already enter on |z|>=1 and expire after 20 sessions.
        ranked = original['W'].copy()
        triggered = original['W'].copy()
    else:
        raise ValueError('Unexpected selected signal kind: '+spec['kind'])
    return {'weekly': original['W'], 'rank_trigger': ranked, 'signal_trigger': triggered}, original, signal


def simulate(W, D, scenario):
    delay = int(scenario == 'delay1')
    c = source.pnl(W, D, cost_mult=2. if scenario == 'cost2x' else 1., delay=delay)
    held = source._shift(W, 2+delay)
    c['net_exposure'] = held.sum(axis=1)
    c['names'] = (np.abs(held)>1e-12).sum(axis=1)
    np.testing.assert_allclose(c.turn, np.abs(source._shift(W, 1+delay)-held).sum(axis=1), atol=1e-12)
    assert (c.index.dayofweek < 5).all()
    return c


def specification():
    paths = [Path(__file__), Path(base.__file__), ROOT/'open_study/open_study.py',
             ROOT/'open_study/fund_pit.py', base.OUT/'panel.pkl', base.OUT/'calendar_policy.json',
             ROOT/'alpha_view/metrics.py']
    config = {'initial_capital': 1., 'periods_per_year': 252, 'synthetic': False,
        'weekend_trading': False, 'protocol_id': 'open-study/signal-strength/20261103/v1',
        'selected': SELECTED, 'period': '2025-2026', 'period_bounds': PERIODS['2025-2026'],
        'mode_labels': MODES, 'source_sha256': {str(p):base.sha(p) for p in paths},
        'execution': 'close decision, next weekday open; unchanged source weight-return engine',
        'strength_rule': 'cross-sectional z-score; equal weights; open at |z|>=1, exit below same-side 0.5',
        'entry_z': ENTRY_Z, 'exit_z': EXIT_Z, 'min_names_per_side': 3,
        'event_rule': 'unchanged: |z| >= 1; 20 sessions; original equal weights, side budgets and universe hedge',
        'pool_allocation': 'fixed 1/9 per alpha for every mode; aggregate positions before execution',
        'risk_free_rate_for_sharpe': 0., 'borrow_cost': 0.,
        'turnover_convention': 'full_traded_notional_over_previous_nav',
        'limitations': base.LIMITATIONS + [
            '2014 has no eligible fundamental universe; missing early signals mean cash, not a successful alpha test.',
            'Periods are inclusive: 2023 overlaps the first two windows. 2026 ends on 30 October.',
            'The nine alphas were selected using 2016–2025, so these windows are retrospective comparisons, not new independent holdouts.',
            'Three execution rules and the z=1/0.5 hysteresis thresholds were fixed before these results; no parameter search.',
            'Fixed equal alpha pool weights avoid fitting risk weights on future observations; they differ from the earlier inverse-volatility pool.'
        ]}
    # The prior-window disclaimer names 2026 specifically; keep the accurate original limits,
    # then explicitly describe the retrospective windows above.
    return {'name': 'Open Study · сила сигнала · 2025–2026',
            'entrypoint': 'scripts.open_study_strength_20261103:run', 'max_seconds': 1800, 'config': config}


def publish(writer, key, mode, scenario, period, curve, rows_out):
    c = curve.loc[slice(*PERIODS[period])]
    rows = base.normalized_rows(c)
    card = base.curve_checks(c, rows)
    active = c.index[c.gmv > 1e-12]
    active_all = curve.index[curve.gmv > 1e-12]
    sid = source.split_key(key)[0]
    eid = base.entity_id(key)+'__'+mode+'__'+scenario
    label = key+' · '+MODES[mode]+(' · '+SCENARIOS[scenario] if scenario!='base' else '')
    if sid in ('E01','E02'):
        label += ' · событийная'
    metadata = {'signal':key,'mode':mode,'scenario':scenario,'period':period,
        'weekend_trading':False,'series':base.SERIES,
        'first_active_date_in_history':str(active_all.min().date()) if len(active_all) else None,
        'first_active_date_in_window':str(active.min().date()) if len(active) else None,
        'active_days':len(active),'event_data_ends':'2025-12-31' if sid in ('E01','E02') else None}
    writer.entity(eid,label,kind='pool' if key=='POOL_EQUAL' else 'alpha',metadata=metadata)
    for start in range(0,len(rows),256):writer.append(eid,rows[start:start+256])
    previous=(1+c.net).cumprod().shift(1,fill_value=1.)
    rows_out.append({'run_id':writer.run_id,'entity_id':eid,'key':key,'mode':mode,
        'scenario':scenario,'period':period,'first_date':str(c.index.min().date()),
        'last_date':str(c.index.max().date()),**metadata,
        'annual_volatility':float(c.net.std()*np.sqrt(252)),
        'turnover_per_year':float(c.turn.mean()*252),
        'trade_days':int((c.turn>1e-12).sum()),'active_share':len(active)/len(c),
        'mean_gross_exposure':float(c.gmv.mean()),'costs_total':float((previous*c.cost).sum()),
        'cumulative_source_cost':float(c.cost.sum()),**card})


def check_causality(key,D,signals,books):
    sid,uk=source.split_key(key)
    spec=source.SIG[sid]
    U=D[source.UNIVERSES[uk]]
    rows=[]
    for cut in ('2023-12-29','2024-12-30'):
        mask=signals.index<=cut
        changed=signals.copy()
        rng=np.random.default_rng(81)
        changed.loc[~mask]=rng.normal(size=(int((~mask).sum()),signals.shape[1]))
        if spec['kind']=='cs':
            ranked,_=source.cs_book(changed,U,np.ones(len(changed),dtype=bool))
            triggered=trigger_book(source.cs_z(changed,U,minn=10),U,D['close'].notna())
            np.testing.assert_allclose(triggered[mask],books['signal_trigger'][mask],rtol=0,atol=1e-12)
            np.testing.assert_allclose(ranked[mask],books['rank_trigger'][mask],rtol=0,atol=1e-12)
        else:
            triggered,_=source.event_book(changed,U,spec['thr'],spec['hold'],tradable=D['close'].notna())
            np.testing.assert_allclose(triggered[mask],books['signal_trigger'][mask],rtol=0,atol=1e-12)
        rows.append({'key':key,'cut':cut,'future_signal_perturbation_leaves_past_weights_unchanged':True})
    return rows


def run(writer,config):
    OUT.mkdir(exist_ok=True)
    (OUT/'curves').mkdir(exist_ok=True)
    (OUT/'weights').mkdir(exist_ok=True)
    for p,h in config['source_sha256'].items():
        if base.sha(p)!=h:raise ValueError('Input changed: '+p)
    D=pd.read_pickle(base.OUT/'panel.pkl')
    assert (D['close'].index.dayofweek<5).all()
    base.dump(OUT/'protocol.json',config)
    metrics,causality,baseline_checks=[],[],[]
    curves={}
    pool_weights={mode:np.zeros(D['close'].shape) for mode in MODES}
    normal={'2025-2026':writer}
    with contextlib.ExitStack() as stack:
        for period in ('2014-2023','2023-2024'):
            normal[period]=stack.enter_context(RunWriter.create(writer.store.root,
                'Open Study · сила сигнала · '+period,
                dict(config,period=period,period_bounds=PERIODS[period]),
                run_id='open-study-strength-'+period+'-20261103'))
        stress={}
        for period in PERIODS:
            stress[period]=stack.enter_context(RunWriter.create(writer.store.root,
                'Open Study · сила сигнала · стресс · '+period,
                dict(config,period=period,period_bounds=PERIODS[period],stress=True),
                run_id='open-study-strength-stress-'+period+'-20261103'))
        for i,key in enumerate(SELECTED):
            writer.progress(i,10,'Расчёт правил для '+key)
            books,original,signal=weights_for(key,D)
            ref=pd.read_parquet(base.OUT/'curves'/(base.entity_id(key)+'_LS.parquet'))
            pd.testing.assert_frame_equal(original['LS'],ref[['gross','cost','net','turn','gmv']],check_exact=True)
            baseline_checks.append({'key':key,'weekly_matches_previous_calculation_exactly':True})
            causality+=check_causality(key,D,signal,books)
            for mode,W in books.items():
                np.testing.assert_allclose(W.sum(axis=1),0.,atol=1e-12)
                assert np.isfinite(W).all() and (np.abs(W).sum(axis=1)<=2.+1e-10).all()
                pool_weights[mode]+=W/len(SELECTED)
                np.savez_compressed(OUT/'weights'/(base.entity_id(key)+'__'+mode+'.npz'),weights=W)
                for scenario in SCENARIOS:
                    c=simulate(W,D,scenario)
                    curves[(key,mode,scenario)]=c
                    c.to_parquet(OUT/'curves'/(base.entity_id(key)+'__'+mode+'__'+scenario+'.parquet'))
                    for period in PERIODS:
                        publish(normal[period] if scenario=='base' else stress[period],key,mode,scenario,period,c,metrics)
            for w in [*normal.values(),*stress.values()]:w.progress(i+1,10,'Готово '+key)
            print(f'{i+1}/9 {key}',flush=True)
        for mode,W in pool_weights.items():
            np.savez_compressed(OUT/'weights'/('POOL_EQUAL__'+mode+'.npz'),weights=W)
            for scenario in SCENARIOS:
                c=simulate(W,D,scenario)
                components=[curves[(k,mode,scenario)] for k in SELECTED]
                np.testing.assert_allclose(c.gross,sum(x.gross for x in components)/len(SELECTED),atol=1e-12)
                assert (c.cost<=sum(x.cost for x in components)/len(SELECTED)+1e-12).all()
                curves[('POOL_EQUAL',mode,scenario)]=c
                c.to_parquet(OUT/'curves'/('POOL_EQUAL__'+mode+'__'+scenario+'.parquet'))
                for period in PERIODS:
                    publish(normal[period] if scenario=='base' else stress[period],'POOL_EQUAL',mode,scenario,period,c,metrics)
        result=pd.DataFrame(metrics).drop(columns=['series'])
        result.to_csv(OUT/'metrics.csv',index=False)
        selected_summary=result[(result.scenario=='base')&(result.key!='POOL_EQUAL')]
        selected_summary.to_csv(OUT/'selected_metrics.csv',index=False)
        coverage=selected_summary[['key','mode','period','n_bars','active_days','active_share',
            'first_active_date_in_history','first_active_date_in_window']]
        coverage.to_csv(OUT/'coverage.csv',index=False)
        pd.DataFrame(causality).to_csv(OUT/'causality.csv',index=False)
        yearly=[]
        for (key,mode,scenario),c in curves.items():
            if scenario!='base':continue
            for year,frame in c.groupby(c.index.year):
                yearly.append({'key':key,'mode':mode,'year':int(year),
                    'net_return':float((1+frame.net).prod()-1),'active_days':int(frame.gmv.gt(0).sum()),
                    'turnover':float(frame.turn.sum())})
        pd.DataFrame(yearly).to_csv(OUT/'annual_returns.csv',index=False)
        base.dump(OUT/'runs.json',{**{p:w.run_id for p,w in normal.items()},
                                   **{'stress_'+p:w.run_id for p,w in stress.items()}})
        base.dump(OUT/'verification.json',{'passed':True,'baseline_checks':baseline_checks,
            'causality_checks':len(causality),'weekend_execution_observations':0,
            'pool_gross_and_netting_costs_checked':True,'curve_accounting_checked':True,
            'source_files_unchanged':all(base.sha(p)==h for p,h in config['source_sha256'].items())})
        make_report(result,curves)
        for w in [*normal.values(),*stress.values()]:w.progress(10,10,'Все правила и окна рассчитаны')
        writer.log('Completed results: '+str(OUT))


def make_report(metrics,curves):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for period,bounds in PERIODS.items():
        fig,axes=plt.subplots(2,1,figsize=(11,7),sharex=True)
        for mode in MODES:
            r=curves[('POOL_EQUAL',mode,'base')].net.loc[slice(*bounds)]
            equity=(1+r).cumprod()
            axes[0].plot(equity.index,(equity-1)*100,label=mode)
            axes[1].plot(equity.index,(equity/equity.cummax().clip(lower=1)-1)*100)
        axes[0].set_title('Fixed equal-alpha pool | '+period)
        axes[0].set_ylabel('Return, %');axes[1].set_ylabel('Drawdown, %')
        axes[0].legend()
        for ax in axes:ax.grid(alpha=.2)
        fig.tight_layout();fig.savefig(OUT/(period+'.png'),dpi=150);plt.close(fig)
    text='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Open Study — торговля по силе сигнала</title>
<style>body{font:16px system-ui;max-width:1350px;margin:35px auto;padding:0 20px;color:#203044}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:7px;border-bottom:1px solid #ddd;text-align:right}td:first-child,th:first-child{text-align:left}img{width:100%;max-width:1100px}li{margin:8px 0}</style>
<h1>Торговля по силе сигнала: три заданных окна</h1>
<p>Все границы включительны: 2023 год входит в оба первых окна; 2026 заканчивается 30 октября.
Сделки только в будни, решение на закрытии, исполнение на следующем открытии.
Капитал 1, реинвестирование, Sharpe при нулевой ставке и 252 наблюдениях в год.</p>
<ul><li><b>Недельная база:</b> исходные равные веса и недельный пересмотр семи медленных альф.
E01/E02 уже торгуются по событиям, без недельного ожидания.</li>
<li><b>Порог ранга:</b> тот же вход в верхние/нижние 30%, удержание до пересечения середины рейтинга;
пересмотр каждый будний день. При неизменном составе сделок нет.</li>
<li><b>Порог силы:</b> сигнал нормирован по среднему и стандартному отклонению среди доступных бумаг дня.
Вход в long при z ≥ 1, в short при z ≤ −1; выход при ослаблении до z &lt; 0,5 / z &gt; −0,5 соответственно.
Веса равные. Нужны минимум три бумаги на каждой стороне; иначе книга закрыта.
При сохранении состава целевые веса не меняются. E01/E02 сохраняют исходные событийные правила.</li></ul>
<p><b>Ограничение первого окна:</b> в 2014 нет подходящего фундаментального юниверса. Ранние дни без сигнала —
денежный остаток с нулевой доходностью, а не свидетельство устойчивости альфы. Даты первого входа и активность — в coverage.csv.</p>
<p>Список девяти альф не менялся; он ранее отобран на 2016–2025. Эти окна — историческое сравнение,
а не независимая проверка вне выборки. Правила и пороги z=1/0,5 заданы до результатов, без подбора.</p>
<p>Пул: фиксированные 1/9 каждой альфы, позиции объединены до расчёта издержек.
Здесь нет весов, оценённых на будущей волатильности. Модель исходная: издержки по изменениям целевых весов,
без стоимости шорта и финансирования, без учёта дрейфа весов. Отчётность заканчивается 2025 годом.</p>
<p><a href="metrics.csv">Все метрики и стресс-сценарии</a> · <a href="coverage.csv">Покрытие данных</a> ·
<a href="annual_returns.csv">Доходности по годам</a> · <a href="verification.json">Проверки</a></p>'''
    cols=['key','mode','total_return','cagr','sharpe','max_drawdown','turnover_per_year',
          'pnl_per_turnover_bps','active_days','first_active_date_in_window']
    for period in PERIODS:
        frame=metrics[(metrics.period==period)&(metrics.scenario=='base')][cols].copy()
        for col in ['total_return','cagr','max_drawdown']:frame[col]*=100
        frame['mode']=frame['mode'].map(MODES)
        frame.columns=['Альфа','Правило','Доходность, %','CAGR, %','Sharpe','Просадка, %',
                       'Оборот/год','PnL/оборот, bp','Активных дней','Первый вход в окне']
        text+='<h2>'+period+'</h2><p><a href="http://127.0.0.1:8766/?run=open-study-strength-'+period+'-20261103">Открыть в Alpha View</a></p>'
        text+=frame.to_html(index=False,float_format=lambda x:f'{x:.2f}')
        text+='<img src="'+period+'.png">'
    (OUT/'report.html').write_text(text+'</html>',encoding='utf-8')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    base.dump(OUT/'run_spec.json',specification())
    print(OUT/'run_spec.json')
