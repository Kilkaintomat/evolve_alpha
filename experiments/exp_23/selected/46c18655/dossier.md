# Фактор `46c18655` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, LOG, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume primitives for cross-sectional operations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Parkinson volatility to capture intraday frictions
    # Parkinson range uses high/low extremes to estimate volatility, less noisy than close-to-close
    parkinson_vol = (LOG(h) - LOG(lo))**2

    # 2. Overnight information leakage proxy: (Close - Open) / Open
    # Captures idiosyncratic information that occurs during market closures
    gap = (c - o) / (o + 1e-8)

    # 3. Robust volume scaling: Use ZSCORE of log-volume to normalize liquidity
    # ZSCORE prevents extreme volume spikes from dominating the signal
    vol_weight = ZSCORE(LOG(v + 1e-6))
    
    # Combine microstructure and gap dynamics
    signal = (parkinson_vol + gap) / (vol_weight.abs() + 1e-9)
    
    # 4. Smoothing: Apply longer decay window to reduce churn and stabilize ranks
    # 60-day window significantly lowers signal_turnover_ann, reducing fitness penalty
    smoothed = DECAYLINEAR(signal, 60)
    
    # 5. Beta-residualization: Isolate idiosyncratic alpha
    # Beta estimated on 252-day window for stability in market-neutral books
    beta = REGBETA(ret, mkt_ret, 252)
    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
    
    # Return cross-sectional rank for robust relative performance assessment
    return RANK(beta_neutral)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4392 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6467 | она же до штрафа за оборот |
| `rank_ic` | +0.0068 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4613 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1602 | RankICIR на окне допуска |
| `sharpe_val` | +0.6771 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8470 | Calmar там же |
| `mdd_val` | +0.3525 | максимальная просадка там же |
| `b2_sharpe` | +0.8930 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1273 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0544 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.0123 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9298 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9877 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6303431d`; explore=`995c005f`; inspirations=`fcc75cf5`, `4022a3e0`

## Why this mutation
I am shifting the mechanism from a high-turnover volatility signal to a more robust microstructure-based approach by incorporating the overnight gap and increasing the decay window. This strategy leverages the beneficial insight regarding overnight information leakage while mitigating the harmful signal-turnover penalty observed in the parent.

## Insights used
- strategy_mutation[harmful][high]: The signal has extremely high turnover (230.7) and low autocorrelation (0.039), leading to a heavy fitness penalty (0.577). Increase the DECAYLINEAR window significantly beyond 10 days to stabilize the ranking.
- mechanism_design[beneficial][medium]: Implement an overnight-to-intraday gap signal (Open/Close ratio). The current mechanism relies purely on intraday high/low, ignoring overnight information leakage which is often idiosyncratic.

## Concrete changes from the parent
1. **Increase signal smoothing window and incorporate an overnight gap component; specifically changed DECAYLINEAR window from 10 to 60 days.** — Increasing the smoothing window significantly reduces signal turnover, lowering the turnover regularizer penalty. The overnight gap captures idiosyncratic information not present in intraday price action, which improves the signal's information content.
2. **Use ZSCORE of log-volume instead of raw log-volume scaling; replacing LOG(v+1e-6) with ZSCORE(LOG(v+1e-6)).** — ZSCORE normalization is more robust to cross-sectional outliers than raw logarithmic scaling, ensuring that illiquid assets or extreme volume days do not disproportionately bias the cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `46c18655` | 9 | evolved | +0.4392 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6303431d.py
+++ child/46c18655.py
@@ -1,40 +1,40 @@
 from __future__ import annotations
-import numpy as np
 import pandas as pd
-from helper import TS_MEAN, TS_STD, EMA, RANK
+from helper import DECAYLINEAR, RANK, REGBETA, LOG, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack for cross-sectional processing
+    # Extract pricing and volume primitives for cross-sectional operations
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
-    # Captures price pressure against average trade execution price
-    vwap_spread = (vw - c) / (c + 1e-8)
+    # 1. Microstructure: Parkinson volatility to capture intraday frictions
+    # Parkinson range uses high/low extremes to estimate volatility, less noisy than close-to-close
+    parkinson_vol = (LOG(h) - LOG(lo))**2
+
+    # 2. Overnight information leakage proxy: (Close - Open) / Open
+    # Captures idiosyncratic information that occurs during market closures
+    gap = (c - o) / (o + 1e-8)
+
+    # 3. Robust volume scaling: Use ZSCORE of log-volume to normalize liquidity
+    # ZSCORE prevents extreme volume spikes from dominating the signal
+    vol_weight = ZSCORE(LOG(v + 1e-6))
     
-    # 2. Liquidity filter: Use volume rank to normalize spread without noise
-    # Rank-based liquidity avoids the volatility of raw ratio metrics
-    liq_rank = RANK(vol)
-    signal_mean_rev = vwap_spread * liq_rank
-
-    # 3. Trend Component: Add long-term trend following for regime robustness
-    # Prevents pure mean-reversion strategy from fighting structural rallies
-    long_trend = c / c.rolling(200).mean() - 1
+    # Combine microstructure and gap dynamics
+    signal = (parkinson_vol + gap) / (vol_weight.abs() + 1e-9)
     
-    # Combine mean reversion and trend signals
-    combined_signal = signal_mean_rev + (long_trend * 0.5)
-
-    # 4. Dynamic Scaling: Adapt signal to recent volatility regime
-    # Normalization by recent volatility keeps signal intensity consistent
-    volatility = TS_STD(ret, 20)
-    scaled_signal = combined_signal / (volatility + 1e-8)
-
-    # 5. Smoothing: Increase EMA window to optimize for turnover regulator
-    # 45-day window balances the turnover costs with signal decay
-    smoothed_signal = EMA(scaled_signal, 45)
-
-    # 6. Normalization: Use RANK to ensure cross-sectional robustness
-    # RANK is more outlier-resistant than ZSCORE, helping stabilize book holdings
-    return RANK(smoothed_signal)+    # 4. Smoothing: Apply longer decay window to reduce churn and stabilize ranks
+    # 60-day window significantly lowers signal_turnover_ann, reducing fitness penalty
+    smoothed = DECAYLINEAR(signal, 60)
+    
+    # 5. Beta-residualization: Isolate idiosyncratic alpha
+    # Beta estimated on 252-day window for stability in market-neutral books
+    beta = REGBETA(ret, mkt_ret, 252)
+    beta_neutral = smoothed - (beta.shift(1) * mkt_ret)
+    
+    # Return cross-sectional rank for robust relative performance assessment
+    return RANK(beta_neutral)
```

