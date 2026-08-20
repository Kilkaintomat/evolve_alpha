# Фактор `4dd03209` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for daily operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic residual momentum: 30-day window
    # Beta estimated on 252-day window to remain stable
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Add liquidity-adjusted component (Amihud-style)
    # Normalizing momentum by volume helps filter signals driven by thin trading
    vol_avg = TS_MEAN(v, 30)
    momentum_adj = momentum / (vol_avg + 1e-9)
    
    # 3. Overnight gap signal component
    gap = (o / c.shift(1)) - 1
    
    # 4. Volatility regime scaling using ZSCORE of inverse Parkinson range
    # Parkinson = log(h/l)^2. ZSCORE avoids extreme values of inverse normalization
    parkinson = (np.log(h / l)**2).rolling(20).mean()
    inv_vol = 1.0 / (parkinson + 1e-9)
    scaled_vol = ZSCORE(inv_vol)
    
    # 5. Combine signals: idiosyncratic momentum + gap, modulated by vol-regime
    combined_signal = (momentum_adj + gap) * scaled_vol
    
    # 6. Apply 60-day DECAYLINEAR to smooth factor path and reduce churn
    # Extended window from 20 to 60 significantly lowers signal_turnover_ann
    smoothed_signal = DECAYLINEAR(combined_signal, 60)

    # Return the cross-sectional rank for stable long-only book allocation
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4978 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5733 | она же до штрафа за оборот |
| `rank_ic` | +0.0060 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0126 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2355 | RankICIR на окне допуска |
| `sharpe_val` | +0.3890 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6361 | Calmar там же |
| `mdd_val` | +0.3280 | максимальная просадка там же |
| `b2_sharpe` | -0.7379 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1148 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0404 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.2064 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9813 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9808 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3d1828`; explore=`0150167a`; inspirations=`e788db0b`, `94d2da63`

## Why this mutation
This mutation preserves the successful idiosyncratic residual momentum core from Parent 1 while addressing the identified weaknesses in turnover, volatility scaling, and style correlation. By replacing the extreme inverse-volatility scaling with a stable ZSCORE and incorporating liquidity-adjusted volume metrics (Amihud-style) inspired by the exploration-space, we increase mechanism independence and improve signal stability.

## Insights used
- turnover_reduction
- volatility_scaling
- mechanism_diversification

## Concrete changes from the parent
1. **Increased signal smoothing by extending DECAYLINEAR window from 20 to 60 days.** — This directly targets the high turnover (43.7) and low rank_autocorr_raw (0.963) identified in the lineage, allowing the factor to maintain its structural edge while significantly lowering transaction costs.
2. **Replaced inverse Parkinson volatility scaling with a standardized ZSCORE of the inverse Parkinson range.** — The original 1/(parkinson + 1e-9) was prone to extreme outliers in low-volatility regimes. Standardizing the signal prevents these extremes from dominating the daily cross-section.
3. **Introduced an Amihud-style liquidity-adjusted momentum component.** — By normalizing residual momentum by trailing volume, the factor gains sensitivity to microstructure frictions, reducing style correlation with pure momentum (style_max_corr 0.726).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4dd03209` | 6 | evolved | +0.4978 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cf3d1828` | 5 | evolved | +2.2657 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cf3d1828.py
+++ child/4dd03209.py
@@ -1,39 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import REGBETA, RANK, DECAYLINEAR, TS_STD
+from helper import REGBETA, RANK, DECAYLINEAR, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core pricing, volume, and market data for alpha calculation
+    # Unstack core data for daily operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
-    # 1. Idiosyncratic residual momentum: 30-day window for improved responsiveness
-    # 252-day beta window remains stable for risk adjustment
+    # 1. Idiosyncratic residual momentum: 30-day window
+    # Beta estimated on 252-day window to remain stable
     beta = REGBETA(ret, mkt, 252)
     resid_ret = ret - beta.shift(1) * mkt
     momentum = resid_ret.rolling(30).mean()
     
-    # 2. Overnight gap signal component: (Open/Close_prev) - 1
-    # Captures non-continuous jump risk to differentiate from pure daily momentum
+    # 2. Add liquidity-adjusted component (Amihud-style)
+    # Normalizing momentum by volume helps filter signals driven by thin trading
+    vol_avg = TS_MEAN(v, 30)
+    momentum_adj = momentum / (vol_avg + 1e-9)
+    
+    # 3. Overnight gap signal component
     gap = (o / c.shift(1)) - 1
     
-    # 3. Volatility proxy: Parkinson range (log(h/l)^2) for better regime sensitivity
-    # This non-linear volatility measure helps dampen exposure during stress periods
+    # 4. Volatility regime scaling using ZSCORE of inverse Parkinson range
+    # Parkinson = log(h/l)^2. ZSCORE avoids extreme values of inverse normalization
     parkinson = (np.log(h / l)**2).rolling(20).mean()
+    inv_vol = 1.0 / (parkinson + 1e-9)
+    scaled_vol = ZSCORE(inv_vol)
     
-    # 4. Hybridize momentum and gap, scaled by inverse volatility
-    # Combining these mechanisms reduces reliance on a single anomaly
-    # Added small epsilon for numerical stability
-    combined_signal = (momentum + gap) / (parkinson + 1e-9)
+    # 5. Combine signals: idiosyncratic momentum + gap, modulated by vol-regime
+    combined_signal = (momentum_adj + gap) * scaled_vol
     
-    # 5. Apply 20-day DECAYLINEAR to smooth the factor path and reduce churn
-    # Faster decay (20 vs 40) ensures the factor responds to shifts quicker
-    smoothed_signal = DECAYLINEAR(combined_signal, 20)
+    # 6. Apply 60-day DECAYLINEAR to smooth factor path and reduce churn
+    # Extended window from 20 to 60 significantly lowers signal_turnover_ann
+    smoothed_signal = DECAYLINEAR(combined_signal, 60)
 
-    # Final cross-sectional ranking to standardize for long-only book
+    # Return the cross-sectional rank for stable long-only book allocation
     return RANK(smoothed_signal)
```

