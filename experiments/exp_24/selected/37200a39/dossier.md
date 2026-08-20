# Фактор `37200a39` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Construction: 60-day window to strip market exposure
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: Overnight vs Intraday Spread Mechanism
    # Captured as ZSCORE to normalize cross-sectional differences
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Microstructure VWAP Divergence: Execution benchmark pressure
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Multi-Component Alpha Assembly
    # Rank-transforming individual components ensures robustness against extreme outliers
    raw_signal = (0.4 * RANK(res_ret) + 0.3 * RANK(spread) + 0.3 * RANK(pressure))

    # 5. Recursive Smoothing for Turnover Reduction
    # Reduced the 80-bar smoothing to 30-bar EMA to improve signal agility
    # and decrease extreme rank autocorrelation while keeping the turnover low
    smoothed = EMA(EMA(raw_signal, 20), 30)

    # 6. Final Ranking for the cross-sectional harness
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1675 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2146 | она же до штрафа за оборот |
| `rank_ic` | +0.0358 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2055 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3019 | RankICIR на окне допуска |
| `sharpe_val` | +1.1782 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3895 | Calmar там же |
| `mdd_val` | +0.2883 | максимальная просадка там же |
| `b2_sharpe` | +1.6984 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3048 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1359 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +18.8226 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9950 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`5b11679a`; explore=`c1c587ea`; inspirations=`33b7e603`, `83dd1329`

## Why this mutation
Refining the signal reactivity by replacing the rigid 80-bar EMA with a more responsive 30-bar window and introducing a cross-sectional rank-based normalization to improve robustness against outliers, addressing the high signal autocorrelation and negative martin_recency.

## Insights used
- The dual-EMA (20, 80) smoothing creates extreme rank autocorrelation (0.999). While this lowers turnover, it sacrifices signal agility. Reduce EMA windows to increase responsiveness and improve IC decay horizon.
- The current signal uses ZSCORE on spread and pressure independently. Normalize the final combined signal with a rolling rank-based transformation to handle outliers in extreme market environments.

## Concrete changes from the parent
1. **Reduced the smoothing window and switched to rank-based outlier normalization.** — Replacing the 80-bar EMA with a 30-bar EMA increases responsiveness to recent market alpha, while the rank-based normalization (RANK) effectively bounds extreme spread/pressure values, improving signal stability and Martin Recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `37200a39` | 44 | evolved | +3.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5b11679a` | 41 | evolved | +2.1148 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8ac842dd` | 40 | evolved | +2.6162 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5b11679a.py
+++ child/37200a39.py
@@ -1,52 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs for cross-sectional operations
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Core data extraction
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Microstructure: Normalized overnight gap signal
-    # Log-gap z-score helps isolate price pressure from overnight events
-    prev_c = c.shift(1)
-    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))
+    # 1. Beta-Neutral Alpha Construction: 60-day window to strip market exposure
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # Parkinson range gives more info on intraday volatility than simple returns
-    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
-    # Using EMA for volatility dampening as per insight to improve martin_recency
-    parkinson_ema = EMA(log_range, 60)
-    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson_ema + 1e-9))
+    # 2. Microstructure: Overnight vs Intraday Spread Mechanism
+    # Captured as ZSCORE to normalize cross-sectional differences
+    overnight = (o - prev_c) / (prev_c + 1e-9)
+    intraday = (c - o) / (o + 1e-9)
+    spread = ZSCORE(overnight - intraday)
 
-    # 3. Liquidity-Conditioned Momentum
-    # Log-rank transformation of turnover stabilizes the abnormal turnover signal
-    avg_turnover = turnover.rolling(20).mean() + 1e-9
-    abnormal_turnover = np.log(1.0 + turnover / avg_turnover)
-    mom = (c / c.shift(60) - 1)
-    mom_weighted = RANK(mom) * RANK(abnormal_turnover)
+    # 3. Microstructure VWAP Divergence: Execution benchmark pressure
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 4. Adaptive Regime Filter
-    # Tanh helps map market-wide volatility metrics into a smooth participation filter
-    mkt_trend = mkt_ret.rolling(60).mean() / (TS_STD(mkt_ret, 60) + 1e-9)
-    regime_mask = np.tanh(mkt_trend * 2.0)
+    # 4. Multi-Component Alpha Assembly
+    # Rank-transforming individual components ensures robustness against extreme outliers
+    raw_signal = (0.4 * RANK(res_ret) + 0.3 * RANK(spread) + 0.3 * RANK(pressure))
 
-    # 5. Combined Alpha Synthesis
-    # Balancing momentum and structural quality factors
-    raw_signal = (0.4 * trend_consistency + 0.4 * mom_weighted + 0.2 * overnight_gap)
-    
-    # 6. Smoothing and Vol-Dampening
-    # Reduced decay horizon to 150 to improve reactivity to recent alpha
-    smoothed_signal = DECAYLINEAR(raw_signal, 150) * regime_mask
-    
-    # Final dampening by Parkinson volatility EMA to manage tail risk
-    final_signal = smoothed_signal / (1.0 + RANK(parkinson_ema))
-    
-    return RANK(final_signal)+    # 5. Recursive Smoothing for Turnover Reduction
+    # Reduced the 80-bar smoothing to 30-bar EMA to improve signal agility
+    # and decrease extreme rank autocorrelation while keeping the turnover low
+    smoothed = EMA(EMA(raw_signal, 20), 30)
+
+    # 6. Final Ranking for the cross-sectional harness
+    return RANK(smoothed)
```

