"""Build two shareable reports from frozen experiment evidence, without selection."""
from __future__ import annotations

import argparse
import base64
from datetime import datetime
import hashlib
import html
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/reports/20260910_fast_hourly'


def read(path):
    return json.loads(Path(path).read_text())


def table(headers, rows):
    return '<table><thead><tr>' + ''.join('<th>'+html.escape(str(x))+'</th>' for x in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table>'


def p(text):
    return '<p>'+html.escape(text)+'</p>'


def h(text):
    return '<h2>'+html.escape(text)+'</h2>'


def fig(name, caption):
    return f'<figure><img src="figures/{name}"><figcaption>{html.escape(caption)}</figcaption></figure>'


def num(value, percent=False):
    if value is None or not np.isfinite(value):
        return 'нет расчёта'
    return f'{value*100:.2f}%' if percent else f'{value:.3f}'


def metric_rows(seed, evolved):
    result = []
    for key, title, pct in [('net_pnl','PnL после комиссии',True),('cagr','CAGR, 2458 баров/год',True),('sharpe','Sharpe',False),('sortino','Sortino',False),('calmar','Calmar',False),('max_drawdown','Максимальная просадка',True),('rank_ic','RankIC',False),('sharpe_excess_ruonia','Sharpe excess RUONIA',False),('turnover_ann','Оборот в год, ×NAV',False)]:
        a, b = seed.get(key), evolved.get(key)
        delta = None if a is None or b is None else b-a
        change = num(delta, pct)
        if pct and delta is not None:
            change = f'{delta*100:+.2f} п.п.'
        result.append([title,num(a,pct),num(b,pct),change])
    return result


def save_report(name, title, body):
    css = 'body{font:16px/1.55 Arial,sans-serif;color:#172033;max-width:1120px;margin:35px auto;padding:0 24px}h1{font-size:32px}h2{margin-top:34px;color:#164566}table{border-collapse:collapse;width:100%;font-size:13px;margin:18px 0}th,td{padding:9px;border:1px solid #cbd5e1;text-align:left}th{background:#edf4f8}figure{margin:24px 0;break-inside:avoid}img{max-width:100%;height:auto}figcaption{font-size:13px;color:#526176}code{font-family:monospace}a{color:#065a91}'
    body = '<h1>'+html.escape(title)+'</h1>'+p('10 сентября 2026. Часовой контур, exp35. Ревизия и воспроизводимое сравнение с исходным пулом.')+body
    web = body
    for path in (OUT/'figures').glob('*.png'):
        web = web.replace('src="figures/'+path.name+'"','src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"')
    (OUT/f'{name}.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>'+css+'</style><body>'+web+'</body></html>')
    import fitz
    font = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    archive = fitz.Archive(str(OUT))
    archive.add(str(font.parent))
    pdfcss = '@font-face{font-family:review;src:url(DejaVuSans.ttf)}body{font-family:review;font-size:9pt;line-height:1.4}h1{font-size:21pt}h2{font-size:14pt;margin-top:18pt;page-break-after:avoid}table{font-size:7pt;border-collapse:collapse;width:100%}td,th{border:0.5pt solid #bbb;padding:4pt}img{max-width:500px}figure{page-break-inside:avoid}figcaption{font-size:8pt;color:#555}'
    story = fitz.Story(html='<body>'+body+'</body>', user_css=pdfcss, archive=archive)
    writer = fitz.DocumentWriter(str(OUT/f'{name}.pdf'))
    story.write(writer, lambda *args: (fitz.Rect(0,0,595,842),fitz.Rect(35,35,560,807),None))
    writer.close()
    with fitz.open(OUT/f'{name}.pdf') as doc:
        page_count = len(doc)
        doc.save(OUT/f'{name}_small.pdf',garbage=4,deflate=True)
    (OUT/f'{name}_small.pdf').replace(OUT/f'{name}.pdf')
    return page_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evolution-exp',type=int,default=35)
    parser.add_argument('--baseline-exp',type=int,default=60035)
    args = parser.parse_args()
    exp = ROOT/'experiments'/f'exp_{args.evolution_exp}'
    baseline = ROOT/'experiments'/f'exp_{args.baseline_exp}'
    evidence = ROOT/'reports/review'
    evolved, seed = read(exp/'robust/result.json'), read(baseline/'robust/result.json')
    frozen, initial = read(exp/'robust/frozen_selection.json'),read(baseline/'robust/frozen_selection.json')
    trace = read(evidence/'execution_reproduction.json')
    checks = read(evidence/'checks.json')
    benchmark = read(evidence/'benchmark_comparison.json')
    cost = read(evidence/'exp35_cost.json')
    meta = read(exp/'run_meta.json')
    llm = read(evidence/'llm_failure_summary.json')
    spec = read(baseline/'comparison_spec.json')
    if evolved['manifest_sha256'] != seed['manifest_sha256']:
        raise ValueError('Comparison protocols differ')
    if not trace['historical_returns_reproduced'] or not benchmark['all_values_equal']:
        raise ValueError('Reproduction has not passed')
    if any(row['exit_code'] for row in checks.values()):
        raise ValueError('Required checks have not passed')
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'figures').mkdir(exist_ok=True)
    data = OUT/'evidence'
    data.mkdir(exist_ok=True)
    curves = pd.read_csv(exp/'robust/test_curves.csv',index_col=0,parse_dates=True)
    original = pd.read_csv(baseline/'robust/test_curves.csv',index_col=0,parse_dates=True)
    pd.testing.assert_index_equal(curves.index,original.index)
    joined = pd.DataFrame({'seed_pool':original['equity'],'evolution':curves['equity'],
                           'IMOEX':curves['imoex_equity'],'RUONIA':curves['ruonia_equity']})
    joined.to_csv(data/'test_equity.csv')
    drawdown = joined/ joined.cummax().clip(lower=1.)-1
    drawdown.to_csv(data/'test_drawdown.csv')
    palette = ['#c2731b','#146b9c','#78858a','#57946a']
    for name, frame, ylabel, title in [('test_equity.png',joined,'Капитал, начальный = 1','Одинаковый тест 2023–2024: исходный пул и эволюция'),('test_drawdown.png',drawdown*100,'Просадка, %','Просадки от предыдущего максимума капитала')]:
        fig_, ax = plt.subplots(figsize=(11.5,4.6))
        frame.rename(columns={'seed_pool':'Исходный пул','evolution':'Эволюция exp35'}).plot(ax=ax,color=palette,lw=1.35)
        ax.set(title=title,ylabel=ylabel,xlabel='');ax.grid(alpha=.18)
        fig_.tight_layout();fig_.savefig(OUT/'figures'/name,dpi=160);plt.close(fig_)
    monitor = pd.read_csv(exp/'monitor/quality_curve.csv')
    monitor.to_csv(data/'quality_curve.csv',index=False)
    fig_, axes = plt.subplots(2,1,figsize=(10,6),sharex=True)
    for ax, key, label in zip(axes,['rank_ic','sharpe'],['RankIC','Sharpe']):
        for role, label_role in [('evolution','IS: эволюция'),('admission','Блоки допуска')]:
            ax.plot(monitor['epoch'],monitor[f'{role}_{key}'],marker='o',label=label_role)
        ax.set_ylabel(label);ax.grid(alpha=.2);ax.legend()
    axes[-1].set_xlabel('Завершённые эпохи')
    fig_.suptitle('Одинаковое правило top-16 по TRAIN; тест не участвует')
    fig_.tight_layout();fig_.savefig(OUT/'figures/epochs.png',dpi=160);plt.close(fig_)
    metric_rows_out = metric_rows(seed['metrics'],evolved['metrics'])
    pd.DataFrame(metric_rows_out,columns=['metric','seed','evolved','delta']).to_csv(data/'metrics_comparison.csv',index=False)
    summary = {'source_experiment':args.evolution_exp,'baseline_experiment':args.baseline_exp,
               'baseline':seed,'evolution':evolved,'comparison_protocol':{k:v for k,v in spec.items() if k!='pool'},
               'execution':trace,'benchmark':benchmark,'checks':checks,'cost':cost}
    (data/'comparison.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
    for label, experiment in [('evolution',exp),('seed',baseline)]:
        archive = {path.parent.name:path.read_text() for path in sorted((experiment/'all_elites').glob('*/strategy.py'))}
        (data/f'{label}_candidates.json').write_text(json.dumps(archive,indent=2,ensure_ascii=False))
    for source, dest in [(exp/'robust/frozen_selection.json','evolution_selection.json'),
                         (baseline/'robust/frozen_selection.json','seed_selection.json'),
                         (baseline/'comparison_spec.json','comparison_spec.json'),
                         (evidence/'execution_reproduction.json','execution_reproduction.json'),
                         (evidence/'overnight_example.csv','overnight_example.csv'),
                         (evidence/'trade_example.csv','trade_example.csv'),
                         (evidence/'llm_failure_summary.json','llm_failure_summary.json')]:
        shutil.copy2(source,data/dest)
    # Metrics of the same final selections, never separate best factors per period.
    all_periods = []
    for period, key in [('IS: 24 квартала','evolution_metrics'),('Допуск: 8 кварталов','admission_metrics'),('Тест: 2023–2024','metrics')]:
        for label, result in [('Исходный пул',seed),('Эволюция',evolved)]:
            m = result.get(key,{})
            all_periods.append([period,label,num(m.get('net_pnl'),True),num(m.get('cagr'),True),num(m.get('sharpe')),num(m.get('sortino')),num(m.get('calmar')),num(m.get('max_drawdown'),True)])
    trades = pd.read_csv(evidence/'trade_example.csv')
    positions = pd.read_csv(evidence/'overnight_example.csv')
    gaps = positions.index[positions['gap_hours']>1].tolist()
    sample_rows = sorted(set(j for i in gaps[:2] for j in [i-1,i] if j>=0))
    overnight = positions.iloc[sample_rows]
    duration = (datetime.fromisoformat(cost['engine_result']['finished_at_utc'])-datetime.fromisoformat(meta['started_at'])).total_seconds()
    improved = []
    worsened = []
    for key,title in [('net_pnl','PnL'),('cagr','CAGR'),('sharpe','Sharpe'),('sortino','Sortino'),('calmar','Calmar'),('max_drawdown','просадка')]:
        delta=evolved['metrics'][key]-seed['metrics'][key]
        (improved if (delta<0 if key=='max_drawdown' else delta>0) else worsened).append(title)
    conclusion = 'На одинаковом тесте улучшились: '+', '.join(improved)+'.' if improved else 'На одинаковом тесте улучшения перечисленных финансовых метрик не получено.'
    if worsened: conclusion += ' Не улучшились: '+', '.join(worsened)+'.'
    body = p(conclusion)+p('Показатели ниже получены из исходных 448 seed-формул с теми же правилами допуска. Число прошедших отбор факторов не выравнивалось искусственно. У исходного пула осталась одна формула Alpha158 RANK5 с часовым окном 50 баров; она выбрана до просмотра теста, а не как лучший результат на тесте.')
    body += p('RankIC на тесте вырос с 0,02492 до 0,03190, примерно на 28%. Цель эволюции оптимизирует устойчивость IC со штрафом за оборот, поэтому повышение этой цели не гарантирует роста PnL, Sharpe или Calmar. В данном прогоне финансовый результат стал хуже.')
    body += h('Итог на одном и том же тесте')+table(['Метрика','Исходный пул','После 30 эпох','Изменение'],metric_rows_out)
    body += p(f'Стартовый капитал в модели — 1 млн руб. Итог: {1e6*(1+seed["metrics"]["net_pnl"]):,.0f} руб. у исходного пула и {1e6*(1+evolved["metrics"]["net_pnl"]):,.0f} руб. у exp35. Это результат симуляции, а не фактического брокерского счёта.')
    body += fig('test_equity.png','После комиссии 3 б.п. на каждую сторону сделки. IMOEX — ценовой ориентир, RUONIA — отдельный денежный ориентир; они не отбираются как факторы.')
    body += fig('test_drawdown.png','Просадка включает начальный капитал до первой комиссии. Для MDD меньше 1% код использует пол 1% в знаменателе Calmar; здесь этот пол не активен.')
    body += h('Как устроено корректное сравнение')
    body += table(['Этап','Исходный пул','Эволюция exp35'],[
        ['Всего проверяемых программ',448,2765],['Новые LLM-программы',0,2317],
        ['Кандидаты перед допуском',spec['train_eligible'],234],
        ['Рассчитанные карточки допуска',len(initial['admission_rows']),len(frozen['admission_rows'])],
        ['Ошибки расчёта допуска',len(initial['errors']),len(frozen['errors'])],
        ['Прошли BH FDR',sum(r['fdr_pass'] for r in initial['admission_rows']),sum(r['fdr_pass'] for r in frozen['admission_rows'])],
        ['Прошли BH и дополнительные условия',sum(r['fdr_pass'] and r['eligible'] for r in initial['admission_rows']),sum(r['fdr_pass'] and r['eligible'] for r in frozen['admission_rows'])],
        ['Итоговых факторов',seed['selected'],evolved['selected']],
        ['Число попыток в поправке FDR',initial['n_trials'],frozen['n_trials']]])
    body += p('131 исходная формула прошла проверку TRAIN при запуске exp35. Остальные 317 не подменяются новыми формулами. Для этих 131 формулы применяется ровно тот же допуск на восьми кварталах, FDR, удаление коррелирующих факторов и смесь равных процентильных рангов. Спецификация сравнения сохранена до вскрытия теста для исходного пула. У эволюции проверяется конечный архив 234 программ, как в исходном postrun. Разное число попыток FDR учитывает разный объём поиска.')
    body += p('Знаки факторов выбираются только на IS. Порогов и состава после просмотра теста не меняли. Тест 2023–2024 уже использовался в старых экспериментах и не является исторически нетронутым holdout. Период 2025+ не открывался. Эти результаты показывают разницу конкретных портфелей, но одного прогона недостаточно для доказательства систематического превосходства алгоритма.')
    body += h('Периоды, переносимость и IS/OOS')
    body += p('2013 служит прогревом. Из TRAIN 2014–2021 заранее выделены 8 случайных кварталов, по одному в год, для допуска: 2014Q1, 2015Q1, 2016Q2, 2017Q1, 2018Q4, 2019Q1, 2020Q3, 2021Q1. Оставшиеся 24 квартала дают fitness. На границах удаляется по 50 баров. 2022 зарезервирован; отчётный тест — 2023–2024.')
    body += table(['Период','Портфель','PnL','CAGR','Sharpe','Sortino','Calmar','MDD'],all_periods)
    body += p('IS и допуск объединяют отдельные квартальные симуляции с закрытием и перезапуском капитала. Их суммарный PnL не представляет непрерывный счёт за восемь лет. Тестовая кривая непрерывна. Для сравнения длительностей используются CAGR, Sharpe и RankIC.')
    body += table(['Портфель','Test/IS CAGR','Test/IS Sharpe','Test/IS RankIC'],[[label]+[num(r['test_is_ratios'].get(k)) for k in ['cagr','sharpe','rank_ic']] for label,r in [('Исходный пул',seed),('Эволюция',evolved)]])
    body += h('Как исполняются часовые сделки')
    body += p('Фактор использует завершённый часовой бар t. Решение исполняется на open следующего доступного бара t+1. Доходность open(t) → open(t+1) новой позиции не начисляется; первый заработанный интервал — open(t+1) → open(t+2). Цель IC суммирует 10 последующих доступных баров остаточной доходности. Пересмотр состава происходит раз в 10 баров, а не каждый час.')
    body += p('B1 держит до 10 длинных позиций и при очередном пересмотре меняет не больше одной. В конце дня позиции не закрываются: они переносятся через ночь, выходные и неторговые интервалы. Смена календарной даты сама по себе не вызывает сделку. Между сделками стоимость позиции меняется вместе с total return, включая дивидендную корректировку панели.')
    body += p('При покупке действует предел 20% текущего капитала и 5% исторического оборота, оценённого по 60 прошлым часовым барам. Остаток остаётся в деньгах, без начисления RUONIA. Комиссия 0,03% списывается при покупке и продаже, включая финальное закрытие. Объём выхода не ограничен участием в обороте; модель не учитывает очередь заявок, лоты, проскальзывание и ограничение доступного объёма в момент открытия.')
    body += table(['Время сделки','Время сигнала','Бумага','Сторона','Объём, руб.','Комиссия, руб.'],[[r.time,r.signal_time,r.symbol,r.side,f'{r.notional_rub:,.2f}',f'{r.fee_rub:,.2f}'] for r in trades.head(12).itertuples()])
    body += p('Пример из реального воспроизведения итоговой смеси, первые торговые дни теста. Времена приведены как в панели данных; часовой пояс не переопределялся.')
    body += table(['Бар','Разрыв, часов','Позиций','Капитал, руб.','Бумаги после бара'],[[r.time,num(r.gap_hours),r.n_positions,f'{r.equity_rub:,.2f}',r.symbols] for r in overnight.itertuples()])
    body += p(f'Воспроизведено {trace["test_bars"]} баров и {trace["trade_events"]} операций. Максимальная разница с сохранёнными доходностями exp35 — {trace["max_abs_return_difference"]:.3g}. Сделок без положительного объёма часового бара: {trace["trades_without_positive_bar_volume"]}. Это проверка имеющейся панели, а не доказательство исполнимости на бирже.')
    body += h('Изменение качества по эпохам')+fig('epochs.png','Каждые 5 эпох берётся top-16 по TRAIN. Это другой диагностический портфель, чем финальные 32 фактора после статистического допуска.')
    body += p('Рост IC замедляется после 15–20 эпох; поздние точки не показывают устойчивого дальнейшего улучшения. Это описательная диагностика одного прогона. Она не использовалась для остановки, выбора лучшей эпохи или подгонки по тесту. Пропуски Sharpe у отдельных точек означают невозможность ликвидации приостановленной позиции на границе блока, а не нулевую доходность.')
    body += h('Время, ресурсы и стоимость')
    body += p(f'30 эпох заняли {duration/3600:.2f} часа, с 35 разрешёнными CPU и 35 одновременными DAG. Модель — google/gemini-3-flash-preview. Оплаченные API-ответы: {cost["requests"]}; полный известный счёт — ${cost["billed_usd_known"]:.4f}. Учёт включает preflight, не включает аренду сервера и комиссии покупки кредитов. Отдельный postrun завершился позже эволюционного цикла.')
    body += p('Из 2317 сохранённых LLM-программ 17 имели синтаксическую ошибку (0,73%), 233 — ошибку исполнения (10,06%), 3 — нарушение контракта (0,13%), ещё 126 — только отказ по ресурсам (5,44%). Всего технически неуспешных: 379 (16,36%). Старый исполнитель терял подробный stderr, поэтому все 233 ошибки нельзя уверенно приписать качеству кода модели. Отсев по качеству сигнала и статистике к этому проценту не относится.')
    body += h('Материалы для проверки')+p('Числа, составы, код факторов, кривые, сделки и проверки приложены в evidence. Изменения кода описаны в техническом отчёте.')
    pages_results = save_report('results_for_colleagues','Результаты часовой эволюции: сравнение с исходными альфами',body)

    technical = p('Ревизия выявила ошибки исполнения и диагностики; они исправлены в отдельной копии. Исторический exp35 не перезапускался и не переписывался. Исправленный исполнитель проверен на фиксированном наборе формул, итоговый исторический портфель воспроизведён отдельно.')
    technical += h('Область изменений и сохранность результатов')
    technical += p('Рабочая копия на сервере: /home/kulichenko/rakhmankin/evolve_alpha_review_20260910. Исторические exp34 и exp35 сохранены. Код готовится относительно main 8fd5866819fc5b0d25e9bbe28b46a566f2c958ba в ветке fix/fast-hourly-audit-20260910 репозитория iani-kuli/evolve_alpha. src/gigaevo_core совпадает с main; доменные расширения находятся отдельно.')
    technical += table(['Область','Что изменено','Как проверено'],[
        ['Часовой контур','H=10, лаг исполнения 1 бар, ребаланс каждые 10 баров, 2458 баров/год; общая цель forward_return','Тесты горизонта, лага, годового масштаба; журнал сделок'],
        ['Данные и IC','Маска повреждённого VWAP; общая маска до Spearman ranking; запрет тестовой партиции в поиске','Тесты пропусков, блока, границ доступа'],
        ['B1','Подготовленные массивы; комиссия входа в MDD; лимиты текущего NAV; запрет фиктивного выхода при отсутствии open','Тесты комиссии, позиции через ночь, финального выхода'],
        ['Блоки и статистика','24 квартала поиска, 8 допуска; purge; HAC и FDR; фиксирование смеси до теста','Тесты полноты блоков и порядка доступа к тесту'],
        ['Параллельность','Панель кешируется внутри worker; передаются ссылки на контекст; каждому кандидату глубокая копия','80 задач, равенство хешей всех факторных матриц и всех метрик'],
        ['Таймауты','Одна попытка исполнения; убитый worker заменяется; очередь не зависает','Зависшая формула с внешним маркером выполняется ровно один раз'],
        ['Ошибки Python','Сохраняется stderr и категория ошибки, вместо пустого SubprocessError','NameError сохраняет имя отсутствующего оператора; следующий кандидат выполняется'],
        ['Монитор','Экспорт каждые 5 эпох, без feedback; ошибки симулятора учитываются отдельно','Неизменяемые checkpoint; тест ошибки ликвидации у кандидата и смеси'],
        ['Операторы','ABS и abs добавлены; сигнатуры helper перечислены как исчерпывающие; обязательны импорты','Тесты контракта и helper'],
        ['Запуск','Переносимые пути, отдельный номер/ledger, tmux, явная передача ресурсов, primary proxy, INFO и telemetry120','Dry-run, устаревшее окружение tmux, shell syntax и полный pytest'],
        ['Расходы','Фактический usage.cost, дедупликация, неполнота биллинга видна отдельно','Тесты учёта LLM; итоговый ledger exp35']])
    technical += h('Скорость после исправлений')
    technical += table(['Вариант','80 задач, сек.','Ускорение','Средние CPU','Пиковая память, GiB'],[[r['label'],f'{r["seconds"]:.2f}',f'{benchmark["baseline_seconds"]/r["seconds"]:.2f}×',num(r.get('mean_cpu_cores')),num(r.get('sampled_peak_rss_gb'))] for r in benchmark['runs']])
    technical += p('Набор: восемь заранее фиксированных исходных формул, каждая повторена десять раз; полное вычисление, prefix replay и validator. Все 80 результатов совпали по факторной матрице и всей карте метрик. Замер не делает LLM-запросов. Ускорение вычислителя нельзя переносить целиком на длительность эволюции: остаются сеть, генерация, отбор и тяжёлые формулы. Параллельно на сервере работали другие разрешённые задачи.')
    technical += p('metrics-interval=120 управляет периодической телеметрией; он не задаёт частоту эволюции или статистического допуска. Увеличение до 300/600 секунд уменьшит число служебных сборов, но сделает мониторинг менее оперативным. Пропорционального ускорения нет: основная экономия получена от исключения пересылки панели и повторных вычислений. В публикуемом профиле оставлено 120 секунд и INFO.')
    technical += h('Что именно исправлено при этой ревизии')
    technical += p('В исходном быстром пути таймаут мог приводить к скрытому повторному запуску той же формулы. Новый доменный executor вызывает worker один раз; время ожидания свободного worker отделено от бюджета формулы. Общий семафор формул и валидатора позволяет очереди продолжиться после уничтожения зависшего worker. Обычные исключения сохраняют stderr и не выводят здоровый worker из пула. Обратная пауза при пустой мутации перенесена из замороженного ядра в ObservedEvolutionEngine.')
    technical += p('Полный pytest сначала выявил восемь отсутствующих файлов в ревизионной копии: документы протокола, профиль wf_contour.env и пул alpha_150. Это ошибка переноса окружения, не восемь новых ошибок стратегии. Файлы восстановлены из репозитория, полный набор повторён. Неуспешные предварительные проверки не выдаются за успешный результат.')
    technical += p('Параметры числа worker, CPU, модели, лимитов и пути прокси теперь передаются в tmux явно через -e. Повторный вход в tmux внутри обвязки исключён. Это защищает новый запуск от старого окружения уже работающего сервера tmux; проверка воспроизводит такой сервер с намеренно другими значениями.')
    technical += p('Проверка GitHub Actions требовала устаревший флаг --block-consistency, удалённый из проекта в августе. Теперь CI проверяет актуальный --gates и подключение обычного и robust postrun. В компиляцию CI добавлен alpha_pipeline. Этот ремонт CI не меняет результаты симуляций.')
    technical += h('Статистическая строгость и ограничения')
    technical += p('Односторонние p-value вычисляются для знака, выбранного на IS: Newey–West на часовом IC с 50 лагами и на средних по сессиям с 5 лагами; используется большее значение. BH при q=0,10 считает все попытки поиска, а не только победителей; BY записывается как более консервативная диагностика. Требуются положительные IC как минимум в 5 из 8 кварталов, положительное среднее PnL и PnL минимум в половине блоков, устойчивость на 28 парах кварталов. Эти 28 перекрывающихся пар не являются 28 независимыми тестами или обучением CPCV.')
    technical += p('Пороги не пересматривались после нового сравнения. Достаточная мощность этих тестов на произвольном часовом факторе не доказана. Зависимость факторов и адаптивный поиск ограничивают буквальную интерпретацию BH как точной гарантии. Тест 2023–2024 повторно использовался исследователями ранее. Следующий независимый эксперимент требует заранее объявленного нового периода и зафиксированной схемы; результат этого отчёта не используется для открытия 2025+.')
    technical += p('Большая часть исключений на допуске связана с невозможностью закрыть приостановленную бумагу на конце квартала. Это консервативный фильтр исполнимости. Его ослабление изменит математическую задачу и потребует нового номера эксперимента; в данной ревизии оно не выполнялось. Нет строгой модели биржевого исполнения, а deep-copy и Python audit hook не являются защитной песочницей для недоверенного кода.')
    technical += h('Проверки и воспроизводимость')
    technical += table(['Проверка','Результат'],[['make lint','код возврата '+str(checks['lint']['exit_code'])],['make test',checks['test'].get('summary','код возврата '+str(checks['test']['exit_code']))],['80 задач фиксированного benchmark','все матрицы и метрики совпали'],['Исторические test returns exp35','max |Δ| = '+str(trace['max_abs_return_difference'])],['Часовых баров в воспроизведении',trace['test_bars']],['Доступ к 2025+','не выполнялся']])
    technical += p('Один новый запуск: scripts/run_parallel.sh --name expN. Выберите свободный номер. По умолчанию 30 эпох, 40 кандидатов на обновление, 35 worker/DAG, 8 GiB на формулу, 240 секунд чистого выполнения, INFO, telemetry120. ALPHA_EXECUTOR_WORKERS и ALPHA_CPU_LIST задаются до запуска; основной прокси находится в локальном .runtime/proxy_primary.json и не публикуется. OPENAI_API_KEY берётся из локального .env. Контроль состояния: scripts/status_parallel.py --exp N. Для проверки команды без API: scripts/run_parallel.sh --name expN --dry-run.')
    technical += p('Скрипт создаёт tmux и отдельный Redis с сохранением состояния. Разрыв SSH не завершает эволюцию. Автоматическое восстановление после падения самого сервера не обещается; запуск нового robust-эксперимента через этот wrapper не поддерживает --resume. Значения контракта и данные зафиксированы, существующие checkpoint не перезаписываются.')
    technical += p('Сравнение воспроизводят prepare_seed_comparison.py, robust_postrun.py, review_trade_trace.py и build_fast_hourly_review_reports.py. Первые два выполняют допуск только до фиксации состава; повторять postrun для новой настройки после просмотра теста запрещено протоколом. Отчётный скрипт читает сохранённые артефакты и ничего не отбирает. Исторические показатели exp35 относятся к версии до исправления таймаутов; подтверждена численная эквивалентность успешных вычислений, а не побитовое повторение случайной траектории эволюции.')
    pages_technical = save_report('technical_changes','Ревизия быстрой часовой эволюции: изменения и проверки',technical)
    (OUT/'README.md').write_text('# Часовая эволюция exp35\n\n'+conclusion+'\n\n'
        '- [Отчёт для коллег (PDF)](results_for_colleagues.pdf) · [HTML](results_for_colleagues.html)\n'
        '- [Технический отчёт (PDF)](technical_changes.pdf) · [HTML](technical_changes.html)\n'
        '- [Численные результаты и проверки](evidence/comparison.json)\n'
        '- [Исходные ряды капитала](evidence/test_equity.csv) · [просадки](evidence/test_drawdown.csv)\n\n'
        'Тест 2023–2024 ранее использовался в исследованиях; это отчётный тест, не нетронутый holdout. 2025+ не открывался.\n')
    manifest = {'results_pdf_pages':pages_results,'technical_pdf_pages':pages_technical,
                'conclusion':conclusion,'artifacts':{str(x.relative_to(OUT)):hashlib.sha256(x.read_bytes()).hexdigest() for x in OUT.rglob('*') if x.is_file() and x.name!='manifest.json'}}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    print('REPORTS_DONE',json.dumps({k:v for k,v in manifest.items() if k!='artifacts'},ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
