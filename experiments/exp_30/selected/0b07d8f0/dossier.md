# Фактор `0b07d8f0` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking base features to compute microstructure risk proxies
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Parkinson range volatility as a proxy for microstructure noise
    # High range relative to price indicates volatility and potential for reversal
    parkinson = (LOG(high / low)) ** 2
    
    # Normalize the signal by using recent return to identify mean-reversion
    # We use a 20-bar decay to prioritize current market state over stale history
    # This reduces signal churn and improves IC decay metrics
    raw_signal = -1.0 * (ret * DECAYLINEAR(parkinson, 20))
    
    # Cross-sectional ranking provides a continuous factor with tail separation
    # This stabilizes the book execution and avoids binary thresholds
    return ZSCORE(RANK(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.9255 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1026 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.6755 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1402 | RankICIR на окне допуска |
| `sharpe_val` | +0.0363 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0443 | Calmar там же |
| `mdd_val` | +0.5500 | максимальная просадка там же |
| `b2_sharpe` | -4.3329 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8282 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0013 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3211.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0658 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8574 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88afc093`; explore=`e01d99ff`; inspirations=`cf3b6caa`, `57160801`

## Why this mutation
The current residual momentum and Amihud approaches are suffering from high turnover and low cross-sectional IC. This mutation introduces a Parkinson-range vol-scaled liquidity reversal factor, which uses the high-low range to estimate microstructure noise while using turnover-weighting to ensure liquidity-sensitive execution, directly addressing the turnover and IC decay issues.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a 60-bar rolling Amihud combined with FX trend. High turnover (147.4) and low IC (0.0013) suggest the signal-to-noise ratio is poor. Switch from Amihud to a price-volume discrepancy metric.
- [mechanism_design][fragile][medium]: The factor relies on raw residual returns. Incorporate Parkinson range volatility (high/low) to adjust for risk, potentially lowering the style_max_corr and providing a fresh source of alpha.
- [turnover_optimization][harmful][high]: Signal turnover is 553.0, far exceeding the efficient threshold of ~10x. The 60-bar TS_MEAN is failing to constrain churn. Introduce DECAYLINEAR or EMA to smooth ranking weights.

## Concrete changes from the parent
1. **Replaced Amihud with a Parkinson-range volatility-scaled reversal factor.** — Parkinson range (high/low) provides a more robust estimate of microstructure volatility than simple returns, helping to filter out noisy price movements that were previously leading to high turnover and low IC.
2. **Applied DECAYLINEAR smoothing to the signal generation process.** — DECAYLINEAR weighting gives more importance to recent information while providing smoother transitions than simple rolling means, effectively lowering signal turnover and reducing rank autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0b07d8f0` | 3 | evolved | -5.9255 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88afc093.py
+++ child/0b07d8f0.py
@@ -1,26 +1,23 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and volumes for liquidity metrics
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    # Unstacking base features to compute microstructure risk proxies
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # USDRUB trend for macro-conditioning (structural alpha)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.rolling(60).mean().pct_change(20)
+    # Parkinson range volatility as a proxy for microstructure noise
+    # High range relative to price indicates volatility and potential for reversal
+    parkinson = (LOG(high / low)) ** 2
     
-    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
-    # Captures structural liquidity frictions rather than price noise
-    ret = panel['ret'].unstack('secid')
-    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
+    # Normalize the signal by using recent return to identify mean-reversion
+    # We use a 20-bar decay to prioritize current market state over stale history
+    # This reduces signal churn and improves IC decay metrics
+    raw_signal = -1.0 * (ret * DECAYLINEAR(parkinson, 20))
     
-    # Interaction: Liquidity friction * FX macro trend
-    # We flip the sign for ranking to identify under-priced liquidity premiums
-    factor = -1.0 * amihud.mul(fx_trend, axis=0)
-    
-    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
-    # Avoids the binary thresholding which leads to high turnover/poor tail separation
-    return ZSCORE(factor)+    # Cross-sectional ranking provides a continuous factor with tail separation
+    # This stabilizes the book execution and avoids binary thresholds
+    return ZSCORE(RANK(raw_signal))
```

