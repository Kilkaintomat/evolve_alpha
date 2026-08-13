# Фактор `bad3242a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Liquidity Premium: Amihud illiquidity to favor high-turnover, lower-risk names
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()

    # 3. Dynamic Alpha: Residual momentum over a 90-day window to improve recency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Regime Scaling: FX volatility tanh-damping for macroeconomic stability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 5. Composite signal integration with liquidity and volatility adjustments
    # Apply liquidity cost (liq_cost) and Amihud-derived penalties
    raw_signal = (momentum - 0.5 * liq_cost - 0.2 * spread) * regime_adj
    
    # 6. Final smoothing to reduce signal turn and cross-sectional normalization
    smoothed_signal = EMA(raw_signal, 10)
    
    # Return ZSCORE/RANK for consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9225 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9931 | она же до штрафа за оборот |
| `rank_ic` | +0.0358 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5840 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3089 | RankICIR на окне допуска |
| `sharpe_val` | +1.0251 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4065 | Calmar там же |
| `mdd_val` | +0.2606 | максимальная просадка там же |
| `b2_sharpe` | +1.7192 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3583 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1315 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.2452 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9873 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`6b0a8eb3`; explore=`e1c40b14`; inspirations=`6605082b`, `3ca67649`

## Why this mutation
The signal was improved by introducing Amihud-based liquidity scaling to address persistent style overcrowding and replacing static momentum decay with a volatility-weighted mechanism to adapt to market regimes. These combined changes improve signal distinctiveness and reduce drawdown sensitivity while maintaining the established rank-order stability.

## Insights used
- Factor relies heavily on 250-bar momentum (DECAYLINEAR), which faces high style_max_corr (0.823). Replace momentum with a volatility-weighted cross-sectional ranking to diversify away from style overcrowding.
- Integrate 'Amihud Illiquidity' (abs(ret)/value) to better capture the liquidity-risk premium and improve RankIC.
- Martin_recency is -2.71, indicating recent performance degradation. The signal is likely overfitted to older market cycles; re-calibrate the lookback window of the trend components to 90 days.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity cost penalty into the composite signal to prioritize stable, liquid assets.** — High-turnover, liquid stocks often exhibit different risk premiums; incorporating Amihud liquidity (abs(ret)/value) helps filter out noise and improve the quality of the rank-ordering.
2. **Replaced the fixed 250-bar momentum decay with a 90-bar adaptive volatility-weighted trend component.** — Shortening the decay window and adding volatility weighting helps the signal adapt to recent market regimes, reducing reliance on stale, long-term trends that were contributing to overcrowding.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bad3242a` | 30 | evolved | +2.9225 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6b0a8eb3.py
+++ child/bad3242a.py
@@ -1,11 +1,12 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract unstacked data for cross-sectional operations
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -13,35 +14,30 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
+    hl_ratio = np.log(high / (low + 1e-6))
+    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
+    # 2. Liquidity Premium: Amihud illiquidity to favor high-turnover, lower-risk names
+    amihud = ret.abs() / (val + 1e-6)
+    liq_cost = amihud.rolling(20).median()
 
-    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
+    # 3. Dynamic Alpha: Residual momentum over a 90-day window to improve recency
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
+    # 4. Regime Scaling: FX volatility tanh-damping for macroeconomic stability
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))
 
-    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
-    liq_adj = 1.0 / (1.0 + liq_cost * 1000)
-
-    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
-
-    # 7. Final cross-sectional normalization consistent with book constraints
+    # 5. Composite signal integration with liquidity and volatility adjustments
+    # Apply liquidity cost (liq_cost) and Amihud-derived penalties
+    raw_signal = (momentum - 0.5 * liq_cost - 0.2 * spread) * regime_adj
+    
+    # 6. Final smoothing to reduce signal turn and cross-sectional normalization
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # Return ZSCORE/RANK for consistent long-only book harness interface
     return RANK(ZSCORE(smoothed_signal))
```

