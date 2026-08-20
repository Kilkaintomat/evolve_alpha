# Фактор `18df6185` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
    beta = REGBETA(ret, mkt, 42)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
    # Captured as a fast-decaying signal to correct for temporary liquidity shocks
    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
    # This captures cross-sectional anomalies in response to market volatility/direction
    market_sensitivity = REGBETA(ret, mkt, 20)
    lead_lag = market_sensitivity * mkt.shift(1)

    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
    # Using a 60-day EMA for the trend to keep it responsive (replaces 126-day DECAYLINEAR)
    trend_signal = EMA(resid_ret, 60)
    combined_alpha = (0.5 * trend_signal) + (0.3 * v_pressure) + (0.2 * ZSCORE(lead_lag))

    # 5. Final RANK: Normalizing output for the long-only book
    # Rank ensures robustness to outliers in a cross-sectional framework
    return RANK(combined_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1753 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5380 | она же до штрафа за оборот |
| `rank_ic` | +0.0046 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7054 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1996 | RankICIR на окне допуска |
| `sharpe_val` | +0.5855 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7439 | Calmar там же |
| `mdd_val` | +0.3504 | максимальная просадка там же |
| `b2_sharpe` | +0.3172 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0465 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0681 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +145.0810 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7789 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61c9ee8e`; explore=`0fb9cc0e`; inspirations=`91914eac`, `61dbcde5`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism tied to market performance to capture microstructure anomalies, while simultaneously replacing the heavy DECAYLINEAR(126) with a faster, two-component signal blend to improve the RankIC decay and responsiveness. This hybrid strategy preserves the proven idiosyncratic return extraction while addressing the sluggish signal autocorrelation and poor recency performance observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag factor using LAGGED market returns correlated with current stock returns to capture microstructure anomalies
- [parameter_optimization][rigid][medium]: The 0.972 rank autocorrelation confirms a very slow-moving factor. Balance this by introducing a smaller, faster-decaying component.
- [mechanism_mutation][beneficial][high]: Incorporate a volume-price interplay mechanism like VWAP-close divergence or abnormal volume

## Concrete changes from the parent
1. **Introduced a lead-lag cross-sectional component using REGBETA correlation of past market moves to current returns.** — This captures lead-lag effects where specific stocks over- or under-react to market shifts, adding an informational edge not present in pure residual momentum.
2. **Replaced the single slow-moving DECAYLINEAR(126) with a blend of a fast-decaying microstructure component (VWAP divergence) and a medium-term idiosyncratic trend.** — The previous single-component approach was too slow (autocorr 0.972). Blending a faster signal reduces autocorrelation and improves recency-weighted RankICIR by capturing short-term microstructure alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `18df6185` | 24 | evolved | +1.1753 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61c9ee8e.py
+++ child/18df6185.py
@@ -1,42 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, DECAYLINEAR, REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core signals for cross-sectional processing
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unstack inputs for cross-sectional processing
+    c = panel['adj_close'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 63 bars
-    # Captured using a shorter window to stay responsive to regime changes
-    beta = REGBETA(ret, mkt_ret, 63)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures microstructure divergence without relying on raw volume volatility
-    v_pressure = (adj_close - vwap) / (adj_close + 1e-9)
+    # 1. Idiosyncratic return: Beta-neutralized return for market-orthogonality
+    beta = REGBETA(ret, mkt, 42)
+    resid_ret = ret - beta.shift(1) * mkt
 
-    # 3. Cross-sectional Volatility Normalization: Dampen alpha in volatile states
-    # TS_STD of the residual returns helps stabilize the alpha during regime shifts
-    vol_norm = 1.0 / (TS_STD(resid_ret, 60) + 1e-9)
+    # 2. Microstructure: VWAP-close divergence as a reversal/mean-reversion pressure
+    # Captured as a fast-decaying signal to correct for temporary liquidity shocks
+    v_pressure = ZSCORE((c - vwap) / (c + 1e-9))
 
-    # 4. Macro Regime Filter: Cross-sectional FX sensitivity proxy
-    # Dampen signals when USD-RUB volatility exceeds rolling norm
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 3. Lead-Lag mechanism: sensitivity of stock returns to previous market regime
+    # This captures cross-sectional anomalies in response to market volatility/direction
+    market_sensitivity = REGBETA(ret, mkt, 20)
+    lead_lag = market_sensitivity * mkt.shift(1)
 
-    # 5. Combined Alpha: Balance momentum, microstructure, and volatility guards
-    raw_alpha = (0.5 * trend_signal + 0.5 * v_pressure) * vol_norm
-    filtered_alpha = raw_alpha * regime_filter
+    # 4. Signal Synthesis: Blend slow idiosyncratic trend with fast microstructure
+    # Using a 60-day EMA for the trend to keep it responsive (replaces 126-day DECAYLINEAR)
+    trend_signal = EMA(resid_ret, 60)
+    combined_alpha = (0.5 * trend_signal) + (0.3 * v_pressure) + (0.2 * ZSCORE(lead_lag))
 
-    # 6. Smoothing: Moderate decay linear window (40 bars)
-    # Reduces turnover while keeping the information horizon fresh
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 40)
-
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed_alpha)+    # 5. Final RANK: Normalizing output for the long-only book
+    # Rank ensures robustness to outliers in a cross-sectional framework
+    return RANK(combined_alpha)
```

