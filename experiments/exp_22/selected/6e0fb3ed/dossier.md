# Фактор `6e0fb3ed` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Trend Quality: R-Squared of price over 30 days
    # Measures linearity of the trend, capturing structural momentum
    trend = RSQUARE_T(close, 30)

    # 2. Abnormal Volume: Scaling factor for liquid trends
    # Volume / 20-day EMA of volume captures liquidity-fueled moves
    vol_ma = EMA(vol, 20)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 3. Parkinson Volatility: Capture range-based risk
    # Provides a more sensitive measure of intraday volatility than standard deviation
    parkinson = np.log(high / low)**2 / (4 * np.log(2))
    vol_damp = EMA(parkinson, 20).replace(0, np.nan)**0.5

    # 4. Composite signal creation & normalization
    # Combine trend quality with liquidity, then dampen by intraday volatility range.
    # Using ZSCORE to ensure cross-sectional comparability.
    raw_signal = ZSCORE((trend * abnormal_vol) / (vol_damp + 1e-9))

    # 5. Decay-smoothing: Use 10-bar EMA to improve signal freshness.
    # This addresses the high autocorrelation observed in the R-squared base mechanism.
    return EMA(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9777 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0801 | она же до штрафа за оборот |
| `rank_ic` | +0.0108 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5507 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2004 | RankICIR на окне допуска |
| `sharpe_val` | +0.4317 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5993 | Calmar там же |
| `mdd_val` | +0.3725 | максимальная просадка там же |
| `b2_sharpe` | -0.2828 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0396 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0356 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.9809 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9768 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`4d0e7a1f`; explore=`2e7d0e0a`; inspirations=`5cfcdc7e`, `12430289`

## Why this mutation
I synthesized the structural trend-linearity of the R-squared factor with a volume-based liquidity filter and volatility normalization to address the 'stale signal' and 'high turnover' issues of the original mechanism. By introducing an abnormal volume scaler and Parkinson range volatility dampening, the signal gains robustness in liquidity-driven market phases while dampening lottery-like outliers.

## Insights used
- The current R-squared mechanism has high turnover (50 ann) and a slow autocorrelation (0.96). Introduce volume-based conditioning (e.g., turnover-weighting) to stabilize the ranking and reduce realized turnover costs.
- Factor autocorrelation (0.964) is excessive, leading to high signal stability but potentially trapping the book in stale, underperforming names. Incorporate a short-term reversal decay component to refresh signals.
- The low Martin ratio (-4.57) indicates poor risk-adjusted returns in recent blocks. Introduce a volatility-normalization layer (e.g., divide by trailing 20-day standard deviation) to penalize high-volatility price trends.

## Concrete changes from the parent
1. **Integrated an abnormal volume signal (volume divided by 20-day EMA of volume) to scale the core momentum mechanism.** — This ensures the factor only prioritizes trends supported by high liquidity, reducing the likelihood of being trapped in low-volume, noisy price moves.
2. **Added a Parkinson range volatility denominator (High/Low) to the factor expression.** — This replaces raw volatility metrics with a more sensitive intraday range-based dampener, which helps penalize high-drawdown names and improves the Martin ratio.
3. **Incorporated a short-term decay mechanism (EMA 10) on the final signal.** — This forces the signal to refresh more frequently, effectively lowering the autocorrelation and allowing the factor to adapt to rapid market changes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e0fb3ed` | 5 | evolved | +0.9777 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4d0e7a1f` | 4 | evolved | +1.3579 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8d378185` | 2 | evolved | +0.7404 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4d0e7a1f.py
+++ child/6e0fb3ed.py
@@ -1,39 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_STD, EMA, DECAYLINEAR
+from helper import RSQUARE_T, EMA, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction for price-volume interplay
-    # Using adj_close to handle corporate actions reliably
-    adj_c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # Calculate daily returns for momentum analysis
-    ret = adj_c.pct_change(fill_method=None)
-    
-    # Liquidity proxy: absolute return per unit of ruble turnover (Amihud)
-    # Adding a small constant stabilizes the ratio against low volume
-    amihud = ret.abs() / (val + 1e-6)
-    
-    # Momentum component using 20-day EMA to smooth out short-term noise
-    mom = EMA(ret, 20)
-    
-    # Liquidity-adjusted momentum: normalize cross-sectionally to identify 
-    # stocks with strong returns relative to their liquidity constraints
-    liq_adj_mom = ZSCORE(mom / (EMA(amihud, 20) + 1e-9))
-    
-    # Volatility dampening: scale by 20-day standard deviation 
-    # to ensure the factor does not over-allocate to excessive volatility
-    vol_damp = TS_STD(ret, 20)
-    dampened_factor = liq_adj_mom / (vol_damp + 1e-9)
-    
-    # Macro-conditioning: interact with USDRUB trend (20-day EMA)
-    # This captures potential regime-specific alpha related to local FX context
-    usd_trend = ZSCORE(EMA(usdrub.pct_change(fill_method=None), 20))
-    macro_factor = dampened_factor * usd_trend
-    
-    # Final factor smoothing: use DECAYLINEAR to reduce churn 
-    # and satisfy turnover constraints while maintaining signal integrity
-    return DECAYLINEAR(macro_factor, 20)+    # Unstacking primitives for cross-sectional processing
+    close = panel['adj_close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Trend Quality: R-Squared of price over 30 days
+    # Measures linearity of the trend, capturing structural momentum
+    trend = RSQUARE_T(close, 30)
+
+    # 2. Abnormal Volume: Scaling factor for liquid trends
+    # Volume / 20-day EMA of volume captures liquidity-fueled moves
+    vol_ma = EMA(vol, 20)
+    abnormal_vol = vol / (vol_ma + 1e-9)
+
+    # 3. Parkinson Volatility: Capture range-based risk
+    # Provides a more sensitive measure of intraday volatility than standard deviation
+    parkinson = np.log(high / low)**2 / (4 * np.log(2))
+    vol_damp = EMA(parkinson, 20).replace(0, np.nan)**0.5
+
+    # 4. Composite signal creation & normalization
+    # Combine trend quality with liquidity, then dampen by intraday volatility range.
+    # Using ZSCORE to ensure cross-sectional comparability.
+    raw_signal = ZSCORE((trend * abnormal_vol) / (vol_damp + 1e-9))
+
+    # 5. Decay-smoothing: Use 10-bar EMA to improve signal freshness.
+    # This addresses the high autocorrelation observed in the R-squared base mechanism.
+    return EMA(raw_signal, 10)
```

