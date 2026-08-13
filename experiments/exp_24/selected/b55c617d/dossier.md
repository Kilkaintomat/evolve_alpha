# Фактор `b55c617d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, SMA_CN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and turnover ratios to build a liquidity-aware factor
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 20-day momentum (log return-like proxy) for trend identification
    # Using SMA_CN ensures stability against daily noise as requested by fragility insights
    momentum = SMA_CN(c / SHIFT(c, 20) - 1.0, 20, 1)
    
    # Calculate rolling volatility to normalize the momentum signal
    # This penalizes high-volatility periods that lead to poor Martin ratios
    vol = SMA_CN(TS_STD(c.pct_change(fill_method=None), 20), 20, 1)
    
    # Scale momentum by volatility to flatten the signal
    risk_adj_momentum = momentum / (vol + 1e-6)
    
    # Apply a liquidity filter: invert turnover to prioritize stable, liquid names
    # This mitigates the impact of high-turnover noise observed in previous iterations
    liquidity_weight = 1.0 / (SMA_CN(turnover, 20, 1) + 1e-6)
    
    # Final cross-sectional ranking to produce the alpha factor
    # Rank ensures neutral and stable exposure across the cross-section
    return RANK(risk_adj_momentum * liquidity_weight)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6835 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7275 | она же до штрафа за оборот |
| `rank_ic` | +0.0261 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9803 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2572 | RankICIR на окне допуска |
| `sharpe_val` | +0.9565 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1703 | Calmar там же |
| `mdd_val` | +0.3007 | максимальная просадка там же |
| `b2_sharpe` | +2.4015 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3574 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0578 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.5959 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9945 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9739acdd`; explore=`a9937ecd`; inspirations=`387ab1af`, `cb295ab5`

## Why this mutation
I am synthesizing the stable structural framework of price-volume interplay with a cross-sectional liquidity filter to address the high-turnover/high-overlap issues of the parents. By combining a volatility-normalized momentum signal with a liquidity-based weight, I aim to improve the signal-to-noise ratio and reduce reliance on fragile daily price flips.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on raw price series c. Incorporate liquidity-sensitive metrics like Amihud or turnover ratios to better filter for price impact, as style_max_corr is high (0.829).
- [strategy_mutation][fragile][medium]: The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.
- [noise_reduction][fragile][medium]: The ternary _ite function using pct_change is extremely sensitive to daily noise. Use SMA_CN on the volatility component to stabilize the regime switching input.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted momentum signal by scaling price-based returns with the inverse of the turnover ratio.** — This stabilizes the signal by reducing the weight of illiquid, high-impact stocks, directly addressing style overlap and improving the robustness of the ranking.
2. **Incorporated volatility normalization using a rolling standard deviation to scale the momentum component.** — This penalizes high-volatility, lower-quality price moves which contributed to the previous poor Martin ratio performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b55c617d` | 2 | evolved | +2.6835 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9739acdd.py
+++ child/b55c617d.py
@@ -1,12 +1,27 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import RANK, TS_STD, SMA_CN, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extract close prices and turnover ratios to build a liquidity-aware factor
+    c = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate 20-day momentum (log return-like proxy) for trend identification
+    # Using SMA_CN ensures stability against daily noise as requested by fragility insights
+    momentum = SMA_CN(c / SHIFT(c, 20) - 1.0, 20, 1)
+    
+    # Calculate rolling volatility to normalize the momentum signal
+    # This penalizes high-volatility periods that lead to poor Martin ratios
+    vol = SMA_CN(TS_STD(c.pct_change(fill_method=None), 20), 20, 1)
+    
+    # Scale momentum by volatility to flatten the signal
+    risk_adj_momentum = momentum / (vol + 1e-6)
+    
+    # Apply a liquidity filter: invert turnover to prioritize stable, liquid names
+    # This mitigates the impact of high-turnover noise observed in previous iterations
+    liquidity_weight = 1.0 / (SMA_CN(turnover, 20, 1) + 1e-6)
+    
+    # Final cross-sectional ranking to produce the alpha factor
+    # Rank ensures neutral and stable exposure across the cross-section
+    return RANK(risk_adj_momentum * liquidity_weight)
```

