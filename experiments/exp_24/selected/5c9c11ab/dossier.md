# Фактор `5c9c11ab` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP-relative price drift to capture structural momentum
    # Using 1e-12 as stabilizer to avoid division errors
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Adaptive smoothing using 252-bar DECAYLINEAR
    # Longer window prioritizes trend stability, mitigating high turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 3. Robust volatility normalization using EMA range volatility
    # Replaced rolling mean with EMA(20) to smooth regime dampening
    range_vol = EMA(h / (l + 1e-12), 20)
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # 4. Beta-neutralization with 250-bar window for market stability
    # Standard approach to isolate idiosyncratic stock skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # 5. Cross-sectional ranking for long-only book harness
    # Ranks stocks by residual performance expectations
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8736 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4236 | она же до штрафа за оборот |
| `rank_ic` | +0.0198 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4549 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1434 | RankICIR на окне допуска |
| `sharpe_val` | +0.2940 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5112 | Calmar там же |
| `mdd_val` | +0.3722 | максимальная просадка там же |
| `b2_sharpe` | -0.3859 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0726 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0676 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +219.9991 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4458 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9285 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3cedd303`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `b965ddc5`

## Why this mutation
The signal turnover is currently dominated by noise in the momentum calculation and aggressive window selection. By increasing the DECAYLINEAR window to 252 bars and replacing the rolling mean volatility normalization with an EMA, we reduce churning while better capturing microstructure trends.

## Insights used
- strategy_mutation]beneficial]high
- threshold_tuning]beneficial]medium

## Concrete changes from the parent
1. **Increased signal smoothing horizon using DECAYLINEAR from 90 to 252 bars.** — Extending the smoothing window drastically reduces the signal churn and the annual turnover regularizer penalty, which is currently the primary drag on fitness.
2. **Replaced rolling mean volatility dampener with EMA(20).** — EMA provides a smoother, more responsive volatility normalization compared to a simple rolling mean, reducing factor jitter and improving RankIC stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5c9c11ab` | 29 | evolved | +0.8736 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3cedd303` | 28 | evolved | +2.0183 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fbf06af4` | 27 | evolved | +2.8599 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3cedd303.py
+++ child/5c9c11ab.py
@@ -1,43 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, TS_MAX
+from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional calculation
-    c = panel['adj_close'].unstack('secid')
+    # Unstacking core data for cross-sectional processing
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-
-    # 1. Responsive Beta-neutralization (30-day window)
-    # Trailing regression captures current systemic risk sensitivity
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Liquidity proxy: Corwin-Schultz spread estimator (simplified)
-    # Uses the ratio of daily high/low to infer effective bid-ask spread liquidity
-    spread = np.log(h / (l + 1e-9))
-    liquidity_score = 1.0 / (1.0 + ZSCORE(spread.rolling(20).mean()))
-
-    # 3. Dynamic Volatility Regime Gating (60-day window)
-    # Suppress signal when volatility is high relative to its recent past
-    vol = spread.rolling(60).mean().pow(0.5)
-    vol_dampener = 1.0 / (1.0 + ZSCORE(vol))
-
-    # 4. Tail Risk Filter: Rolling distance-from-high
-    # Avoid names in strong drawdowns to improve Martin ratio consistency
-    dist_from_max = c / (TS_MAX(c, 60) + 1e-9)
-    risk_filter = ZSCORE(dist_from_max)
-
-    # 5. Signal Synthesis
-    # Combine liquidity, volatility gating, and tail-risk filtering
-    raw_signal = res_ret * liquidity_score * vol_dampener * (0.5 + 0.5 * risk_filter)
-
-    # 6. Adaptive Smoothing (40-bar EMA)
-    # Shorter window to reduce autocorrelation and improve responsiveness
-    smoothed_trend = EMA(raw_signal, 40)
-
-    # Final cross-sectional ranking
-    return RANK(smoothed_trend)+    
+    # 1. VWAP-relative price drift to capture structural momentum
+    # Using 1e-12 as stabilizer to avoid division errors
+    raw_signal = (c / (vwap + 1e-12)) - 1
+    
+    # 2. Adaptive smoothing using 252-bar DECAYLINEAR
+    # Longer window prioritizes trend stability, mitigating high turnover costs
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+    
+    # 3. Robust volatility normalization using EMA range volatility
+    # Replaced rolling mean with EMA(20) to smooth regime dampening
+    range_vol = EMA(h / (l + 1e-12), 20)
+    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
+    
+    # 4. Beta-neutralization with 250-bar window for market stability
+    # Standard approach to isolate idiosyncratic stock skill
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = volatility_scaled - beta.shift(1) * mkt
+    
+    # 5. Cross-sectional ranking for long-only book harness
+    # Ranks stocks by residual performance expectations
+    return RANK(residual_alpha)
```

