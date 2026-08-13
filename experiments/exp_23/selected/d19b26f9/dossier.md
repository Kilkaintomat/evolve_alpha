# Фактор `d19b26f9` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility scaled by turnover, smoothed over 120 days
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    
    # 3. Residual Momentum: Isolate idiosyncratic component with a 252-bar window to enforce persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integrate momentum and microstructure divergence
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Tighter 20-bar Amihud liquidity threshold to focus on tradable assets
    amihud = abs(ret) / (val + 1e-6)
    liq_threshold = amihud.rolling(20).median()
    liq_filter = (amihud <= liq_threshold).astype(float)
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6709 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1429 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6991 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2267 | RankICIR на окне допуска |
| `sharpe_val` | +0.3394 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5810 | Calmar там же |
| `mdd_val` | +0.3451 | максимальная просадка там же |
| `b2_sharpe` | +0.0971 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0092 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1278 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +188.7868 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3061 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6879 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`f90fb3e0`; inspirations=`d32b8de0`, `8890559a`

## Why this mutation
The current factor suffers from high turnover and inconsistent returns due to excessive sensitivity to short-term noise. By extending the momentum decay window to 252 bars, implementing a macro-regime interaction with USDRUB, and sharpening the liquidity filter with a 20-bar median, we improve the signal-to-noise ratio and align the factor with structural persistence rather than microstructure noise.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_adjustment][fragile][high]
- [liquidity_filtering][beneficial][medium]

## Concrete changes from the parent
1. **Increased decay window for momentum from 180 to 252 bars to enforce long-term persistence and reduce signal turnover regularizer impact.** — Longer decay windows smooth out high-frequency noise and encourage lower-turnover rankings, directly addressing the fitness penalty associated with high annual turnover.
2. **Introduced a macro-regime adjustment by multiplying the signal by the inverse of the 60-day USDRUB volatility.** — Normalizing the signal against macro volatility ensures that the factor reduces exposure during periods of extreme FX-driven instability, improving Martin ratio consistency.
3. **Tightened the liquidity filter by reducing the Amihud median window from 60 to 20 bars.** — A faster liquidity filter responds more dynamically to changes in market depth per asset, focusing the signal on names that are consistently liquid in recent days.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d19b26f9` | 17 | evolved | +1.6709 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c710e37a.py
+++ child/d19b26f9.py
@@ -4,7 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data for efficient cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,39 +12,35 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
     vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
     
-    # 2. Overnight Gap: Capture information leakage from overnight trading
-    gap = np.log(open_p / (prev_close + 1e-6))
-
-    # 3. Path-Quality: Parkinson range volatility scaled by turnover
-    # Increased smoothing to 120 to reduce sensitivity to regime shifts
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
+    # 2. Path-Quality: Parkinson range volatility scaled by turnover, smoothed over 120 days
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 120)
     
-    # 4. Residual Momentum: Isolate idiosyncratic component
-    # Increased decay to 180 to enforce persistence and lower turnover penalty
+    # 3. Residual Momentum: Isolate idiosyncratic component with a 252-bar window to enforce persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
+    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 5. Integrate momentum, microstructure, and gap
-    # Prioritize momentum and gap to satisfy turnover constraints
-    raw_signal = momentum + (0.1 * gap) - (0.2 * vwap_divergence)
+    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+
+    # 5. Integrate momentum and microstructure divergence
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
     # 6. Volatility adjustment: Normalize by volume-aware vol proxy
     scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
     
-    # 7. Quality Filter: Dynamic Amihud-based liquidity threshold
-    # Median-based adaptive filter to focus on tradable assets
+    # 7. Quality Filter: Tighter 20-bar Amihud liquidity threshold to focus on tradable assets
     amihud = abs(ret) / (val + 1e-6)
-    liq_threshold = amihud.rolling(60).median()
+    liq_threshold = amihud.rolling(20).median()
     liq_filter = (amihud <= liq_threshold).astype(float)
     final_signal = scaled_signal * liq_filter
 
-    # 8. Final cross-sectional normalization
+    # 8. Final cross-sectional normalization for a stable ranking
     return ZSCORE(final_signal)
```

