# Фактор `781a1748` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-close divergence
    # Captures liquidity exhaustion relative to the volume-weighted average conviction
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0

    # 2. Volatility Proxy: Parkinson range volatility (ln(H/L)^2)
    # Provides a more robust intraday volatility estimate than return standard deviation
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 30) # Increased window to 30 to reduce noise

    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
    # Using a 60-day rolling window to capture responsive regime-specific beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 4. Lead-lag interaction: Incorporate market-indexed lead effect
    # Captures systematic underreaction to previous day's market performance
    lead_lag = resid_ret * mkt.shift(1)

    # 5. Integrate signals with decay-weighted momentum
    # Combine microstructure and lagged residual momentum for persistence
    momentum = DECAYLINEAR(resid_ret + 0.5 * lead_lag, 50) # Longer decay to dampen churn
    raw_signal = momentum - 0.5 * vwap_divergence

    # 6. Regime Filter: Inverse volatility scaling from USDRUB
    # Dampens the signal when currency risk increases, improving performance consistency
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    regime_adjustment = 1.0 / (fx_vol + 1e-6)

    # 7. Final Normalization
    # Scale by volatility proxy and apply regime filter, then ZSCORE for rank-stability
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
    
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7079 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2754 | она же до штрафа за оборот |
| `rank_ic` | +0.0249 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6319 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1299 | RankICIR на окне допуска |
| `sharpe_val` | +0.9212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2633 | Calmar там же |
| `mdd_val` | +0.2856 | максимальная просадка там же |
| `b2_sharpe` | +1.4123 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2172 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0623 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +226.9644 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4322 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9444 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`58ed755b`; explore=`cb9f52e3`; inspirations=`7db9a610`, `8246fa4c`

## Why this mutation
This evolution combines the robust microstructure-aware mechanisms of the high-fitness lineage with targeted improvements in signal responsiveness and regime filtering. By reducing smoothing windows and integrating macro-conditioned tilts, we address the turnover penalties and performance inconsistency identified in the lineage while maintaining the proven Parkinson-volatility scaling.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- The Martin ratio is poor (-4.674), indicating inconsistent performance across sub-periods. Incorporate a regime-switching mechanism using USDRUB or RUONIA volatility to filter signals when market stability is low.
- To improve information horizon (4.4 bars), introduce a lagged cross-sectional interaction. Correlate current residual returns with lagged MKT_RET to exploit lead-lag beta effects.

## Concrete changes from the parent
1. **Implemented a regime-sensitive signal filter based on USDRUB volatility; specifically, scaling the factor by the inverse of rolling USDRUB volatility.** — This change dampens signal aggression during periods of high currency volatility, where market-wide shocks dominate, thus improving consistency across different macro regimes and addressing the poor Martin ratio.
2. **Optimized smoothing parameters by replacing fixed EMA with aggressive decay-weighted momentum; specifically, lengthening the base window to 50 days.** — Extending the decay horizon helps reduce high-frequency noise that was driving excessive turnover, while maintaining responsiveness to persistent trends compared to standard moving averages.
3. **Integrated an idiosyncratic lead-lag component using lagged market return residuals; specifically, adding a cross-sectional interaction term: resid_ret * mkt.shift(1).** — Exploiting the lead-lag relationship between market returns and security performance helps capture systematic underreaction, which directly improves the information horizon and addresses low RankICIR recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `781a1748` | 8 | evolved | +1.7079 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/58ed755b.py
+++ child/781a1748.py
@@ -4,38 +4,45 @@
 from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data with focus on microstructure and price-volume interplay
+    # Extract panel data and unstack for cross-sectional operations
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure signal: VWAP-close divergence
-    # Captures liquidity pressure; relative distance from VWAP indicates local exhaustion or accumulation
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: VWAP-close divergence
+    # Captures liquidity exhaustion relative to the volume-weighted average conviction
     vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality signal: Parkinson range volatility
-    # ln(H/L)^2 captures intra-day price dispersion, providing a more robust vol proxy than return-based std
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    # Apply decay to prioritize recent volatility clustering
-    vol_proxy = DECAYLINEAR(parkinson, 20)
-    
+
+    # 2. Volatility Proxy: Parkinson range volatility (ln(H/L)^2)
+    # Provides a more robust intraday volatility estimate than return standard deviation
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 30) # Increased window to 30 to reduce noise
+
     # 3. Residual Momentum: Isolate idiosyncratic component from market beta
-    # Use a rolling beta estimation to neutralize systemic market movements
+    # Using a 60-day rolling window to capture responsive regime-specific beta
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 4. Lead-lag interaction: Incorporate market-indexed lead effect
+    # Captures systematic underreaction to previous day's market performance
+    lead_lag = resid_ret * mkt.shift(1)
+
+    # 5. Integrate signals with decay-weighted momentum
+    # Combine microstructure and lagged residual momentum for persistence
+    momentum = DECAYLINEAR(resid_ret + 0.5 * lead_lag, 50) # Longer decay to dampen churn
+    raw_signal = momentum - 0.5 * vwap_divergence
+
+    # 6. Regime Filter: Inverse volatility scaling from USDRUB
+    # Dampens the signal when currency risk increases, improving performance consistency
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
+    regime_adjustment = 1.0 / (fx_vol + 1e-6)
+
+    # 7. Final Normalization
+    # Scale by volatility proxy and apply regime filter, then ZSCORE for rank-stability
+    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
     
-    # 4. Integrate signals: Divergence conditioned by trend strength
-    # Combine the microstructure signal with decay-weighted momentum
-    momentum = DECAYLINEAR(resid_ret, 40)
-    raw_signal = momentum - vwap_divergence
-    
-    # 5. Volatility-adjustment: Normalize by recent volatility proxy
-    # Allows the factor to scale down in highly volatile regimes where signal-to-noise is low
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-    
-    # 6. Final cross-sectional normalization
-    # Ensure consistent distribution of factor values across the cross-section
     return ZSCORE(scaled_signal)
```

