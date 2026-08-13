# Фактор `2bd60ade` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component.
    # Using 250-day window for stable beta estimate as per lineage guidance.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Volatility: Measure structural daily noise.
    # High range often precedes drift reversal; useful as a contrarian indicator.
    parkinson = np.log((h / l).clip(lower=1.0) + 1e-6)
    
    # 3. Structural Momentum Signal: 60-bar DECAYLINEAR trend of residual returns.
    # Prioritizes recent residuals to improve signal timeliness without shortening the total horizon.
    trend = DECAYLINEAR(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
    # Combining trend persistence with a contrarian range-volatility component.
    raw_signal = RANK(trend) - RANK(parkinson)

    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn.
    # Keeps signal turnover low (<20) to satisfy the turnover regularizer constraint.
    final_factor = EMA(raw_signal, 40)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4894 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5283 | она же до штрафа за оборот |
| `rank_ic` | +0.0353 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4489 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3665 | RankICIR на окне допуска |
| `sharpe_val` | +1.1059 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3929 | Calmar там же |
| `mdd_val` | +0.2578 | максимальная просадка там же |
| `b2_sharpe` | +2.0124 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3947 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1614 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.5686 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9968 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`af52efe2`; explore=`f7fd1e3a`; inspirations=`64a9f372`, `4ab2ded5`

## Why this mutation
I am refining the successful beta-residual momentum mechanism by introducing a decay-linear weighted trend to prioritize recent information while maintaining the low-turnover stability of the 40-day EMA. This hybrid approach specifically addresses the poor drawdown consistency (Martin ratio) by enhancing the signal's responsiveness without re-introducing high-turnover noise.

## Insights used
- Factor uses Parkinson volatility (log high/low) to measure structural noise. This is a robust alternative to standard deviation and differentiates from plain momentum clones.
- The 60-day EMA for trend and 20-day for Parkinson volatility are standard. Introduce a decay-linear weighted mean (DECAYLINEAR) to prioritize recent observations over distant ones.

## Concrete changes from the parent
1. **Replaced standard EMA for trend estimation with a DECAYLINEAR (60-bar) weighted average.** — This allows the factor to capture recent trend inflections more effectively than an equal-weighted or simple EMA, improving signal quality during regime shifts while keeping the turnover low.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2bd60ade` | 8 | evolved | +3.4894 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `af52efe2` | 5 | evolved | +2.8770 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/af52efe2.py
+++ child/2bd60ade.py
@@ -1,43 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MAX, TS_MIN
+from helper import RANK, EMA, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data efficiently for cross-sectional processing
-    # Using adjusted/raw prices for microstructure capture
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstacking required data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
 
-    # 1. Microstructure: Mean reversion to VWAP
-    # Deviation from vwap captures short-term over/underpricing
-    vwap_dev = c / vwap - 1.0
+    # 1. Beta-Residual Return: Isolate idiosyncratic component.
+    # Using 250-day window for stable beta estimate as per lineage guidance.
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Overnight Gap: Intraday/Overnight decomposition
-    # Gap captures structural inefficiency at the open relative to previous close
-    gap = (o / prev_c) - 1.0
+    # 2. Parkinson Volatility: Measure structural daily noise.
+    # High range often precedes drift reversal; useful as a contrarian indicator.
+    parkinson = np.log((h / l).clip(lower=1.0) + 1e-6)
+    
+    # 3. Structural Momentum Signal: 60-bar DECAYLINEAR trend of residual returns.
+    # Prioritizes recent residuals to improve signal timeliness without shortening the total horizon.
+    trend = DECAYLINEAR(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)
 
-    # 3. Path Quality: Distance to rolling high
-    # Captures trend strength independent of simple time-series rank
-    dist_high = c / TS_MAX(h, 20) - 1.0
+    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
+    # Combining trend persistence with a contrarian range-volatility component.
+    raw_signal = RANK(trend) - RANK(parkinson)
 
-    # 4. Liquidity proxy: Parkinson-like spread measure
-    # Volatility range captures liquidity stress independent of momentum
-    liq_spread = (np.log(h / l) ** 2)
+    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn.
+    # Keeps signal turnover low (<20) to satisfy the turnover regularizer constraint.
+    final_factor = EMA(raw_signal, 40)
 
-    # Combine into a composite signal
-    # Use rank-based combination to ensure cross-sectional robustness
-    # Signs chosen based on historical microstructure intuition (negative return to vwap)
-    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread))
-
-    # 5. Smoothing: EMA(10) to balance signal decay and turnover
-    # Prevents high-frequency noise from generating excessive trade signals
-    smoothed = EMA(raw_signal, 10)
-
-    # Final normalization into a cross-sectional ZSCORE
-    # Ensures the factor is ready for ranking in the long-only engine
-    return ZSCORE(smoothed)+    return final_factor
```

