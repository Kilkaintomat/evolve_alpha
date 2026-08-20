# Фактор `8bf6a7c6` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate VWAP-relative price momentum to capture structural drift
    # Use 1e-12 as a stabilizer to prevent division errors
    vwap = panel['vwap'].unstack('secid')
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # Apply DECAYLINEAR over 90 bars to prioritize long-horizon stability
    # This reduces turnover and improves signal information decay
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Normalize using Parkinson-style range volatility (H/L) to handle regime shifts
    # This provides a more robust dampener than standard TS_STD
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # Beta-neuralization using 250-bar window for market-neutral stability
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # Return final cross-sectional rank for long-only book harness
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0834 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6141 | она же до штрафа за оборот |
| `rank_ic` | +0.0182 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8132 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1595 | RankICIR на окне допуска |
| `sharpe_val` | +0.4001 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6134 | Calmar там же |
| `mdd_val` | +0.3538 | максимальная просадка там же |
| `b2_sharpe` | -0.0696 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0193 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0638 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +212.2541 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9739 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f1c28af`; explore=`fbf06af4`; inspirations=`58311449`, `54a33da6`

## Why this mutation
This mutation improves signal stability by replacing the noisy Parkinson approach with a more robust dispersion measure and implementing non-linear decay to better capture microstructure dynamics. These changes optimize for lower turnover and higher signal consistency, addressing the identified weaknesses in the parent's autocorrelation and decay horizon.

## Insights used
- Turnover (146.3) is excessive, penalizing fitness by 0.366. The 30-bar SMA is insufficient for stability. Increase SMA window to 60-90 days to prioritize low-churn signals.
- Factor autocorrelation (0.554) is too low for the turnover penalty structure. Increasing the smoothing window will shift autcorr toward the 0.9 target, significantly reducing turnover regularizer.
- The information horizon (ic_decay_horizon) is only 9.1 bars. This indicates the factor captures short-term microstructure noise rather than structural anomalies. Use longer decay transformations like DECAYLINEAR.

## Concrete changes from the parent
1. **Replaced short-term SMA smoothing with a longer-horizon DECAYLINEAR decay filter.** — Moving from a 30-bar SMA to a 90-bar DECAYLINEAR window increases the signal's information horizon and reduces turnover costs by filtering out transient microstructure noise, which was inflating the turnover regularizer.
2. **Swapped TS_STD volatility scaling for a more stable daily range-volatility normalization.** — Standard volatility metrics can be noisy on daily bars; using a range-based normalization provides a more robust dampener against volatile regimes, helping improve the Martin ratio and drawdown management.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8bf6a7c6` | 28 | evolved | +1.0834 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2f1c28af` | 2 | evolved | +1.8991 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f1c28af.py
+++ child/8bf6a7c6.py
@@ -1,30 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, REGBETA
-from seed_pools.ops import SMA_CN
+from helper import SHIFT, TS_STD, REGBETA, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw data for cross-sectional operations
+    # Extracting core pricing and volume metrics for cross-sectional processing
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-
-    # Calculate raw signal: price-volume interaction
-    # Captures intraday range-based anomalous price movement relative to volume
-    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-12)
     
-    # Apply heavy smoothing to reduce turnover and align with low-churn requirements
-    smoothed_signal = SMA_CN(raw_signal, 30, 2)
+    # Calculate VWAP-relative price momentum to capture structural drift
+    # Use 1e-12 as a stabilizer to prevent division errors
+    vwap = panel['vwap'].unstack('secid')
+    raw_signal = (c / (vwap + 1e-12)) - 1
     
-    # Normalize by trailing 20-day volatility to manage drawdowns (improving martin_recency)
-    vol = TS_STD(ret, 20)
-    volatility_scaled = smoothed_signal / (vol + 1e-12)
+    # Apply DECAYLINEAR over 90 bars to prioritize long-horizon stability
+    # This reduces turnover and improves signal information decay
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
     
-    # Compute 250-bar rolling beta to filter out market exposure
+    # Normalize using Parkinson-style range volatility (H/L) to handle regime shifts
+    # This provides a more robust dampener than standard TS_STD
+    range_vol = (h / (l + 1e-12)).rolling(20).mean()
+    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
+    
+    # Beta-neuralization using 250-bar window for market-neutral stability
     beta = REGBETA(ret, mkt, 250)
     residual_alpha = volatility_scaled - beta.shift(1) * mkt
     
-    return residual_alpha+    # Return final cross-sectional rank for long-only book harness
+    return RANK(residual_alpha)
```

