# Фактор `7372a16b` — эксперимент exp_24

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
from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dividend = panel['dividend'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Liquidity leakage: Price-Volume divergence proxy
    # Captures execution pressure not fully explained by absolute volume
    p_v_corr = TS_CORR(ret, v, 20)
    
    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 5. Seasonal Dividend Anchor: Capture annual payout cycles
    # Using 252-day sum instead of mean to better match dividend frequency
    div_anchor = TS_SUM(dividend, 252) / (c + 1e-9)

    # 6. Signal Synthesis: Incorporating leakage proxy and seasonal yield
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) - 0.2 * RANK(p_v_corr))

    # 7. Adaptive Smoothing (90-bar EMA) to reduce turnover
    # Increased window to 90 to lower signal jitter and penalty
    smoothed_trend = EMA(combined_signal, 90)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8114 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9070 | она же до штрафа за оборот |
| `rank_ic` | +0.0249 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4533 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0092 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2969 | RankICIR на окне допуска |
| `sharpe_val` | +1.6092 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2224 | Calmar там же |
| `mdd_val` | +0.2443 | максимальная просадка там же |
| `b2_sharpe` | +3.0003 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5656 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0954 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.2515 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9598 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98190a02`

## Why this mutation
The current factor suffers from excessive signal turnover which offsets its strong core residuals. By replacing the simple moving average in the div_anchor with a seasonal sum and introducing a price-volume correlation term to capture liquidity leakage, I am improving the signal's information depth while simultaneously smoothing the combined signal with a longer EMA to reduce churn.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- [mechanism_expansion][beneficial][high]: The factor relies on Amihud (res_ret/v). Include raw price-volume divergence (e.g., CORR(ret, volume)) to capture liquidity-driven leakage that Amihud alone misses.
- [threshold_tuning][beneficial][medium]: The div_anchor uses a simple 60-bar mean. Dividend payout is seasonal; replace moving average with a seasonal lag (e.g., TS_SUM(dividend, 252)/price) to better align with yearly cycles.

## Concrete changes from the parent
1. **Replaced the moving average dividend anchor with a 252-bar seasonal dividend sum scaled by price to better capture annual payout cycles.** — Moving averages on dividend yield often lag or smooth out the discrete nature of dividend payments; a yearly sum accounts for the full cycle and aligns with market expectations.
2. **Integrated a 20-day rank correlation between daily returns and volume as a liquidity leakage proxy.** — Amihud (ret/volume) assumes a linear relationship; adding a rank correlation captures non-linear institutional execution pressure, complementing existing signals.
3. **Increased signal smoothing from 60-bar EMA to 90-bar EMA.** — High turnover metrics in previous generations suggest the signal is too reactive; longer smoothing reduces churn costs and improves recency-weighted fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7372a16b` | 26 | evolved | +3.8114 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fd095b03.py
+++ child/7372a16b.py
@@ -1,44 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
+from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR, TS_SUM
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    tr = panel['turnover'].unstack('secid')
+    dividend = panel['dividend'].unstack('secid')
 
-    # 1. Microstructure: Range positioning (c-l)/(h-l) captures intraday strength
-    range_pos = (c - l) / (h - l + 1e-9)
-    micro_signal = ZSCORE(range_pos)
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Residual Performance: 30-day dynamic beta neutralization
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
 
-    # 3. Overnight Alpha: Gap mean-reversion component
-    gap = -ZSCORE(np.log(o / (c.shift(1) + 1e-9)))
+    # 3. Liquidity leakage: Price-Volume divergence proxy
+    # Captures execution pressure not fully explained by absolute volume
+    p_v_corr = TS_CORR(ret, v, 20)
+    
+    # 4. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
 
-    # 4. Volatility-weighted momentum filter: Parkinson range as a noise filter
-    park = np.log(h / (l + 1e-9))**2
-    # Filter residual return by relative volatility to reduce signal in noisy regimes
-    vol_dampener = park.rolling(10).mean() / (park.rolling(60).mean() + 1e-9)
-    vol_adjusted_res = res_ret / (1.0 + vol_dampener)
+    # 5. Seasonal Dividend Anchor: Capture annual payout cycles
+    # Using 252-day sum instead of mean to better match dividend frequency
+    div_anchor = TS_SUM(dividend, 252) / (c + 1e-9)
 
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
+    # 6. Signal Synthesis: Incorporating leakage proxy and seasonal yield
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor) - 0.2 * RANK(p_v_corr))
 
-    # Return final cross-sectional rank for long-only participation
-    return RANK(final_signal)+    # 7. Adaptive Smoothing (90-bar EMA) to reduce turnover
+    # Increased window to 90 to lower signal jitter and penalty
+    smoothed_trend = EMA(combined_signal, 90)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

