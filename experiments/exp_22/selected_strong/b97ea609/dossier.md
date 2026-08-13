# Фактор `b97ea609` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    daily_ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Normalized by rolling volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Lottery Effect Penalty: Recent max returns to filter volatile junk
    # High max returns often signal speculative bubbles/underperformance
    lottery_penalty = RANK(TS_MAX(daily_ret, 5))

    # 5. Non-linear Volatility-Volume interaction to diversify style
    # Interaction term creates a non-canonical anomaly
    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite construction: combine signals with dynamic filtering
    # Weight reduction on trend_signal to lower momentum correlation
    raw_signal = (0.3 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Faster decay window (EMA 8) to improve responsiveness,
    # which helps lower the autocorrelation of the final ranking.
    return RANK(EMA(raw_signal, 8))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5866 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6908 | она же до штрафа за оборот |
| `rank_ic` | +0.0369 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.9449 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0031 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3757 | RankICIR на окне допуска |
| `sharpe_val` | +1.9967 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5931 | Calmar там же |
| `mdd_val` | +0.2563 | максимальная просадка там же |
| `b2_sharpe` | +1.9889 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3618 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1103 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.6754 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9824 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c2f7eaca`; explore=`61ee87e7`; inspirations=`543b961d`, `427ad1e7`

## Why this mutation
I addressed the signal stagnation and high autocorrelation by replacing the static EMA(15) smoothing with a faster-decaying EMA(8) and incorporating a non-linear volatility-weighted volume component. This structure targets the high turnover regularizer penalty while diversifying away from the style-crowded momentum components as suggested by the high style_max_corr.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation][beneficial][high]: Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.
- [strategy_mutation][fragile][high]: Current signal is heavily dependent on momentum-style components (trend_signal). Introduce a non-linear interaction between volatility and volume (e.g., volume-volatility product) to create a genuinely new anomaly and reduce style correlation.

## Concrete changes from the parent
1. **Replaced static EMA smoothing with a faster-decaying EMA(8) and integrated a lottery-effect penalty based on recent maximum returns.** — This increases signal responsiveness and reduces autocorrelation while simultaneously filtering out volatile 'lottery' stocks that often underperform, directly addressing the negative Martin ratio.
2. **Introduced a non-linear volume-volatility interaction component to the composite signal.** — By interacting volume with volatility, we capture liquidity-based regimes rather than raw momentum, effectively diversifying the signal source and reducing style-max-corr.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

