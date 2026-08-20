# Фактор `1be18579` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residualized Institutional Flow Proxy (15-day window for responsiveness)
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    # Use RANK to keep signal distribution stable against outliers
    flow = RANK(CORR(resid_ret, val, 15))
    
    # 2. Intraday Microstructure: Open-to-Close return captures session friction
    intraday_p = (close - open_p) / (open_p + 1e-9)
    
    # 3. Path Quality: Volatility-adjusted price range to filter noise
    range_vol = ((high - low) / (close + 1e-9)).rolling(20).mean()
    noise_filter = 1.0 / (range_vol + 1e-9)
    
    # 4. Composite Alpha Mechanism: Non-linear interaction between Flow and Intraday Pressure
    # Captures institutional accumulation confirmed by session-specific price action
    raw_signal = (flow * intraday_p) * RANK(noise_filter)
    
    # 5. Dynamic Liquidity Gate (120-day median)
    liq_gate = RANK(turnover.rolling(120).median())
    
    # Apply gate to filter for persistent liquidity regimes
    constrained_signal = raw_signal * (0.5 + 0.5 * liq_gate)
    
    # 6. Temporal Smoothing: 30-bar decay for responsive turnover management
    smoothed = DECAYLINEAR(constrained_signal, 30)
    
    # Final ZSCORE transformation preserves relative magnitudes for projection
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.2226 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.0804 | она же до штрафа за оборот |
| `rank_ic` | +0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5592 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2091 | RankICIR на окне допуска |
| `sharpe_val` | +0.6722 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7616 | Calmar там же |
| `mdd_val` | +0.3773 | максимальная просадка там же |
| `b2_sharpe` | +1.5309 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2226 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0203 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.8702 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9406 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9750 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a5e18336`; explore=`b304dd98`; inspirations=`8c375afa`, `dd8770a9`

## Why this mutation
I integrated an intraday microstructure signal (Open-to-Close return) to capture frictions, combined it with a rank-normalized flow proxy to ensure stability, and applied a non-linear interaction with price-range volatility to differentiate noise from institutional activity. This approach targets improved signal responsiveness and cross-sectional robustness, addressing the identified autocorrelation and RankIC shortcomings.

## Insights used
- [strategy_mutation][beneficial][high]: Add an intraday vs overnight component (e.g., open-to-close vs close-to-open returns).
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)).
- [parameter_tuning][fragile][medium]: The 30-day CORR(ret, val) used in 'flow' is too long, causing lag. Shorten the window to 10-15 bars.

## Concrete changes from the parent
1. **Integrated intraday microstructure signal using Open-to-Close returns.** — Exploits microstructure frictions occurring during the core trading session that simple daily return correlations miss, providing a more granular signal for reversals.
2. **Replaced long-window flow proxy with a shorter-term (15-bar) window and introduced a non-linear product interaction.** — Shortening the window reduces signal lag, while multiplying the flow signal by the volatility-adjusted pressure component captures regimes where volume-price behavior is most predictive.
3. **Added price-range volatility normalization to the composite signal.** — Conditioning the flow signal with High-Low/Close range helps filter out noise-driven volatility, ensuring the rank is based on institutional conviction rather than transient range expansions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1be18579` | 28 | evolved | -1.2226 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5e18336` | 27 | evolved | +1.4889 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `998bea36` | 26 | evolved | -1.7987 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `53f65a9c` | 7 | evolved | +0.8266 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6ce2197e` | 1 | seed | +1.4195 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5e18336.py
+++ child/1be18579.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, ZSCORE, DECAYLINEAR
+from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitives
+    # Unpack primitives with alignment for cross-sectional operations
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 1. Flow Proxy: 30-day return-turnover correlation
-    # Measures institutional participation strength
-    flow = ZSCORE(CORR(ret, val, 30))
+    # 1. Residualized Institutional Flow Proxy (15-day window for responsiveness)
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    # Use RANK to keep signal distribution stable against outliers
+    flow = RANK(CORR(resid_ret, val, 15))
     
-    # 2. VWAP Pressure: Intraday microstructure signal
-    # Deviation from vwap captures short-term price pressure relative to institutional execution
-    pressure = (close - vwap) / (close + 1e-9)
+    # 2. Intraday Microstructure: Open-to-Close return captures session friction
+    intraday_p = (close - open_p) / (open_p + 1e-9)
     
-    # 3. Amihud illiquidity shock proxy
-    # Captures liquidity demand per unit of volume
-    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
-    liq_shock = ZSCORE(amihud)
+    # 3. Path Quality: Volatility-adjusted price range to filter noise
+    range_vol = ((high - low) / (close + 1e-9)).rolling(20).mean()
+    noise_filter = 1.0 / (range_vol + 1e-9)
     
-    # 4. Dynamic Liquidity Gate (120-day window for persistence)
-    # Filters for names with reliable, persistent liquidity
-    liq_gate = ZSCORE(turnover.rolling(120).median())
+    # 4. Composite Alpha Mechanism: Non-linear interaction between Flow and Intraday Pressure
+    # Captures institutional accumulation confirmed by session-specific price action
+    raw_signal = (flow * intraday_p) * RANK(noise_filter)
     
-    # 5. Additive Composite
-    # Combine flow, pressure, and shocks; weighted to prioritize stable flow signals
-    raw_signal = (flow + 0.5 * pressure + 0.5 * liq_shock) * (0.5 + 0.5 * liq_gate)
+    # 5. Dynamic Liquidity Gate (120-day median)
+    liq_gate = RANK(turnover.rolling(120).median())
     
-    # 6. Temporal Smoothing: 40-bar decay
-    # Adjusted to 40 bars to balance responsiveness with turnover penalty
-    smoothed = DECAYLINEAR(raw_signal, 40)
+    # Apply gate to filter for persistent liquidity regimes
+    constrained_signal = raw_signal * (0.5 + 0.5 * liq_gate)
     
-    # Final transformation for rank-based stability in projection space
+    # 6. Temporal Smoothing: 30-bar decay for responsive turnover management
+    smoothed = DECAYLINEAR(constrained_signal, 30)
+    
+    # Final ZSCORE transformation preserves relative magnitudes for projection
     return ZSCORE(smoothed)
```

