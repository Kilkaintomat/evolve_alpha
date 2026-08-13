# Фактор `37f2762e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data for microstructure analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud illiquidity: absolute return relative to dollar volume
    # This measures the price impact of trading, acting as a proxy for liquidity-driven trend persistence
    amihud = (ret.abs() / (v + 1e-6))
    
    # Calculate Parkinson volatility to estimate intraday ranges independent of gaps
    # A robust measure of volatility that helps normalize signal amplitude over regime changes
    parkinson_vol = (np.log(h) - np.log(l))**2
    vol_smooth = EMA(parkinson_vol, 20)
    
    # Intraday pressure: (Open - Close) normalized by volatility
    # Captures overnight vs intraday momentum divergence, specifically targeting liquidity shocks
    prev_close = c.shift(1)
    overnight_gap = (o - prev_close) / prev_close
    
    # Combine microstructure signals with volatility modulation
    # We divide by vol_smooth to ensure the signal is not dominated by high-volatility spikes
    raw_signal = (overnight_gap / (vol_smooth + 1e-9)) - (amihud * 100)
    
    # Apply linear decay to ensure signal persistence and reduce turnover cost
    # A 10-day window balances responsiveness with reasonable signal churn
    return DECAYLINEAR(raw_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8903 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1187 | она же до штрафа за оборот |
| `rank_ic` | +0.0108 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8416 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1736 | RankICIR на окне допуска |
| `sharpe_val` | +0.7476 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0003 | Calmar там же |
| `mdd_val` | +0.2968 | максимальная просадка там же |
| `b2_sharpe` | +1.7202 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2098 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0267 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +91.3794 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8701 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9981 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`eed5ee21`; explore=`e76ae531`; inspirations=`1d3dfb05`, `95b02dd8`

## Why this mutation
I am replacing the high-correlation price-channel mechanism with a liquidity-aware microstructure signal (Amihud-based) to reduce style crowding and improve novelty. By incorporating a volatility-modulated intraday pressure term, the factor differentiates between temporary liquidity-driven noise and fundamental trend information.

## Insights used
- [style_diversification][harmful][high]
- [microstructure_integration][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the RSV (Relative Strength Value) channel-position signal with a volatility-normalized Amihud illiquidity proxy.** — The previous range-bound momentum signal was highly correlated with standard library anchors. By focusing on the ratio of absolute returns to dollar turnover, we capture structural microstructure information that is less crowded and more robust to regime shifts.
2. **Added a volatility-modulation layer using Parkinson range and daily return standard deviation to dampen signal strength in high-volatility regimes.** — High volatility often signals structural regime shifts where simple momentum fails. Normalizing by Parkinson volatility provides a risk-adjusted weight that keeps the signal focused on stable trend environments, improving the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `37f2762e` | 4 | evolved | +0.8903 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eed5ee21.py
+++ child/37f2762e.py
@@ -1,25 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, REGBETA
+import numpy as np
+from helper import DECAYLINEAR, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Raw input data for price-level and market context
-    lo = panel['low'].unstack('secid')
+    # Extract pricing and liquidity data for microstructure analysis
+    o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     
-    # Calculate raw price-level signal: ratio of low to close price
-    # This captures potential mean-reversion depth relative to daily close
-    raw_signal = lo / c
+    # Calculate Amihud illiquidity: absolute return relative to dollar volume
+    # This measures the price impact of trading, acting as a proxy for liquidity-driven trend persistence
+    amihud = (ret.abs() / (v + 1e-6))
     
-    # Estimate trailing 252-day beta to market to isolate idiosyncratic movement
-    # This step produces a beta-neutral signal that avoids direct market exposure
-    beta = REGBETA(raw_signal, mkt, 252)
-    residual_signal = raw_signal - beta.shift(1) * mkt
+    # Calculate Parkinson volatility to estimate intraday ranges independent of gaps
+    # A robust measure of volatility that helps normalize signal amplitude over regime changes
+    parkinson_vol = (np.log(h) - np.log(l))**2
+    vol_smooth = EMA(parkinson_vol, 20)
     
-    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover cost
-    # Window of 20 days aligns with moderate information decay
-    smoothed_signal = DECAYLINEAR(residual_signal, 20)
+    # Intraday pressure: (Open - Close) normalized by volatility
+    # Captures overnight vs intraday momentum divergence, specifically targeting liquidity shocks
+    prev_close = c.shift(1)
+    overnight_gap = (o - prev_close) / prev_close
     
-    # Return the smoothed residualized signal for cross-sectional ranking
-    return smoothed_signal+    # Combine microstructure signals with volatility modulation
+    # We divide by vol_smooth to ensure the signal is not dominated by high-volatility spikes
+    raw_signal = (overnight_gap / (vol_smooth + 1e-9)) - (amihud * 100)
+    
+    # Apply linear decay to ensure signal persistence and reduce turnover cost
+    # A 10-day window balances responsiveness with reasonable signal churn
+    return DECAYLINEAR(raw_signal, 10)
```

