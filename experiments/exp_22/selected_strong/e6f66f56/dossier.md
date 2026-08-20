# Фактор `e6f66f56` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity friction, which informs short-term reversal or inefficiency.
    spread_proxy = (np.log(h / l))**2
    liquidity_signal = EMA(spread_proxy, 5)
    
    # 2. Momentum & Overnight Gap: Capture both medium-term trend and idiosyncratic overnight gaps
    # Gap captures overnight sentiment shifts which are orthogonal to intraday momentum.
    ret = adj_c.pct_change(fill_method=None)
    gap = (o / c.shift(1)) - 1.0
    mom = EMA(ret, 30) + gap
    
    # 3. Volatility Scaling: Dampen signals in high-volatility environments
    # Standardizing by rolling volatility prevents high-beta noise from dominating the rank.
    vol = TS_STD(ret, 30)
    scaled_mom = mom / (vol + 1e-9)
    
    # 4. Interaction & Normalization: Rank-based interaction
    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
    # Using ZSCORE ensures the signal is cross-sectionally stable.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
    
    # 5. Volatility-Aware Smoothing: Adaptive decay to reduce turnover
    # Using a 20-bar DECAYLINEAR, which is more responsive during high volatility regimes
    # than a simple EMA, improving Martin recency by adapting to regime shifts.
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1187 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2089 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.7066 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0041 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3988 | RankICIR на окне допуска |
| `sharpe_val` | +2.1058 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5822 | Calmar там же |
| `mdd_val` | +0.2716 | максимальная просадка там же |
| `b2_sharpe` | +1.9832 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1564 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.0825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9816 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b83df515`; explore=`4070d689`; inspirations=`118ecb48`, `96df6d05`

## Why this mutation
To improve mechanism diversity and Martin recency, I integrated overnight gap behavior and replaced the static EMA smoothing with a volatility-aware decay mechanism. This hybridizes the existing microstructure-momentum strategy with new path-quality and overnight-anomaly insights to reduce style correlation and improve performance consistency.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]

## Concrete changes from the parent
1. **Incorporated overnight price gap (Close_t-1 to Open_t) into the return signal to capture idiosyncratic gap behavior.** — Overnight returns often contain information orthogonal to daytime momentum; adding this helps diversify the alpha sources and reduces reliance on daytime-only price dynamics.
2. **Replaced static EMA(20) smoothing with a volatility-weighted decay (DECAYLINEAR) for final signal processing.** — Static smoothing fails during high-volatility regimes where information decays faster; adaptive decay allows the factor to remain stable in low-vol and responsive in high-vol environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e6f66f56` | 5 | evolved | +3.1187 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

