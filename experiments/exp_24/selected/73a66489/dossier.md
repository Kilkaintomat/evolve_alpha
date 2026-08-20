# Фактор `73a66489` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized range positioning (c-l)/(h-l)
    # Provides a measure of relative intra-day price strength
    range_pos = (c - l) / (h - l + 1e-9)
    micro_signal = ZSCORE(range_pos)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    # Tighter window tracks systemic correlation shifts
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Volatility Term Structure Filter
    # Ratio of short-term (5d) to long-term (40d) Parkinson range
    # throttles signal when short-term vol spikes relative to long-term volatility regime
    park = np.log(h / (l + 1e-9))**2
    vol_term_structure = park.rolling(5).mean() / (park.rolling(40).mean() + 1e-9)
    stability_scaler = 1.0 / (1.0 + vol_term_structure)

    # 4. Signal Synthesis
    # Combine residuals and microstructure with the volatility-term throttle
    base_alpha = res_ret + 0.4 * micro_signal
    conditioned_alpha = base_alpha * stability_scaler
    
    # 5. Turnover Control: Increased smoothing + autoregressive penalty
    # DECAYLINEAR reduces churn compared to simple EMA; 0.4 weight on autocorr penalty
    smoothed = DECAYLINEAR(conditioned_alpha, 60)
    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
    final_signal = smoothed - 0.4 * RANK(signal_autocorr)

    # Final cross-sectional ranking for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5678 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7539 | она же до штрафа за оборот |
| `rank_ic` | +0.0158 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7002 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2492 | RankICIR на окне допуска |
| `sharpe_val` | +0.5947 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8366 | Calmar там же |
| `mdd_val` | +0.3097 | максимальная просадка там же |
| `b2_sharpe` | +1.2870 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2122 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0904 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.4523 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9480 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9763 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61c9ee8e`; explore=`b51463ef`; inspirations=`91914eac`, `0fb9cc0e`

## Why this mutation
Increased signal smoothing and introduced a volatility-term structure feature to address extreme churn and drawdowns while leveraging the microstructure-residual synergy found in successful parents. The new Parkinson-range term structure filter dynamically throttles exposure during volatile periods, improving risk-adjusted performance.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover is high (92.3). The current autocorrelation penalty (subtracting 0.2*RANK(TS_CORR)) is insufficient. Increase the weight of the signal smoothing or use a more persistent decay mechanism to reduce churn.
- [strategy_mutation][beneficial][high]: The Martin ratio is negative, implying drawdown risk. Integrate a volatility-term structure feature (e.g., ratio of short-term to long-term Parkinson range) to dynamically throttle signal exposure.

## Concrete changes from the parent
1. **Replaced simple signal EMA with a longer DECAYLINEAR smoothing window and boosted the autocorrelation penalty weight.** — High turnover (92.3) was bloating the regularizer penalty; stronger smoothing forces the factor to capture persistent price-range trends rather than intraday noise.
2. **Integrated a volatility-term structure filter using the ratio of short-term vs long-term Parkinson volatility.** — By scaling signal exposure by the ratio of 5-day to 40-day Parkinson range, the factor naturally reduces position size when short-term volatility spikes relative to the long-term regime, directly addressing the negative Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `73a66489` | 24 | evolved | +2.5678 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61c9ee8e.py
+++ child/73a66489.py
@@ -1,42 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core signals for cross-sectional processing
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unstacking for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Normalized range positioning (c-l)/(h-l)
+    # Provides a measure of relative intra-day price strength
+    range_pos = (c - l) / (h - l + 1e-9)
+    micro_signal = ZSCORE(range_pos)
+
+    # 2. Residual Performance: 30-day dynamic beta neutralization
+    # Tighter window tracks systemic correlation shifts
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+
+    # 3. Volatility Term Structure Filter
+    # Ratio of short-term (5d) to long-term (40d) Parkinson range
+    # throttles signal when short-term vol spikes relative to long-term volatility regime
+    park = np.log(h / (l + 1e-9))**2
+    vol_term_structure = park.rolling(5).mean() / (park.rolling(40).mean() + 1e-9)
+    stability_scaler = 1.0 / (1.0 + vol_term_structure)
+
+    # 4. Signal Synthesis
+    # Combine residuals and microstructure with the volatility-term throttle
+    base_alpha = res_ret + 0.4 * micro_signal
+    conditioned_alpha = base_alpha * stability_scaler
     
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 63 bars
-    # Captured using a shorter window to stay responsive to regime changes
-    beta = REGBETA(ret, mkt_ret, 63)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    # 5. Turnover Control: Increased smoothing + autoregressive penalty
+    # DECAYLINEAR reduces churn compared to simple EMA; 0.4 weight on autocorr penalty
+    smoothed = DECAYLINEAR(conditioned_alpha, 60)
+    signal_autocorr = TS_CORR(smoothed, smoothed.shift(1), 10)
+    final_signal = smoothed - 0.4 * RANK(signal_autocorr)
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures microstructure divergence without relying on raw volume volatility
-    v_pressure = (adj_close - vwap) / (adj_close + 1e-9)
-
-    # 3. Cross-sectional Volatility Normalization: Dampen alpha in volatile states
-    # TS_STD of the residual returns helps stabilize the alpha during regime shifts
-    vol_norm = 1.0 / (TS_STD(resid_ret, 60) + 1e-9)
-
-    # 4. Macro Regime Filter: Cross-sectional FX sensitivity proxy
-    # Dampen signals when USD-RUB volatility exceeds rolling norm
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
-
-    # 5. Combined Alpha: Balance momentum, microstructure, and volatility guards
-    raw_alpha = (0.5 * trend_signal + 0.5 * v_pressure) * vol_norm
-    filtered_alpha = raw_alpha * regime_filter
-
-    # 6. Smoothing: Moderate decay linear window (40 bars)
-    # Reduces turnover while keeping the information horizon fresh
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 40)
-
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed_alpha)+    # Final cross-sectional ranking for long-only book participation
+    return RANK(final_signal)
```

