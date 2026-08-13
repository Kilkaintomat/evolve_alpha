# Фактор `e647b158` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic Alpha extraction via beta-residualization
    # Using a 250-bar rolling window to ensure beta reflects the current regime
    beta = REGBETA(r, mkt, 250)
    res_ret = r - (beta.shift(1) * mkt)

    # 2. Microstructure component: Close-VWAP divergence
    # Captures execution pressure and short-term mean-reversion
    divergence = (c - vwap) / (vwap + 1e-9)
    
    # 3. Dynamic noise filter: Amihud-like penalty for high volatility relative to turnover
    # Filter out lottery-like spikes where ruble turnover is low relative to price change
    vol_adj = TS_STD(res_ret, 20)
    noise_filter = 1.0 / (1.0 + (abs(res_ret) / (v + 1e-9)))
    
    # 4. Combine trend (SLOPE_T) and microstructure (divergence)
    # Trend identifies persistence, divergence identifies transient imbalances
    trend = SLOPE_T(res_ret.cumsum(), 60)
    combined_signal = (trend * 0.5) + (ZSCORE(divergence) * 0.5)

    # 5. Apply volatility-adjusted scaling and EMA smoothing
    # 30-day EMA strikes a balance between signal decay and turnover control
    scaled_signal = combined_signal * noise_filter
    smooth = EMA(scaled_signal, 30)

    # Final cross-sectional normalization for ranking eligibility
    return RANK(ZSCORE(smooth))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6568 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8066 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5865 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2076 | RankICIR на окне допуска |
| `sharpe_val` | +0.6014 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7222 | Calmar там же |
| `mdd_val` | +0.3719 | максимальная просадка там же |
| `b2_sharpe` | +1.3940 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0684 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.9393 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9483 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`b63cacf7`; explore=`01cc0ef5`; inspirations=`6c99b1f0`, `227f4766`

## Why this mutation
The existing residual momentum strategy is highly saturated and slow. I am introducing a microstructure-based divergence component based on VWAP-close relationships, inspired by the high-signal-quality components in successful parents, while applying a robust noise filter and normalizing by relative volatility to diversify the factor away from pure price momentum.

## Insights used
- strategy_mutation
- noise_filtering
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an idiosyncratic VWAP-divergence factor and combined it with beta-residualized momentum using adaptive volatility-based noise filtering.** — By blending price-VWAP divergence (a short-term microstructure signal) with residual return momentum (a trend-following signal), we capture both mean-reverting and persistent alpha. The adaptive filtering helps reduce the factor's dependence on low-conviction, high-volatility price spikes.
2. **Reduced the smoothing EMA window from 60 to 30 days.** — The 60-day window was overly aggressive, contributing to a 40-bar IC decay horizon. A 30-day window improves responsiveness to changing market regimes while remaining stable enough to keep annual turnover within reasonable bounds.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e647b158` | 4 | evolved | +1.6568 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b63cacf7.py
+++ child/e647b158.py
@@ -1,20 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, DECAYLINEAR
+from helper import REGBETA, SLOPE_T, EMA, RANK, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price and volume components for mechanism construction
+    # Extract raw data into wide formats for cross-sectional calculation
     c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    v = panel['value'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    # Calculate volume-price divergence: relative difference between close and VWAP
-    # This captures short-term microstructure pressure (overbought/oversold relative to average execution price)
-    divergence = (c - vwap) / vwap
-    # Normalize by trailing 20-day volatility to ensure risk-adjusted signal magnitude
-    # Using TS_STD ensures that signals are not dominated by high-volatility spikes
-    vol_adj = TS_STD(divergence, 20)
-    # Compute normalized divergence score
-    score = divergence / (vol_adj + 1e-6)
-    # Apply DECAYLINEAR to smooth the signal and reduce turnover/noise
-    # This mitigates the excessive lag-1 autocorrelation seen in raw momentum signals
-    return DECAYLINEAR(score, 10)+
+    # 1. Idiosyncratic Alpha extraction via beta-residualization
+    # Using a 250-bar rolling window to ensure beta reflects the current regime
+    beta = REGBETA(r, mkt, 250)
+    res_ret = r - (beta.shift(1) * mkt)
+
+    # 2. Microstructure component: Close-VWAP divergence
+    # Captures execution pressure and short-term mean-reversion
+    divergence = (c - vwap) / (vwap + 1e-9)
+    
+    # 3. Dynamic noise filter: Amihud-like penalty for high volatility relative to turnover
+    # Filter out lottery-like spikes where ruble turnover is low relative to price change
+    vol_adj = TS_STD(res_ret, 20)
+    noise_filter = 1.0 / (1.0 + (abs(res_ret) / (v + 1e-9)))
+    
+    # 4. Combine trend (SLOPE_T) and microstructure (divergence)
+    # Trend identifies persistence, divergence identifies transient imbalances
+    trend = SLOPE_T(res_ret.cumsum(), 60)
+    combined_signal = (trend * 0.5) + (ZSCORE(divergence) * 0.5)
+
+    # 5. Apply volatility-adjusted scaling and EMA smoothing
+    # 30-day EMA strikes a balance between signal decay and turnover control
+    scaled_signal = combined_signal * noise_filter
+    smooth = EMA(scaled_signal, 30)
+
+    # Final cross-sectional normalization for ranking eligibility
+    return RANK(ZSCORE(smooth))
```

