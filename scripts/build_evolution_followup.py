"""Reproducible linear charts, epoch diagnostics and matched robustness report."""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import io
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd


def read(path):
    return json.loads(Path(path).read_text())


def pct(x):
    return f'{100*x:+.2f}%'


def statistics(net):
    values = np.asarray(net, dtype=float)
    equity = np.r_[1., np.cumprod(1+values)]
    std = values.std(ddof=1)
    return dict(pnl=float(equity[-1]-1), arithmetic_sum=float(values.sum()),
                sharpe=float(values.mean()/std*np.sqrt(2458)) if std else None,
                mdd=float(-(equity/np.maximum.accumulate(equity)-1).min()),
                bars=len(values))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--epoch-study', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--robustness', type=Path, required=True)
    args = parser.parse_args()
    root, old, out = args.audit.resolve(), args.epoch_study.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for sub in ('figures', 'data'):
        (out/sub).mkdir(exist_ok=True)
    comp = read(root/'analysis/comparison.json')
    protocol = read(root/'audit_input.json')
    frozen = read(root/'analysis/controls_frozen.json')
    epoch = read(old/'comparison.json')
    method = read(old/'methodology.json')
    monitors = read(root/'epoch_monitors.json')
    robust = read(args.robustness/'comparison.json')
    for name, r in robust.items():
        expected = comp[name]['centered_metrics']['reporting_2023_2024']['net_pnl']
        actual = r['metrics']['reporting_2023_2024']['net_pnl']
        if not np.isclose(expected, actual, atol=1e-9, rtol=1e-9):
            raise ValueError(f'Centered replay does not match the original: {name}')
    sections, figures, verification = [], [], []
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                         'axes.spines.top':False, 'axes.spines.right':False})
    pdf = PdfPages(out/'ALL_LINEAR_CHARTS.pdf')

    def paragraph(text):
        sections.append('<p>'+text+'</p>')

    def title(text):
        sections.append('<h2>'+html.escape(text)+'</h2>')

    def table(headers, rows):
        sections.append('<div class="table"><table><thead><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+
                        '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+
                        '</tbody></table></div>')

    def savefig(name, fig, caption, inline=True):
        for ax in fig.axes:
            if ax.get_yscale() != 'linear':
                ax.set_yscale('linear')
            assert ax.get_yscale() == 'linear'
        fig.tight_layout(rect=(0, .045, 1, .96))
        fig.text(.02,.013,'Линейные оси. Комиссия включена; спред, проскальзывание и заём отдельно не моделировались.',fontsize=8,color='#526170')
        path = out/'figures'/f'{name}.png'
        fig.savefig(path,dpi=135,bbox_inches='tight')
        pdf.savefig(fig,bbox_inches='tight')
        plt.close(fig)
        figures.append(dict(name=name,caption=caption,all_y_axes_linear=True))
        if inline:
            sections.append('<figure><img src="figures/'+name+'.png"><figcaption>'+html.escape(caption)+'</figcaption></figure>')

    def curve_pair(name, data, labels, caption, period, book, inline=True):
        fig, axes = plt.subplots(2,1,figsize=(12,8),sharex=True)
        for key, label in labels.items():
            r = data[key]
            nav = (1+r).cumprod()
            compounded = 100*(nav-1)
            arithmetic = 100*r.cumsum()
            # Include the initial capital before the first (possibly fee-paying) bar.
            x = [pd.Timestamp(r.index[0])-pd.Timedelta(seconds=1), *r.index]
            axes[0].plot(x,[0.,*compounded],lw=1.2,label=f'{label}: PnL {compounded.iloc[-1]:+.2f}%')
            axes[1].plot(x,[0.,*arithmetic],lw=1.2,label=f'{label}: Σr {arithmetic.iloc[-1]:+.2f}%')
            verification.append(dict(figure=name,arm=key,period=period,book=book,**statistics(r)))
        axes[0].set_ylabel('Накопленный PnL, %\nс реинвестированием')
        axes[1].set_ylabel('Арифметическая сумма r, %\nдиагностика, не капитал счёта')
        for ax in axes:
            ax.axhline(0,color='grey',lw=.6);ax.grid(alpha=.2);ax.legend(fontsize=7.5,loc='best')
        fig.suptitle(f'{caption}\n{book} · {period}',fontsize=13)
        savefig(name,fig,caption,inline)

    title('Что выяснено')
    paragraph('<b>Стабильный прирост качества от увеличения числа эпох не установлен.</b> '
              'Уже рассчитанные срезы 5–35 эпох немонотонны. Преимущество финальных наборов над исходным Top‑32 '
              'не подтверждено парными интервалами. При комиссии 10 б.п. оба двухчасовых финальных набора '
              'уходят в минус; универсального преимущества по робастности нет.')
    paragraph('Здесь две разные серии: <b>аудит финальных наборов</b> с фактическими 11–32 формулами после прежнего отбора '
              'и <b>архивное сравнение эпох</b>, где на каждой эпохе ровно Top‑32 по TRAIN. '
              'Они не подменяют друг друга. Исторические тестовые периоды уже просматривались; все выводы ретроспективные.')

    title('Линейная шкала и арифметическое накопление — разные вещи')
    paragraph('Во всех рисунках линейная вертикальная шкала. Верхняя панель: '
              '<code>100 × (∏(1+rₜ) − 1)</code>, фактическая кривая симулированного счёта с реинвестированием. '
              'Нижняя: <code>100 × Σrₜ</code>, арифметическая сумма тех же часовых доходностей после комиссии. '
              'Нижняя панель убирает эффект перемножения, но не является новым бэктестом с фиксированным номиналом: '
              'исходные позиции, ограничения капитала и комиссии формировались в счёте с меняющимся капиталом. '
              'Геометрический рост капитала нельзя устранить простым переключением масштаба оси.')
    paragraph('Пример B1, исходные 445/448: +1671.15% за 2014–2024 = рост капитала в 17.71 раза, '
              'CAGR +29.65%, полная просадка 49.92%. На 2023 приходится +148.64%, на 2024 +6.37%. '
              'Это длинная книга, а не рыночно нейтральная доходность. Направления исходных факторов настроены на TRAIN, '
              'поэтому результат за всю историю включает обучение.')

    title('Почему меняется контроль между отчётами')
    control_rows, changes = [], {}
    for group, family in [('cost10h','b2_10'),('steps2h','b2_2')]:
        a = epoch['groups'][group]['arms']['seed_top32']['keys']
        b = frozen['controls'][family]['top32']
        signs = method['controls'][group]['signs']
        signchanges = sum(signs[k]!=frozen['controls'][family]['signs'][k] for k in signs)
        changes[family] = dict(old_top32=a,new_top32=b,overlap=len(set(a)&set(b)),
                               added=sorted(set(b)-set(a)),removed=sorted(set(a)-set(b)),sign_changes=signchanges)
        old_pnl=epoch['groups'][group]['scenarios']['continuous_2014']['cards']['seed_top32']['metrics']['net_pnl']
        new_pnl=comp[family+'_seed_top32']['metrics']['full_2014_2024']['net_pnl']
        control_rows.append([family,len(set(a)&set(b)),signchanges,pct(old_pnl),pct(new_pnl)])
    table(['Режим','Совпало из 32','Изменено знаков из 448','Старый Top‑32, 2014–24','Аудит Top‑32, 2014–24'],control_rows)
    paragraph('Для B2/2 изменились 8 формул. Каждая из восьми новых раньше исключалась с '
              '<code>Block cannot liquidate a suspended B2 holding</code>. Исправление позволило посчитать их TRAIN fitness, '
              'и они вытеснили восемь прежних кандидатов. Это изменение вычислимости и состава контроля, не результат эволюции. '
              'Для B2/10 состав совпал полностью. Все 448 направлений сохранились в обоих режимах.')
    paragraph('Сам частичный пул содержит те же 445 формул. Старый B2/2 даёт +326.61%, новый +327.71%. '
              'Различаются только пять часовых доходностей: с 6 августа 2024, 15:00 до 7 августа, 09:00. '
              'На первом спорном решении Alpha96 после пересчёта изменила ранг TRMK, что изменило также ранг SFIN. '
              'Смешанный score SFIN вырос с 0.1195786242 до 0.1196041604 и пересёк score SIBN 0.1195870254: '
              'третьим кандидатом на покупку стал SFIN вместо SIBN. Внутренний источник изменения вычисления Alpha96 '
              'пока не локализован. Это чувствительность пересчёта и дискретного отбора, не эффект эволюции. '
              'Порядок 445 формул и все знаки совпадают. В графиках эпох используется одна архивная версия контроля для всех эпох; '
              'в графиках текущего аудита — одна новая версия. При фиксированных сигналах, периоде, составе и исполнении '
              'исходный контроль не должен меняться от номера эпохи.')
    paragraph('По календарному времени меняется стоимость портфеля даже при неизменных формулах: поступают новые цены, '
              'меняются сигналы, позиции и доступные акции. Top‑32 обозначает 32 формулы, а не 32 постоянно удерживаемые акции. '
              'Между режимами B1, B2/10 и B2/2 меняются торговая книга, горизонт и иногда TRAIN-ранжирование.')

    title('Сравнение финальных наборов с одинаковыми контролями')
    summary = []
    for name, spec in protocol['scenarios'].items():
        family=f'{spec["book"]}_{spec["manifest"]["horizon_bars"]}'
        r=robust[name];m=r['metrics']['reporting_2023_2024']
        top=comp[family+'_seed_top32']['metrics']['reporting_2023_2024']
        pool=comp[family+'_seed_pool']['metrics']['reporting_2023_2024']
        summary.append([name,r['actual'],pct(m['net_pnl']),pct(top['net_pnl']),pct(pool['net_pnl']),
                        f'{100*(m["net_pnl"]-top["net_pnl"]):+.2f} п.п.'])
    table(['Набор','Формул','После эволюции','Исходный Top‑32','Пул 445/448','Разница с Top‑32'],summary)
    paragraph('2023–2024, продолжение счёта с 2014 года; все смешивания центрированы, комиссия 3 б.п. '
              'Разница накопленного PnL — описательная величина, не статистический тест. '
              'Составы после статистического допуска могут включать исходные формулы. '
              'Сравнение оценивает результат всего процесса генерации и отбора, не изолированный эффект LLM.')
    paired=read(root/'analysis/paired_controls.json')
    table(['Набор','Средняя дневная разница ×252','Парный 95% интервал, блок 20 сессий'],[
        [r['portfolio'],f'{100*r["annual_mean_difference"]:+.2f} п.п.',
         '['+'; '.join(f'{100*x:+.2f}' for x in r['bootstrap']['blocks'][1]['annual_mean_return_ci95'])+'] п.п.']
        for r in paired if r['control'].endswith('top32')])
    paragraph('Все интервалы включают ноль; при средних блоках 5 и 60 сессий вывод такой же. '
              'Это условные интервалы для уже выбранных наборов, без поправки на многократный поиск. '
              'Они не доказывают равенство, но не дают уверенно заявить преимущество эволюции.')

    title('Когда останавливать эволюцию')
    quality_rows=[]
    for number, record in monitors.items():
        frame=pd.read_csv(io.StringIO(record['quality_curve_csv']))
        frame['experiment']=int(number)
        frame.to_csv(out/'data'/f'exp{number}_monitor.csv',index=False)
        first,last=frame.iloc[0],frame.iloc[-1]
        quality_rows.append([number,int(first.epoch),int(last.epoch),f'{first.evolution_rank_ic:.4f} → {last.evolution_rank_ic:.4f}',
                             f'{first.admission_rank_ic:.4f} → {last.admission_rank_ic:.4f}'])
    table(['Exp','Первая эпоха','Последняя','TRAIN RankIC монитора','Admission RankIC монитора'],quality_rows)
    paragraph('RankIC — корреляция рангов сигнала и будущей целевой доходности. Это качество ранжирования, '
              'не доходность портфеля. Исторический монитор смотрел Top‑16, тогда как графики срезов ниже смотрят Top‑32. '
              'В части старых финансовых метрик монитора есть пропуски из-за ошибок ликвидации; пропуски не интерполированы '
              'и не превращены в нулевую доходность. Даже рост RankIC не гарантирует роста прибыли смеси.')
    paragraph('<b>Доказанного оптимального номера эпохи сейчас нет.</b> Например, exp39 с новым счётом в 2023: '
              '+50.97% на эпохе 5, −0.90% на 15, +84.64% на 25, +48.11% на 35. '
              'Exp40: +38.42% на 5, −1.81% на 30, +14.40% на 35. '
              'Максимум по просмотренному тесту нельзя превращать в правило остановки. '
              'У exp36 между 25 и 30 эпохами архивный TRAIN RankIC Top‑32 вырос с 0.05033 до 0.05432, '
              'а PnL 2023–2024 продолжения счёта упал с +64.92% до +36.33%.')
    archived_metrics=pd.read_csv(old/'metrics_all.csv')
    small=archived_metrics[(archived_metrics.group=='steps2h') & (archived_metrics.scenario=='fresh_2023')]
    table(['Эпоха','Exp39, новый счёт 2023–24','Exp40, новый счёт 2023–24','Исходный Top‑32','Пул 445/448'],[
        [e, f'{small.loc[small.arm==f"exp39_e{e:02}","pnl_pct"].iloc[0]:+.2f}%',
         f'{small.loc[small.arm==f"exp40_e{e:02}","pnl_pct"].iloc[0]:+.2f}%',
         '+41.27%', '+29.58%'] for e in range(5,36,5)])
    paragraph('Exp39 обгоняет этот архивный Top‑32 на 5 из 7 срезов, exp40 — на 0 из 7. '
              'У каждого из двух запусков улучшение от предыдущего среза есть лишь в 2 из 6 переходов. '
              'Это зависимые срезы двух траекторий, а не 14 независимых испытаний. '
              'TRAIN fitness Top‑32 при этом вырос у exp39 примерно с −0.151 до +0.397, '
              'у exp40 с −0.116 до +0.783. Оптимизируемый критерий улучшается, но прибыль не следует за ним монотонно.')
    paragraph('<b>Предлагаемое правило для следующего запуска:</b> сохранять исходный контроль как эпоху 0; '
              'проверять каждые 5 эпох фактический портфель после одинакового отбора; '
              'заранее задать минимальный практически полезный прирост и бюджет. '
              'Останавливать при отсутствии полезного улучшения на отдельном development-validation в двух последовательных проверках '
              '(10 эпох), возвращая последний улучшившийся сохранённый набор. Первая возможная остановка при проверках 5/10/15 — '
              'после 15-й эпохи. Это предложенный бюджетный регламент, не эмпирически установленный оптимум.')
    paragraph('Критерий должен оценивать портфель относительно исходного Top‑32: '
              '<code>dₑ,ₜ = rₑ,ₜ(net) − rTop32,ₜ(net)</code>. '
              'Например, заранее задать <code>Qₑ = median₍blocks₎(252 × mean(dₑ)) − λ × MAD₍blocks₎(252 × mean(dₑ))</code>, '
              'где MAD — медиана абсолютных отклонений, и требовать прирост Q больше фиксированного δ, '
              'допустимую просадку и сохранение результата при повышенной комиссии. λ, δ, комиссия и риск-лимит '
              'выбираются до проверки на финальном тесте. Условия <i>нет статистической значимости</i> и '
              '<i>доказано отсутствие полезного прироста</i> не эквивалентны; предложенная остановка ограничивает затраты на поиск.')
    paragraph('Development-validation при таком выборе становится частью настройки. Финальный тест нужен отдельно и '
              'не должен использоваться ни для остановки, ни для выбора признаков. Для проверки самого регламента нужны '
              'вложенные хронологические разбиения с повторным запуском генерации внутри обучающих частей и независимые повторения '
              'с разными случайными seed. Переразбиение уже сгенерированных на всей истории формул не создаёт чистую проверку процесса. '
              'В текущем мониторе <code>plateau_diagnostic</code> смотрит последние три среза и порог |ΔRankIC| &lt; 0.002, '
              'но явно возвращает <code>stops_evolution=False</code>: автоматической остановки он не делает.')
    paragraph('Методологические основания: <a href="https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html">'
              'разделение настройки и оценки</a>; <a href="https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf">'
              'Bailey и соавторы, вероятность переобучения бэктеста</a>. '
              'PBO/DSR для всей истории наших поисков здесь не рассчитаны: одного ряда победителя или семи срезов недостаточно '
              'для честной поправки на все опробованные варианты.')

    title('Робастность: одинаковые проверки исходного Top‑32 и эволюции')
    robustness_rows=[]
    for name,r in robust.items():
        loo=r['leave_one_out'];individual=[x['individual']['reporting_2023_2024']['net_pnl'] for x in loo]
        worst=min(x['test_pnl_change'] for x in loo)
        row=dict(arm=name,n=r['actual'],test_pnl=r['metrics']['reporting_2023_2024']['net_pnl'],
                 fee10_pnl=r['cost_stress']['0.001']['reporting_2023_2024']['net_pnl'],
                 individual_positive=sum(x>0 for x in individual),individual_median=float(np.median(individual)),
                 worst_removal_change=worst,effective_factors=r['signal_redundancy']['effective_factors'],
                 first_pc_fraction=r['signal_redundancy']['first_pc_fraction'])
        robustness_rows.append(row)
    pd.DataFrame(robustness_rows).to_csv(out/'data/robustness_summary.csv',index=False)
    table(['Набор','PnL 3 б.п.','PnL 10 б.п.','Положительных отдельных формул','Медиана отдельных PnL','Худшее удаление','Эффективных направлений'],[
        [r['arm'],pct(r['test_pnl']),pct(r['fee10_pnl']),f'{r["individual_positive"]}/{r["n"]}',pct(r['individual_median']),
         f'{100*r["worst_removal_change"]:+.2f} п.п.',f'{r["effective_factors"]:.2f}'] for r in robustness_rows])
    paragraph('Все числа PnL в этой таблице относятся к 2023–2024 как продолжению счёта. '
              'Каждая формула отдельно торгует в своей книге с тем же знаком и комиссией; удаление оставляет прочие знаки фиксированными '
              'и меняет равные веса на 1/(N−1). Эффективное число направлений посчитано по TRAIN-корреляции сигналов. '
              'Положительный результат отдельной формулы на одном просмотренном периоде не означает, что она робастна. '
              'Строки не являются независимыми испытаниями: формулы и портфели коррелируют.')
    paragraph('<b>Вывод из одинаковых проверок:</b> в B1 exp34 уступает исходному Top‑32 и при базовой комиссии '
              '(+150.20% против +162.93%), и при 10 б.п. (+133.80% против +153.07%); '
              'его худшее удаление одной формулы болезненнее (−34.01 против −26.92 п.п.). '
              'В B2/10 exp36 и exp38 дают при 10 б.п. лишь +1.92% и +7.69% против +9.76% исходного Top‑32. '
              'У exp36 худшее удаление стоит 29.37 п.п., у исходного Top‑32 — 10.65 п.п. '
              'Убедительного улучшения устойчивости в этих сравнениях не видно.')
    paragraph('В B2/2 exp39 сохраняет более высокий итог, чем исходный Top‑32, и при 3 б.п. '
              '(+49.25% против +20.57%), и при 10 б.п. (−2.36% против −24.13%). '
              'Но переход в убыток при большей комиссии не позволяет называть его экономически устойчивым. '
              'Exp40 при 10 б.п. даёт −32.77%. Эффективное число направлений у эволюционных наборов 2.72–3.32, '
              'у исходных Top‑32 — 2.62–2.82: десятки формул не превратились в десятки независимых сигналов.')
    paragraph('Для полного пула 445/448 имеются одинаковые проверки комиссий и временных периодов; '
              'удаление каждой из 445 формул и индивидуальные бэктесты всех 445 в этом дополнении не выполнялись. '
              'Подробное сравнение отдельных факторов сделано с исходным Top‑32. '
              'Это не позволяет объявить эволюционные формулы более робастными, чем каждая формула исходного пула.')
    paragraph('Не проверены систематически: небольшие изменения окон всех формул, задержка исполнения, реалистичный bid/ask, '
              'стоимость и доступность займа, другие рынки, новые независимые периоды и случайные повторения всей эволюции. '
              'Проверка причинности пройдена 119 выбранными формулами; это техническое необходимое условие, а не доказательство '
              'экономической устойчивости. Незакрытые позиции остаются оценёнными в капитале; доходность не вся реализована деньгами.')

    title('Графики текущего аудита: одинаковое смешивание и контроль')
    current_curves={name:pd.read_csv(root/'analysis/arms'/name/'curves.csv',index_col=0,parse_dates=True)['centered_net'] for name in comp}
    for name,spec in protocol['scenarios'].items():
        family=f'{spec["book"]}_{spec["manifest"]["horizon_bars"]}'
        keys=[name,family+'_seed_top32',family+'_seed_pool']
        labels={k:f'{k} ({comp[k]["actual"]}/{comp[k]["intended"]})' for k in keys}
        data=pd.DataFrame({k:current_curves[k] for k in keys})
        data.to_csv(out/'data'/f'{name}_centered_returns.csv')
        for span,part in [('2014–2024',data),('2023–2024, продолжение',data.loc['2023':'2024'])]:
            suffix='full' if span=='2014–2024' else 'test'
            curve_pair(f'audit_{name}_{suffix}',part,labels,f'{name}: эволюция и исходные контроли',span,spec['book'].upper())

    title('Стоимость и зависимость от одной формулы')
    families=[('b1_10',['exp34']),('b2_10',['exp36_epoch25','exp38']),('b2_2',['exp39','exp40'])]
    for family,evolved in families:
        fig,axes=plt.subplots(1,2,figsize=(12,5))
        names=evolved+[family+'_seed_top32',family+'_seed_pool']
        for name in names:
            r=robust.get(name,comp[name]);fees=[.0003,.0006,.001]
            axes[0].plot([x*10000 for x in fees],[100*r['cost_stress'][str(x)]['reporting_2023_2024']['net_pnl'] for x in fees],marker='o',label=name)
        boxes=[100*np.array([v['test_pnl_change'] for v in robust[n]['leave_one_out']]) for n in names[:-1]]
        axes[1].boxplot(boxes,tick_labels=names[:-1],showmeans=True)
        axes[1].tick_params(axis='x',rotation=20)
        axes[0].set(xlabel='Комиссия на сторону, б.п.',ylabel='PnL 2023–2024, %',title='Повторный бэктест при разных комиссиях')
        axes[1].set(ylabel='ΔPnL при удалении формулы, п.п.',title='Распределение чувствительности к одной формуле')
        for ax in axes:ax.axhline(0,color='grey',lw=.6);ax.grid(alpha=.2)
        axes[0].legend(fontsize=8)
        fig.suptitle(f'{family}: центрированные смеси, продолжение счёта')
        savefig('robustness_'+family,fig,'Составы не переотбираются по стресс-тесту или чувствительности.')

    title('Архивные эпохи: все портфели и все сценарии')
    paragraph('В следующих графиках архивные контроли остаются одинаковыми на каждой эпохе. '
              '«Старт 2023» означает настоящий новый счёт без прежних позиций, а не нормировку продолжения. '
              'Внутри отдельного бэктеста набор формул фиксирован; эпохи не являются торговыми датами.')
    all_epoch_rows=[]
    scenarios={'continuous_2014':'2014–2024, непрерывный счёт','fresh_2022':'2022–2024, новый счёт','fresh_2023':'2023–2024, новый счёт'}
    for group in ['cost10h','steps2h']:
        g=epoch['groups'][group]
        for scenario,period in scenarios.items():
            data=pd.read_csv(old/'data'/group/scenario/'returns_hourly.csv',index_col=0,parse_dates=True)
            data.to_csv(out/'data'/f'archive_{group}_{scenario}_returns.csv')
            for name,card in g['scenarios'][scenario]['cards'].items():
                actual=statistics(data[name]);expected=card['metrics']['net_pnl']
                assert np.isclose(actual['pnl'],expected,atol=1e-8,rtol=1e-8),(group,scenario,name)
                all_epoch_rows.append(dict(group=group,scenario=scenario,arm=name,**actual))
            if group=='steps2h':
                fig,axes=plt.subplots(2,1,figsize=(12,8),sharex=True)
                for number in [39,40]:
                    keys=[f'exp{number}_e{x:02}' for x in range(5,36,5)]
                    axes[0].plot(range(5,36,5),[statistics(data[k])['pnl']*100 for k in keys],marker='o',label=f'exp{number}, Top‑32')
                    axes[1].plot(range(5,36,5),[statistics(data[k])['arithmetic_sum']*100 for k in keys],marker='o',label=f'exp{number}, Top‑32')
                for control in ['seed_partial','seed_top32']:
                    s=statistics(data[control])
                    color = '#ba8c13' if control=='seed_partial' else '#248252'
                    label = 'Исходный пул 445/448' if control=='seed_partial' else 'Исходный Top‑32'
                    axes[0].axhline(s['pnl']*100,ls='--',color=color,label=f'{label}: {pct(s["pnl"])}')
                    axes[1].axhline(s['arithmetic_sum']*100,ls='--',color=color,label=f'{label}: Σr {pct(s["arithmetic_sum"])}')
                axes[0].set_ylabel('Итоговый PnL, %');axes[1].set(ylabel='Итоговая Σr, %',xlabel='Эпоха эволюции',xticks=range(5,36,5))
                for ax in axes:ax.legend(fontsize=8);ax.grid(alpha=.2);ax.axhline(0,color='grey',lw=.6)
                fig.suptitle(f'Эпохи 5–35 · B2/2 · {period}')
                savefig('epochs_'+scenario,fig,'Каждая точка — отдельный фиксированный Top‑32; линии контроля не меняются от эпохи.')
                for e in range(5,36,5):
                    keys=[f'exp39_e{e:02}',f'exp40_e{e:02}','seed_top32','seed_partial','IMOEX','RUONIA']
                    labels={k:(k+' (32)' if k.startswith('exp') else k+' (445/448)' if k=='seed_partial' else k) for k in keys if k in data}
                    curve_pair(f'epoch_{e:02}_{scenario}',data,labels,f'Top‑32 после {e} эпох',period,'B2/2',inline=False)
            else:
                keys=['exp36_e30','exp37_e30','exp38_e30','seed_top32','seed_partial','IMOEX','RUONIA']
                curve_pair('models30_'+scenario,data,{k:k for k in keys if k in data},'Разные модели: общий бюджет 30 эпох',period,'B2/10',inline=False)
                keys=['exp38_e30','exp38_e35','seed_top32','seed_partial','IMOEX','RUONIA']
                curve_pair('exp38_30_35_'+scenario,data,{k:k for k in keys if k in data},'Exp38: 30 и 35 эпох',period,'B2/10',inline=False)

    title('Монитор TRAIN/admission и смена состава')
    for number,record in monitors.items():
        data=pd.read_csv(io.StringIO(record['quality_curve_csv']))
        fig,axes=plt.subplots(1,2,figsize=(12,4.5))
        axes[0].plot(data.epoch,data.evolution_rank_ic,marker='o',label='TRAIN Top‑16')
        axes[0].plot(data.epoch,data.admission_rank_ic,marker='o',label='Admission Top‑16')
        axes[0].set(xlabel='Эпоха',ylabel='RankIC, не доходность');axes[0].legend()
        checkpoints=record['checkpoints'];x=[];means=[];retention=[];previous=None
        for c in checkpoints:
            programs=[p for p in c['programs'] if p.get('metrics',{}).get('is_valid',0)>0 and np.isfinite(p.get('metrics',{}).get('fitness',np.nan))]
            programs.sort(key=lambda p:(-p['metrics']['fitness'],p['id']))
            chosen=programs[:32];ids={p['id'] for p in chosen}
            x.append(c['metadata']['epoch']);means.append(np.mean([p['metrics']['fitness'] for p in chosen]))
            retention.append(len(ids & previous) if previous is not None else None);previous=ids
        axes[1].plot(x,means,marker='o');axes[1].set(xlabel='Эпоха',ylabel='Средний TRAIN fitness Top‑32 по ID')
        for ax in axes:ax.grid(alpha=.2)
        fig.suptitle(f'exp{number}: обучающая метрика и монитор проверки')
        savefig('monitor_exp'+number,fig,'Top‑16 монитора и Top‑32 архива — разные наборы; финансовые ошибки монитора не заменены нулями.')

    pd.DataFrame(all_epoch_rows).to_csv(out/'data/epoch_metrics_recomputed.csv',index=False)
    pd.DataFrame(verification).to_csv(out/'data/plotted_endpoints.csv',index=False)
    (out/'data/control_versions.json').write_text(json.dumps(changes,indent=2))
    (out/'data/matched_robustness.json').write_text(json.dumps(robust,ensure_ascii=False,indent=2))
    shutil.copy2(root/'epoch_monitors.json',out/'data/epoch_monitors.json')
    shutil.copy2(old/'selection_top32.csv',out/'data/archive_selection_top32.csv')
    shutil.copy2(old/'methodology.json',out/'data/archive_methodology.json')
    for evidence in ('control_top32_changes.json','pool_version_diagnosis.json','pool_bar_old.npz','pool_bar_new.npz'):
        shutil.copy2(root/'evidence'/evidence,out/'data'/evidence)
    title('Полный атлас и воспроизводимость')
    paragraph('<a href="ALL_LINEAR_CHARTS.pdf">Все новые графики в одном PDF</a>. '
              'Все календарные кривые представлены в двух вариантах; дополнительные графики каждого из семи срезов '
              'и трёх стартов находятся ниже. Исходные числа и проверки концов кривых сохранены в data. '
              'Обновлённый первоначальный аудит: <a href="full_audit/REPORT_RU.html">17 исходных рисунков и полная статистика</a>. '
              'Там также явно разделены риск за 2014–2024 и риск за 2023–2024.')
    for f in figures:
        if f['name'].startswith(('epoch_','models30_','exp38_30_35_')):
            sections.append('<details><summary>'+html.escape(f['name'])+'</summary><figure><img src="figures/'+f['name']+'.png">'+
                            '<figcaption>'+html.escape(f['caption'])+'</figcaption></figure></details>')
    pdf.close()
    body='\n'.join(sections)
    for f in figures:
        source='figures/'+f['name']+'.png'
        data=base64.b64encode((out/source).read_bytes()).decode()
        body=body.replace('src="'+source+'"','src="data:image/png;base64,'+data+'"')
    document='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Эволюция: линейные графики и робастность</title>
<style>body{font:17px/1.6 system-ui,sans-serif;max-width:1180px;margin:32px auto;padding:0 20px;color:#183047}h1,h2{line-height:1.2}h2{margin-top:42px}img{width:100%;height:auto}figure{margin:28px 0}figcaption{color:#536574;font-size:14px}table{border-collapse:collapse;font-size:14px;white-space:nowrap}th,td{padding:9px;border-bottom:1px solid #dce3ea;text-align:left}.table{overflow:auto}th{background:#eef3f7}code{background:#eef3f7;padding:2px 4px}details{margin:12px 0}a{color:#126bc1}</style>
<h1>Эволюция: что улучшается, когда останавливаться и насколько устойчив результат</h1>
<p>Дополнение к аудиту 14 сентября 2026. Новых вызовов LLM нет. Эволюции не изменялись. Все показатели относятся к симуляции.</p>'''+body+'</html>'
    (out/'REPORT_RU.html').write_text(document)
    (out/'verification.json').write_text(json.dumps(dict(figures=len(figures),all_y_axes_linear=True,
        centered_replays_match=True,plotted_series=len(verification),epoch_metric_rows=len(all_epoch_rows),
        test_2025_opened=False,new_llm_calls=0,figures_manifest=figures),ensure_ascii=False,indent=2))
    hashes={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file() and p.name!='SHA256SUMS.json'}
    (out/'SHA256SUMS.json').write_text(json.dumps(hashes,indent=2))
    print(json.dumps(dict(output=str(out),figures=len(figures),verified_series=len(verification)),ensure_ascii=False))


if __name__=='__main__':
    main()
