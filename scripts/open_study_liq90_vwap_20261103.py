"""Parallel top-90 signal audit and finite-capital VWAP replay for 2025/H1 2026."""
import os
for name in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[name]='1'
from concurrent.futures import ProcessPoolExecutor, as_completed
import contextlib
from dataclasses import asdict
import json
import multiprocessing as mp
from pathlib import Path
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scripts import open_study_liq90_parallel_20261103 as p
from scripts.open_study_vwap_20261103 import Execution, add_execution_market, replay
from alpha_view.metrics import summarize
from alpha_view.sdk import RunWriter

h=p.h
OUT=ROOT/'reports/open_study_liq90_vwap_20261103'
SCENARIOS={'hard':1.,'stress2x':2.}
KEYS=[*h.SELECTED,'POOL_EQUAL']
_CACHE={}


def panel_job(cut):
    result=p.build_panel_job(cut)
    path=Path(result['path'])
    D=pd.read_pickle(path)
    if 'execution_vwap' not in D:
        D=add_execution_market(D,cut,h)
        pd.to_pickle(D,path)
    return result


def eligible_periods(cut):
    return [period for period,(start,end) in p.PERIODS.items() if start <= cut and
            (cut <= end or cut==p.FULL)]


def entity_id(key,mode,scenario):
    return h.base.entity_id(key)+'__'+mode+'__'+scenario


def execute_job(task):
    cut,key,mode,period,scenario,capital=task
    if cut not in _CACHE:
        _CACHE.clear()
        _CACHE[cut]=pd.read_pickle(p.OUT/'panels'/(cut+'.pkl'))
    D=_CACHE[cut]
    W=p.load_weights(cut,key,mode)
    start,end=p.PERIODS[period]
    settings=Execution(capital=capital,cost_multiplier=SCENARIOS[scenario])
    curve,held,fills=replay(W,D,start,min(end,cut),settings)
    folder=OUT/'execution'/cut/period
    folder.mkdir(parents=True,exist_ok=True)
    eid=entity_id(key,mode,scenario)
    curve.to_parquet(folder/(eid+'.parquet'))
    np.savez_compressed(folder/(eid+'.npz'),held_weights=held,filled_shares=fills)
    return {'cutoff':cut,'key':key,'mode':mode,'period':period,'scenario':scenario,'pid':os.getpid()}


def audit_execution_prefix(cut):
    panel=pd.read_pickle(p.OUT/'panels'/(cut+'.pkl'))
    full=pd.read_pickle(p.OUT/'panels'/(p.FULL+'.pkl'))
    checks=[]
    for period in eligible_periods(cut):
        for key in KEYS:
            for mode in h.MODES:
                for scenario in SCENARIOS:
                    eid=entity_id(key,mode,scenario)
                    folder=OUT/'execution'/cut/period
                    complete=OUT/'execution'/p.FULL/period
                    a=pd.read_parquet(folder/(eid+'.parquet'))
                    b=pd.read_parquet(complete/(eid+'.parquet')).reindex(a.index)
                    np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-8,err_msg=cut+' '+period+' '+eid)
                    aw=np.load(folder/(eid+'.npz'))['held_weights']
                    bw=np.load(complete/(eid+'.npz'))['held_weights']
                    bw=pd.DataFrame(bw,index=pd.read_parquet(complete/(eid+'.parquet')).index,
                                    columns=full['close'].columns).reindex(index=a.index,columns=panel['close'].columns)
                    np.testing.assert_allclose(aw,bw,atol=1e-10,rtol=1e-9)
                    checks.append({'cutoff':cut,'period':period,'entity_id':eid,'cash_pnl_weights_and_costs_equal':True})
    return checks


def rows_for(curve):
    rows=h.normalized_rows(curve)
    extras=['execution_cost','borrow_cost','funding_cost','participation_max','stale_names','blocked_entries','unfilled_weight']
    for row,(_,values) in zip(rows,curve.iterrows()):
        for key in extras:row[key]=float(values[key])
    return rows


def report(period,frame,run_id,base_url,capital):
    table=frame[['key','mode','scenario','total_return','sharpe','max_drawdown','holdings_mean',
                 'universe_max','max_abs_weight_mean','costs_total','borrow_total','stale_position_days']].copy()
    table['key']=table.key.map(lambda key:'Пул девяти альф' if key=='POOL_EQUAL' else key.split('@')[0])
    table['mode']=table['mode'].map(h.MODES)
    table['scenario']=table.scenario.map({'hard':'Жёсткие','stress2x':'Торговые ×2'})
    for key in ['total_return','max_drawdown','max_abs_weight_mean']:table[key]*=100
    table.columns=['Альфа','Пересмотр','Издержки','Доходность, %','Sharpe','Просадка, %','Бумаг, среднее',
                   'Юниверс, макс.','Макс. вес, средний, %','Все издержки, ₽','Шорт, ₽','Дней с оценкой без свежей цены']
    text=f'''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Топ-90 · VWAP · {period}</title>
<style>body{{font:16px system-ui;max-width:1600px;margin:30px auto;padding:20px;line-height:1.5}}td,th{{padding:6px;border:1px solid #ddd}}table{{border-collapse:collapse;font-size:13px}}aside{{background:#fff0d0;padding:16px}}</style>
<h1>Топ-90 · VWAP · {p.PERIODS[period][0]} — {p.PERIODS[period][1]}</h1>
<p>Капитал каждой альфы и каждого пула: {capital:,.0f} ₽. Оба периода начинаются с денег без позиций;
первый вход оплачивается. Сигналы используют предшествующую историю. Пул: фиксированные 1/9 целевых весов,
совместное исполнение после взаимозачёта. Юниверс максимум 90 по медиане денежного оборота за 60 будних сессий.</p>
<p>Решение и размер заявки определяются на предыдущем закрытии, исполнение — VWAP следующей будней сессии:
VALUE / VOLUME с поправкой на известные сплиты. Доходность учитывает денежный счёт, дивиденды,
изменение рыночной стоимости позиций и все списания. Изменение сигнала заменяет остаток заявки;
при неизменном сигнале доводится только ранее неисполненная заявка, ежедневного восстановления весов нет.</p>
<p>Лимит исполнения: 5% от меньшего из фактического дневного оборота и заранее известной медианы за 60 сессий.
Нет VWAP — нет сделки, позиция остаётся. Непроданные позиции занимают места в лимите 90;
старые позиции исполняются раньше новых. Остаток переносится до исполнения или замены сигнала.</p>
<p>Жёсткие издержки на каждую покупку и продажу: комиссия 10 bps + запас на спред 5/10/25/50 bps
при медиане оборота ≥1 млрд / ≥100 млн / ≥10 млн / &lt;10 млн ₽ + влияние заявки
10 000 × max(σ60, 2%) × √(сумма исполнения / медиана оборота). При обороте &lt;20 млн ₽ минимум 50 bps.
Для 500 тыс. ₽ в бумаге с оборотом 10 млн ₽ и σ=2% получается около 79,7 bps (0,797%) на одну сторону.
Стресс удваивает комиссию, спред и влияние заявки; стоимость переноса сохраняется.</p>
<p>Шорт: фиксированные 2% годовых, по календарным дням, включая выходные; стресс ставку не меняет.
Отрицательный денежный остаток финансируется по известной ключевой ставке +5 п.п.; положительный остаток не приносит проценты.
Максимальный вес — среднее дневных максимумов |вес акции / NAV|, включая дни без позиций, после исполнения.</p>
<aside>Это допущения строгого сценария, а не восстановленные исторические спреды и брокерские тарифы.
Дневной VWAP не доказывает точную внутридневную цену исполнения. Историческая доступность шорта и размеры лотов
не подтверждены; допускаются дробные количества. При отсутствии свежей цены оценка переносится с последнего
закрытия, без фиктивной продажи: стоимость замороженной позиции не равна гарантированной цене выхода.
Нет новых финансовых публикаций 2026 года; исторические версии отчётности и состав эмитентов независимо не подтверждены.</aside>
<p>Официальные определения: <a href="https://www.moex.com/s1194">средневзвешенная цена Мосбиржи</a>,
<a href="https://www.moex.com/a3049">биржевые комиссии</a>. Модель влияния заявки:
<a href="https://arxiv.org/abs/2502.16246">исследование square-root impact</a>.
Коэффициенты сценария выбраны консервативно, не перенесены из этих источников как калибровка Мосбиржи.</p>
<p><a href="{base_url}/?run={run_id}">Alpha View</a> · <a href="metrics.csv">Метрики CSV</a> ·
<a href="../verification.json">Проверки</a> · <a href="../execution_audit.csv">Аудит исполнения</a></p>'''
    text+=table.to_html(index=False,float_format=lambda v:f'{v:,.3f}')+'</html>'
    (OUT/period/'report.html').write_text(text,encoding='utf-8')


def run(writer,config):
    p.configure();capital=float(config['initial_capital']);workers=int(config['worker_processes'])
    for folder in [OUT,*[p.OUT/'jobs'/cut for cut in p.CUTS],p.OUT/'panels',*[OUT/period for period in p.PERIODS]]:
        folder.mkdir(parents=True,exist_ok=True)
    h.base.dump(OUT/'protocol.json',config)
    tasks=[(cut,key,mode,period,scenario,capital) for cut in p.CUTS for period in eligible_periods(cut)
           for key in KEYS for mode in h.MODES for scenario in SCENARIOS]
    execution_cuts=[cut for cut in p.CUTS if cut!=p.FULL and eligible_periods(cut)]
    total=7+63+7+6+len(tasks)+len(execution_cuts)+80;done=0
    processes=set();source_checks=[];execution_checks=[]
    with contextlib.ExitStack() as stack:
        writers={'2026_h1':writer}
        year_config=dict(config,start='2025-01-01',end='2025-12-31',period='2025')
        writers['2025']=stack.enter_context(RunWriter.create(writer.store.root,
            'Open Study · топ-90 · VWAP и издержки · весь 2025 год',year_config,run_id=config['paired_2025_run_id']))
        def progress(message):
            nonlocal done
            done+=1
            for w in writers.values():w.progress(done,total,message)
        def collect(executor,function,items,label):
            pending=[executor.submit(function,item) for item in items]
            values=[]
            for future in as_completed(pending):
                value=future.result();values.append(value)
                if isinstance(value,dict) and 'pid' in value:processes.add(value['pid'])
                progress(label)
            return values
        with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('spawn')) as executor:
            collect(executor,panel_job,p.CUTS,'Подготовлены источники и дневной VWAP')
            collect(executor,p.books_job,[(cut,key) for cut in p.CUTS for key in h.SELECTED],'Рассчитаны сигналы топ-90')
            collect(executor,p.pool_job,p.CUTS,'Объединены целевые позиции пулов')
            source_checks=sum(collect(executor,p.prefix_audit_job,p.CUTS[:-1],'Проверены сигналы на обрезанной истории'),[])
            collect(executor,execute_job,tasks,'VWAP: капитал, частичные исполнения и издержки')
            execution_checks=sum(collect(executor,audit_execution_prefix,execution_cuts,'Проверена причинность исполнения и PnL'),[])
        assert len(source_checks)==120 and len(execution_checks)==200
        pd.DataFrame(source_checks).to_csv(OUT/'signal_prefix_audit.csv',index=False)
        pd.DataFrame(execution_checks).to_csv(OUT/'execution_prefix_audit.csv',index=False)
        viewer=writer.store.get_run(writer.run_id).get('viewer',{})
        base_url=viewer.get('base_url',config.get('view_base_url','http://127.0.0.1:8768'))
        D=pd.read_pickle(p.OUT/'panels'/(p.FULL+'.pkl'))
        combined=[];audit=[]
        for period,(start,end) in p.PERIODS.items():
            metrics=[]
            for key in KEYS:
                for mode in h.MODES:
                    for scenario in SCENARIOS:
                        eid=entity_id(key,mode,scenario)
                        folder=OUT/'execution'/p.FULL/period
                        c=pd.read_parquet(folder/(eid+'.parquet'))
                        positions=np.load(folder/(eid+'.npz'))
                        weights=positions['held_weights'];fills=positions['filled_shares']
                        absent=D['execution_vwap'].reindex(c.index).isna().to_numpy()
                        assert not (fills[absent]!=0).any()
                        assert c.names.max()<=90 and c.universe_size.max()<=90
                        np.testing.assert_allclose(c.max_abs_weight,abs(weights).max(axis=1),atol=1e-12)
                        np.testing.assert_allclose(c.names,(abs(weights)>1e-12).sum(axis=1))
                        rows=rows_for(c);card=summarize(rows,initial_capital=capital)
                        np.testing.assert_allclose(card['equity'],c.nav_rub.iloc[-1],rtol=1e-12)
                        label=('Пул девяти альф' if key=='POOL_EQUAL' else key.split('@')[0]+'@liq90')+' · '+h.MODES[mode]
                        label+=' · '+('жёсткие' if scenario=='hard' else 'торговые ×2')
                        writers[period].entity(eid,label,kind='pool' if key=='POOL_EQUAL' else 'alpha',metadata={
                            'signal':key,'mode':mode,'cost_scenario':scenario,'execution':asdict(Execution(capital=capital,cost_multiplier=SCENARIOS[scenario])),
                            'series':h.base.SERIES+[
                                {'key':'max_abs_weight','label':'Максимальный абсолютный вес акции','unit':'percent'},
                                {'key':'universe_size','label':'Размер юниверса','unit':'integer'},
                                {'key':'borrow_cost','label':'Стоимость переноса шорта / капитал','unit':'percent'},
                                {'key':'execution_cost','label':'Торговые издержки / капитал','unit':'percent'},
                                {'key':'stale_names','label':'Позиций без свежей цены','unit':'integer'}]})
                        writers[period].append(eid,rows)
                        previous=c.nav_rub.shift(1,fill_value=capital)
                        record={'run_id':writers[period].run_id,'entity_id':eid,'period':period,'key':key,'mode':mode,'scenario':scenario,
                                **card,'costs_total':float((previous*c.cost).sum()),'borrow_total':float((previous*c.borrow_cost).sum()),
                                'stale_position_days':int(c.stale_names.gt(0).sum()),'active_days':int(c.names.gt(0).sum())}
                        metrics.append(record)
                        audit.append({'period':period,'entity_id':eid,'holdings_max':int(c.names.max()),
                            'universe_max':int(c.universe_size.max()),'max_abs_weight_mean':card['max_abs_weight_mean'],
                            'participation_max':float(c.participation_max.max()),'trades_without_vwap':0,
                            'stale_position_days':record['stale_position_days'],'terminal_stale_names':int(c.stale_names.iloc[-1]),
                            'terminal_unfilled_weight':float(c.unfilled_weight.iloc[-1])})
                        progress('Опубликовано '+period+' · '+label)
            frame=pd.DataFrame(metrics);frame.to_csv(OUT/period/'metrics.csv',index=False);combined.append(frame)
            report(period,frame,writers[period].run_id,base_url,capital)
            writers[period].progress(total,total,'VWAP и издержки рассчитаны; сделки без цены запрещены, оценки замороженных позиций отмечены в отчёте')
        frame=pd.concat(combined,ignore_index=True);frame.to_csv(OUT/'metrics.csv',index=False)
        pd.DataFrame(audit).to_csv(OUT/'execution_audit.csv',index=False)
        h.base.dump(OUT/'runs.json',{period:w.run_id for period,w in writers.items()})
        h.base.dump(OUT/'verification.json',{'calculation_passed':True,'api_reconciliation_pending':True,
            'source_prefix_checks':len(source_checks),'execution_prefix_checks':len(execution_checks),
            'trades_without_vwap':0,'weekend_trades':0,'max_participation':.05,'universe_and_holdings_limit':90,
            'workers_configured':workers,'worker_pids':sorted(processes),'base_url':base_url,'execution_audit':audit,
            'point_in_time_data_certified':False,'capital_assumed_rub':capital,
            'cost_parameters_are_scenario_assumptions':True})
        print(frame[frame.key.eq('POOL_EQUAL')][['period','mode','scenario','total_return','sharpe','max_drawdown','max_abs_weight_mean']].to_string(index=False),flush=True)


def specification(capital=10_000_000.):
    spec=p.specification()
    spec.update(name='Open Study · топ-90 · VWAP и издержки · январь–июнь 2026',entrypoint='scripts.open_study_liq90_vwap_20261103:run')
    spec['config'].update(initial_capital=capital,currency='RUB',execution=asdict(Execution(capital=capital)),
        paired_2025_run_id='open-study-liq90-vwap-2025-'+uuid.uuid4().hex[:12],
        protocol_id='open-study/liq90/vwap/finite-capital/2025-h1-2026/v1',
        initial_positions='cash; pay first entry; signals warmed on past history',
        cost_scenarios=SCENARIOS,capital_assumption_pending_user_input=True,
        audit_report=str(OUT/'2026_h1/report.html'))
    spec['config']['limitations']=[item for item in spec['config']['limitations']
        if 'нет стоимости шорта' not in item]
    spec['config']['limitations'].append('Шорт 2% годовых фиксирован; историческая доступность займа не проверена.')
    spec['config']['protocol_id']='open-study/liq90/vwap/fixed-borrow-2pct/2025-h1-2026/v2'
    return spec


if __name__=='__main__':
    import argparse
    import datetime as dt
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capital',type=float,default=10_000_000.,help='RUB per standalone alpha and per pool')
    parser.add_argument('--paired-2025-id',help='Optional unique ID for the companion annual run')
    args=parser.parse_args()
    Execution(capital=args.capital).validate()
    OUT.mkdir(parents=True,exist_ok=True)
    spec=specification(args.capital)
    spec['config']['paired_2025_run_id']=args.paired_2025_id or 'open-study-liq90-vwap-2025-'+dt.datetime.now().strftime('%Y%m%d%H%M%S')
    spec['config']['capital_assumption_pending_user_input']=not any(
        arg == '--capital' or arg.startswith('--capital=') for arg in sys.argv[1:])
    h.base.dump(OUT/'run_spec.json',spec)
    print('Workers:',spec['config']['worker_processes'])
    print(OUT/'run_spec.json')
