# Фактор `4c8f9dec` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Factor: Decay-stabilized, volatility-weighted liquidity momentum.
    Mechanism: Combines 60-bar momentum and VWAP divergence, both smoothed with DECAYLINEAR
    to reduce turnover, then volatility-weighted to ensure robust contribution.
    """
    # Unstack data into wide format
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate raw components
    momentum = np.log(c / c.shift(60))
    divergence = (c - vwap) / vwap
    
    # Apply DECAYLINEAR to stabilize signal response (Reduces turnover)
    # Window 60 matches the horizon of the momentum calculation
    mom_decay = DECAYLINEAR(momentum, 60)
    div_decay = DECAYLINEAR(divergence, 60)
    
    # Calculate volatility weights to dampen noisy signals
    # Use 20-day trailing volatility as a proxy for signal reliability
    vol_mom = TS_STD(mom_decay, 20)
    vol_div = TS_STD(div_decay, 20)
    
    w_mom = 1.0 / (vol_mom + 1e-6)
    w_div = 1.0 / (vol_div + 1e-6)
    
    # Combine signals: momentum trend and mean-reversion of vwap divergence
    # Signals are rank-centralized and weighted by inverse volatility
    signal = (RANK(mom_decay) * w_mom) - (RANK(div_decay) * w_div)
    
    # Final cross-sectional normalization to maintain factor stability
    return ZSCORE(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0206 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0850 | она же до штрафа за оборот |
| `rank_ic` | -0.0134 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.0271 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2412 | RankICIR на окне допуска |
| `sharpe_val` | +0.0833 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2972 | Calmar там же |
| `mdd_val` | +0.4348 | максимальная просадка там же |
| `b2_sharpe` | -1.0557 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1614 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0776 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.2452 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9770 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9713 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`174630f9`; explore=`bc8dc20f`; inspirations=`8a49ffde`, `90b6f0ab`

## Why this mutation
I am applying a decay mechanism to the momentum and divergence components to reduce the excessive signal turnover (211.4) and improve fitness. By integrating a DECAYLINEAR operator and a volatility-weighted blend of signals, I aim to stabilize the ranking and improve the rank_icir_recency while preserving the strong information extraction observed in the parents.

## Insights used
- [strategy_mutation][harmful][high]: Signal turnover (211.4) is excessive, incurring heavy penalties. Reduce churn by applying a decay operator (e.g., DECAYLINEAR) to the momentum and divergence components to stabilize the ranking.
- [strategy_mutation][beneficial][high]: The divergence (c - vwap) / vwap is highly mean-reverting but high-frequency. Incorporate volume-weighting or turnover-relative scaling to better capture structural microstructure pressure instead of purely price-based residuals.
- [strategy_mutation][fragile][high]: Factor autocorrelation (0.479) is too low for a stable long-only book, leading to high transaction costs. Target an autocorrelation > 0.8 by blending the current signal with its own past values.

## Concrete changes from the parent
1. **Integrated DECAYLINEAR operators (window=60) on momentum and divergence components to slow down signal response.** — This reduces high-frequency noise and stabilizes the ranking, directly addressing the excessive turnover penalty which was the primary driver of poor fitness.
2. **Implemented volatility-based weight scaling using 1 / TS_STD for signal components.** — Volatility-based weighting prevents the most volatile (and potentially noisy) components of the factor from dominating the cross-sectional ranking, improving the stability of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c8f9dec` | 3 | evolved | -0.0206 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `174630f9` | 2 | evolved | -1.2094 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/174630f9.py
+++ child/4c8f9dec.py
@@ -1,22 +1,38 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-from helper import ZSCORE, EMA
+from helper import ZSCORE, RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and liquidity data for microstructure analysis
-    close = panel['close'].unstack('secid')
+    """
+    Factor: Decay-stabilized, volatility-weighted liquidity momentum.
+    Mechanism: Combines 60-bar momentum and VWAP divergence, both smoothed with DECAYLINEAR
+    to reduce turnover, then volatility-weighted to ensure robust contribution.
+    """
+    # Unstack data into wide format
+    c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
     
-    # Calculate the deviation of Close from VWAP (pressure indicator)
-    # A positive deviation suggests exhaustion, negative suggests buying pressure
-    # Use EMA to smooth the microstructure signal to reduce noise-induced churn
-    signal_raw = (close - vwap) / close
-    smoothed_signal = EMA(signal_raw, 10)
+    # Calculate raw components
+    momentum = np.log(c / c.shift(60))
+    divergence = (c - vwap) / vwap
     
-    # Condition the signal on turnover to capture liquidity-beta effects
-    # High-turnover names (higher liquidity) usually provide more reliable signals
-    # Normalize across the cross-section to maintain factor stability
-    factor = ZSCORE(smoothed_signal * EMA(turnover, 20))
+    # Apply DECAYLINEAR to stabilize signal response (Reduces turnover)
+    # Window 60 matches the horizon of the momentum calculation
+    mom_decay = DECAYLINEAR(momentum, 60)
+    div_decay = DECAYLINEAR(divergence, 60)
     
-    return factor+    # Calculate volatility weights to dampen noisy signals
+    # Use 20-day trailing volatility as a proxy for signal reliability
+    vol_mom = TS_STD(mom_decay, 20)
+    vol_div = TS_STD(div_decay, 20)
+    
+    w_mom = 1.0 / (vol_mom + 1e-6)
+    w_div = 1.0 / (vol_div + 1e-6)
+    
+    # Combine signals: momentum trend and mean-reversion of vwap divergence
+    # Signals are rank-centralized and weighted by inverse volatility
+    signal = (RANK(mom_decay) * w_mom) - (RANK(div_decay) * w_div)
+    
+    # Final cross-sectional normalization to maintain factor stability
+    return ZSCORE(signal)
```

