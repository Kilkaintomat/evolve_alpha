# Фактор `9c92034e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative microstructure cost proxy
    # Captured as spread friction relative to liquidity depth; higher weight reduces style crowding
    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)

    # 3. Residual Momentum with 60-day window for trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Liquidity Gate using 60-day trailing percentile
    # Switched from 252-day to 60-day to adapt to rapid liquidity regime shifts
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 5. Combined Signal with increased weight on microstructure spread and liquidity gate
    # Reduced momentum weight relative to spread_proxy to diversify style
    raw_signal = (RANK(momentum) * 0.5 * liq_gate) - 0.4 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment scaled by a non-linear sigmoid gate
    # Replaces linear ZSCORE clip with smooth sigmoid scaling to prevent discrete signal breaks
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    z_v = ZSCORE(vol_proxy)
    regime_gate = 1.0 / (1.0 + np.exp(z_v)) 

    # 7. Final cross-sectional normalization for stable ranking
    # Use 5-day EMA to capture short-term microstructure alpha faster than the 8-day baseline
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0338 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2079 | она же до штрафа за оборот |
| `rank_ic` | +0.0234 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5273 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2581 | RankICIR на окне допуска |
| `sharpe_val` | +0.7595 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0822 | Calmar там же |
| `mdd_val` | +0.2691 | максимальная просадка там же |
| `b2_sharpe` | +1.1958 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1604 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0391 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.6570 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9268 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9810 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`9c8935ff`; explore=`2ca0f34e`; inspirations=`38f1218d`, `35f2aa02`

## Why this mutation
I am combining the microstructure-based cost penalty from the parent with a new, more responsive 60-day liquidity gate and a non-linear volatility regime adjuster. This balances the need for style independence with the requirement for robust, regime-aware adaptation to improve the Martin recency and consistency.

## Insights used
- strategy_mutation: The factor relies heavily on residual momentum (fitness_core 2.80). Given the style_max_corr of 0.712, it is crowding the momentum niche. Shift towards microstructure-based alpha to improve style independence.
- mechanism_design: The Parkinson regime gate (vol_proxy) uses a linear ZSCORE clip. Non-linear scaling (e.g., sigmoid or power functions) on volatility regimes may better dampen noise during high-volatility, low-alpha periods.
- liquidity_gate: The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.

## Concrete changes from the parent
1. **Replaced linear ZSCORE-based volatility clipping with a non-linear sigmoid-style scaling for the regime gate.** — Linear clipping creates sharp boundaries that can induce spurious signal churn; a sigmoid-based dampener allows for smoother transition into risk-off states, improving signal stability in volatile market conditions.
2. **Switched from a 252-day static liquidity gate to a 60-day rolling Amihud quantile.** — Liquidity regimes evolve faster than 252 days; a shorter, adaptive window ensures the filter remains relevant to current market depth, reducing noise from stale liquidity measurements.
3. **Increased the weighting of the microstructure spread proxy relative to momentum.** — By tilting the factor towards microstructure cost-avoidance, we reduce direct momentum crowding and gain unique information from order-book friction, helping to lower style_max_corr.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c92034e` | 35 | evolved | +2.0338 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9c8935ff` | 18 | evolved | +2.6351 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9c8935ff.py
+++ child/9c92034e.py
@@ -1,49 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs for cross-sectional processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    ruonia = panel['ruonia'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Residual Momentum: Capture stock-specific skill using 60-bar residual returns
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
-    
-    # 2. Adaptive Liquidity Filter: Use Amihud-style impact measure (ret/value) for normalization
-    amihud = ret.abs() / (val + 1e-6)
-    liq_risk = resid_ret / (amihud.rolling(60).median() + 1e-6)
-    
-    # 3. Microstructure Signal: VWAP divergence to capture price-volume interplay
-    # We use VWAP deviation to measure institutional price pressure
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    vwap_pressure = vwap_divergence * RANK(val)
+    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 4. Regime Modulation: Use RUONIA rate changes to pick macro-sensitive alpha
-    ruonia_trend = ruonia.diff(20)
-    macro_factor = 1.0 + RANK(ruonia_trend)
+    # 2. Turnover-relative microstructure cost proxy
+    # Captured as spread friction relative to liquidity depth; higher weight reduces style crowding
+    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
 
-    # 5. Parkinson range normalization for cross-sectional stability
-    # Parkinson uses High/Low to reflect intraday vol better than return std
-    parkinson = np.log(high / (low + 1e-6))**2
-    vol_adj = DECAYLINEAR(parkinson, 20) + 1e-9
-    
-    # 6. Composite signal: Combine momentum, impact, microstructure, and regime sensitivity
-    # Reduce weight of VWAP component to ensure it acts as a complement not a replacement
-    raw_signal = ((liq_risk - 0.1 * vwap_pressure) * macro_factor) / (vol_adj + 1e-9)
+    # 3. Residual Momentum with 60-day window for trend persistence
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 7. Smoothing: Reduced decay window to 80-bar to increase responsiveness
-    # This balances RankIC persistence against the high autocorrelation observed in 120-bar variants
-    smoothed_signal = DECAYLINEAR(raw_signal, 80)
-    
-    # Normalize cross-sectionally for stable ranking input
-    return RANK(smoothed_signal)+    # 4. Dynamic Liquidity Gate using 60-day trailing percentile
+    # Switched from 252-day to 60-day to adapt to rapid liquidity regime shifts
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_threshold = amihud_rel.rolling(60).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+
+    # 5. Combined Signal with increased weight on microstructure spread and liquidity gate
+    # Reduced momentum weight relative to spread_proxy to diversify style
+    raw_signal = (RANK(momentum) * 0.5 * liq_gate) - 0.4 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+
+    # 6. Parkinson Regime adjustment scaled by a non-linear sigmoid gate
+    # Replaces linear ZSCORE clip with smooth sigmoid scaling to prevent discrete signal breaks
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    z_v = ZSCORE(vol_proxy)
+    regime_gate = 1.0 / (1.0 + np.exp(z_v)) 
+
+    # 7. Final cross-sectional normalization for stable ranking
+    # Use 5-day EMA to capture short-term microstructure alpha faster than the 8-day baseline
+    return RANK(EMA(raw_signal * regime_gate, 5))
```

