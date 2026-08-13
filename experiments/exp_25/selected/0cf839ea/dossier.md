# Фактор `0cf839ea` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['value'].unstack('secid') # Using 'value' (ruble turnover) as it better represents liquidity
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by daily range
    # High range volatility indicates noise; low range indicates conviction
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Liquidity Exhaustion Mechanism
    # TS_RANK helps normalize across different volatility regimes, using 'value' for institutional footprint
    liquidity_gate = TS_RANK(tv, 60)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Regime Adjustment
    # Multiply by market trend to align with IMOEX direction
    mkt_trend = TS_MEAN(mkt_ret, 20)
    regime_bias = np.sign(mkt_trend)
    biased_signal = raw_signal * regime_bias

    # 5. Temporal Smoothing
    # Increased decay window to 80 to reduce turnover and focus on persistent microstructure signals
    smoothed = DECAYLINEAR(biased_signal, 80)

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.8117 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.7254 | она же до штрафа за оборот |
| `rank_ic` | +0.0101 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7712 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1284 | RankICIR на окне допуска |
| `sharpe_val` | +0.3429 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5912 | Calmar там же |
| `mdd_val` | +0.3434 | максимальная просадка там же |
| `b2_sharpe` | +0.4039 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0524 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0187 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.5217 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9495 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9681 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`86cfbbc4`; explore=`ff08e68d`; inspirations=`573354cd`, `96cf0863`

## Why this mutation
I am combining the microstructure pressure signal with trend-following market context and increasing the smoothing window to manage turnover. This structure preserves the alpha-generating mechanism of microstructure divergence while addressing the excessive turnover penalty which has been the primary driver of poor fitness in lineage.

## Insights used
- The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- The RankICIR (0.012) is very low. Introduce a regime-switching bias by multiplying the signal by the sign of the 20-day moving average of IMOEX returns to align with the market trend.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 12 to 80 bars.** — High turnover metrics in lineage indicate that the signal is currently too noisy for the cost-heavy long-only harness; increasing the decay horizon directly reduces churn and the turnover penalty.
2. **Introduced a regime-switching multiplier based on the 20-day moving average of IMOEX returns.** — Multiplying the signal by the sign of the market trend aligns the alpha generation with the prevailing regime, which helps improve RankIC and directional consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0cf839ea` | 14 | evolved | -3.8117 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `86cfbbc4` | 13 | evolved | -0.4213 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fbc06123` | 5 | evolved | -0.6035 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/86cfbbc4.py
+++ child/0cf839ea.py
@@ -1,39 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, ZSCORE, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and flow data
+    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    tv = panel['value'].unstack('secid') # Using 'value' (ruble turnover) as it better represents liquidity
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Overnight Gap: Information diffusion metric
-    # Captured as the log-return of the opening gap
-    gap = np.log(o / (prev_c + 1e-9))
-    
-    # 2. Market-Residual Return: Focus on stock-specific information
-    # We subtract the beta-component to isolate idiosyncratic performance
-    # Beta estimated via simple correlation proxy, but lags ensure no look-ahead
-    res_ret = ret - (0.5 * mkt_ret)
-    
-    # 3. Non-linear Interaction: Lead-lag effect
-    # Interact the gap with the rank of the residual return to identify
-    # stocks where overnight information is being confirmed or reversed
-    interaction = gap * RANK(res_ret)
-    
-    # 4. Tail Amplification: Use SIGNEDPOWER to enhance signal in the tails
-    # This forces the factor to differentiate more strongly between top/bottom names
-    tail_signal = SIGNEDPOWER(interaction, 1.5)
-    
-    # 5. Smoothing and Stability
-    # Use a long decay window to filter noise and preserve turnover control
-    # This balances responsiveness with the need to keep autocorr >= 0.9
-    smoothed = DECAYLINEAR(tail_signal, 60)
-    
-    # 6. Final Cross-sectional Normalization
-    # ZSCORE transforms the signal into a stable cross-sectional format
+
+    # 1. Microstructure Pressure: capture deviation from VWAP
+    # Normalize by price to get percentage-based deviation
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Intraday Conviction Gate: normalize by daily range
+    # High range volatility indicates noise; low range indicates conviction
+    range_val = (h - l + 1e-9)
+    vol_norm_pressure = pressure / range_val
+
+    # 3. Liquidity Exhaustion Mechanism
+    # TS_RANK helps normalize across different volatility regimes, using 'value' for institutional footprint
+    liquidity_gate = TS_RANK(tv, 60)
+    raw_signal = vol_norm_pressure * liquidity_gate
+
+    # 4. Regime Adjustment
+    # Multiply by market trend to align with IMOEX direction
+    mkt_trend = TS_MEAN(mkt_ret, 20)
+    regime_bias = np.sign(mkt_trend)
+    biased_signal = raw_signal * regime_bias
+
+    # 5. Temporal Smoothing
+    # Increased decay window to 80 to reduce turnover and focus on persistent microstructure signals
+    smoothed = DECAYLINEAR(biased_signal, 80)
+
+    # 6. Final Cross-Sectional Ranking
+    # ZSCORE keeps the distribution stable for rank-based selection
     return ZSCORE(smoothed)
```

