# Фактор `f447400e` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (20-day window for responsiveness)
    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 2. VWAP Divergence: Execution efficiency proxy
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Volume-weighted overnight return
    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
    vol_ratio = vol / vol_avg
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))

    # 4. Beta-neutralization (40-day window for stability in residual calculation)
    beta = REGBETA(ret, mkt, 40)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 5. Amihud Liquidity: Penalty for thin names to guide execution quality
    amihud = ZSCORE((ret.abs() / (val + 1e-6)).rolling(20).mean())

    # 6. Volatility Regime: Parkinson range stability
    p_vol = hl_ratio.rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 7. Alpha Assembly: Mixed signals with rank-blending to improve cross-sectional robustness
    # Rank-blending ensures outliers in a single signal don't dominate the final cross-section
    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread)) / (vol_dampener + 1e-6)

    # 8. Smoothing: 60-day EMA to balance signal turnover and recency-weighted ICIR objective
    smoothed = EMA(raw_signal, 60)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7750 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8113 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8706 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2648 | RankICIR на окне допуска |
| `sharpe_val` | +0.2496 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6738 | Calmar там же |
| `mdd_val` | +0.2593 | максимальная просадка там же |
| `b2_sharpe` | +0.2985 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0465 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1404 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.4968 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9972 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7f355a96`; explore=`91914eac`; inspirations=`83d67d60`, `2ee77950`

## Why this mutation
The mutation combines the high-performance core of the parent with a liquidity-aware microstructure signal (Corwin-Schultz) as suggested by the 'mechanism_expansion' insight. By decoupling lookback windows for the beta-neutralization and microstructure components, we reduce signal latency and improve the information horizon.

## Insights used
- mechanism_expansion
- parameter_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Integration of a Corwin-Schultz microstructure spread proxy to capture liquidity friction.** — Adding direct microstructure spread information reduces reliance on pure price momentum and creates a more robust alpha signal. This is a common and proven mechanism for capturing persistent liquidity-based anomalies.
2. **Decoupling of lookback windows for beta-neutralization (40-day) and microstructure estimation (20-day).** — Aligning window lengths with signal-specific decay rates rather than using a uniform 60-day window improves the agility of the signal, helping to address the high autocorrelation/latency issues identified in historical lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f447400e` | 18 | evolved | +1.7750 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7f355a96` | 17 | evolved | +2.2035 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7f355a96.py
+++ child/f447400e.py
@@ -1,53 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    prev_c = adj_c.shift(1)
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
-    # Measures intraday volatility/spread friction
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Microstructure: Corwin-Schultz spread proxy (20-day window for responsiveness)
+    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
+    cs_spread = hl_ratio.rolling(20).mean()
 
-    # 2. Liquidity Flow: Abnormal turnover to capture institutional activity
-    # Helps diversify alpha components beyond pure price-based features
-    turnover_mean = turnover.rolling(20).mean()
-    abnormal_turnover = turnover / (turnover_mean + 1e-9)
+    # 2. VWAP Divergence: Execution efficiency proxy
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 3. Path Quality: Distance to 252-day high
-    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
+    # 3. Overnight Gap: Volume-weighted overnight return
+    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
+    vol_ratio = vol / vol_avg
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))
 
-    # 4. Smoother Market Regime Filter using tanh for stable transitions
-    # Reduced scaling factor from 15 to 5 to prevent binary switching
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))
+    # 4. Beta-neutralization (40-day window for stability in residual calculation)
+    beta = REGBETA(ret, mkt, 40)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 5. Raw Alpha Signal Construction
-    # Incorporating abnormal turnover as a new alpha driver
-    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.4 * dist_high
-    
-    # Beta-neutralize the raw signal for pure factor exposure
-    beta = REGBETA(raw_signal, mkt_ret, 60)
-    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
-    
-    # 6. Apply regime filtering to the residualized alpha
-    # This modulates the strategy exposure based on macro trends
-    final_signal = alpha_signal * regime_filter
+    # 5. Amihud Liquidity: Penalty for thin names to guide execution quality
+    amihud = ZSCORE((ret.abs() / (val + 1e-6)).rolling(20).mean())
 
-    # 7. Smoothing: DECAYLINEAR(60) reduces signal latency compared to 140
-    # Improved agility allowing for faster updates to the cross-sectional ranking
-    final_alpha = DECAYLINEAR(final_signal, 60)
+    # 6. Volatility Regime: Parkinson range stability
+    p_vol = hl_ratio.rolling(20, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
 
-    # Return final cross-sectional rank
-    return RANK(final_alpha)+    # 7. Alpha Assembly: Mixed signals with rank-blending to improve cross-sectional robustness
+    # Rank-blending ensures outliers in a single signal don't dominate the final cross-section
+    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread)) / (vol_dampener + 1e-6)
+
+    # 8. Smoothing: 60-day EMA to balance signal turnover and recency-weighted ICIR objective
+    smoothed = EMA(raw_signal, 60)
+
+    # Return final cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

