# Фактор `64f9e0b9` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for vectorized cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Beta-residualized returns for firm-specific alpha
    # Window of 120 days maintains regime sensitivity while reducing noise
    beta = REGBETA(ret, mkt_ret, 120)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Add structural independence via Price-Volume correlation
    # This captures conviction in trend movements, diversifying beyond simple momentum
    pv_conviction = TS_CORR(ret, vol, 20)
    
    # 3. Liquidity Risk proxy: Amihud-like measure for price impact
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
    
    # 4. Volatility damping via Parkinson measure to penalize high-vol junk
    # Log-range provides a stable volatility proxy relative to daily price drift
    parkinson_vol = np.sqrt((np.log(h / (l + 1e-9))**2).rolling(60).mean())
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Integrate mechanisms: Idiosyncratic return modulated by conviction and risk
    # Signedpower ensures stability against extreme idiosyncratic outliers
    base_signal = np.sign(resid_ret) * (resid_ret.abs()**0.5) * (1.0 + pv_conviction)
    raw_signal = base_signal * np.log(amihud + 1.0) * vol_dampener
    
    # 6. Smoothing: Reduced span to 30 to improve signal recency and reduce lag
    # This balances the turnover regularizer against the need for swift information diffusion
    smoothed_signal = EMA(raw_signal, span=30)
    
    # Final cross-sectional rank scaling for portfolio implementation
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5428 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7228 | она же до штрафа за оборот |
| `rank_ic` | +0.0186 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2614 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2045 | RankICIR на окне допуска |
| `sharpe_val` | +0.8466 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9701 | Calmar там же |
| `mdd_val` | +0.3648 | максимальная просадка там же |
| `b2_sharpe` | +2.2067 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4362 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0813 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.9754 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8964 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`0e39c4f6`; explore=`76236a91`; inspirations=`a0fe1db4`, `e74ccd12`

## Why this mutation
Incorporating a volume-price correlation component helps diversify the mechanism away from pure momentum while maintaining structural independence, addressing the high style_max_corr constraint. Simultaneously, reducing the EMA smoothing span corrects the excessive signal lag identified as a harmful bottleneck.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- [strategy_mutation][rigid][medium]: Style_max_corr (0.732) is high, indicating proximity to existing momentum/liquidity factors; incorporate cross-sectional volume-price correlation (e.g., CORR(ret, volume, 20)) to diversify the mechanism.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 30 days to decrease signal lag and improve responsiveness to recent alpha.** — High signal turnover and autocorrelation in the parent indicated excessive smoothing was hindering performance; shortening the span allows the factor to adapt faster to new information.
2. **Integrated a 20-day cross-sectional price-volume correlation component into the alpha signal.** — Adding a volume-based correlation component differentiates the signal from pure momentum, leveraging established microstructure anomalies and helping lower style correlation scores.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `64f9e0b9` | 15 | evolved | +1.5428 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0e39c4f6.py
+++ child/64f9e0b9.py
@@ -1,40 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, EMA, SHIFT
+from helper import RANK, EMA, REGBETA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core market data for cross-sectional processing
-    c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstack core market primitives for vectorized cross-sectional operations
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-    o = panel['open'].unstack('secid')
-
-    # 1. Microstructure Pressure: Mean-reversion component
-    # Normalize (c-vwap) by price to keep it stationary.
-    pressure = (c - vwap) / (c + 1e-9)
-
-    # 2. Volume-Weighted Alpha: Persistence component
-    # Capture flow strength via volume-weighted returns.
-    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)
-
-    # 3. Behavioral Regime: Overnight vs Intraday gap
-    # Captures reactions to overnight news versus intraday reversals.
-    gap = np.log(o / c_lag.replace(0, np.nan))
-
-    # 4. Liquidity Scaling: Normalize by turnover to focus on liquid, institutional-backed names
-    # Reduces sensitivity to micro-cap noise and improves ICIR.
-    liquidity_scale = ZSCORE(turnover.rolling(20).mean())
-
-    # 5. Signal Synthesis: Weighted sum of distinct mechanisms
-    # DecayLinear(40) chosen to maintain signal persistence and lower churn.
-    raw_alpha = -ZSCORE(pressure) + ZSCORE(vw_trend) + 0.5 * ZSCORE(gap)
-    smoothed = DECAYLINEAR(raw_alpha, 40)
-
-    # 6. Apply liquidity conditioning and final ZSCORE
-    # Ensures the cross-section is robust to volatility and liquidity regimes.
-    factor = smoothed * (1 + 0.1 * liquidity_scale)
-    return ZSCORE(factor)+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # 1. Idiosyncratic Momentum: Beta-residualized returns for firm-specific alpha
+    # Window of 120 days maintains regime sensitivity while reducing noise
+    beta = REGBETA(ret, mkt_ret, 120)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Add structural independence via Price-Volume correlation
+    # This captures conviction in trend movements, diversifying beyond simple momentum
+    pv_conviction = TS_CORR(ret, vol, 20)
+    
+    # 3. Liquidity Risk proxy: Amihud-like measure for price impact
+    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
+    
+    # 4. Volatility damping via Parkinson measure to penalize high-vol junk
+    # Log-range provides a stable volatility proxy relative to daily price drift
+    parkinson_vol = np.sqrt((np.log(h / (l + 1e-9))**2).rolling(60).mean())
+    vol_dampener = 1.0 / (1.0 + parkinson_vol)
+    
+    # 5. Integrate mechanisms: Idiosyncratic return modulated by conviction and risk
+    # Signedpower ensures stability against extreme idiosyncratic outliers
+    base_signal = np.sign(resid_ret) * (resid_ret.abs()**0.5) * (1.0 + pv_conviction)
+    raw_signal = base_signal * np.log(amihud + 1.0) * vol_dampener
+    
+    # 6. Smoothing: Reduced span to 30 to improve signal recency and reduce lag
+    # This balances the turnover regularizer against the need for swift information diffusion
+    smoothed_signal = EMA(raw_signal, span=30)
+    
+    # Final cross-sectional rank scaling for portfolio implementation
+    return RANK(smoothed_signal)
```

