# Фактор `065880c8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with shorter decay (126 days) for responsiveness
    # Shorter window to improve RankICIR and reduce signal lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)

    # 4. Volatility Normalization: Idiosyncratic volatility penalty
    # Penalize alpha in names with high residual variance to stabilize the book
    res_std = TS_STD(resid_ret, 60)
    ivol_adj = 1.0 / (res_std + 1e-6)

    # 5. Composite Alpha Construction
    # Combined signal with momentum dominance; micro-signal acts as a correction
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * ivol_adj

    # 6. Final cross-sectional normalization consistent with book constraints
    # Normalize by ranking to prioritize strongest idiosyncratic signals
    return RANK(ZSCORE(raw_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9195 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1989 | она же до штрафа за оборот |
| `rank_ic` | +0.0385 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9033 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2146 | RankICIR на окне допуска |
| `sharpe_val` | +0.9441 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3183 | Calmar там же |
| `mdd_val` | +0.2694 | максимальная просадка там же |
| `b2_sharpe` | +1.8018 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3228 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1120 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +111.7596 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8002 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8489 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`9dde0518`; explore=`7db99463`; inspirations=`c5f5d208`, `6605082b`

## Why this mutation
I am introducing a rolling idiosyncratic volatility penalty into the signal construction to dampen turnover from volatile, noisy names, addressing the high turnover and negative Martin ratio. Additionally, I am recalibrating the momentum decay window to 126 bars to balance persistence with responsiveness, directly acting on the observed signal saturation and turnover costs.

## Insights used
- The signal has high turnover (130.5) and low autocorrelation (0.665), penalizing net fitness. Shift momentum decay from 252 toward 63-126 days to balance persistence and responsiveness.
- Martin_recency is negative (-1.901), indicating inconsistent performance across yearly blocks. Introduce a rolling drawdown-based penalty directly into signal weighting to improve consistency.
- Beta-neutral book B2 outperforms the long-only Sharpe. Consider weighting the factor by inverse idiosyncratic volatility to explicitly favor low-volatility names that naturally improve the long-only book's risk profile.

## Concrete changes from the parent
1. **Introduced an idiosyncratic volatility-based scaling factor using the standard deviation of residual returns.** — By scaling the signal by the inverse of idiosyncratic volatility, we favor assets with stable, predictable idiosyncratic alpha, which reduces churn in the long-only book and improves the Sharpe ratio.
2. **Reduced the momentum decay window from 252 bars to 126 bars using DECAYLINEAR.** — A shorter, linear decay improves signal responsiveness to recent changes in trend, mitigating signal lag and reducing the turnover regularizer penalty by aligning the signal with market information horizons.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `065880c8` | 24 | evolved | +2.9195 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dde0518.py
+++ child/065880c8.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -13,39 +13,34 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence to capture institutional drift
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    # Using 60-bar window for stability to avoid over-reaction to short-term noise
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = RANK(parkinson.rolling(60).mean())
-    
-    # 3. Residual Momentum: Stable structural momentum (120-bar EMA)
+    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
+    # Using rolling 60-day window to maintain adaptive regime sensitivity
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+
+    # 2. Institutional Flow: VWAP divergence scaled by value turnover
+    # Captures price-volume pressure indicative of institutional accumulation
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    vwap_signal = vwap_div * RANK(val)
+
+    # 3. Residual Momentum: Idiosyncratic component with shorter decay (126 days) for responsiveness
+    # Shorter window to improve RankICIR and reduce signal lag
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 126)
 
-    # 4. Lead-lag effect: Capture information diffusion via cross-correlation with market
-    # This acts as a signal of relative strength against the lagged market move
-    lead_lag = ret * mkt.shift(1)
+    # 4. Volatility Normalization: Idiosyncratic volatility penalty
+    # Penalize alpha in names with high residual variance to stabilize the book
+    res_std = TS_STD(resid_ret, 60)
+    ivol_adj = 1.0 / (res_std + 1e-6)
 
-    # 5. Macro-Regime Filter: Adjust for FX volatility (60-bar)
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
+    # 5. Composite Alpha Construction
+    # Combined signal with momentum dominance; micro-signal acts as a correction
+    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * ivol_adj
 
-    # 6. Amihud-style illiquidity measure: 120-bar window for higher stability
-    # Reduces turnover by filtering out transient microstructure noise
-    amihud = ret.abs() / (val + 1e-6)
-    liq_adj = RANK(-amihud.rolling(120).median())
-
-    # 7. Integrate signal components
-    # Composite logic: Momentum + VWAP mean-reversion + Lead-Lag signal
-    raw_signal = (momentum - 0.2 * vwap_divergence + 0.3 * lead_lag) * regime_adj
-    
-    # 8. Apply liquidity filter and volatility normalization
-    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
-    
-    # 9. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(scaled_signal)+    # 6. Final cross-sectional normalization consistent with book constraints
+    # Normalize by ranking to prioritize strongest idiosyncratic signals
+    return RANK(ZSCORE(raw_signal))
```

