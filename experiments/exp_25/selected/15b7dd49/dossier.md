# Фактор `15b7dd49` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Amihud Illiquidity Proxy: captures price impact per unit of ruble turnover
    # A higher value indicates lower liquidity and potentially higher risk premia
    amihud = np.abs(ret) / (value + 1e-9)
    
    # 2. Smooth the illiquidity metric over 20 days to filter out idiosyncratic spikes
    # Rolling mean provides a stable baseline for liquidity-risk assessment
    smooth_amihud = TS_MEAN(amihud, 20)
    
    # 3. Incorporate price relative to 20-day mean to capture mean-reversion
    # This balances liquidity risk with short-term price exhaustion signals
    price_dev = (close / TS_MEAN(close, 20)) - 1.0
    
    # 4. Construct composite signal: liquidity-risk adjusted price momentum
    # We subtract normalized illiquidity from the trend to favor liquid, trending names
    # and filter out illiquid stocks that may be prone to excessive slippage costs
    raw_signal = price_dev - ZSCORE(smooth_amihud)
    
    # 5. Final RANK cross-sectional transformation for a clean, stable book
    # ZSCORE normalization is applied beforehand to maintain cross-sectional dispersion
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2474 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3882 | она же до штрафа за оборот |
| `rank_ic` | +0.0072 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7880 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0094 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2190 | RankICIR на окне допуска |
| `sharpe_val` | +0.9282 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2437 | Calmar там же |
| `mdd_val` | +0.2756 | максимальная просадка там же |
| `b2_sharpe` | +0.6197 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0945 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0439 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.3486 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9775 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e2d4d08a`; explore=`38c38d20`; inspirations=`6788978b`, `775c3483`

## Why this mutation
The parent factor failed due to excessive turnover and noisy power-law scaling of microstructure variables. This mutation replaces the brittle exponentiation with a robust, volume-weighted liquidity-risk signal that uses a longer-horizon Amihud-style illiquidity measure to filter for stable quality, thereby aligning with the 'Computational Reinvention' archetype's goal of introducing structural stability.

## Insights used
- [strategy_mutation][harmful][high]: Factor exhibits high turnover (186.7) and short information decay (1.0). Power-based rank correlation leads to noisy signals; replace exponentiation logic with linear combination or orthogonal projections to stabilize ranking.
- [new_mechanism][beneficial][high]: Integrate liquidity-beta (correlation of individual turnover with IMOEX volume) or Amihud illiquidity measures. The current price-volume mix is failing to capture meaningful residual edge.
- [policy_bias][harmful][high]: The power operation (base ** expo) introduces extreme values in the cross-section. Use ZSCORE or simpler linear ranking to improve the distribution of factor values and reduce MDD.

## Concrete changes from the parent
1. **Replaced non-linear exponentiation with a linear combination of liquidity and price-momentum metrics.** — Exponential scaling created extreme cross-sectional values susceptible to noise; linear combinations provide a more stable and interpretable ranking surface.
2. **Integrated an Amihud-style illiquidity proxy (absolute price return divided by volume) to capture liquidity-risk premia.** — Microstructure edge is often embedded in the cost of liquidity; Amihud metrics explicitly model the price impact of trading, which provides a more robust signal than raw price-volume correlations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `15b7dd49` | 4 | evolved | +1.2474 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e2d4d08a` | 3 | evolved | -1.7369 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e2d4d08a.py
+++ child/15b7dd49.py
@@ -1,26 +1,31 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, ZSCORE
+from helper import RANK, ZSCORE, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for cross-sectional operations
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
     
-    # Intraday microstructure pressure: divergence from the volume-weighted average
-    # This captures short-term mean-reversion or momentum in execution flow
-    pressure = (close / vwap) - 1.0
+    # 1. Amihud Illiquidity Proxy: captures price impact per unit of ruble turnover
+    # A higher value indicates lower liquidity and potentially higher risk premia
+    amihud = np.abs(ret) / (value + 1e-9)
     
-    # Normalize pressure by rolling volatility to ensure signal stability in different regimes
-    # 20-day window provides a robust baseline for recent volatility
-    vol = TS_STD(pressure, 20)
-    norm_pressure = pressure / (vol + 1e-9)
+    # 2. Smooth the illiquidity metric over 20 days to filter out idiosyncratic spikes
+    # Rolling mean provides a stable baseline for liquidity-risk assessment
+    smooth_amihud = TS_MEAN(amihud, 20)
     
-    # Apply EMA smoothing to the signal to filter out high-frequency noise
-    # This directly addresses the excessive turnover identified in the lineage
-    smoothed_signal = EMA(norm_pressure, 10)
+    # 3. Incorporate price relative to 20-day mean to capture mean-reversion
+    # This balances liquidity risk with short-term price exhaustion signals
+    price_dev = (close / TS_MEAN(close, 20)) - 1.0
     
-    # Final cross-sectional ranking defines the long-only strategy
-    # ZSCORE ensures stable input distribution for the ranking engine
-    return RANK(ZSCORE(smoothed_signal))+    # 4. Construct composite signal: liquidity-risk adjusted price momentum
+    # We subtract normalized illiquidity from the trend to favor liquid, trending names
+    # and filter out illiquid stocks that may be prone to excessive slippage costs
+    raw_signal = price_dev - ZSCORE(smooth_amihud)
+    
+    # 5. Final RANK cross-sectional transformation for a clean, stable book
+    # ZSCORE normalization is applied beforehand to maintain cross-sectional dispersion
+    return RANK(ZSCORE(raw_signal))
```

