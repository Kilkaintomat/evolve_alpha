# Фактор `c0c257d3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic pricing data to compute microstructure and momentum
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    
    # Liquidity-adjusted momentum: capture structural trend strength
    # Using a 20-day horizon for trend
    ret = adj_c.pct_change(fill_method=None)
    mom = EMA(ret, 20)
    
    # Corwin-Schultz spread proxy: use high/low ratio for liquidity measure
    # Higher range relative to price often indicates wider spreads/higher risk
    spread = (h / l).rolling(5).mean()
    
    # Combine momentum with microstructure spread
    # We look for stocks where momentum is high but microstructure spread is narrowing
    # Normalizing via ZSCORE ensures cross-sectional tail information is retained
    signal = ZSCORE(mom) - ZSCORE(spread)
    
    # Apply EMA to smooth the signal and reduce turnover
    # This prevents the signal from reacting too sharply to daily microstructure noise
    smoothed_signal = EMA(signal, 10)
    
    # Final ranking for stable book construction
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6771 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7586 | она же до штрафа за оборот |
| `rank_ic` | +0.0276 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2353 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3944 | RankICIR на окне допуска |
| `sharpe_val` | +1.9573 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4455 | Calmar там же |
| `mdd_val` | +0.2758 | максимальная просадка там же |
| `b2_sharpe` | +2.7546 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5902 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1419 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.5908 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9876 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`9e59c094`; inspirations=`8fefb0b8`, `9f790892`

## Why this mutation
This model blends the liquidity-adjusted momentum framework of Parent 1 with the microstructure-anomaly-focused insights from Parent 2. By replacing the boolean logic with a continuous Corwin-Schultz spread proxy and integrating EMA smoothing, the mechanism becomes more robust to regime changes while maintaining a low-style-correlation profile.

## Insights used
- [mechanism_design][beneficial][high]
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced binary boolean output with a continuous spread-based indicator based on Corwin-Schultz microstructure logic.** — Boolean indicators often lead to high turnover and noise; continuous signals allow the ranking algorithm to better distinguish between the strength of different securities.
2. **Integrated EMA smoothing into the factor construction to dampen volatility and reduce signal turnover.** — High turnover (95.4 in parent 2) was a major drag on performance; applying EMA to the signal stabilizes the ranking and improves rank_icir.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c0c257d3` | 3 | evolved | +2.6771 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

