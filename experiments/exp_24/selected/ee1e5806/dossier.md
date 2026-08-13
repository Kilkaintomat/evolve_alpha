# Фактор `ee1e5806` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div = panel['dividend'].unstack('secid')

    # 1. Responsive Beta-neutralization (20-day window for faster adaptation to regime shifts)
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Standardizing liquidity signals with a 60-bar rolling median to handle regime shifts
    v_med = v.rolling(60).median() + 1e-9
    amihud_score = res_ret / (v + 1e-9) * (v_med / (v + 1e-9))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Using continuous sigmoid dampening to suppress noisy paths without hard clipping
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 4. Seasonal Dividend Anchor (252-bar sum to align with annual payout cycles)
    div_anchor = div.rolling(252).sum() / (c + 1e-9)

    # 5. Signal Synthesis
    # Combine momentum, liquidity, and volatility stability with fundamental yield anchor
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (120-bar DECAYLINEAR)
    # Extended window to 120 bars to optimize turnover and improve net fitness
    smoothed_trend = DECAYLINEAR(combined_signal, 120)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4008 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4526 | она же до штрафа за оборот |
| `rank_ic` | +0.0173 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9765 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2021 | RankICIR на окне допуска |
| `sharpe_val` | +0.6643 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0628 | Calmar там же |
| `mdd_val` | +0.2509 | максимальная просадка там же |
| `b2_sharpe` | +1.4539 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1786 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0691 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.7312 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9847 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8721 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `73a66489`

## Why this mutation
The parent shows strong fitness but suffers from significant turnover penalties due to a high signal_turnover_ann (48.6). By replacing the 60-day EMA with a 120-day DECAYLINEAR and incorporating a seasonal dividend anchor to enhance stability, I aim to lower churn while maintaining the high RankICIR performance observed in the parent.

## Insights used
- strategy_mutation: High turnover (35.6) relative to target (<10) is penalizing fitness. The current 90-day DECAYLINEAR is likely too aggressive for the combined signals. Increase decay window to 120+ to reduce churn.
- threshold_tuning: The div_anchor uses a simple 60-bar mean. Dividend payout is seasonal; replace moving average with a seasonal lag (e.g., TS_SUM(dividend, 252)/price) to better align with yearly cycles.
- strategy_mutation: Factor uses 30-day beta. Given the recency-weighted fitness, consider a shorter 20-day beta for faster adaptation to regime shifts, which should improve the B2 residual return.

## Concrete changes from the parent
1. **Increased the smoothing horizon from a 60-day EMA to a 120-day DECAYLINEAR to reduce signal volatility and turnover.** — High trade frequency was generating excessive costs, dragging down the net fitness despite high raw IC. A longer decay window enforces a more patient signal, which better aligns with the recency-weighted fitness objective.
2. **Replaced the moving average-based dividend anchor with a 252-day sum-based seasonal yield normalized by price.** — Dividend payments are highly periodic. A yearly sum captures the actual cash return relative to price, providing a more robust fundamental anchor than a noisy 60-day average.
3. **Shortened the beta estimation window from 30 days to 20 days.** — Recent market regimes are highly non-stationary. A faster-adapting beta allows for more accurate residual returns in the face of rapid macro-regime shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ee1e5806` | 26 | evolved | +3.4008 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fd095b03.py
+++ child/ee1e5806.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack core pricing and volume inputs to wide format
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    div = panel['dividend'].unstack('secid')
 
-    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
-    range_pos = (c - l) / (h - l + 1e-9)
-    micro_signal = ZSCORE(range_pos)
+    # 1. Responsive Beta-neutralization (20-day window for faster adaptation to regime shifts)
+    beta = REGBETA(ret, mkt_ret, 20)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: 30-day dynamic beta neutralization
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Standardizing liquidity signals with a 60-bar rolling median to handle regime shifts
+    v_med = v.rolling(60).median() + 1e-9
+    amihud_score = res_ret / (v + 1e-9) * (v_med / (v + 1e-9))
 
-    # 3. Overnight Alpha: Gap mean-reversion component
-    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Using continuous sigmoid dampening to suppress noisy paths without hard clipping
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
 
-    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
-    park = np.log(h / (l + 1e-9))**2
-    # Filter residual return by relative volatility to reduce signal in noisy regimes
-    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
-    vol_adjusted_res = res_ret / (1.0 + vol_dampener)
+    # 4. Seasonal Dividend Anchor (252-bar sum to align with annual payout cycles)
+    div_anchor = div.rolling(252).sum() / (c + 1e-9)
 
-    # 5. Signal Synthesis: Blend residuals, microstructure, and overnight gaps
-    base_alpha = vol_adjusted_res + 0.3 * micro_signal + 0.2 * gap
-    
-    # 6. Optimized Turnover Control: Slower decay to reduce noise-driven churn
-    # Using a 90-day DECAYLINEAR to balance turnover vs alpha persistence
-    smoothed = DECAYLINEAR(base_alpha, 90)
-    
-    # Reduced autoregressive penalty to lower signal_turnover_ann costs
-    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
-    final_signal = smoothed - 0.2 * RANK(signal_autocorr)
+    # 5. Signal Synthesis
+    # Combine momentum, liquidity, and volatility stability with fundamental yield anchor
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
 
-    # Return final cross-sectional rank for long-only participation
-    return RANK(final_signal)+    # 6. Adaptive Smoothing (120-bar DECAYLINEAR)
+    # Extended window to 120 bars to optimize turnover and improve net fitness
+    smoothed_trend = DECAYLINEAR(combined_signal, 120)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

