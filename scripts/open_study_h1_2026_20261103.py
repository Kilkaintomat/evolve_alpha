"""H1 2026 replay with dated inputs, lookahead diagnostics and Alpha View coverage."""
from __future__ import annotations

import contextlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import open_study_weekdays_alpha_view_20261103 as base
from scripts import open_study_strength_20261103 as strength
from alpha_view.sdk import RunWriter
from alpha_view.metrics import summarize

source = base.source
OUT = ROOT / 'reports/open_study_h1_2026_20261103'
START, END = '2026-01-01', '2026-06-30'
MODES = {'weekly': 'Недельный пересмотр', 'signal_trigger': 'По силе сигнала'}
SELECTED = base.SELECTED
UNIVERSE_LIMIT = None
LIMITS = [
    'Дата снимка числа акций используется как нижняя граница доступности; независимый архив публикаций не проверен.',
    'Текущие секторы и набор эмитентов не являются историческим справочником. Риск изменения классификаций и выживших компаний остаётся.',
    'Исторические версии финансовых значений не подтверждены: поставка выгружена в 2026 году по датам публикации до 2026 года.',
    'Новых отчётов 2026 года нет; последние финансовые значения сохраняются не более 456 дней от конца периода.',
    'Девять альф ранее отобраны на 2016–2025, а 2026 уже просматривался. Это повторный исследовательский расчёт.',
    'Исходная модель весов и издержек сохранена; нет стоимости шорта, финансирования и проверки доступности займа.',
]


def load_snapshot():
    p = base.INPUT / 'moex-dataset/datasets/ticker_lists/moex_stocks.csv'
    x = pd.read_csv(p, low_memory=False)
    x = x[x.SUPERTYPE.astype(str).str.contains('Акции')].copy()
    x['shares'] = pd.to_numeric(x.ISSUE_AMOUNT.astype(str).str.replace(' ', '').str.replace(',', '.'), errors='coerce')
    x['date'] = pd.to_datetime(x.DATESTAMP, dayfirst=True)
    return x.rename(columns={'TRADE_CODE': 'ticker'})[['ticker', 'date', 'shares']].dropna().drop_duplicates('ticker')


def dated_shares(ref, idx, tickers, momentum, cutoff, snapshot=None):
    """No backward fill; undated history cannot use a later share-count snapshot."""
    snapshot = load_snapshot() if snapshot is None else snapshot
    out = pd.DataFrame(np.nan, index=idx, columns=tickers)
    for ticker in tickers:
        rows = ref['index_base'].loc[lambda x: x.ticker.eq(ticker) & x.date.le(cutoff)].sort_values('date')
        path = Path(momentum) / 'data/splits' / (ticker + '.csv')
        splits = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=['date','before','after'])
        splits = splits[pd.to_datetime(splits.date) <= cutoff]
        if len(rows):
            s = pd.Series(rows.shares.to_numpy(), index=pd.DatetimeIndex(rows.date))
            s = s[~s.index.duplicated(keep='last')]
            s *= source._split_factor(s.index, splits)
            out[ticker] = s.reindex(s.index.union(idx)).ffill().reindex(idx)
        snap = snapshot[snapshot.ticker.eq(ticker)]
        if len(snap):
            row = snap.iloc[0]
            adjusted = row.shares * source._split_factor(pd.DatetimeIndex([row.date]), splits)[0]
            available = pd.Series(np.where(idx > row.date, adjusted, np.nan), index=idx)
            out[ticker] = out[ticker].fillna(available)
    return out


def market_asof(momentum, dash, tickers, cutoff, start='2014-01-01'):
    """Read dated source observations; exclude future actions before mapping dividends."""
    root = Path(momentum) / 'data'
    usd = pd.read_csv(Path(dash)/'data/usdrub_daily.csv', parse_dates=['date']).set_index('date').usdrub
    usd = usd.loc[:cutoff]
    frames, dividends = {}, {}
    for ticker in tickers:
        path = root / 'prices_iss' / (ticker + '.csv')
        if not path.exists():
            continue
        px = source._read_prices(str(path)).loc[start:cutoff].copy()
        if len(px) < 60:
            continue
        spath = root / 'splits' / (ticker + '.csv')
        splits = pd.read_csv(spath) if spath.exists() else pd.DataFrame(columns=['date','before','after'])
        splits = splits[pd.to_datetime(splits.date) <= cutoff]
        factor = source._split_factor(px.index, splits)
        px[['open','high','low','close']] = px[['open','high','low','close']].div(factor, axis=0)
        px['volume'] *= factor
        frames[ticker] = px
        dpath = root / 'dividends' / (ticker + '.csv')
        if not dpath.exists():
            continue
        div = pd.read_csv(dpath, parse_dates=['registry_close'])
        div = div[(div.amount > 0) & div.registry_close.le(cutoff)].copy()
        needed = source._split_factor(pd.DatetimeIndex(div.registry_close), splits)
        done = pd.to_numeric(div.split_adjusted_back_by, errors='coerce').fillna(1).to_numpy()
        div['amount'] /= needed / done
        fx = np.where(div.currency.eq('USD'), usd.reindex(div.registry_close, method='ffill').to_numpy(), 1.)
        fx = np.where(div.currency.isin(['RUB','USD']), fx, np.nan)
        dividends[ticker] = pd.Series(div.amount.to_numpy()*fx, index=div.registry_close).dropna()
    all_dates = pd.DatetimeIndex(sorted(set().union(*(set(v.index) for v in frames.values()))))
    raw = {field: pd.DataFrame({t: v[field] for t,v in frames.items()}).reindex(all_dates)
           for field in ['open','high','low','close','volume','value']}
    div = pd.DataFrame(0., index=all_dates, columns=raw['open'].columns)
    for ticker, payments in dividends.items():
        for registry, amount in payments.items():
            pos = all_dates.searchsorted(registry, side='right')-1
            if registry < source.T1_SWITCH:
                pos -= 1
            if pos < 0:
                continue
            # Global session calendar: a future dividend cannot be shifted back
            # to a suspended/delisted stock's last historical quote.
            date = all_dates[pos]
            div.loc[date, ticker] += amount
    idx = all_dates[all_dates.dayofweek < 5]
    destination = idx.searchsorted(all_dates, side='left')
    valid = destination < len(idx)
    div = div.loc[valid].copy()
    div.index = idx[destination[valid]]
    raw = {k: v.reindex(idx) for k,v in raw.items()}
    raw['div'] = div.groupby(level=0).sum().reindex(idx, fill_value=0.)
    previous = raw['open'].ffill().shift(1)
    raw['ret'] = ((raw['open']+raw['div'])/previous-1).where(raw['open'].notna()).clip(-.6,1.5)
    raw['usdrub'] = usd.reindex(idx, method='ffill')
    return raw


def prepare_panel(cutoff):
    cutoff = pd.Timestamp(cutoff)
    original_tables = source.F.load_tables
    def tables(ifrs_dir, rsbu_dir, pol):
        policy = source.F.DatePolicy(placeholder='drop')
        return source.F.truncate_tables(original_tables(ifrs_dir, rsbu_dir, policy), cutoff)
    args = SimpleNamespace(ifrs=str(base.FINANCIAL/'msfo_structured'), rsbu=str(base.FINANCIAL/'rsbu'),
        momentum=str(base.INPUT/'moex-momentum'), moexutils=str(base.INPUT/'moexutils'),
        dash=str(base.INPUT/'imoex-dashboard'), foykes=str(base.INPUT/'moex-dataset'), min_value=3e6,n_liq=40)
    with patch.object(source.F, 'load_tables', tables), \
         patch.object(source, 'load_market', lambda *a, **kw: market_asof(*a, cutoff=cutoff, **kw)), \
         patch.object(source, 'shares_matrix', lambda *a: dated_shares(*a, cutoff=cutoff)):
        panel = source.build_panel(args)
    assert panel['open'].index.max() <= cutoff
    assert (panel['open'].index.dayofweek < 5).all()
    if UNIVERSE_LIMIT is not None:
        panel = restrict_universe(panel, UNIVERSE_LIMIT)
    panel['_calendar_policy'] = 'weekdays_only'
    return panel


def restrict_universe(panel, limit):
    """One shared daily liquidity universe, with a hard cap including ties."""
    panel = dict(panel)
    order = sorted(panel['U'].columns)
    eligible = panel['med_value'][order].where(panel['U'][order])
    ranks = eligible.rank(axis=1, ascending=False, method='first')
    common = ranks.le(limit).reindex(columns=panel['U'].columns)
    panel['U'] = common
    panel['U_liq'] = common.copy()
    assert (common.sum(axis=1) <= limit).all()
    return panel


def causal_event_score(D, sid):
    """Event reference samples must not depend on a ticker's future price history.

    The source loader admits columns with 60 observations by the end of the
    requested sample. Gate each report on 60 already observed weekday closes
    instead, so a later admitted ticker cannot alter old event normalization.
    The reference sample still includes all historically observable stocks,
    while portfolio eligibility is separately restricted by the daily universe.
    """
    events = D['fe_ni_surp'] if sid == 'E01' else D['fe_rev_accel'].clip(-3, 3)
    available = D['close'].notna().cumsum().ge(60)
    eligible = events.where(available).reindex(columns=sorted(events.columns))
    return source.F.event_z(eligible).clip(-4, 4).reindex(columns=events.columns)


def books_for(key, D):
    sid, uk = source.split_key(key)
    spec = source.SIG[sid]
    U = D[source.UNIVERSES[uk]]
    base_sid = spec.get('base', sid)
    score = (causal_event_score(D, base_sid) if base_sid in {'E01', 'E02'}
             else source.SIG[base_sid]['fn'](D, U))
    if spec.get('sector_neutral'):
        score = source.sector_neutral(score, D, U)
    if spec['kind'] == 'cs':
        weekly = stable_weekly_book(score, U, enforce_universe=UNIVERSE_LIMIT is not None)
        triggered = strength.trigger_book(source.cs_z(score, U, minn=10), U, D['close'].notna())
    elif spec['kind'] == 'event':
        weekly, _ = source.event_book(score, U, spec['thr'], spec['hold'], tradable=D['close'].notna(),
                                      exit_mask=~U if UNIVERSE_LIMIT is not None else None)
        triggered = weekly.copy()
    else:
        raise ValueError('Unsupported selected kind: '+spec['kind'])
    return {'weekly':weekly, 'signal_trigger':triggered}, score, U


def stable_weekly_book(score, universe, enforce_universe=False, rebalance_mask=None):
    """Original 30%/50% rule, resolving exact score ties by ticker explicitly.

    The source's unstable double argsort changes old ranks when an all-NaN
    future IPO column is appended. Sorting only eligible names, with a ticker
    tie-break, makes this rule independent of unavailable future instruments.
    """
    # Sector means can differ by a few machine epsilons when extra all-NaN
    # columns change summation layout. Treat these numerical ties identically.
    values = score.where(universe).round(12).to_numpy(dtype=float)
    names = np.asarray([str(c) for c in score.columns])
    rebal = source.weekly_rebal(score.index) if rebalance_mask is None else np.asarray(rebalance_mask, dtype=bool)
    if rebal.shape != (len(score),):
        raise ValueError('Rebalance mask must align with score dates')
    weights = np.zeros_like(values)
    long = np.zeros(values.shape[1], dtype=bool)
    short = long.copy()
    target = np.zeros(values.shape[1])
    for t, scores in enumerate(values):
        if rebal[t]:
            eligible = np.flatnonzero(np.isfinite(scores))
            target = np.zeros_like(target)
            if len(eligible) < 10:
                long[:] = False
                short[:] = False
            else:
                order = eligible[np.lexsort((names[eligible], scores[eligible]))]
                percentile = np.full(len(scores), np.nan)
                percentile[order] = (np.arange(len(order))+.5)/len(order)
                long = (percentile >= .7) | (long & (percentile >= .5))
                short = (percentile <= .3) | (short & (percentile <= .5))
                if long.sum() >= 3 and short.sum() >= 3:
                    target[long] = 1./long.sum()
                    target[short] = -1./short.sum()
        if enforce_universe:
            # Membership exits apply to every alpha on the same close, so the
            # union of their positions cannot exceed the common universe cap.
            allowed = universe.iloc[t].to_numpy(dtype=bool)
            long &= allowed
            short &= allowed
            target = np.zeros_like(target)
            if long.sum() >= 3 and short.sum() >= 3:
                target[long] = 1./long.sum()
                target[short] = -1./short.sum()
        weights[t] = target
    return weights


def curve_for(W, D, U):
    c = strength.simulate(W, D, 'base')
    c['universe_size'] = U.sum(axis=1)
    c['max_abs_weight'] = np.abs(source._shift(W, 2)).max(axis=1)
    return c


def normalized_rows(c):
    rows = base.normalized_rows(c)
    maxima = c['max_abs_weight'] if 'max_abs_weight' in c else [None]*len(c)
    for row, count, maximum in zip(rows, c.universe_size, maxima):
        row['universe_size'] = int(count)
        row['max_abs_weight'] = float(maximum) if maximum is not None else None
    return rows


def write_entity(writer, key, mode, curve, output):
    c = curve.loc[START:END]
    rows = normalized_rows(c)
    metrics = base.curve_checks(c, rows)
    eid = base.entity_id(key)+'__'+mode
    display_key = key.split('@')[0]+'@liq'+str(UNIVERSE_LIMIT) if UNIVERSE_LIMIT is not None else key
    label = ('Пул девяти альф' if key == 'POOL_EQUAL' else display_key) + ' · ' + MODES[mode]
    metadata = {'signal':key, 'mode':mode, 'period':START+' / '+END,
                'series':base.SERIES+[{'key':'universe_size','label':'Размер юниверса','unit':'integer'},
                                     {'key':'max_abs_weight','label':'Максимальный абсолютный вес акции','unit':'percent'}],
                'weight_definition':'mean over all bars of max_i(abs(held_weight_i)), including cash days; relative to NAV, after pool netting',
                'coverage_definition':'names: held unique tickers after netting; universe_size: eligible U or U_liq, union for pool; cash days included',
                'lookahead_status':'identified date leaks removed; historical versions, universe and sector membership not certified',
                'event_caveat':'No new 2026 reports; January positions inherited from 2025'
                    if key.startswith(('E01','E02')) and START>='2026-01-01' else None}
    writer.entity(eid, label, kind='pool' if key=='POOL_EQUAL' else 'alpha', metadata=metadata)
    writer.append(eid, rows)
    curve.to_parquet(OUT/'curves'/(eid+'.parquet'))
    output.append({'run_id':writer.run_id, 'entity_id':eid,'key':key,'mode':mode,
                   'active_days':int(c.gmv.gt(1e-12).sum()), 'turnover_per_year':float(c.turn.mean()*252),
                   'annual_volatility':float(c.net.std()*np.sqrt(252)), **metrics})


def audit_sources(original, corrected):
    idx, tick = original['open'].index, original['open'].columns
    ref = source.load_reference(str(base.INPUT/'moexutils'), str(base.INPUT/'moex-momentum'),
                               str(base.INPUT/'imoex-dashboard'), str(base.INPUT/'moex-dataset'),idx,list(tick))
    first = ref['index_base'].groupby('ticker').date.min()
    snapshot = load_snapshot().set_index('ticker')
    leaks = pd.DataFrame(False, index=idx, columns=tick)
    details = []
    for ticker in tick:
        if ticker in first:
            leaks[ticker] = idx < first[ticker]
            origin, date = 'first_index_base_backfilled', first[ticker]
        elif ticker in snapshot.index:
            date = snapshot.loc[ticker,'date']
            leaks[ticker] = idx <= date
            origin = 'future_share_snapshot'
        else:
            continue
        details.append({'ticker':ticker,'source':origin,'source_date':date,
                        'h1_days_using_future_share_count':int(leaks.loc[START:END,ticker].sum())})
    pd.DataFrame(details).to_csv(OUT/'share_count_date_audit.csv', index=False)
    all_reports = pd.concat([original['T']['rep_i'],original['T']['rep_r']])
    removed = all_reports[all_reports.date_class.eq('placeholder')]
    removed.to_csv(OUT/'excluded_uncertain_publication_dates.csv',index=False)
    exposure = []
    for key in SELECTED:
        for mode in MODES:
            path = strength.OUT/'weights'/(base.entity_id(key)+'__'+mode+'.npz')
            W = np.load(path)['weights']
            held = source._shift(W, 2)
            mask = (idx>=START)&(idx<=END)
            exposed = abs(held[mask])*leaks.iloc[mask].to_numpy()
            exposure.append({'key':key,'mode':mode,
                             'held_stock_days_with_future_cap_input':int((exposed>1e-12).sum()),
                             'mean_absolute_weight_with_future_cap_input':float(exposed.sum(axis=1).mean()),
                             'uses_capitalization':key not in ['F14','F19_SN','E01@liq40','E02@liq40']})
    pd.DataFrame(exposure).to_csv(OUT/'original_future_share_exposure.csv',index=False)
    before = original['div'].reindex_like(corrected['div'])
    differences = np.argwhere(abs(before.to_numpy()-corrected['div'].to_numpy())>1e-8)
    div_changes = [{'date':before.index[i],'ticker':before.columns[j],
                    'original':before.iat[i,j],'corrected':corrected['div'].iat[i,j]} for i,j in differences]
    pd.DataFrame(div_changes,columns=['date','ticker','original','corrected']).to_csv(OUT/'dividend_mapping_changes.csv',index=False)
    return {'future_share_snapshot_and_backward_fill_found':True,
            'excluded_placeholder_reports':len(removed),
            'dividend_mapping_changed_cells_all_history':len(div_changes),
            'dividend_mapping_changed_cells_h1':sum(START<=str(x['date'].date())<=END for x in div_changes),
            'mitigations':['index share count forward only', 'share snapshot only after DATESTAMP',
                           'placeholder publication dates excluded', 'future reports/actions/prices filtered before panel build',
                           'dividends mapped to global sessions, not the last quote of a delisted stock',
                           'fixed equal 1/9 pool weights; no future risk-weight estimation',
                           'equal weekly scores ordered by ticker, independent of future all-missing ticker columns'],
            'unstable_tie_break_found': {'example_cutoff':'2025-12-30',
                'future_inactive_columns':['BAZA','DOMRF','GLRX'],
                'raw_F20_scores_identical':True,'original_weekly_weight_mismatches':2469,
                'first_mismatch':'2015-04-06',
                'cause':'unstable argsort depends on full array length including future all-NaN tickers'},
            'remaining_limitations':LIMITS}


def audit_prefixes(full, full_books):
    rows = []
    for cutoff in ['2025-12-30','2026-03-31','2026-06-15']:
        print('Source-level prefix replay',cutoff,flush=True)
        prefix = prepare_panel(cutoff)
        pd.to_pickle(prefix,OUT/('prefix_'+cutoff+'.pkl'))
        prefix_books = {}
        for key in SELECTED:
            books, _, _ = books_for(key,prefix)
            prefix_books[key] = books
            for mode,W in books.items():
                expected = pd.DataFrame(full_books[key][mode],index=full['open'].index,columns=full['open'].columns).reindex_like(prefix['open'])
                np.testing.assert_allclose(W,expected.to_numpy(),rtol=0,atol=1e-10,err_msg=key+' '+mode+' '+cutoff)
                rows.append({'cutoff':cutoff,'key':key,'mode':mode,'weights_equal_to_full_run':True})
        # PnL must also remain identical when later raw observations are absent.
        for mode in MODES:
            pool = sum(prefix_books[k][mode] for k in SELECTED)/len(SELECTED)
            original_pool = sum(full_books[k][mode] for k in SELECTED)/len(SELECTED)
            left = strength.simulate(pool,prefix,'base')
            right = strength.simulate(original_pool,full,'base').reindex(left.index)
            np.testing.assert_allclose(left[['gross','net','cost','turn']],right[['gross','net','cost','turn']],rtol=0,atol=1e-10)
    pd.DataFrame(rows).to_csv(OUT/'prefix_replay.csv',index=False)
    return len(rows)


def run(writer, config):
    OUT.mkdir(exist_ok=True)
    (OUT/'curves').mkdir(exist_ok=True)
    (OUT/'weights').mkdir(exist_ok=True)
    base.dump(OUT/'protocol.json',config)
    writer.progress(0,12,'Сборка панели с ограничением дат доступности')
    D = prepare_panel(END)
    pd.to_pickle(D,OUT/'panel.pkl')
    original = pd.read_pickle(base.OUT/'panel.pkl')
    audit = audit_sources(original,D)
    books, curves, rows = {}, {}, []
    union = D['U'] & False
    for i,key in enumerate(SELECTED):
        B, score, U = books_for(key,D)
        books[key]=B
        union |= U
        for mode,W in B.items():
            assert np.isfinite(W).all()
            np.testing.assert_allclose(W.sum(axis=1),0,atol=1e-12)
            if UNIVERSE_LIMIT is not None:
                assert ((abs(W)>1e-12).sum(axis=1)<=UNIVERSE_LIMIT).all()
                assert not ((abs(W)>1e-12)&~U.to_numpy()).any()
            np.savez_compressed(OUT/'weights'/(base.entity_id(key)+'__'+mode+'.npz'),weights=W)
            c=curve_for(W,D,U)
            curves[(key,mode)]=c
            write_entity(writer,key,mode,c,rows)
        writer.progress(i+1,12,'Рассчитана '+key)
        print(i+1,key,flush=True)
    for mode in MODES:
        W=sum(books[k][mode] for k in SELECTED)/len(SELECTED)
        if UNIVERSE_LIMIT is not None:
            assert ((abs(W)>1e-12).sum(axis=1)<=UNIVERSE_LIMIT).all()
        c=curve_for(W,D,union)
        components=[curves[(k,mode)] for k in SELECTED]
        np.testing.assert_allclose(c.gross,sum(x.gross for x in components)/len(SELECTED),atol=1e-12)
        assert (c.cost<=sum(x.cost for x in components)/len(SELECTED)+1e-12).all()
        np.savez_compressed(OUT/'weights'/('POOL_EQUAL__'+mode+'.npz'),weights=W)
        curves[('POOL_EQUAL',mode)]=c
        write_entity(writer,'POOL_EQUAL',mode,c,rows)
    result=pd.DataFrame(rows)
    result.to_csv(OUT/'metrics.csv',index=False)
    writer.progress(10,12,'Проверка причинности на обрезанных исходных данных')
    audit['source_prefix_weight_checks']=audit_prefixes(D,books)
    audit['source_prefix_pool_pnl_checks']=6
    audit['prefix_checks_passed']=True
    comparison=[]
    for (key,mode),c in curves.items():
        old=pd.read_parquet(strength.OUT/'curves'/(base.entity_id(key)+'__'+mode+'__base.parquet')).loc[START:END]
        prior=summarize(base.normalized_rows(old))
        current=result[(result.key==key)&(result['mode']==mode)].iloc[0]
        comparison.append({'key':key,'mode':mode,**{'original_'+k:prior[k] for k in ['total_return','sharpe','max_drawdown']},
                           **{'corrected_'+k:current[k] for k in ['total_return','sharpe','max_drawdown']}})
    pd.DataFrame(comparison).to_csv(OUT/'original_vs_dated_inputs.csv',index=False)
    # Preserve one explicit report of price completeness for the actual held books.
    missing=[]
    for key,B in books.items():
        for mode,W in B.items():
            held=source._shift(W,2)
            delta=source._shift(W,1)-held
            window=(D['open'].index>=START)&(D['open'].index<=END)
            unavailable=D['open'].isna().to_numpy()&window[:,None]
            missing.append({'key':key,'mode':mode,
                            'held_without_quote':int(((abs(held)>1e-12)&unavailable).sum()),
                            'traded_without_quote':int(((abs(delta)>1e-12)&unavailable).sum())})
    audit['position_price_coverage']=missing
    audit['weekend_bars']=0
    audit['common_universe_limit']=UNIVERSE_LIMIT
    audit['universe_max_observed']=int(D['U'].loc[START:END].sum(axis=1).max())
    audit['run_id']=writer.run_id
    audit['fully_point_in_time_certified']=False
    base.dump(OUT/'lookahead_audit.json',audit)
    make_report(result,audit)
    writer.progress(12,12,'Пересчёт и проверка завершены')


def make_report(metrics,audit):
    table=metrics[['key','mode','total_return','sharpe','max_drawdown','holdings_mean','universe_max','active_days']].copy()
    table['mode']=table['mode'].map(MODES)
    for col in ['total_return','max_drawdown']:table[col]*=100
    table.columns=['Альфа','Пересмотр','Доходность, %','Sharpe','Просадка, %','Бумаг в среднем','Юниверс, макс.','Активных дней']
    text='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Open Study · первое полугодие 2026</title>
<style>body{font:16px system-ui;max-width:1300px;margin:35px auto;padding:0 20px;line-height:1.5}table{border-collapse:collapse;font-size:14px}td,th{padding:7px;border:1px solid #ddd}aside{background:#fff0d0;padding:16px}</style>
<h1>Альфы и два пула: 1 января — 30 июня 2026</h1>
<aside>Обнаруженные нарушения дат доступности устранены. Полная историческая достоверность не подтверждена:
версии отчётности, секторная классификация и состав эмитентов не имеют полного исторического архива.
Новых отчётов 2026 года нет. Результат использует старую отчётность и цены первого полугодия.</aside>
<p>В исходном расчёте число акций из снимка мая 2026 использовалось раньше даты снимка; первая индексная база
заполняла прошлое. Теперь используются только базы с датой начала не позже дня сигнала и снимок со следующего
дня после DATESTAMP. Отчёты с условной датой публикации исключены. Корпоративные действия после границы расчёта
не загружаются; дивиденды больше не сдвигаются к последней котировке при отсутствии торгов.</p>
<p>Проверка также выявила зависимость старых весов от будущих неактивных тикеров при одинаковых значениях сигнала:
исходная нестабильная сортировка меняла выбор на границе. Теперь при точном равенстве сигнала порядок задаётся тикером;
пороги 30%/50%, расписание, веса и издержки сохранены.</p>
<p>Решение на закрытии, исполнение на следующем буднем открытии. Без торговли по выходным.
Порог силы сохранён: вход при |z| ≥ 1, удержание до ослабления ниже 0,5 по прежней стороне;
веса равные, минимум три бумаги с каждой стороны. E01/E02 остаются событийными.
Пулы объединяют позиции девяти альф с фиксированными долями 1/9 до расчёта издержек.
Позиции на начало окна унаследованы из истории, доходности нормированы к капиталу 1.</p>
<p>«Бумаг в среднем» включает дни без позиций и считает уникальные ненулевые позиции после взаимного сокращения.
«Юниверс, макс.» — максимум дневного U / U_liq; для пула объединение, а не сумма.
Наличие бумаги в юниверсе не гарантирует достаточности всех полей конкретного сигнала.</p>'''
    text+=f'<p>Проверено {audit["source_prefix_weight_checks"]} совпадения весов при пересборке из обрезанных источников и 6 совпадений доходностей пулов.</p>'
    if UNIVERSE_LIMIT is not None:
        text+=f'<p><b>Общий юниверс — не более {UNIVERSE_LIMIT} бумаг для всех альф и обоих пулов.</b> '
        text+='На каждом закрытии отбор по медиане денежного оборота за последние 60 будних сессий '
        text+='среди бумаг, прошедших прежние фильтры данных и ликвидности. Равный оборот разрешается по тикеру. '
        text+='Недельный режим открывает и пересматривает сигналы раз в неделю; выход бумаги из общего юниверса '
        text+='вызывает обязательное закрытие на следующем буднем открытии. Событийные позиции также закрываются '
        text+='при выходе из юниверса. Поэтому объединение позиций пула тоже ограничено 40 бумагами. '
        text+='Сравнение с исходным расчётом в CSV включает эффект ограничения юниверса.</p>'
    text+=f'<p><a href="http://127.0.0.1:8766/?run={audit["run_id"]}">Открыть в Alpha View</a></p>'
    text+=table.to_html(index=False,float_format=lambda x:f'{x:.3f}')
    text+='<p><a href="metrics.csv">Метрики</a> · <a href="lookahead_audit.json">Проверка будущих данных</a> · <a href="original_vs_dated_inputs.csv">Влияние исправления входных данных</a> · <a href="prefix_replay.csv">Пересборка префиксов</a></p></html>'
    (OUT/'report.html').write_text(text,encoding='utf-8')


def specification():
    return {'name':'Open Study · январь–июнь 2026 · проверка дат',
            'entrypoint':'scripts.open_study_h1_2026_20261103:run','max_seconds':1800,
            'config':{'initial_capital':1.,'periods_per_year':252,'start':START,'end':END,
                      'weekend_trading':False,'synthetic':False,'selected':SELECTED,
                      'protocol_id':'open-study/h1-2026/dated-inputs/v1','pool_weights':'fixed equal 1/9',
                      'entry_z':1.,'exit_z':.5,'full_point_in_time_certified':False,
                      'limitations':LIMITS,'coverage':'mean held names including cash days; maximum daily eligible universe',
                      'audit_report':str(OUT/'report.html')}}


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    base.dump(OUT/'run_spec.json',specification())
    print(OUT/'run_spec.json')
