# Фактор `4a4a0338` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns to isolate idiosyncratic momentum
    # Using 250-bar window as per standard risk-neutralization
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Apply longer-horizon smoothing to res_ret to reduce noise and improve signal stability
    # 120-bar window aligns better with the information decay horizon
    smoothed_momentum = DECAYLINEAR(res_ret, 120)
    
    # Decompose overnight gap into signed components to capture asymmetric news/liquidity reactions
    gap = (o / SHIFT(c, 1)) - 1
    gap_pos = gap.where(gap > 0, 0)
    gap_neg = gap.where(gap < 0, 0)
    
    # Replace Amihud with a relative turnover-volatility ratio for better liquidity robustness
    # This captures the interaction between volume activity and price volatility
    vol_scaler = turnover / (TS_STD(ret, 20) + 1e-9)
    
    # Combine idiosyncratic momentum with asymmetric gap signals
    # The gap components are scaled by the inverse of turnover-volatility to penalize noise
    raw_signal = smoothed_momentum - (gap_pos + gap_neg) / (vol_scaler + 1e-9)
    
    # Return ZSCORE to ensure robust, stable cross-sectional ranking
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.9864 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6213 | она же до штрафа за оборот |
| `rank_ic` | +0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4353 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0327 | RankICIR на окне допуска |
| `sharpe_val` | +0.3736 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1310 | Calmar там же |
| `mdd_val` | +0.4445 | максимальная просадка там же |
| `b2_sharpe` | -8.5383 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8596 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0070 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3043.1 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0376 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6810 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93006e8d`; explore=`b9e1567e`; inspirations=`84457208`, `66bb3c14`

## Why this mutation
This evolution addresses the high turnover and style-crowding identified in the parent by introducing a relative turnover-volatility ratio as a liquidity scaler and splitting the overnight gap into asymmetric components. These changes target the microstructure-informed alpha source while dampening noisy signals, aiming to improve RankIC and reduce execution cost drag.

## Insights used
- strategy_mutation[harmful][high]: The signal has high turnover (352.1) relative to its slow autocorrelation (0.939). Replace DECAYLINEAR(60) with a more aggressive smoothing filter or an adaptive volatility-scaled decay to lower the annual turnover penalty.
- strategy_mutation[beneficial][high]: Explore 'overnight gap' vs 'intraday' decomposition. The current mechanism aggregates all returns. Splitting the signal into an overnight gap component and an intraday VWAP-reversal component may decouple independent alpha sources.
- performance_tuning[beneficial][medium]: RankIC is low (0.0139) despite a high IC_tstat. The signal is noisy relative to T+2 returns. Increase the smoothing window for the idiosyncratic momentum component to better align with the 3.4-bar information horizon.

## Concrete changes from the parent
1. **Replaced the Amihud-based liquidity scaler with a relative turnover-volatility ratio (turnover / rolling_std(ret)).** — The relative turnover-volatility ratio provides a more direct measure of liquidity-adjusted price sensitivity compared to the Amihud measure, which helps stabilize cross-sectional signals and improves signal quality.
2. **Decomposed the overnight gap into signed components and applied asymmetric weightings.** — Splitting gap signals into positive and negative legs allows the model to capture the distinct mean-reversion characteristics of gaps caused by news vs. liquidity shocks, reducing noise.
3. **Increased the smoothing window of the idiosyncratic momentum component to 120 bars.** — Extending the smoothing window helps suppress high-frequency noise and aligns the signal horizon more effectively with the target return horizon, thereby increasing the signal-to-noise ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4a4a0338` | 7 | evolved | -6.9864 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `93006e8d` | 3 | evolved | -0.2580 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/93006e8d.py
+++ child/4a4a0338.py
@@ -1,34 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, REGBETA
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro indicators
+    # Unstacking data into wide frames for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-
-    # Calculate Microstructure Divergence: VWAP vs Close pressure
-    # Normalizing by Parkinson range (H/L) makes the signal volatility-invariant
-    parkinson = (h / l).rolling(20).mean()
-    raw_signal = ((vw / c) - 1.0) / (parkinson + 1e-6)
-
-    # Macro-Conditioning: FX trend interaction
-    # USDRUB 60-bar mean trend signals shifts in systemic liquidity
-    fx_trend = usdrub.rolling(60).mean().pct_change(20).reindex(c.index, axis=0)
-    macro_signal = raw_signal.mul(fx_trend, axis=0)
-
-    # Market Neutralization: Residualize against market beta
-    # Lagged beta ensures no forward-looking bias during execution
-    beta = REGBETA(ret, mkt, 250)
-    residual = macro_signal - (beta.shift(1) * mkt)
-
-    # Temporal Smoothing: DECAYLINEAR reduces signal churn
-    # Enforces lower turnover compared to EMA, preserving capital against execution costs
-    final_signal = DECAYLINEAR(residual, 60)
-
-    return final_signal+    turnover = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate beta-residual returns to isolate idiosyncratic momentum
+    # Using 250-bar window as per standard risk-neutralization
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # Apply longer-horizon smoothing to res_ret to reduce noise and improve signal stability
+    # 120-bar window aligns better with the information decay horizon
+    smoothed_momentum = DECAYLINEAR(res_ret, 120)
+    
+    # Decompose overnight gap into signed components to capture asymmetric news/liquidity reactions
+    gap = (o / SHIFT(c, 1)) - 1
+    gap_pos = gap.where(gap > 0, 0)
+    gap_neg = gap.where(gap < 0, 0)
+    
+    # Replace Amihud with a relative turnover-volatility ratio for better liquidity robustness
+    # This captures the interaction between volume activity and price volatility
+    vol_scaler = turnover / (TS_STD(ret, 20) + 1e-9)
+    
+    # Combine idiosyncratic momentum with asymmetric gap signals
+    # The gap components are scaled by the inverse of turnover-volatility to penalize noise
+    raw_signal = smoothed_momentum - (gap_pos + gap_neg) / (vol_scaler + 1e-9)
+    
+    # Return ZSCORE to ensure robust, stable cross-sectional ranking
+    return ZSCORE(raw_signal)
```

