# Фактор `5c6554cc` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: 126-day momentum dampened by Parkinson volatility
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(126)) / (c.shift(126).replace(0, np.nan))
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Overnight sentiment: gap return as a signal of overnight microstructure friction
    # RANKed to normalize against cross-sectional outliers.
    gap = RANK((o / prev_c) - 1.0)

    # 3. Liquidity/Volume conviction:
    # Using EMA volatility of log-volume to dampen signal churn.
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)

    # 4. Composite Signal:
    # Combination of trend persistence, overnight gaps, and volume conviction.
    # Using RANK before combination ensures bounded signal distribution for additive interaction.
    raw_signal = RANK(trend_quality) + gap + RANK(rel_vol)

    # 5. Final smoothing:
    # Applying DECAYLINEAR to enforce signal persistence and minimize daily churn.
    # Window reduced from 30 to 20 to improve signal responsiveness.
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3931 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4713 | она же до штрафа за оборот |
| `rank_ic` | +0.0347 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2515 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2653 | RankICIR на окне допуска |
| `sharpe_val` | +1.7488 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3256 | Calmar там же |
| `mdd_val` | +0.2678 | максимальная просадка там же |
| `b2_sharpe` | +1.6475 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2648 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1035 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.2944 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9863 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9923 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ed89bdaa`; explore=`c9c913b3`; inspirations=`37ddcecd`, `94dd670d`

## Why this mutation
I am introducing a path-quality metric based on Parkinson volatility and adjusting the signal smoothing to balance responsiveness versus turnover regularizer costs. This addresses the identified fragility in recent momentum-heavy approaches by shifting mechanism focus toward microstructure-informed trend conviction.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced pure 126-day price momentum with a volatility-dampened trend quality metric.** — Pure price momentum is a saturated family. Dampening the trend by Parkinson volatility (high/low range) captures 'trend quality'—how much of the move is noise-free—improving robustness against regime-specific noise.
2. **Adjusted the DECAYLINEAR smoothing window from 30 to 20.** — An autocorrelation of 0.993 is too rigid, limiting responsiveness and IC decay. Reducing the window promotes slightly higher signal turnover in exchange for better IC retrieval as suggested by the plateauing fitness metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5c6554cc` | 8 | evolved | +3.3931 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

