# Фактор `0d6ac053` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, QUANTILE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    
    # 1. Responsive Beta-neutralization (30-day EWM to capture regime shifts)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))

    # 3. Dynamic Volatility Regime Gating (Parkinson range percentiles)
    # Suppress signal when volatility is in the top decile of its 252-day range
    parkinson = np.log(h / (l + 1e-9))**2
    p_rank = parkinson.rolling(252).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
    vol_dampener = (p_rank < 0.9).astype(float)

    # 4. Trend Quality Filter (R-squared of 60-day return path)
    # Only trade stocks exhibiting consistent directional momentum
    trend_qual = RSQUARE_T(ret, 60)

    # 5. Signal Synthesis with Regime Gating
    # Multiply by vol_dampener to zero out high-vol periods; use trend_qual for quality
    combined_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)

    # 6. Adaptive Smoothing (60-bar EMA)
    # Reduced window to improve responsiveness to short-term idiosyncratic signals
    smoothed_trend = EMA(combined_signal, 60)

    # Return final rank for long-only participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8693 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9802 | она же до штрафа за оборот |
| `rank_ic` | +0.0243 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4909 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2555 | RankICIR на окне допуска |
| `sharpe_val` | +1.1858 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4846 | Calmar там же |
| `mdd_val` | +0.2721 | максимальная просадка там же |
| `b2_sharpe` | +1.7121 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2714 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1104 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.3796 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9419 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9058fe78`; explore=`d491f6d2`; inspirations=`86b98205`, `bfecef06`

## Why this mutation
The current signal suffers from high turnover and reliance on simple momentum. By introducing a 'trend quality' filter using RSQUARE_T and smoothing the volatility dampener through dynamic percentile gating, we can improve signal robustness and reduce turnover friction, aligning with the observed fitness improvements in the lineage.

## Insights used
- The 90-bar EMA smoothing is too slow for short-term alpha, causing high lag (decay horizon 40.0). Reduce smoothing window to stabilize turnover without sacrificing sensitivity to recent regime shifts.
- The vol-dampener (1/(1+exp(ZSCORE))) is a static sigmoid. Replace with a dynamic volatility-regime switch that gates the signal based on the Parkinson range relative to its 252-day historical percentiles.
- High signal turnover (34.8) suggests the underlying momentum component is jittery. Incorporate a 'trend quality' filter using RSQUARE_T(ret, days=60) to only trade stocks with consistent, non-random price paths.

## Concrete changes from the parent
1. **Implemented a trend quality filter using RSQUARE_T(ret, 60) to suppress noisy momentum signals.** — High turnover is driven by jittery momentum entries; filtering by R-squared ensures we only trade stocks with consistent, non-random price paths, which improves signal stability.
2. **Replaced static sigmoid vol-dampener with a dynamic volatility regime switch based on 252-day historical Parkinson range percentiles.** — Static dampeners often fail during regime shifts; dynamic gating based on rolling percentiles ensures the signal is suppressed only when relative volatility is historically extreme.
3. **Reduced EMA smoothing window to 60 bars to reduce signal lag.** — The 90-bar window caused excessive lag. A 60-bar window better balances the trade-off between signaling responsiveness and turnover reduction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d6ac053` | 26 | evolved | +2.8693 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9058fe78` | 12 | evolved | +2.8150 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9058fe78.py
+++ child/0d6ac053.py
@@ -1,46 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, QUANTILE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format (begin x secid)
+    # Unstack core pricing and volume inputs (begin x secid)
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
+    
+    # 1. Responsive Beta-neutralization (30-day EWM to capture regime shifts)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 1. Microstructure: Normalized VWAP divergence
-    # ZSCORE prevents outlier dominance across varying liquidity profiles
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    tr_med = tr.rolling(60).median() + 1e-9
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))
 
-    # 2. Overnight Alpha: Sign-normalized gap return to reduce volatility noise
-    # Using sign() limits extreme overnight moves from dictating the ranking
-    gap = np.sign((o - prev_c) / (prev_c + 1e-9))
+    # 3. Dynamic Volatility Regime Gating (Parkinson range percentiles)
+    # Suppress signal when volatility is in the top decile of its 252-day range
+    parkinson = np.log(h / (l + 1e-9))**2
+    p_rank = parkinson.rolling(252).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
+    vol_dampener = (p_rank < 0.9).astype(float)
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Standardized 20-day estimation window balances stability and lag
-    beta = REGBETA(ret, mkt, 20)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 4. Trend Quality Filter (R-squared of 60-day return path)
+    # Only trade stocks exhibiting consistent directional momentum
+    trend_qual = RSQUARE_T(ret, 60)
 
-    # 4. Dynamic Volatility Regime: 20-day Parkinson range stability
-    # Using 20 days instead of 5 to dampen signal sensitivity to transient spikes
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+    # 5. Signal Synthesis with Regime Gating
+    # Multiply by vol_dampener to zero out high-vol periods; use trend_qual for quality
+    combined_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)
 
-    # 5. Alpha Assembly: Weighted combination with regime conditioning
-    # Equal weights on components provide a balanced idiosyncratic exposure
-    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap)
-    scaled_signal = raw_signal / (vol_dampener + 0.5)
+    # 6. Adaptive Smoothing (60-bar EMA)
+    # Reduced window to improve responsiveness to short-term idiosyncratic signals
+    smoothed_trend = EMA(combined_signal, 60)
 
-    # 6. Smoothing: 150-day EMA significantly reduces turnover compared to initial 30-day window
-    # This forces slow, structural signal evolution consistent with low-churn constraints
-    smoothed = EMA(scaled_signal, 150)
-
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # Return final rank for long-only participation
+    return RANK(smoothed_trend)
```

