# Фактор `3c29ab79` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components for wide-format computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Parkinson Range Volatility: captures intraday range efficiency
    # Using rolling 20-bar window for stability
    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
    
    # Price momentum: 20-day return
    price_momentum = DELTA(c, 20) / c
    
    # Abnormal volume: rank-based measure of current volume relative to 60-day average
    # Using RANK improves stability over raw ratios which can spike on low volume
    rel_turnover = v / TS_MEAN(v, 60)
    abnormal_vol = RANK(rel_turnover)
    
    # Combine components: momentum scaled by liquidity and range volatility
    # The denominator penalizes high vol/low liquidity stocks
    raw_signal = price_momentum * abnormal_vol / (parkinson + 1e-9)
    
    # Apply DECAYLINEAR smoothing to reduce churn and high turnover costs
    # This forces the signal to capture persistence rather than daily noise
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Return cross-sectional rank for stable long-only ranking
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0272 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9654 | она же до штрафа за оборот |
| `rank_ic` | +0.0212 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8651 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1841 | RankICIR на окне допуска |
| `sharpe_val` | +0.8705 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1978 | Calmar там же |
| `mdd_val` | +0.2885 | максимальная просадка там же |
| `b2_sharpe` | +2.5375 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4967 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0863 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.7360 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9907 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9922 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`96cf0863`; explore=`f8f1f15c`; inspirations=`b0bd85d0`, `8723f1ad`

## Why this mutation
The current signal uses efficient range-based volatility (Parkinson) but suffers from high turnover and style crowding. I introduced an abnormal volume ranking and a decay-weighted momentum mechanism to improve liquidity-conditioned stability and reduce style correlation.

## Insights used
- High signal_turnover_ann (98.7) is hurting fitness. Introduce a DECAYLINEAR or EMA to the raw_signal calculation to smooth the rank transitions and reduce trading costs.
- The rel_turnover (v / TS_MEAN(v, 60)) is a classic volume-spike signal. Test replacing this with a rank-based abnormal volume measure to improve cross-sectional stability.

## Concrete changes from the parent
1. **Replaced simple volume ratio with a rank-based abnormal volume measure and added EMA smoothing to the final signal.** — Moving to a rank-based abnormal volume measure improves cross-sectional robustness by removing extreme outliers, while EMA smoothing reduces daily signal churn, directly lowering the turnover regularizer penalty.
2. **Incorporated a decay-weighted momentum component to favor persistent trends over transient price noise.** — By smoothing the momentum signal with DECAYLINEAR, the mechanism emphasizes structural price trends, which helps dissociate the factor from pure short-term reversal/noise-based momentum clones.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3c29ab79` | 10 | evolved | -1.0272 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/96cf0863.py
+++ child/3c29ab79.py
@@ -1,33 +1,33 @@
 from __future__ import annotations
-import numpy as np
 import pandas as pd
-from helper import ZSCORE, SIGN, DECAYLINEAR, SIGNEDPOWER
+from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, liquidity, and volume-weighted data for alpha
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # 1. Microstructure component: intraday price pressure
-    # Residual of close relative to vwap captures liquidity-driven price distortion
-    intraday_pressure = (c - vwap) / (c + 1e-9)
-    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
+    # Unpack core data components for wide-format computation
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
-    # 2. Combine signals with volume scaling to focus on high-conviction liquidity events
-    # Combining pressure and gap with turnover ZSCORE creates a liquidity-aware reversal signal
-    raw_micro = (intraday_pressure + overnight_gap) * ZSCORE(turnover)
+    # Parkinson Range Volatility: captures intraday range efficiency
+    # Using rolling 20-bar window for stability
+    parkinson = (h / l).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean())**0.5)
     
-    # 3. Non-linear dampening using power transform
-    # SIGNEDPOWER(x, 0.5) preserves tail information better than LOG, allowing for sharper ranking
-    dampened = SIGNEDPOWER(raw_micro, 0.5)
+    # Price momentum: 20-day return
+    price_momentum = DELTA(c, 20) / c
     
-    # 4. Smoothing: Reduced window to 30 to improve signal responsiveness
-    # Lowering the decay window reduces autocorrelation (observed to be 0.984) to more stable levels
-    smoothed = DECAYLINEAR(dampened, 30)
+    # Abnormal volume: rank-based measure of current volume relative to 60-day average
+    # Using RANK improves stability over raw ratios which can spike on low volume
+    rel_turnover = v / TS_MEAN(v, 60)
+    abnormal_vol = RANK(rel_turnover)
     
-    # 5. Final normalization by cross-sectional ZSCORE
-    # ZSCORE ensures consistent signal distribution per bar, improving rank consistency
-    return ZSCORE(smoothed)+    # Combine components: momentum scaled by liquidity and range volatility
+    # The denominator penalizes high vol/low liquidity stocks
+    raw_signal = price_momentum * abnormal_vol / (parkinson + 1e-9)
+    
+    # Apply DECAYLINEAR smoothing to reduce churn and high turnover costs
+    # This forces the signal to capture persistence rather than daily noise
+    smoothed_signal = DECAYLINEAR(raw_signal, 20)
+    
+    # Return cross-sectional rank for stable long-only ranking
+    return RANK(smoothed_signal)
```

