# Фактор `05455850` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for signal generation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Exogenous FX context

    # 1. Microstructure signal: Overnight gap + macro-regime interaction
    # Capture jump risk and sensitivity to FX shocks
    gap = (o / c.shift(1)) - 1
    fx_shock = (usdrub / usdrub.shift(5)) - 1
    macro_adjusted_gap = gap * fx_shock
    
    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
    flow_pressure = (c / (vwap + 1e-8)) - 1
    
    # 3. Liquidity-weighted normalization: Volume/Value ratio
    # Using this to filter out noise from illiquid symbols
    liq_factor = RANK(v / (val + 1e-8))
    
    # 4. Decay-weighted trend: Reducing decay to 25 days for higher responsiveness
    # This addresses the excessive autocorrelation observed in the parent
    raw_signal = DECAYLINEAR(macro_adjusted_gap + flow_pressure, 25)
    
    # 5. Sign-consistency filter to improve Martin ratio consistency
    # Only propagate signal if the recent rolling mean is significant
    signal_conviction = TS_MEAN(raw_signal, 10)
    filtered_signal = raw_signal * (signal_conviction > 0).astype(int)
    
    # 6. Volatility scaling: Use 20-day returns volatility to control risk
    vol_scale = TS_STD(ret, 20)
    scaled_signal = (filtered_signal * liq_factor) / (vol_scale + 1e-8)
    
    # 7. Final cross-sectional rank for market-neutral output
    return RANK(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6034 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7678 | она же до штрафа за оборот |
| `rank_ic` | +0.0079 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1711 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1405 | RankICIR на окне допуска |
| `sharpe_val` | +0.2723 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4619 | Calmar там же |
| `mdd_val` | +0.3998 | максимальная просадка там же |
| `b2_sharpe` | -0.1568 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0255 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0134 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.7422 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8092 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9258 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`7e87178e`; inspirations=`154f88b9`, `a4016a68`

## Why this mutation
I am introducing a macro-regime interaction by incorporating USDRUB into the microstructure flow, while simultaneously tightening the signal decay to 25 days to address excessive autocorrelation. This combination targets the identified high turnover and poor tail performance by making the signal both more responsive to market stress and more context-aware.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.962) and signal_turnover_ann (44.1) suggest the signal is too slow. Reduce the 60-day DECAYLINEAR to 20-30 days to improve responsiveness and capture faster market regime shifts.
- [policy_bias_optimization][fragile][high]: Negative martin_recency (-3.914) indicates poor performance consistency across time blocks. Introduce a sign-consistency check using TS_SKEW or TS_MEAN of the signal to filter out noisy regime-dependent returns.
- [matrix_reinitialization][beneficial][high]: The current signal uses simple gap + flow_pressure. Incorporate exogenous context like USDRUB or Brent, which are available, to capture macro-regime interaction effects not present in the current pricing-only model.

## Concrete changes from the parent
1. **Reduced signal decay from 60 to 25 days and incorporated USDRUB returns.** — Shortening the decay increases sensitivity to recent market microstructure changes, while USDRUB correlation helps calibrate the signal against macro-regime shifts, reducing reliance on pure historical pricing.
2. **Added a sign-consistency filter using a short-term rolling mean of the signal.** — By filtering out low-conviction signals (where the recent mean trend is near zero), we improve tail performance and martin_recency by avoiding choppy, regime-uncertain trading periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9dd4cdee.py
+++ child/05455850.py
@@ -1,34 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK
+from helper import RANK, DECAYLINEAR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data
+    # Extract pricing, volume, and macro context for signal generation
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid') # Exogenous FX context
 
-    # 1. Long-term trend signal: 60-day decay-weighted momentum
-    # Captures persistent trends while reducing sensitivity to noise
-    trend_signal = DECAYLINEAR(c, 60)
+    # 1. Microstructure signal: Overnight gap + macro-regime interaction
+    # Capture jump risk and sensitivity to FX shocks
+    gap = (o / c.shift(1)) - 1
+    fx_shock = (usdrub / usdrub.shift(5)) - 1
+    macro_adjusted_gap = gap * fx_shock
     
-    # 2. Short-term microstructure signal: 5-day VWAP deviation
-    # Mean-reversion component capturing institutional price pressure relative to intraday average
-    micro_signal = -(c / vwap - 1)
+    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
+    flow_pressure = (c / (vwap + 1e-8)) - 1
     
-    # 3. Hybridize signals: Combine trend and reversal components
-    # This balances structural trend following with tactical mean-reversion
-    raw_signal = trend_signal + micro_signal
+    # 3. Liquidity-weighted normalization: Volume/Value ratio
+    # Using this to filter out noise from illiquid symbols
+    liq_factor = RANK(v / (val + 1e-8))
     
-    # 4. Volatility-scaling: Adjust for regime risk
-    # 20-day rolling returns volatility dampens the signal during noisy market periods
-    # This directly addresses the negative Martin ratio by stabilizing capital allocation
-    vol_adj = TS_STD(ret, 20)
-    scaled_signal = raw_signal / (vol_adj + 1e-6)
+    # 4. Decay-weighted trend: Reducing decay to 25 days for higher responsiveness
+    # This addresses the excessive autocorrelation observed in the parent
+    raw_signal = DECAYLINEAR(macro_adjusted_gap + flow_pressure, 25)
     
-    # 5. Cross-sectional normalization: Ensure market neutrality
-    # Using ZSCORE for robust cross-sectional ordering
-    final_factor = ZSCORE(scaled_signal)
+    # 5. Sign-consistency filter to improve Martin ratio consistency
+    # Only propagate signal if the recent rolling mean is significant
+    signal_conviction = TS_MEAN(raw_signal, 10)
+    filtered_signal = raw_signal * (signal_conviction > 0).astype(int)
     
-    return final_factor+    # 6. Volatility scaling: Use 20-day returns volatility to control risk
+    vol_scale = TS_STD(ret, 20)
+    scaled_signal = (filtered_signal * liq_factor) / (vol_scale + 1e-8)
+    
+    # 7. Final cross-sectional rank for market-neutral output
+    return RANK(scaled_signal)
```

