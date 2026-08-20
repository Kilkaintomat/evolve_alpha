# Фактор `d6905912` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum component: 60-day price change, liquidity-weighted to prioritize tradable liquid names
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Risk filter: Parkinson volatility (intraday price range) 
    # Used to penalize high-volatility, noisy stocks ('lottery' stocks) with non-linear scaling
    parkinson_vol = np.log(h / l)**2
    vol_penalty = SIGNEDPOWER(RANK(parkinson_vol), 1.5)
    
    # 3. Liquidity interaction: Relative turnover anomaly
    # Normalized by 60-day EMA of log-volume trend
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Microstructure: Overnight gap component for mean-reversion
    # Captures opening price discovery dynamics independent of momentum
    gap = (o / c.shift(1)) - 1.0

    # 5. Composite signal construction
    # Rank components individually for cross-sectional stability
    # Subtracting the non-linear volatility penalty and overnight gap for reversal
    raw_signal = RANK(mom) + RANK(norm_vol) - vol_penalty - RANK(gap)

    # 6. Smoothing: Apply 10-day decay to improve responsiveness and decrease decay horizon
    # This balances signal churn while allowing faster capture of market regime shifts
    final_factor = DECAYLINEAR(raw_signal, 10)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9522 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0746 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1791 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2936 | RankICIR на окне допуска |
| `sharpe_val` | +0.9883 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5313 | Calmar там же |
| `mdd_val` | +0.3149 | максимальная просадка там же |
| `b2_sharpe` | +0.2787 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0402 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1231 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.9758 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9761 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9960 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c03d8f02`; explore=`704d4035`; inspirations=`e2df3fed`, `a01281c7`

## Why this mutation
I addressed high signal churn and autocorrelation by replacing the 60-day EMA smoothing with a 10-day decay, improving responsiveness to new information. I also introduced an overnight gap reversal component and non-linear Parkinson volatility scaling to better capture tail-risk and microstructure dynamics.

## Insights used
- The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- Parkinson volatility ranking is currently subtracted linearly. Test non-linear scaling (e.g., SIGNEDPOWER) to see if volatility penalty captures tail-risk better than simple rank subtraction.
- The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.

## Concrete changes from the parent
1. **Replaced the brittle 60-day EMA smoothing with a 10-day DECAYLINEAR to improve information responsiveness.** — High autocorrelation indicates the signal is too sluggish; a shorter decay window allows the strategy to adapt to sudden price changes faster while still keeping turnover managed.
2. **Integrated an overnight gap reversal component using the opening return relative to the previous close.** — Overnight gaps often represent sentiment noise that reverses during the trading day; adding this as a ranked component decorrelates the signal from the pure 60-day momentum trend.
3. **Applied SIGNEDPOWER to the Parkinson volatility rank to non-linearly penalize tail-risk.** — High volatility names often exhibit extreme price ranges that warrant a steeper penalty than linear ranking; non-linear scaling allows for more aggressive filtering of lottery-type stocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d6905912` | 7 | evolved | +2.9522 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

