"""Readable reports using the captured Paris Alpha metric implementations."""
import math
import pandas as pd
from .cli import write_json


def daily_performance(result,output,spec):
    from backtest_functions import performance_reporter as reporter
    import config
    import matplotlib.pyplot as plt
    functions={'cagr':reporter.calculate_portfolio_cagr,'max_drawdown':reporter.calculate_portfolio_max_drawdown,
               'calmar':reporter.calculate_calmar_ratio,'sharpe_excess_ruonia':reporter.calculate_sharpe_ratio,
               'alpha_annual_vs_ruonia':reporter.calculate_alpha,'beta_vs_mcftrr':reporter.calculate_beta}
    metrics={}
    for name,fn in functions.items():
        value=float(fn(result));metrics[name]=value if math.isfinite(value) else None
    metrics.update(initial_capital=float(config.INITIAL_CAPITAL),final_capital=float(result.capital_end.iloc[-1]),
                   final_portfolio_value=float(result.portfolio_value.iloc[-1]),
                   capital_return=float(result.capital_end.iloc[-1]/config.INITIAL_CAPITAL-1),
                   commission_total=float(result.daily_commission.sum()),
                   first_date=str(result.date.min()),last_date=str(result.date.max()),rows=len(result),
                   evaluator='captured Paris Alpha daily portfolio',strategy_type=spec['strategy_type'],
                   variant=spec['config'].get('variant_id',spec['strategy_id']),
                   metric_implementation='backtests/paris-alpha/reference/backtest_functions/performance_reporter.py',
                   missing_metric_policy='non-finite values saved as null',
                   sample_warning='small development run; not independent strategy validation')
    write_json(output/'performance.json',metrics)
    curve=pd.to_numeric(result.portfolio_value)
    fig,(ax,dd)=plt.subplots(2,1,figsize=(10,6),sharex=True,gridspec_kw={'height_ratios':[2,1]})
    ax.plot(result.date,curve,label='Portfolio value');ax.set_ylabel('RUB');ax.legend();ax.grid(alpha=.2)
    dd.fill_between(pd.to_datetime(result.date),100*(curve/curve.cummax()-1),0,alpha=.5)
    dd.set_ylabel('Drawdown, %');dd.grid(alpha=.2);fig.autofmt_xdate();fig.tight_layout()
    fig.savefig(output/'performance.png',dpi=140);plt.close(fig)
    lines=[f"# Performance: {metrics['variant']}",'',f"Strategy: `{spec['strategy_type']}`. Evaluator: original Paris Alpha portfolio.",'',
           f"Период результата: {metrics['first_date']} — {metrics['last_date']}; {len(result)} строк.",
           'Это малый development-прогон, не доказательство доходности и не независимый holdout.','',
           '| Метрика | Значение |','|---|---:|']
    for name in functions:
        value=metrics[name];lines.append(f'| {name} | '+('N/A' if value is None else f'{value:.6f}')+' |')
    lines += [f"| capital_return | {metrics['capital_return']:.6f} |",
              f"| final_capital RUB | {metrics['final_capital']:.2f} |",
              f"| final_portfolio_value RUB | {metrics['final_portfolio_value']:.2f} |",
              f"| commission_total RUB | {metrics['commission_total']:.2f} |",'',
              'CAGR/drawdown/Calmar используют portfolio_value; capital_return — capital_end / INITIAL_CAPITAL − 1.',
              'Sharpe/alpha считаются исходными функциями относительно RUONIA. Поле imoex_value в evaluator загружено из MCFTRR.',
              'Полный исходный performance report и income breakdown сохранены в run.log.','',
              '![Performance](performance.png)','',
              '[Метрики](performance.json) · [Manifest](manifest.json) · [Все trials](optimization.json) · [Portfolio](portfolio.csv)',
              '', 'WF100/step30/performance50, signal lag и бухгалтерия исполнения сохранены.',
              'Entry-фильтр кандидата не переоптимизирует исходный WF под себя. Его фиксированные параметры — часть request.json.',
              'Исходные price repair и выравнивание макрорядов не исправлялись этим демо; PIT-проверка отдельно.']
    (output/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return metrics
