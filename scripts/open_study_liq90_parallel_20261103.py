"""Parallel dated-input replay: one common top-90 universe, 2025 and H1 2026."""
from __future__ import annotations

import os
for _thread_variable in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[_thread_variable]='1'

from concurrent.futures import ProcessPoolExecutor, as_completed
import contextlib
import json
import math
import multiprocessing as mp
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from scripts import open_study_h1_2026_20261103 as h
from alpha_view.sdk import RunWriter

OUT=ROOT/'reports/open_study_liq90_2025_2026_20261103'
PERIODS={'2025':('2025-01-01','2025-12-31'),'2026_h1':('2026-01-01','2026-06-30')}
FULL='2026-06-30'
CUTS=['2024-12-30','2025-06-30','2025-09-30','2025-12-30','2026-03-31','2026-06-15',FULL]
_CACHE={}
PRICE_WARNINGS = {}
VIEW_URL = 'http://127.0.0.1:8768'


def configure():
    h.UNIVERSE_LIMIT=90


def build_panel_job(cutoff):
    configure()
    path=OUT/'panels'/(cutoff+'.pkl')
    reused=path.exists()
    if reused:
        panel=pd.read_pickle(path)
        assert panel['open'].index.max()<=pd.Timestamp(cutoff)
        assert panel['U'].sum(axis=1).max()==90
        assert (panel['open'].index.dayofweek<5).all()
    else:
        # Reuse the dated financial/market matrices, rebuilding the *uncapped*
        # original eligibility before selecting 90. Never expand the top-50 mask.
        dated=ROOT/'reports/open_study_liq50_2025_2026_20261103/panels'/(cutoff+'.pkl')
        if dated.exists():
            panel=pd.read_pickle(dated)
            hist=panel['close'].notna().rolling(250,min_periods=1).sum()
            has_fund=panel['f_ta'].notna()|panel.get('fb_eq_p',panel['f_ta']).notna()
            panel['U']=(panel['med_value']>=3e6)&(hist>=120)&panel['close'].notna()&has_fund
            panel=h.restrict_universe(panel,90)
            panel['_dated_source_panel_sha256']=h.base.sha(dated)
        else:
            panel=h.prepare_panel(cutoff)
        pd.to_pickle(panel,path)
    return {'cutoff':cutoff,'path':str(path),'rows':len(panel['open']),
            'universe_max':int(panel['U'].sum(axis=1).max()),'pid':os.getpid(),'reused_panel':reused}


def books_job(task):
    configure()
    cutoff,key=task
    # Each worker reuses its latest panel; no shared mutable frames between jobs.
    if cutoff not in _CACHE:
        _CACHE.clear()
        _CACHE[cutoff]=pd.read_pickle(OUT/'panels'/(cutoff+'.pkl'))
    D=_CACHE[cutoff]
    books,score,U=h.books_for(key,D)
    folder=OUT/'jobs'/cutoff
    paths={}
    for mode,W in books.items():
        assert np.isfinite(W).all()
        np.testing.assert_allclose(W.sum(axis=1),0,atol=1e-12)
        assert not ((abs(W)>1e-12)&~U.to_numpy()).any()
        assert ((abs(W)>1e-12).sum(axis=1)<=90).all()
        eid=h.base.entity_id(key)+'__'+mode
        path=folder/(eid+'.npz')
        np.savez_compressed(path,weights=W)
        h.curve_for(W,D,U).to_parquet(folder/(eid+'.parquet'))
        paths[mode]=str(path)
    return {'cutoff':cutoff,'key':key,'pid':os.getpid(),'weights':paths}


def load_weights(cutoff,key,mode):
    return np.load(OUT/'jobs'/cutoff/(h.base.entity_id(key)+'__'+mode+'.npz'))['weights']


def pool_job(cutoff):
    configure()
    D=pd.read_pickle(OUT/'panels'/(cutoff+'.pkl'))
    result=[]
    for mode in h.MODES:
        W=sum(load_weights(cutoff,k,mode) for k in h.SELECTED)/len(h.SELECTED)
        assert ((abs(W)>1e-12).sum(axis=1)<=90).all()
        c=h.curve_for(W,D,D['U'])
        pieces=[pd.read_parquet(OUT/'jobs'/cutoff/(h.base.entity_id(k)+'__'+mode+'.parquet')) for k in h.SELECTED]
        np.testing.assert_allclose(c.gross,sum(x.gross for x in pieces)/len(pieces),atol=1e-12)
        assert (c.cost<=sum(x.cost for x in pieces)/len(pieces)+1e-12).all()
        eid='POOL_EQUAL__'+mode
        np.savez_compressed(OUT/'jobs'/cutoff/(eid+'.npz'),weights=W)
        c.to_parquet(OUT/'jobs'/cutoff/(eid+'.parquet'))
        result.append({'cutoff':cutoff,'mode':mode,'netting_checked':True})
    return result


def prefix_audit_job(cutoff):
    configure()
    p=pd.read_pickle(OUT/'panels'/(cutoff+'.pkl'))
    full=pd.read_pickle(OUT/'panels'/(FULL+'.pkl'))
    rows=[]
    for key in [*h.SELECTED,'POOL_EQUAL']:
        for mode in h.MODES:
            W=load_weights(cutoff,key,mode)
            expected=pd.DataFrame(load_weights(FULL,key,mode),index=full['open'].index,
                                  columns=full['open'].columns).reindex_like(p['open'])
            np.testing.assert_allclose(W,expected,rtol=0,atol=1e-10,
                                       err_msg=cutoff+' '+key+' '+mode)
            eid=h.base.entity_id(key)+'__'+mode
            a=pd.read_parquet(OUT/'jobs'/cutoff/(eid+'.parquet'))
            b=pd.read_parquet(OUT/'jobs'/FULL/(eid+'.parquet')).reindex(a.index)
            np.testing.assert_allclose(a[['gross','net','cost','turn','names','universe_size','max_abs_weight']],
                                      b[['gross','net','cost','turn','names','universe_size','max_abs_weight']],
                                      rtol=0,atol=1e-10,err_msg='curve '+cutoff+' '+eid)
            rows.append({'cutoff':cutoff,'key':key,'mode':mode,'weights_equal':True,
                         'pnl_and_coverage_equal':True})
    return rows


def report_period(period,metrics,run_id):
    start,end=PERIODS[period]
    table=metrics[['key','mode','total_return','sharpe','max_drawdown','holdings_mean','universe_max','max_abs_weight_mean','active_days']].copy()
    table['key']=table['key'].map(lambda k: 'Пул девяти альф' if k=='POOL_EQUAL' else k.split('@')[0]+'@liq90')
    table['mode']=table['mode'].map(h.MODES)
    for k in ['total_return','max_drawdown','max_abs_weight_mean']:table[k]*=100
    table.columns=['Альфа','Пересмотр','Доходность, %','Sharpe','Просадка, %','Бумаг в среднем','Юниверс, макс.','Макс. вес акции, средний, %','Активных дней']
    warning=('Новых отчётов 2026 года в поставке нет; используются последние известные финансовые показатели.'
             if period=='2026_h1' else 'Отчётность обновляется по указанным датам публикации. Исторические версии показателей независимо не подтверждены.')
    warning=PRICE_WARNINGS.get(period,'')+' '+warning
    page=f'''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Open Study · топ-90 · {period}</title>
<style>body{{font:16px system-ui;max-width:1300px;margin:35px auto;padding:0 20px;line-height:1.5}}td,th{{padding:7px;border:1px solid #ddd}}table{{border-collapse:collapse;font-size:14px}}aside{{background:#fff0d0;padding:16px}}</style>
<h1>Общий топ-90: {start} — {end}</h1>
<aside>{warning} Секторная классификация и состав эмитентов также не имеют полного исторического архива.
Найденные нарушения дат доступности исправлены; полная историческая достоверность не сертифицирована.</aside>
<p>Общий дневной юниверс для всех девяти альф и обоих пулов: максимум 90 бумаг по медиане денежного оборота
за 60 будних сессий среди бумаг с подходящими данными. Одинаковые обороты и сигналы разрешаются по тикеру;
недельные оценки округляются до 12 знаков для устранения машинной погрешности при равенствах.
Выход из юниверса вызывает закрытие на следующем буднем открытии, включая недельную и событийные стратегии.
Объединённый пул также ограничен 90 удерживаемыми бумагами.</p>
<p>Недельный режим открывает позиции по сигналу раз в неделю. Порог силы: вход |z| ≥ 1, удержание до ослабления
ниже 0,5 по прежней стороне. Минимум три бумаги на сторону, равные веса. E01/E02 остаются событийными.
Доли в каждом пуле фиксированы: 1/9 на альфу, позиции объединяются до расчёта издержек.
Решение на закрытии, исполнение на следующем буднем открытии; торговли в выходные нет.</p>
<p>Период начинается с позиций, унаследованных из истории, и капитала 1. «Бумаг в среднем» включает дни без позиций;
«Юниверс, макс.» — максимум дневного количества, не сумма тикеров за всю историю. Sharpe: 252 наблюдения в год,
«Макс. вес акции, средний» — среднее дневных максимумов абсолютных весов относительно капитала, включая нулевые дни.
нулевая ставка. Стоимость шорта и финансирования отсутствует; исходная модель целевых весов не учитывает их дрейф.</p>
<p>Проверка будущих данных: 120 совпадений весов, доходностей и покрытия при пересборке из источников,
обрезанных на шести датах 2024–2026. Данные числа акций не заполняются назад; майский снимок 2026 года
не применяется до своей даты. Отчёты с условными датами публикации исключены.
Для нормировки E01/E02 отчёт эмитента участвует только после накопления 60 известных будних цен закрытия;
будущие появления тикеров не меняют прошлую выборку событий. Этот порог не заменяет общий торговый топ-90.</p>
<p><a href="{VIEW_URL}/?run={run_id}">Открыть в Alpha View</a></p>'''
    page+=table.to_html(index=False,float_format=lambda x:f'{x:.3f}')
    page+='<p><a href="metrics.csv">Метрики</a> · <a href="../lookahead_audit.json">Аудит</a> · <a href="../prefix_replay.csv">Проверки префиксов</a> · <a href="../position_price_coverage.csv">Покрытие цен позиций</a> · <a href="../position_price_gaps.csv">Даты и тикеры пропусков</a></p></html>'
    (OUT/period/'report.html').write_text(page,encoding='utf-8')


def run(writer,config):
    global VIEW_URL
    configure()
    VIEW_URL=config.get('view_base_url',VIEW_URL)
    for folder in [OUT/'panels',*[OUT/'jobs'/c for c in CUTS],*[OUT/p/'curves' for p in PERIODS],*[OUT/p/'weights' for p in PERIODS]]:
        folder.mkdir(parents=True,exist_ok=True)
    h.base.dump(OUT/'protocol.json',config)
    workers=int(config['worker_processes'])
    done,total=0,123
    def update(message):
        nonlocal done
        done+=1
        for w in writers.values():w.progress(done,total,message)
    panel_results,job_results,pool_results,checks=[],[],[],[]
    with contextlib.ExitStack() as stack:
        writers={'2026_h1':writer}
        ycfg=dict(config,start=PERIODS['2025'][0],end=PERIODS['2025'][1],period='2025',
                  audit_report=str(OUT/'2025/report.html'))
        writers['2025']=stack.enter_context(RunWriter.create(writer.store.root,
            'Open Study · общий топ-90 · весь 2025 год',ycfg,run_id=config['paired_2025_run_id']))
        for w in writers.values():w.progress(0,total,'Параллельная сборка источников и проверок')
        with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('spawn')) as executor:
            pending=[executor.submit(build_panel_job,c) for c in CUTS]
            for future in as_completed(pending):
                result=future.result();panel_results.append(result)
                update('Подготовлены источники по '+result['cutoff'])
                print('panel ready',result['cutoff'],flush=True)
            pending=[executor.submit(books_job,(c,k)) for c in CUTS for k in h.SELECTED]
            for future in as_completed(pending):
                result=future.result();job_results.append(result)
                update(result['cutoff']+' · '+result['key'])
            pending=[executor.submit(pool_job,c) for c in CUTS]
            for future in as_completed(pending):
                result=future.result();pool_results.extend(result)
                update('Пулы рассчитаны по '+result[0]['cutoff'])
            pending=[executor.submit(prefix_audit_job,c) for c in CUTS if c!=FULL]
            for future in as_completed(pending):
                result=future.result();checks.extend(result)
                update('Проверена причинность по '+result[0]['cutoff'])
        assert len(checks)==120
        pd.DataFrame(checks).to_csv(OUT/'prefix_replay.csv',index=False)
        D=pd.read_pickle(OUT/'panels'/(FULL+'.pkl'))
        all_metrics,coverage,gaps=[],[],[]
        for period,(start,end) in PERIODS.items():
            h.OUT=OUT/period;h.START=start;h.END=end
            rows=[]
            for key in [*h.SELECTED,'POOL_EQUAL']:
                for mode in h.MODES:
                    eid=h.base.entity_id(key)+'__'+mode
                    c=pd.read_parquet(OUT/'jobs'/FULL/(eid+'.parquet'))
                    h.write_entity(writers[period],key,mode,c,rows)
                    W=load_weights(FULL,key,mode)
                    np.savez_compressed(h.OUT/'weights'/(eid+'.npz'),weights=W)
                    held=h.source._shift(W,2);delta=h.source._shift(W,1)-held
                    window=(D['open'].index>=start)&(D['open'].index<=end)
                    bad=D['open'].isna().to_numpy()&window[:,None]
                    for kind,position in [('held',held),('traded',delta)]:
                        for row,col in np.argwhere((abs(position)>1e-12)&bad):
                            gaps.append({'period':period,'entity_id':eid,'kind':kind,
                                         'date':str(D['open'].index[row].date()),
                                         'ticker':D['open'].columns[col],'weight':float(position[row,col])})
                    coverage.append({'period':period,'key':key,'mode':mode,
                        'held_without_quote':int(((abs(held)>1e-12)&bad).sum()),
                        'traded_without_quote':int(((abs(delta)>1e-12)&bad).sum()),
                        'holdings_max':int((abs(held[window])>1e-12).sum(axis=1).max()),
                        'universe_max':int(D['U'].loc[start:end].sum(axis=1).max()),
                        'max_abs_weight_mean':float(abs(held[window]).max(axis=1).mean())})
                    update('Опубликовано '+period+' · '+key+' · '+mode)
            frame=pd.DataFrame(rows);frame['period']=period
            assert frame.universe_max.max()<=90 and frame.holdings_mean.max()<=90
            frame.to_csv(h.OUT/'metrics.csv',index=False)
            all_metrics.append(frame)
            missing=sorted({g['ticker'] for g in gaps if g['period']==period})
            PRICE_WARNINGS[period]=('Предварительно: позиции или расчётные сделки без цены по '+', '.join(missing)+
                '. Исходная модель не задерживает сделку до появления котировки; PnL может быть искажён.'
                if missing else 'Пропусков цен удерживаемых позиций и расчётных сделок в периоде нет.')
            report_period(period,frame,writers[period].run_id)
        combined=pd.concat(all_metrics,ignore_index=True)
        combined.to_csv(OUT/'metrics.csv',index=False)
        pd.DataFrame(coverage).to_csv(OUT/'position_price_coverage.csv',index=False)
        pd.DataFrame(gaps,columns=['period','entity_id','kind','date','ticker','weight']).to_csv(OUT/'position_price_gaps.csv',index=False)
        h.base.dump(OUT/'runs.json',{p:w.run_id for p,w in writers.items()})
        old=json.loads((ROOT/'reports/open_study_h1_2026_20261103/lookahead_audit.json').read_text())
        audit={'passed':True,'common_universe_limit':90,'periods':PERIODS,
            'source_prefix_weight_and_pnl_and_coverage_checks':len(checks),
            'full_point_in_time_certified':False,'remaining_limitations':h.LIMITS,
            'mitigations':old['mitigations']+['event reference samples gated on 60 already observed weekday closes; stable ticker order',
                'weekly ranking rounds scores to 12 decimals before resolving numerical ties by ticker'],
            'unstable_tie_break_found':old['unstable_tie_break_found'],
            'future_event_reference_universe_found':{
                'example_cutoff':'2024-12-30','future_admitted_ticker_with_earlier_reports':'RAGR',
                'E01_score_mismatches':737,'E02_score_mismatches':128,
                'E02_weekly_weight_mismatches':1050},
            'worker_processes_configured':workers,
            'worker_process_ids_used':sorted({r['pid'] for r in panel_results+job_results}),
            'panels':panel_results,'pool_netting_checks':pool_results,
            'position_price_coverage':coverage,'weekend_execution_observations':0,
            'execution_price_warnings':PRICE_WARNINGS,
            'execution_price_coverage_passed':{period:not any(g['period']==period for g in gaps) for period in PERIODS},
            'passed_scope':'source-prefix replay and accounting, not execution certification',
            'source_snapshot_manifest_sha256':h.base.sha(h.base.INPUT/'manifest.json')}
        h.base.dump(OUT/'lookahead_audit.json',audit)
        h.base.dump(OUT/'verification.json',{'calculation_passed':True,'prefix_checks':len(checks),
            'api_reconciliation_pending':True,'universe_and_holdings_limit':90})
        for period,w in writers.items():w.progress(total,total,PRICE_WARNINGS[period])
        print(combined[combined.key.eq('POOL_EQUAL')][['period','mode','total_return','sharpe','max_drawdown','holdings_mean','universe_max','max_abs_weight_mean']].to_string(index=False),flush=True)


def specification():
    affinity=len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 1)
    load=os.getloadavg()[0] if hasattr(os, 'getloadavg') else 0.
    workers=max(1,min(affinity,math.floor(affinity-load),len(CUTS)*len(h.SELECTED)))
    return {'name':'Open Study · общий топ-90 · январь–июнь 2026',
        'entrypoint':'scripts.open_study_liq90_parallel_20261103:run','max_seconds':2400,
        'config':{'initial_capital':1.,'periods_per_year':252,'start':'2026-01-01','end':FULL,
            'period':'2026_h1','weekend_trading':False,'synthetic':False,
            'paired_2025_run_id':'open-study-liq90-2025-v1-20261103',
            'protocol_id':'open-study/common-liq90/2025-h1-2026/v1',
            'universe':'Общий топ-90 по медиане оборота за 60 будних сессий',
            'common_universe_limit':90,'pool_weights':'fixed equal 1/9','entry_z':1.,'exit_z':.5,
            'selected':h.SELECTED,'worker_processes':workers,'available_logical_cpus':affinity,
            'load_average_at_submission':load,'blas_threads_per_worker':1,
            'full_point_in_time_certified':False,'limitations':h.LIMITS,
            'audit_report':str(OUT/'2026_h1/report.html')}}


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    spec=specification()
    h.base.dump(OUT/'run_spec.json',spec)
    print('Worker processes:',spec['config']['worker_processes'])
    print(OUT/'run_spec.json')
