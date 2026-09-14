"""Render measured retrospective diagnostics and exact selected source into a report."""
from __future__ import annotations

import argparse
import base64
import collections
import hashlib
import html
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def read(path):
    return json.loads(Path(path).read_text())


def pct(value):
    return f'{value*100:+.2f}%'


def table(headers, rows):
    return '\n'.join(['| '+' | '.join(headers)+' |', '| '+' | '.join(['---']*len(headers))+' |']+
                     ['| '+' | '.join(map(str, row))+' |' for row in rows])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root, out = args.audit, args.output
    analysis = root/'analysis'
    # The narrative was reviewed against this snapshot, not arbitrary future reruns.
    expected='5310c3fc923fa53185f939b4d0b1888b38ee863a9321f8b84d4c39720d702a13'
    if hashlib.sha256((analysis/'comparison.json').read_bytes()).hexdigest()!=expected:
        raise ValueError('This narrative belongs to the reviewed 2026-09-14 snapshot; review its conclusions before rendering different results')
    protocol = read(root/'audit_input.json')
    comparison = read(analysis/'comparison.json')
    frozen = read(analysis/'controls_frozen.json')
    out.mkdir(parents=True, exist_ok=True)
    (out/'figures').mkdir(exist_ok=True)
    (out/'formulas').mkdir(exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10})
    sections = []
    def add(text): sections.append(text.strip())
    def figure(name, fig, caption):
        path = out/'figures'/f'{name}.png'
        for axis in fig.axes:
            if axis.get_yscale() != 'linear':
                axis.set_yscale('linear')
        fig.tight_layout(); fig.savefig(path, dpi=165, bbox_inches='tight'); plt.close(fig)
        add(f'![{caption}](figures/{name}.png)\n\n{caption}')
    add('# Аудит часовых альф: исполнение, утечки и устойчивость\n\n14 сентября 2026. Расчёт на Яне; исходные эксперименты сохранены. Все доходности ниже относятся к симуляции, комиссия включена. Данные 2025 года и позже не открывались.')
    add('## Основные результаты\n\n**Преимущество эволюции над исходным TRAIN Top‑32 не подтверждено.** В парных проверках при одинаковой книге и центрированном смешивании все 95% интервалы превышения включают ноль для средних блоков 5, 20 и 60 сессий. Например, exp36 epoch25 даёт на тесте +64.18% против +60.12% исходного Top‑32; разница среднего дневного дохода ×252 составляет +1.23 п.п., 95% интервал при блоке 20 сессий: [−13.91; +16.46] п.п. Это отсутствие достаточного доказательства улучшения, а не доказательство равенства стратегий.\n\n**32 формулы не означают 32 независимых источника сигнала.** Эффективное число направлений у пяти наборов составляет 2.72–3.32; первая компонента объясняет 52.3–58.9% дисперсии стандартизированных TRAIN-сигналов. В exp36 удаление одной из 32 формул снижает тестовую доходность с +64.18% до +34.81%. В exp38 наиболее чувствительная к удалению формула является исходным seed RSV200; всего в этом наборе 8 исходных формул из 22.\n\n**Издержки существенно меняют вывод.** При повышении комиссии с 3 до 10 б.п. тестовый PnL exp36 падает с +64.18% до +1.92%, exp39 с +43.25% до +0.21%, exp40 с +21.21% до −32.62%. Заём акций и проскальзывание в эти числа не включены.\n\n**Проверки исполнения и утечек дали разные результаты.** Сбой закрытия исправлен, exp39/40 завершены. Старые промпты содержали сведения о тесте, новые их исключают. Все 119 выбранных формул прошли проверки префиксов; три исходные формулы из 448 зависят от расширения списка входных акций. Полностью неприкосновенного исторического теста в этих экспериментах нет.')
    add('## Что именно сравниваем\n\nРезультат выше 700% найден в **exp36, эпоха 25: +719.5721% за весь период 2014–2024**, TRAIN Top‑32. Это не доходность за год и не результат только на тесте. Исторический тест 2023–2024 как продолжение счёта давал +64.92%. Exp34 относится к другой, длинной книге B1. У exp38 после допуска осталось 22 фактора, у exp39 11, у exp40 23; доводить их число до 32 по тесту нельзя. Exp40 добавлен как парный контроль двухчасового контура.')
    replay_path=root/'evidence/exp36_archived_blend_replay.json'
    if replay_path.exists():
        replay=read(replay_path)
        add(f'**Проверка воспроизводимости +719.57%.** Старый сохранённый смешанный сигнал в исправленном симуляторе воспроизвёл PnL {pct(replay["full_metrics"]["net_pnl"])} и тест {pct(replay["test_metrics"]["net_pnl"])}. Все {replay["n_bars"]} точек кривой совпали с архивом в пределах допуска; максимальная разница equity {replay["maximum_equity_difference"]:.2e}. Следовательно, исправление ликвидации не изменило этот старый непрерывный результат.\n\nПри новом вычислении тех же формул на Яне получено +708.32% за 2014–2024 и +64.18% за 2023–2024; именно этот пересчёт используется в основном аудите и тестах удаления. Первое расхождение кривой: 11 февраля 2015, 17:00. В сигнале за 16:00 формула `c6eed5ea-be9b-4d6c-bf7b-3acd71198308` дала SBERP 0.8212765957446808 вместо 0.8212765957446809, разница 1.11×10⁻¹⁶. После ранжирования почти равные значения ROSN/SBERP превратились в ничью: ранги 0.825 и 0.850 стали 0.8375. Это обнаруженная численная неустойчивость дискретного ранжирования; весь итоговый разрыв не раскладывался по отдельным эпизодам. Заменять новые сигналы старыми ради более красивого PnL в основном анализе нельзя. Для будущего протокола стоит заранее определить правило почти равных рангов и проверять устойчивость итоговых позиций к точности вычислений.')
    add(table(['Набор', 'Книга', 'Частота ребалансировки, баров', 'Факторов', 'Отбор'], [
        [name, arm['book'].upper(), arm['manifest']['rebalance_bars'], len(arm['keys']), arm['selection']]
        for name, arm in protocol['scenarios'].items()]))
    add(table(['Набор','Точное совпадение с исходными seed-формулами','Остальные выбранные формулы'],[
        [name,sum(k in set(protocol['seed_keys']) for k in arm['keys']),sum(k not in set(protocol['seed_keys']) for k in arm['keys'])]
        for name,arm in protocol['scenarios'].items()]))
    add('B1 держит до 10 длинных позиций, замена до одной за ребалансировку; действуют ограничения по капиталу и ликвидности. B2 строит длинную и короткую стороны по 3 имени с ограничением рыночной беты; для 10-барной версии n_drop=2 и rank_buffer=0, для 2-барной n_drop=1 и rank_buffer=2. Комиссия 3 базисных пункта с оборота. Затраты на заём акций не моделируются. Разные книги, эпохи, горизонты и критерии допуска не позволяют интерпретировать сравнение как чистый эффект выбора LLM.')
    add('## Исправление закрытия позиции\n\nЕсли позиции нет, закрывать нечего: денежный счёт и комиссия не меняются. Если позиция есть, но нет конечной положительной цены открытия, приказ закрытия не исполняется. Доступные для торговли позиции закрываются независимо; недоступная позиция, включая обязательство по шорту, остаётся в учёте. В режиме ликвидации проверка повторяется на каждом следующем предоставленном баре.\n\nРаньше попытка ликвидации такой позиции на последнем баре вызывала `ValueError: Block cannot liquidate a suspended B2 holding`, из-за чего отчёты exp39/40 не завершились. Теперь конечное состояние содержит остаток позиции, деньги, оценку капитала и `pending_exit_symbols`. Если календарь закончился, вывод явно сообщает, что ликвидация не завершена. Цена не выдумывается, остаток не списывается.\n\nАвтоматически продлевать TRAIN до появления котировки нельзя: это переносит будущую доходность через границу выборки. Для проверки ожидания интерфейс принимает заранее заданные бары расчёта и `liquidation_starts`. При обычной ребалансировке B2 прежнее правило сохраняется: при неторгуемой открытой позиции пересмотр книги откладывается до следующей плановой ребалансировки, чтобы не менять ограничения беты. Непрерывная кривая ниже не ликвидируется искусственно на границах лет.')
    add('## Информационные границы\n\n1. **Нарушение требования к тексту промпта подтверждено.** Старый `task_description.txt` включал полный manifest, даты 2023–2024, упоминание 2025+ и правила допуска. Для будущих контрактов введён разрешённый список TRAIN-параметров; закрытые даты и пороги исключены. Изменение закрытых дат и тестовых метрик в регрессионных тестах не меняет новый промпт. Это подтверждает наличие метаданных в старом промпте, но само по себе не доказывает передачу будущих доходностей модели.\n2. В конфигурациях реальных exp34/38/39/40 стоит `NullMemoryProvider`. Форматтер отдаёт только зарегистрированные метрики; добавленные тестовые показатели не попадают в текст. Отбор TRAIN Top‑32 не реагирует на подмену `test_sharpe`/`test_pnl`. В активном robust-контуре TRAIN-фитнес и допуск считают разные кварталы; полный состав сохраняется до чтения отчётной панели. Возобновление использует этот файл и проверяет хеш каждой формулы.\n3. Загрузчик в фазах evolution/admission блокирует чтение val/test ещё до обращения к parquet и удаляет будущие целевые столбцы. Это проверено на специально подставленных данных. Дополнительно ниже проверяется причинность самих сохранённых формул.\n4. **Нельзя утверждать, что во всём репозитории нет отбора по 2023–2024.** Например, старый `holdout26_b1_select_martin.py` ранжирует факторы по Martin на val 2023–2024 для другого разбиения. Он не является текущим robust-отбором, но 2023–2024 уже использовались исследователями. Выбор для разбора exp36 из-за +700% также сделан после просмотра результатов. Это ретроспективная диагностика, не новый подтверждающий тест.\n5. Проверка охватывает сохранённый код, контракты, конфигурации, метрики и воспроизведение. Полного независимого журнала всех HTTP-запросов к LLM нет; абсолютное отсутствие любого исторического канала утечки этим аудитом не доказано.')
    train = {p.stem: read(p) for p in (analysis/'train_rows').glob('*.json')}
    full = {p.stem: read(p) for p in (analysis/'full_rows').glob('*.json')}
    selected = set(k for arm in protocol['scenarios'].values() for k in arm['keys'])
    errors = [(k, v) for k,v in full.items() if v['status']!='computed']
    add('## Проверка формул и исходные контроли\n\nДля каждого фактора сравниваются все значения на TRAIN, вычисленные отдельно и при добавлении более поздней истории. Допуски: rtol=10⁻⁷, atol=10⁻⁹, NaN сопоставляется с NaN. Для выбранных факторов также проверяются префиксы до 2017 и до 2020 года. Это ловит зависимость прошлых сигналов от будущего входа; оно не проверяет достоверность исходных поставщиков котировок и историю всех пересмотров данных.')
    add(table(['Проверка', 'Число'], [
        ['Уникальных формул в протоколе', len(protocol['programs'])],
        ['TRAIN успешно вычислен', sum(r['status']=='computed' for r in train.values())],
        ['Полная история и причинность прошли', sum(r['status']=='computed' for r in full.values())],
        ['Уникальных выбранных формул', len(selected)],
        ['Из выбранных прошли полную проверку', sum(full.get(k,{}).get('status')=='computed' for k in selected)],
        ['Исходных seed-формул', len(protocol['seed_keys'])],
    ]))
    if errors:
        add(table(['Формула', 'Статус'], [[protocol['programs'][k]['id'], html.escape(r.get('error',''))] for k,r in errors]))
    diagnosis_path=root/'evidence/prefix_mismatch_diagnosis.json'
    if diagnosis_path.exists():
        diagnosis=read(diagnosis_path)
        add(f'Дополнительная диагностика: число акций во входной таблице увеличилось с {diagnosis["n_train_symbols"]} до {diagnosis["n_full_symbols"]}. Все исходные столбцы на пересечении старых строк совпали побитово. При повторном расчёте на полной истории с прежним набором акций расхождения у трёх исключённых формул исчезли. Значит, проблема связана с расширением состава таблицы, а не с изменением старых котировок. У Alpha62 сравнение NaN превращается в False/0 перед поперечным ранжированием; добавленные пустые столбцы могут менять ранг. Для остальных формул диагностикой установлена зависимость от набора столбцов, но конкретный путь численного усиления отдельно не доказан.')
        add(table(['ID исходной формулы','Изменённых ячеек до 2022, включая разогрев','Макс. |Δсигнала|','При прежнем составе акций'],[
            [x['id'],x['adding_history']['mismatches'],f'{x["adding_history"]["max_finite_abs_difference"]:.6g}',x['keeping_train_symbol_set']['mismatches']] for x in diagnosis['formulas']]))
    add(f'Контрольные TRAIN Top‑32 заморожены {frozen["created_at"]}, до нового чтения отчётных цен в этом расчёте. SHA256 входного протокола: `{frozen["input_sha256"]}`. Знаки определены по среднему IC на 24 TRAIN-кварталах. Критерий Top‑32: `100 × (mean(IC) − 0.5 × std(IC, ddof=1)) − 0.0025 × turnover_ann`; при равенстве используется SHA256 исходника. Ни знак, ни членство не выбирались по тестовой доходности.')
    add('Полный исходный пул должен содержать 448 формул. Если формула целиком не вычислилась или нарушила причинность, она не подменяется нулём. Тогда показывается отдельный **частичный** контроль R/448, а полный контроль признаётся недоступным. Внутренний пропуск у успешно вычисленного фактора, напротив, нейтрален при смешивании центрированных рангов. Критерии и размер пула зафиксированы в исходном протоколе.')
    add('## Доходности и сопоставимые контроли\n\nОсновной счёт непрерывен с 2014 по 2024 год. Значение за 2023–2024 рассчитано на том же счёте с перенесёнными позициями; оно отличается от запуска с нуля в 2023 году. PnL равен произведению `(1 + r_t)` минус один. Sharpe в таблице использует 2458 часовых баров в году. CAGR и PnL приводятся раздельно.')
    rows = []
    for name, r in comparison.items():
        if r['status']=='unavailable':
            rows.append([name, 'недоступно', '—', '—', '—', '—', '—']); continue
        fullcard = r['metrics']['full_2014_2024']; test = r['metrics']['reporting_2023_2024']
        rows.append([name, f'{r["actual"]}/{r["intended"]}'+(' частичный' if r['status']=='partial' else ''),
                     pct(fullcard['net_pnl']), pct(fullcard['cagr']),
                     f'{fullcard["sharpe"]:.3f}', f'{fullcard["max_drawdown"]*100:.2f}%', pct(test['net_pnl']),
                     f'{test["sharpe"]:.3f}', f'{test["max_drawdown"]*100:.2f}%'])
    add(table(['Портфель', 'Факторов', 'PnL 2014–24', 'CAGR 2014–24', 'Sharpe 2014–24', 'MDD 2014–24', 'PnL 2023–24', 'Sharpe 2023–24', 'MDD 2023–24'], rows))
    add('Во всех графиках этого отчёта вертикальная шкала линейная. Кривая капитала учитывает реинвестирование: PnL = 100 × (произведение (1 + r) − 1). Это отличается от арифметической суммы 100 × сумма r. Периоды риска и доходности явно разделены в таблице: например, для b1_10_seed_pool просадка за 2014–2024 равна 49.92%, за 2023–2024 — 26.91%.')
    add('Для сопоставления со старыми серверными отчётами отдельно приведён старт с нулевыми позициями в 2023 году и запрос закрытия на последнем баре. Для exp34 и exp38 он воспроизводит прежние +107.2608% и +51.4711%. У exp39/40 остаётся шорт POLY без доступного open в конце панели; это оценка капитала с обязательством, а не полностью реализованный денежный результат.')
    add(table(['Портфель','PnL теста с нуля','Sharpe','Незакрытых позиций'],[
        [name,pct(comparison[name]['standalone_test_with_exit']['net_pnl']),f'{comparison[name]["standalone_test_with_exit"]["sharpe"]:.3f}',comparison[name]['standalone_test_with_exit']['unresolved_exit_count']]
        for name in protocol['scenarios'] if comparison[name]['status']!='unavailable']))
    pd.DataFrame(rows, columns=['portfolio','coverage','pnl_2014_2024','cagr_2014_2024','sharpe_2014_2024','mdd_2014_2024','pnl_2023_2024','sharpe_2023_2024','mdd_2023_2024']).to_csv(out/'summary.csv',index=False)
    for name, arm in protocol['scenarios'].items():
        if comparison[name]['status']=='unavailable': continue
        family = f'{arm["book"]}_{arm["manifest"]["horizon_bars"]}'
        fig, axes = plt.subplots(2,1,figsize=(11,7),sharex=True)
        for key in [name, f'{family}_seed_top32', f'{family}_seed_pool']:
            r = comparison[key]
            if r['status']=='unavailable': continue
            curve = pd.read_csv(analysis/'arms'/key/'curves.csv',index_col=0,parse_dates=True)
            value = curve['equity']; pnl = r['metrics']['full_2014_2024']['net_pnl']
            label=f'{key} ({r["actual"]}/{r["intended"]}), PnL {pct(pnl)}'
            axes[0].plot(value.index,(value-1)*100,label=label,lw=1.3)
            axes[1].plot(value.index,(value/value.cummax().clip(lower=1)-1)*100,lw=1.1)
        axes[0].set(title=f'{name}: {arm["book"].upper()}, непрерывный счёт 2014–2024',ylabel='PnL, % начального капитала')
        axes[1].set(ylabel='Просадка, %')
        for ax in axes: ax.axvline(pd.Timestamp('2023-01-01'),color='grey',ls='--'); ax.grid(alpha=.2)
        axes[0].legend(fontsize=8)
        figure(name+'_equity',fig,f'{name}: историческое смешивание выбранного набора, центрированные ранги у исходных контролей, комиссия 3 б.п.; пунктир обозначает начало 2023 года.')
    names=[n for n in protocol['scenarios'] if comparison[n]['status']!='unavailable']
    if names:
        fig, ax=plt.subplots(figsize=(11,4))
        annual=np.array([[comparison[n]['annual'][str(y)]['net_pnl']*100 for y in range(2014,2025)] for n in names])
        im=ax.imshow(annual,aspect='auto',cmap='RdYlGn')
        ax.set(xticks=range(11),xticklabels=range(2014,2025),yticks=range(len(names)),yticklabels=[f'{n} {comparison[n]["book"].upper()}' for n in names],title='Годовая доходность непрерывного счёта, 2014–2024, %')
        for i in range(len(names)):
            for j in range(11):ax.text(j,i,f'{annual[i,j]:.0f}',ha='center',va='center',fontsize=8)
        fig.colorbar(im,ax=ax,label='PnL за год, %')
        figure('annual',fig,'Годы не являются независимыми повторениями эксперимента; таблица показывает устойчивость к историческим режимам без смены состава.')
    add('## Насколько результат зависит от одной альфы\n\nИз каждого уже выбранного набора поочерёдно удаляется ровно одна формула. Остальные сохраняют знаки и получают равные веса 1/(N−1); новый отбор не проводится. ΔPnL = PnL без формулы − PnL полного набора на 2023–2024. Отрицательная величина означает, что удаление ухудшило результат. Это чувствительность нелинейной книги, не аддитивный вклад в прибыль. По этим тестовым значениям не формируется новый портфель.\n\nДля проверки дублирования берётся ковариация центрированных сигналов на TRAIN, каждые 20 баров. Если C — корреляционная матрица и λ её собственные значения, эффективное число факторов равно `(sum λ)² / sum λ²`. Единица соответствует полному дублированию, N — некоррелированным сигналам одинакового масштаба. Доля первой главной компоненты равна λ_max/sum λ. Доля ковариации в дисперсии сигнала не является долей PnL.')
    concentration=[]
    for name in names:
        r=comparison[name]; redundancy=r['signal_redundancy']; loo=r['leave_one_out']
        worst=min(loo,key=lambda x:x['test_pnl_change']) if loo else None
        concentration.append([name,r['actual'],f'{redundancy["effective_factors"]:.2f}',
                              f'{redundancy["first_pc_fraction"]*100:.1f}%',
                              protocol['programs'][worst['sha256']]['id'] if worst else '—',
                              f'{worst["test_pnl_change"]*100:+.2f} п.п.' if worst else '—'])
        corr=np.array(redundancy['correlation']);fig,ax=plt.subplots(figsize=(7,6))
        im=ax.imshow(corr,vmin=-1,vmax=1,cmap='coolwarm');ax.set(title=f'{name}: корреляции сигналов на TRAIN',xlabel='Номер формулы в каталоге',ylabel='Номер формулы в каталоге')
        fig.colorbar(im,ax=ax);figure(name+'_correlation',fig,f'{name}: эффективное число {redundancy["effective_factors"]:.2f} из {r["actual"]}; первая компонента {redundancy["first_pc_fraction"]*100:.1f}%. Нумерация от нуля.')
        fig,ax=plt.subplots(figsize=(10,max(4,len(loo)*.22)))
        ordered=sorted(loo,key=lambda x:x['test_pnl_change'])
        values=np.array([x['test_pnl_change']*100 for x in ordered])
        ax.barh(range(len(ordered)),values,color=np.where(values<0,'#b44b43','#38785b'))
        ax.set(yticks=range(len(ordered)),yticklabels=[protocol['programs'][x['sha256']]['id'][:12] for x in ordered],xlabel='ΔPnL при удалении, процентные пункты',title=f'{name}, {r["book"].upper()}: удаление одной формулы, 2023–2024')
        ax.axvline(0,color='black',lw=.8);ax.grid(axis='x',alpha=.2)
        figure(name+'_leave_one_out',fig,f'{name}: максимальное ухудшение при удалении {values.min():.2f} п.п.; сортировка служит только отображению чувствительности, исходное членство и знаки сохранены.')
    add(table(['Набор','N','Эффективное N','Первая компонента','Наиболее чувствительное удаление','ΔPnL'],concentration))
    add('### Что делают наиболее чувствительные формулы\n\n**Exp34, `8a7014d6`.** Смешивает отклонения цены и её сглаженных версий от средних на 40/80/240 барах с весами 0.5/0.3/0.2, положение в диапазоне, относительный объём и 10-барное изменение цены. Затем применяет степень 0.8 с сохранением знака, вычитает оценённую рыночную компоненту и ранжирует. Удаление даёт −26.81 п.п. на тесте. Название mean reversion в комментарии коду само по себе не задаёт торговый знак; знак определяется фактической формулой.\n\n**Exp36 epoch25, `1dc5c11b-62f1-4179-97b8-b748f9dea02c`.** Четыре составляющих: отклонение от цены-якоря WMA(value,20)/WMA(volume,20), положение в 15-барном диапазоне, 10-барный наклон остаточной доходности и изменение цены за 10 баров. Они стандартизуются поперёк акций, проходят signed power 1.5, умножаются на фильтр связи абсолютной остаточной доходности с оборотом, корректируются на волатильность и асимметрию, затем ранг сглаживается на 5 барах. Удаление: −29.37 п.п. Это составная формула, поэтому тест её удаления не определяет вклад каждой внутренней составляющей.\n\n**Exp38, `fcf310d5`: исходная RSV200.** Точная формула: `(close − min(low,200)) / (max(high,200) − min(low,200) + 10⁻¹²)`. Чем ближе цена к верхней границе 200-барного диапазона, тем выше сигнал. Это уже имеющаяся seed-альфа, а не новое изобретение LLM. Удаление снижает PnL с +61.25% до +46.93%, то есть на 14.32 п.п.\n\n**Exp39, `a75b6df7`.** Из доходности вычитаются три компоненты, оценённые отдельными регрессиями на рынок, Brent и USD/RUB с лагом беты. Сигнал объединяется с разрывом цены, связью доходности и оборота, положением цены внутри бара и сглаживается. Отдельное вычитание трёх бет не тождественно одной совместной многомерной регрессии. Удаление: −4.27 п.п.\n\n**Exp40, `727d3adf`.** Складывает EMA остаточной доходности на 5 барах и отрицательное изменение доходности, умноженное на ранг волатильности. Результат масштабируется произведением рангов диапазона high−low и оборота, затем сглаживается EMA(10). Удаление: −9.00 п.п.\n\nЭто описание исходников, а не доказательство предложенной авторами кода экономической причинности. Полные формулы и их хеши находятся в каталоге ниже.')
    add('## Комиссии и статистическая устойчивость\n\nКомиссия повышается с 3 до 6 и 10 б.п. при неизменных формулах и параметрах книги. Это не полная модель рыночного воздействия: стоимость заимствования, спред, проскальзывание и доступность шортов требуют отдельной проверки.\n\nДля стационарного блочного бутстрэпа часовая доходность сначала складывается геометрически внутри торговой сессии. Делается 2000 повторов; длина последовательного блока геометрическая со средним 5, 20 или 60 сессий, начало равномерно, продолжение циклическое. Показаны процентильные 95% интервалы среднего дневного дохода ×252 и дневного Sharpe ×√252. Это другой масштаб Sharpe, чем часовая таблица. Одностороннее p получено на центрированном ряде для нулевого среднего.\n\nЭти интервалы и p **условны на уже выбранном портфеле**, без поправки на адаптивную эволюцию, выбор эксперимента и многократный просмотр теста. Они не дают вероятности того, что альфа не переобучена. PBO/DSR здесь не заявляются рассчитанными: нужен корректно определённый полный набор проверенных альтернатив и история поиска. Метод бутстрэпа: [Politis & Romano (1994)](https://users.ssc.wisc.edu/~behansen/718/Politis%20Romano.pdf). Проблема множественного поиска: [Bailey et al., The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf).')
    stressrows=[];bootrows=[]
    for name in names:
        r=comparison[name]
        stressrows.append([name]+[pct(r['cost_stress'][str(f)]['reporting_2023_2024']['net_pnl']) for f in (.0003,.0006,.001)])
        for row in r['bootstrap']['blocks']:
            ci=row['daily_sharpe_ci95'];mci=row['annual_mean_return_ci95']
            bootrows.append([name,r['bootstrap']['n_sessions'],row['mean_block_sessions'],
                             f'[{ci[0]:.2f}; {ci[1]:.2f}]',f'[{mci[0]*100:+.1f}%; {mci[1]*100:+.1f}%]',f'{row["one_sided_centered_mean_p"]:.4f}'])
    add(table(['Портфель','PnL теста, 3 б.п.','6 б.п.','10 б.п.'],stressrows))
    add(table(['Портфель','Сессий','Средний блок','95% CI дневного Sharpe','95% CI среднего ×252','p, без поправки на поиск'],bootrows))
    paired_path=analysis/'paired_controls.json'
    if paired_path.exists():
        add('Парное сравнение с исходными контролями использует центрированные ранги у ОБОИХ портфелей, одинаковую книгу и разность доходностей на одних и тех же сессиях. Блоки выбираются совместно, что сохраняет зависимость двух портфелей. Ниже интервал для среднего дневного превышения ×252 при среднем блоке 20 сессий; это не интервал разности геометрического PnL. Полные результаты для 5/20/60 сессий сохранены в `paired_controls.json`. Эта дополнительная ретроспективная диагностика условна на прежнем отборе и просмотренном тесте.')
        paired=[]
        for row in read(paired_path):
            block=next(b for b in row['bootstrap']['blocks'] if b['mean_block_sessions']==20)
            lo,hi=block['annual_mean_return_ci95']
            paired.append([row['portfolio'],row['control'],f'{row["annual_mean_difference"]*100:+.2f} п.п.',f'[{lo*100:+.2f}; {hi*100:+.2f}] п.п.',f'{block["one_sided_centered_mean_p"]:.4f}'])
        add(table(['Портфель','Контроль','Среднее превышение ×252','95% CI','p без поправки'],paired))
    if names:
        fig,ax=plt.subplots(figsize=(10,4))
        for name in names:ax.plot([3,6,10],[comparison[name]['cost_stress'][str(f)]['reporting_2023_2024']['net_pnl']*100 for f in (.0003,.0006,.001)],'-o',label=f'{name} {comparison[name]["book"].upper()}')
        ax.set(xlabel='Комиссия с оборота, б.п.',ylabel='PnL 2023–2024, %',title='Чувствительность фиксированных портфелей к комиссии');ax.axhline(0,color='grey');ax.grid(alpha=.2);ax.legend()
        figure('cost_stress',fig,'Меняется только ставка комиссии; параметры и формулы не оптимизируются под этот график.')
    add('## Смешивание рангов и исполнение\n\nВ старой серверной постобработке складываются нецентрированные процентильные ранги; индивидуальный NaN при наличии других сигналов превращается в нулевой вклад. В прежних локальных отчётах применялось центрирование `rank − 0.5`, а пропуск считался нейтральным. При одинаковой полноте наблюдений это эквивалентный сдвиг, но при разной полноте меняется порядок акций. Поэтому обе версии рассчитаны на одном и том же составе. Основной исторический вариант exp34/38/39/40 оставлен нецентрированным, exp36 epoch25 центрированным. Это различие нужно учитывать при сравнении с исходными контролями.')
    add(table(['Набор','Исторический PnL теста','Центрированный PnL теста','Сделок','Макс. ошибка баланса','Сделок без open'],[
        [n,pct(comparison[n]['metrics']['reporting_2023_2024']['net_pnl']),pct(comparison[n]['centered_metrics']['reporting_2023_2024']['net_pnl']),comparison[n]['trades'],f'{comparison[n]["max_ledger_error"]:.2e}',comparison[n]['unavailable_fills']] for n in names]))
    add('Проверка баланса выполняется на каждом баре: cash + сумма оценок позиций = equity. Для каждой записанной сделки отдельно проверяется наличие разрешённой цены открытия. Последняя оценка при приостановленных торгах остаётся оценкой учёта, а не гарантированной ценой выхода.')
    for name in ('exp39','exp40'):
        path=root/'postrun'/name/'test_result.json'
        if path.exists():
            result=read(path)
            add(f'**Возобновлённый {name}:** {result["selected"]} прежних факторов; тест с нуля и запросом закрытия: PnL {pct(result["metrics"]["net_pnl"])}, Sharpe {result["metrics"]["sharpe"]:.3f}. Остаток: '+json.dumps(result.get('terminal_states'),ensure_ascii=False)+'.')
        else:add(f'**Возобновлённый {name}:** результат отсутствует; проверять журнал, не считать завершённым.')
    add('## Каталог выбранных формул\n\nНиже сохранены точные идентификаторы, знаки, SHA256, поля входа и вызовы функций. Каждый исходник доступен отдельным файлом. Наличие helper-функции в тексте не доказывает её вклад в доходность; количественное влияние проверяется удалением целой формулы. Составы и знаки совпадают с исходным замороженным отбором.')
    catalog=[]
    for name,arm in protocol['scenarios'].items():
        rows=[]
        for j,key in enumerate(arm['keys']):
            program=protocol['programs'][key];code=program['code']
            assert hashlib.sha256(code.encode()).hexdigest()==key
            filename=f'{name}_{j:02d}_{key[:12]}.py'
            (out/'formulas'/filename).write_text(code)
            fields=sorted(set(re.findall(r'panel\[[\"\']([^\"\']+)[\"\']\]',code)))
            helpers=sorted(set(re.findall(r'\b([A-Z][A-Z_0-9]+)\s*\(',code)))
            row=dict(experiment=name,index=j,id=program['id'],sha256=key,sign=arm['signs'][key],fields=fields,helpers=helpers,file='formulas/'+filename)
            catalog.append(row)
            rows.append([j,f'[{program["id"]}](formulas/{filename})',row['sign'],', '.join(helpers)])
        add(f'### {name}\n\n'+table(['№','ID и исходник','Знак','Функции в коде'],rows))
    (out/'formula_catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2))
    add('## Какие выводы допустимы\n\nИсправлен конкретный сбой исполнения и отделены незакрытые позиции от завершённых сделок. Проверки границ подтверждают, что новый промпт исключает сведения о тесте, а текущие пути TRAIN-отбора не используют подставленные тестовые метрики. Исторические промпты и многократное использование 2023–2024 остаются ограничениями результатов.\n\nТаблицы и графики позволяют увидеть зависимость от конкретных формул, общность сигналов, влияние издержек и нестабильность по годам. Они не доказывают отсутствие переобучения. Следующий подтверждающий эксперимент должен заранее фиксировать генерацию, фильтры, правила смешивания, книгу, комиссии и критерий сравнения с исходным пулом, а оцениваться на действительно не использовавшемся периоде. В рамках этого аудита более поздние данные не открывались.')
    add('## Проверки реализации и материалы\n\nНа Яне успешно выполнены `make lint` и `make test`: **906 passed, 8 skipped**, 140.44 секунды на итоговый набор тестов. Тестируются ожидание доступного open, независимое закрытие остальных позиций, денежный баланс, перенос шортового обязательства, запрет выхода за календарь, отсутствие закрытых метаданных в новом промпте, блокировка чтения теста и возобновление прежнего отбора без повторного допуска. Отдельно на всех реальных сделках в аудите проверены open и бухгалтерское равенство.\n\n`comparison.json` содержит полные вычисленные метрики, bootstrap, корреляции и результаты удаления каждой формулы; `paired_controls.json` содержит парные сравнения; `formula_catalog.json` и каталог `formulas` содержат точные исходники; `evidence` хранит диагностические подтверждения и журнал тестов. Для воспроизведения отчёта сохранён архив входных результатов. Большие факторные матрицы остаются в изолированном каталоге аудита на Яне. Исправленный код расположен там же в отдельной рабочей копии, исторические каталоги экспериментов не переписаны.')
    (out/'REPORT_RU.md').write_text('\n\n'.join(sections)+'\n')
    # A standalone HTML document keeps figures available when the file is shared.
    body=[]
    for section in sections:
        lines=section.splitlines(); blocks=[]; in_table=False
        for line in lines:
            if line.startswith('|'):
                cells=[v.strip() for v in line.strip('|').split('|')]
                if all(v=='---' for v in cells):continue
                if not in_table:blocks.append('<table>');in_table=True
                blocks.append('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in cells)+'</tr>');continue
            if in_table:blocks.append('</table>');in_table=False
            match=re.fullmatch(r'!\[(.*?)\]\((.*?)\)',line)
            if match:
                encoded=base64.b64encode((out/match[2]).read_bytes()).decode()
                blocks.append(f'<img alt="{html.escape(match[1])}" src="data:image/png;base64,{encoded}">')
            elif line.startswith('#'):
                level=len(line)-len(line.lstrip('#'));blocks.append(f'<h{level}>'+inline(line[level:].strip())+f'</h{level}>')
            elif line:blocks.append('<p>'+inline(line)+'</p>')
        if in_table:blocks.append('</table>')
        body.extend(blocks)
    (out/'REPORT_RU.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Аудит часовых альф</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:1200px;margin:40px auto;padding:0 24px;color:#20303b}h1,h2,h3{line-height:1.2}h2{margin-top:44px}table{border-collapse:collapse;width:100%;font-size:13px;margin:20px 0}td{border-bottom:1px solid #ccd4d8;padding:8px;vertical-align:top}tr:first-child{font-weight:bold;background:#eaf0f4}img{max-width:100%;height:auto}code{background:#eef0f2;padding:1px 3px;overflow-wrap:anywhere}a{color:#145a91}p{overflow-wrap:anywhere}@media print{body{font-size:11px}h2{break-before:page}img{max-height:85vh}tr{break-inside:avoid}}</style>'+''.join(body)+'</html>')
    print(out/'REPORT_RU.html')


def inline(text):
    value=html.escape(str(text))
    value=re.sub(r'\[([^\]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',value)
    value=re.sub(r'`([^`]+)`',r'<code>\1</code>',value)
    return re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',value)


if __name__=='__main__':main()
