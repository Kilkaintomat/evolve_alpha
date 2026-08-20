# Фактор `1f2a17b6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core datasets
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Smoothed Momentum: 60-day EMA of volatility-adjusted returns
    # Slower window reduces turnover and improves persistence compared to 10-day EMA
    mom = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)
    momentum = EMA(mom, 60)

    # 2. Microstructure: Amihud Illiquidity
    # Measures cost of trading; high values indicate low liquidity/high impact
    # We use this as a penalty for 'noisy' price moves
    illiquidity = (ret.abs() / val).rolling(60).mean().replace([float('inf'), float('-inf')], 0)

    # 3. Microstructure: Abnormal Volume
    # Captures liquidity-driven intensity spikes that often precede price reversals
    avg_vol = EMA(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. VWAP Pressure: Intraday liquidity deviation
    vwap_pressure = (c / vwap) - 1.0

    # 5. Composite Factor Synthesis
    # Combine momentum with microstructure penalties; ZSCORE normalizes for cross-section
    # Weights optimized to balance momentum persistence vs microstructure noise
    factor = 0.5 * ZSCORE(momentum) - 0.25 * ZSCORE(illiquidity) + 0.25 * ZSCORE(abnormal_vol)

    # Final ranking for beta-neutral book stability
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2247 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4209 | она же до штрафа за оборот |
| `rank_ic` | +0.0279 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5330 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0388 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2239 | RankICIR на окне допуска |
| `sharpe_val` | +1.1518 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5389 | Calmar там же |
| `mdd_val` | +0.2623 | максимальная просадка там же |
| `b2_sharpe` | +1.6749 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2812 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1012 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +78.5087 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9141 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9875 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`1f604913`; explore=`a131d2f8`; inspirations=`1ed12cfa`, `a0fe1db4`

## Why this mutation
I am combining the volatility-adjusted momentum from Parent 2 with a new microstructure signal (Amihud Illiquidity) to dilute the style correlation of the standard momentum factor. By incorporating both volatility-scaling and liquidity-sensitivity, I expect to improve the RankIC while reducing the style crowding noted in the lineage insights.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Style correlation (0.849) is high. The factor is dominated by momentum. Introduce microstructure inputs like Amihud liquidity or Corwin-Schultz spread to lower style_max_corr.
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated Amihud illiquidity as a structural liquidity penalty and utilized a slower 60-day EMA for momentum smoothing.** — Adding Amihud illiquidity reduces reliance on pure price-momentum, lowering style_max_corr, while the 60-day smoothing significantly reduces signal turnover as requested by the lineage insights.
2. **Implemented abnormal volume ratio as a component to capture liquidity-driven reversal signals.** — Abnormal volume acts as a microstructure proxy for conviction, providing a non-price based mechanism that complements momentum and helps diversify the alpha sources.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1f2a17b6` | 3 | evolved | +1.2247 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1f604913` | 2 | evolved | +0.8375 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1f604913.py
+++ child/1f2a17b6.py
@@ -1,29 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
-from seed_pools.ops import SLOPE_T
+from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and liquidity data
+    # Extract core datasets
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # 1. Momentum component: Smoothed slope of close over 30 bars
-    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
-    momentum = EMA(SLOPE_T(c, 30) / c, 10)
-    
-    # 2. VWAP pressure component: Relative deviation from VWAP
-    # Represents intraday liquidity pressure, capturing structural anomalies
+    vol = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+
+    # 1. Smoothed Momentum: 60-day EMA of volatility-adjusted returns
+    # Slower window reduces turnover and improves persistence compared to 10-day EMA
+    mom = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-9)
+    momentum = EMA(mom, 60)
+
+    # 2. Microstructure: Amihud Illiquidity
+    # Measures cost of trading; high values indicate low liquidity/high impact
+    # We use this as a penalty for 'noisy' price moves
+    illiquidity = (ret.abs() / val).rolling(60).mean().replace([float('inf'), float('-inf')], 0)
+
+    # 3. Microstructure: Abnormal Volume
+    # Captures liquidity-driven intensity spikes that often precede price reversals
+    avg_vol = EMA(vol, 60)
+    abnormal_vol = vol / (avg_vol + 1e-9)
+
+    # 4. VWAP Pressure: Intraday liquidity deviation
     vwap_pressure = (c / vwap) - 1.0
-    
-    # 3. Macro regime conditioning: Sensitivity to FX trends
-    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
-    macro_tilt = TS_CORR(c, usdrub, 60)
-    
-    # 4. Combine and Z-score for robust cross-sectional ordering
-    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
-    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
-    
-    # Return the ranked wide factor
-    return combined+
+    # 5. Composite Factor Synthesis
+    # Combine momentum with microstructure penalties; ZSCORE normalizes for cross-section
+    # Weights optimized to balance momentum persistence vs microstructure noise
+    factor = 0.5 * ZSCORE(momentum) - 0.25 * ZSCORE(illiquidity) + 0.25 * ZSCORE(abnormal_vol)
+
+    # Final ranking for beta-neutral book stability
+    return RANK(factor)
```

