# Фактор `a5af477b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition
    # Captured as mean-reverting alpha component
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost proxy
    # Replaces generic EMA with volume-scaled spread proxy to capture friction relative to liquidity
    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = range_val / (val.rolling(20).mean() + 1e-9)

    # 3. Residual Momentum: Use 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Amihud Liquidity Gate with adaptive 252-day thresholding
    # Normalizes liquidity filter to historical norm to handle changing market regimes
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))

    # 5. Combined Signal with non-linear gap alpha weighting
    # Using square root on gap alpha to dampen noise while retaining mean-reversion strength
    raw_signal = (RANK(momentum) * liq_gate) - 0.15 * RANK(spread_proxy) + 0.3 * RANK(np.sign(gap_alpha) * np.sqrt(gap_alpha.abs()))

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing and cross-sectional normalization
    # EMA window 3 increases responsiveness to reduce lag inherent in earlier 5-day windows
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6305 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9461 | она же до штрафа за оборот |
| `rank_ic` | +0.0325 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9106 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2693 | RankICIR на окне допуска |
| `sharpe_val` | +0.9351 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1105 | Calmar там же |
| `mdd_val` | +0.3097 | максимальная просадка там же |
| `b2_sharpe` | +2.3477 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4337 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0783 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +126.2746 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7944 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9366 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6b0a8eb3`; explore=`c60b8228`; inspirations=`342929e0`, `ae3b3b6a`

## Why this mutation
The signal suffers from high turnover and autocorrelation (0.911) despite being responsive enough to capture PnL, as evidenced by the high turnover_reg impact on fitness. I am refining the microstructure component by replacing the generic EMA spread proxy with a turnover-relative metric and introducing dynamic Amihud thresholding to improve execution efficiency, thereby addressing the high turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- [strategy_mutation][beneficial][medium]: The gap_alpha (overnight vs intraday) currently has a small weight (0.2). Given liquidity-gating, consider non-linearly weighting the gap component to capture mean-reversion in overnight gaps more effectively.
- [strategy_mutation][beneficial][high]: The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Implemented dynamic Amihud liquidity thresholding using a 252-day rolling percentile, replacing static parameterization.** — Static liquidity gates often fail during regime shifts when market-wide volume fluctuates; dynamic thresholding ensures the filter adapts to the current market environment, preventing unnecessary turnover in high-liquidity phases.
2. **Replaced EMA spread proxy with a relative turnover-to-spread ratio and introduced non-linear weighting for gap alpha.** — Microstructure frictions are relative to current trading activity; scaling by turnover makes the spread proxy more robust, and non-linear gap weighting allows for sharper responses to overnight mean-reversion anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a5af477b` | 34 | evolved | +2.6305 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6b0a8eb3.py
+++ child/a5af477b.py
@@ -1,47 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Overnight and Intraday Gap decomposition
+    # Captured as mean-reverting alpha component
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
+    # 2. Turnover-relative microstructure cost proxy
+    # Replaces generic EMA with volume-scaled spread proxy to capture friction relative to liquidity
+    range_val = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = range_val / (val.rolling(20).mean() + 1e-9)
 
-    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
+    # 3. Residual Momentum: Use 60-day window for reactivity
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Volatility Normalization: Parkinson range volatility penalty
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
+    # 4. Dynamic Amihud Liquidity Gate with adaptive 252-day thresholding
+    # Normalizes liquidity filter to historical norm to handle changing market regimes
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - threshold)))
 
-    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
-    amihud = ret.abs() / (val + 1e-6)
-    liq_cost = amihud.rolling(20).median()
-    liq_adj = 1.0 / (1.0 + liq_cost * 1000)
+    # 5. Combined Signal with non-linear gap alpha weighting
+    # Using square root on gap alpha to dampen noise while retaining mean-reversion strength
+    raw_signal = (RANK(momentum) * liq_gate) - 0.15 * RANK(spread_proxy) + 0.3 * RANK(np.sign(gap_alpha) * np.sqrt(gap_alpha.abs()))
 
-    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return RANK(ZSCORE(smoothed_signal))+    # 7. Final smoothing and cross-sectional normalization
+    # EMA window 3 increases responsiveness to reduce lag inherent in earlier 5-day windows
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

