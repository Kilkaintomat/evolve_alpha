# Фактор `526c8d38` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity friction with 60-day abnormal volume baseline
    # Extended window to 60d to match universe liquidity criteria for better stability
    avg_vol = vol.rolling(60).mean() + 1e-9
    abnormal_vol = vol / avg_vol
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + avg_vol * 0.01 + 1e-9)

    # 2. Residual Performance: Beta neutralization for idiosyncratic alpha isolation
    # Using a blend of horizons to capture multi-regime beta dynamics
    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 3. Path Quality: ZSCORE range ratio as a volatility-regime dampener
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = ZSCORE(range_vol_20 / (range_vol_60 + 1e-9))

    # 4. Macro Conditioning: Cross-sectional rank-based filter for FX trend
    # Replacing linear multiplier with RANK to reduce style correlation
    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
    fx_rank = RANK(fx_trend)

    # 5. Signal Synthesis: Combine illiquidity and alpha factors with longer decay
    # Increased DECAYLINEAR window from 15 to 60 to lower turnover and autocorrelation
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity * abnormal_vol), 60)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 60)
    
    # Integrate signals with path dampening and rank-based macro scaling
    raw_signal = (liquidity_factor + alpha_factor) * (1.0 - 0.5 * path_quality)
    conditioned_signal = raw_signal * (1.0 + fx_rank)
    
    # Smoothing for persistence
    smoothed = EMA(conditioned_signal, 60)

    # Final cross-sectional rank
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6530 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6768 | она же до штрафа за оборот |
| `rank_ic` | +0.0176 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1132 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2066 | RankICIR на окне допуска |
| `sharpe_val` | +0.8159 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9835 | Calmar там же |
| `mdd_val` | +0.3428 | максимальная просадка там же |
| `b2_sharpe` | +1.9174 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3263 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0791 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.4955 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7def41d8`; explore=`55b2198c`; inspirations=`f70baf12`, `f724a3f5`

## Why this mutation
I have increased the signal decay window to 60 days to reduce turnover and stabilize the rank autocorrelation, while replacing the static FX multiplier with a rank-based regime filter to mitigate style crowding. These structural changes prioritize signal persistence and robustness against regime shifts, addressing the high-turnover and high-style-correlation identified in the lineage.

## Insights used
- [strategy_mutation] (beneficial) (high): Current signal turnover of 26.1 is high (fitness penalty 0.065). Factor autocorr is 0.989. Mutation: increase DECAYLINEAR windows from 15 to 45-60 to dampen unnecessary high-frequency noise and lower turnover costs.
- [strategy_mutation] (beneficial) (medium): FX trend conditioning (1.0 + fx_trend) is a weak linear multiplier. Correlation to style anchors (0.869) is high. Mutation: replace direct multiplier with a cross-sectional rank-based regime-switch filter for USDRUB.
- [threshold_tuning] (beneficial) (medium): Illiquidity factor (Amihud variant) uses 20d volume mean. Given the cross-section of 50, liquidity is crucial. Mutation: change volume-mean window to 60d to align with the 60-day liquid universe selection criteria.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by extending DECAYLINEAR windows from 15 to 60 days.** — This reduces high-frequency sensitivity and lowers the turnover penalty by forcing the signal to capture broader trends, directly addressing the high turnover and autocorrelation observed.
2. **Replaced the linear FX trend multiplier with a cross-sectional rank-based filter.** — Linear multipliers are prone to outlier sensitivity and style correlation; a rank-based regime filter normalizes the impact of the USDRUB trend across the cross-section, improving independence from style anchors.
3. **Aligned volume mean calculation window with liquidity universe criteria (60 days).** — Matching the signal's internal normalization window to the universe construction parameters ensures that 'abnormal volume' is measured relative to the correct baseline, increasing signal fidelity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `526c8d38` | 13 | evolved | +2.6530 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7def41d8.py
+++ child/526c8d38.py
@@ -1,42 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format: (begin x secid)
+    # Unstack inputs for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Normalized Price-VWAP divergence as a proxy for execution pressure
-    # Divides by close to ensure unit-invariance, log-volumized to reflect relative liquidity confidence
-    pressure = (c - vw) / (c + 1e-9)
+    # 1. Microstructure: Amihud liquidity friction with 60-day abnormal volume baseline
+    # Extended window to 60d to match universe liquidity criteria for better stability
+    avg_vol = vol.rolling(60).mean() + 1e-9
+    abnormal_vol = vol / avg_vol
+    illiquidity = (np.log(h / (l + 1e-9))) / (vol + avg_vol * 0.01 + 1e-9)
 
-    # 2. Intraday volatility scaling using Parkinson range
-    # Filters signals during low-information/high-noise regimes; (H-L)/Close effectively normalizes volatility
-    parkinson = (np.log(h / (lo + 1e-9))**2)
-    vol_ratio = parkinson.rolling(5, min_periods=3).mean() / (parkinson.rolling(60, min_periods=20).mean() + 1e-9)
-    
-    # 3. Residual Alpha: Beta-neutral returns using a 20-day regression to remove market-wide noise
-    beta = REGBETA(ret, mkt, 20)
+    # 2. Residual Performance: Beta neutralization for idiosyncratic alpha isolation
+    # Using a blend of horizons to capture multi-regime beta dynamics
+    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
     res_ret = ret - beta.shift(1) * mkt
 
-    # 4. Alpha Assembly: Combining pressure and residual return
-    # Z-scoring ensures that the signal does not rely on absolute scale of price/ret
-    raw_signal = 0.6 * ZSCORE(res_ret) + 0.4 * ZSCORE(pressure)
+    # 3. Path Quality: ZSCORE range ratio as a volatility-regime dampener
+    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
+    path_quality = ZSCORE(range_vol_20 / (range_vol_60 + 1e-9))
+
+    # 4. Macro Conditioning: Cross-sectional rank-based filter for FX trend
+    # Replacing linear multiplier with RANK to reduce style correlation
+    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
+    fx_rank = RANK(fx_trend)
+
+    # 5. Signal Synthesis: Combine illiquidity and alpha factors with longer decay
+    # Increased DECAYLINEAR window from 15 to 60 to lower turnover and autocorrelation
+    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity * abnormal_vol), 60)
+    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 60)
     
-    # Apply regime conditioning: dampen signal when short-term volatility is anomalously high relative to long-term
-    # A larger denominator constant (1.0) ensures stability during volatile regime shifts
-    scaled_signal = raw_signal / (vol_ratio + 1.0)
+    # Integrate signals with path dampening and rank-based macro scaling
+    raw_signal = (liquidity_factor + alpha_factor) * (1.0 - 0.5 * path_quality)
+    conditioned_signal = raw_signal * (1.0 + fx_rank)
+    
+    # Smoothing for persistence
+    smoothed = EMA(conditioned_signal, 60)
 
-    # 5. Smoothing: Increased agility by moving to a 10-day window
-    # Improves responsiveness to short-term microstructure anomalies, reducing lag-based decay
-    smoothed = EMA(scaled_signal, 10)
-    
-    # Final cross-sectional normalization via ranking
+    # Final cross-sectional rank
     return RANK(smoothed)
```

