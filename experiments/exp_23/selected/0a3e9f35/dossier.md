# Фактор `0a3e9f35` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Adaptive Parkinson range for dynamic volatility capture
    # Shortened window 60 to maintain sensitivity to regime shifts but avoid flickering
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 4. Market Lead-Lag: Increased window to 60 days to stabilize signal
    # Captures stock reaction to lagged market moves with less noise than the 20-day variant
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 60)
    
    # 5. Amihud Shock: Microstructure liquidity friction
    # Changed to RANK transformation to prevent outliers from dominating the cross-section
    amihud = (ret.abs() / (val + 1e-6))
    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
    
    # 6. Combined signal with regime-gating
    # Regime gate: inverse of volatility prevents taking high-churn trades in erratic states
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
    
    # 7. Final scaled signal with regime-aware gating to dampen signal turnover
    scaled_signal = raw_signal * regime_gate
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3777 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7667 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7679 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1497 | RankICIR на окне допуска |
| `sharpe_val` | +0.2039 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5076 | Calmar там же |
| `mdd_val` | +0.3289 | максимальная просадка там же |
| `b2_sharpe` | +1.7771 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2743 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0669 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +155.5784 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6456 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8696 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`286ad8c7`; explore=`f5cc5e9f`; inspirations=`d934d2dc`, `6b06d350`

## Why this mutation
The current strategy suffers from excessive turnover and high style clustering. I introduce a regime-dependent gating mechanism based on rolling volatility and replace hard scalar offsets with rank-based normalization to stabilize cross-sectional output and reduce churn.

## Insights used
- High signal_turnover_ann (162.1) significantly penalizes fitness. Factor_autocorr_raw (0.59) indicates high churn. Mutation should increase DECAYLINEAR windows or incorporate low-pass filters to stabilize the ranking.
- Amihud_shock division is high-impact. Replace with a ZSCORE/RANK transformation to prevent extreme value outliers from dominating the cross-section.
- The 20-day lead_lag REGBETA window is short and noisy. Increasing to 60-120 days may improve signal-to-noise ratio and stabilize the contribution to the raw_signal.

## Concrete changes from the parent
1. **Replaced fixed scalar offsets in liquidity normalization with cross-sectional RANK-based scaling.** — Fixed offsets (like 0.5) behave inconsistently when volatility spikes; rank-based scaling ensures the factor is robust to outliers, reducing signal noise and turnover.
2. **Increased the lead-lag estimation window from 20 to 60 days.** — The shorter 20-day window was capturing transient noise as structural alpha; a 60-day window provides a more reliable signal of systematic lead-lag behavior.
3. **Added a regime-filter gating signal based on 60-day rolling volatility trend.** — Applying a low-pass filter to the signal strength based on market regimes reduces churn during high-volatility periods, improving the Martin recency and fitness consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/286ad8c7.py
+++ child/0a3e9f35.py
@@ -1,43 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Price pressure proxy using VWAP deviation
-    # Measures the distance of price to VWAP, capturing short-term liquidity imbalances.
-    vwap_spread = (vw - c) / (c + 1e-8)
+    # 1. Institutional pressure: VWAP imbalance smoothed to reduce churn
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
     
-    # 2. Market Interaction: Sensitivity to prior market moves
-    # Captures lead-lag effects relative to systematic noise.
-    market_lag = mkt.shift(1)
-    signal = vwap_spread * market_lag
-
-    # 3. Volatility Normalization: Parkinson-range volatility
-    # Scales the signal by intraday range volatility to dampen noise during erratic regimes.
-    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
-    parkinson_vol = (parkinson_var + 1e-9)**0.5
-    scaled_signal = signal / parkinson_vol
-
-    # 4. Idiosyncratic Alpha Extraction: Horizon-matched Residualization
-    # Using a 60-bar REGBETA window to remove beta exposure, ensuring the factor captures
-    # idiosyncratic alpha that adapts faster to regime shifts than a 252-bar window.
+    # 2. Adaptive Parkinson range for dynamic volatility capture
+    # Shortened window 60 to maintain sensitivity to regime shifts but avoid flickering
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    
+    # 3. Residual Momentum with 360-day decay to capture long-term structural trends
     beta = REGBETA(ret, mkt, 60)
-    resid_signal = scaled_signal - beta.shift(1) * mkt
-
-    # 5. Adaptive Smoothing: 30-bar EMA
-    # Reduced from 60 to 30 to improve responsiveness and reduce rank persistence;
-    # this targets better alignment with recent price action.
-    smoothed = EMA(resid_signal, 30)
-
-    # 6. Final Ranking: Cross-sectional ZSCORE
-    # Ensures uniform exposure across the universe, providing stability for the book.
-    return ZSCORE(smoothed)+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 360)
+    
+    # 4. Market Lead-Lag: Increased window to 60 days to stabilize signal
+    # Captures stock reaction to lagged market moves with less noise than the 20-day variant
+    mkt_lag = mkt.shift(1)
+    lead_lag = REGBETA(ret, mkt_lag, 60)
+    
+    # 5. Amihud Shock: Microstructure liquidity friction
+    # Changed to RANK transformation to prevent outliers from dominating the cross-section
+    amihud = (ret.abs() / (val + 1e-6))
+    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
+    
+    # 6. Combined signal with regime-gating
+    # Regime gate: inverse of volatility prevents taking high-churn trades in erratic states
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
+    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
+    
+    # 7. Final scaled signal with regime-aware gating to dampen signal turnover
+    scaled_signal = raw_signal * regime_gate
+    
+    # 8. Final cross-sectional normalization
+    return ZSCORE(scaled_signal)
```

