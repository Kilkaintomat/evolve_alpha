# Фактор `ef9dbd23` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure analysis
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Range Oscillator (stochastic-like relative positioning)
    # Normalizes price within a 30-day range to capture short-term mean reversion
    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)

    # 2. VWAP-Close Divergence (Microstructure Friction)
    # Captures institutional accumulation/distribution pressure distinct from volume
    micro_friction = (c / (vwap + 1e-9)) - 1
    
    # 3. Volatility Scalar and Convergence
    # Dampens the signal in high-volatility regimes to improve RankIC stability
    vol = TS_STD(ret, 20)
    
    # Combine oscillator with microstructure friction and scale by volatility
    # The interaction captures mean-reversion with flow conditioning
    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)

    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
    # This addresses the poor Martin recency by being more responsive to recent trend shifts
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7756 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8075 | она же до штрафа за оборот |
| `rank_ic` | +0.0328 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6232 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3566 | RankICIR на окне допуска |
| `sharpe_val` | +1.0391 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4104 | Calmar там же |
| `mdd_val` | +0.2416 | максимальная просадка там же |
| `b2_sharpe` | +1.7458 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3359 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1398 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.7647 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9980 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`05455850`; explore=`8cd9bb86`; inspirations=`69548b5d`, `4dd03209`

## Why this mutation
The existing Price-Range Oscillator is effective but suffers from poor Martin recency; I am introducing a volatility-adjusted DECAYLINEAR to improve persistence and signal quality during recent regimes. I also replaced raw volume/mean-volume with a VWAP-close divergence, aiming to lower the style_max_corr and tap into microstructure frictions for better idiosyncratic alpha.

## Insights used
- The factor has high turnover (15.5) and autocorrelation (0.995). The 60-day EMA is likely insufficient for current market conditions. Suggest reducing turnover by implementing a momentum-filtering decay on the oscillator.
- The Martin Recency is negative (-4.9), indicating poor tail performance. Replace the uniform 60-day EMA with a volatility-adjusted DECAYLINEAR to prioritize recent predictive signal information and improve drawdown recovery.
- Explore microstructure friction by comparing VWAP to close price (VWAP-close spread percentage). This mechanism is distinct from current price-range oscillators and likely lowers style_max_corr.

## Concrete changes from the parent
1. **Replaced the 60-day EMA with a volatility-adjusted DECAYLINEAR window to prioritize recent predictive information.** — Simple moving averages treat all past data equally, which is suboptimal for capturing signal decay. A decay-linear approach, conditioned on current volatility, allows the factor to remain adaptive when market conditions change rapidly, directly addressing the poor Martin recency.
2. **Integrated a VWAP-close divergence metric to replace the raw volume-ratio for capturing microstructure behavior.** — Comparing price (close) to execution benchmarks (VWAP) captures institutional flow pressure more directly than volume alone. This provides a more distinct signal source, reducing the factor's correlation with canonical momentum/volatility styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05455850.py
+++ child/ef9dbd23.py
@@ -1,43 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, TS_MEAN
+from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and macro context for signal generation
+    # Extract pricing and volume for microstructure analysis
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid') # Exogenous FX context
 
-    # 1. Microstructure signal: Overnight gap + macro-regime interaction
-    # Capture jump risk and sensitivity to FX shocks
-    gap = (o / c.shift(1)) - 1
-    fx_shock = (usdrub / usdrub.shift(5)) - 1
-    macro_adjusted_gap = gap * fx_shock
+    # 1. Price-Range Oscillator (stochastic-like relative positioning)
+    # Normalizes price within a 30-day range to capture short-term mean reversion
+    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
+    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)
+
+    # 2. VWAP-Close Divergence (Microstructure Friction)
+    # Captures institutional accumulation/distribution pressure distinct from volume
+    micro_friction = (c / (vwap + 1e-9)) - 1
     
-    # 2. Flow pressure: Deviation from VWAP measures institutional accumulation
-    flow_pressure = (c / (vwap + 1e-8)) - 1
+    # 3. Volatility Scalar and Convergence
+    # Dampens the signal in high-volatility regimes to improve RankIC stability
+    vol = TS_STD(ret, 20)
     
-    # 3. Liquidity-weighted normalization: Volume/Value ratio
-    # Using this to filter out noise from illiquid symbols
-    liq_factor = RANK(v / (val + 1e-8))
+    # Combine oscillator with microstructure friction and scale by volatility
+    # The interaction captures mean-reversion with flow conditioning
+    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)
+
+    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
+    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
+    # This addresses the poor Martin recency by being more responsive to recent trend shifts
+    smoothed = DECAYLINEAR(raw_signal, 60)
     
-    # 4. Decay-weighted trend: Reducing decay to 25 days for higher responsiveness
-    # This addresses the excessive autocorrelation observed in the parent
-    raw_signal = DECAYLINEAR(macro_adjusted_gap + flow_pressure, 25)
-    
-    # 5. Sign-consistency filter to improve Martin ratio consistency
-    # Only propagate signal if the recent rolling mean is significant
-    signal_conviction = TS_MEAN(raw_signal, 10)
-    filtered_signal = raw_signal * (signal_conviction > 0).astype(int)
-    
-    # 6. Volatility scaling: Use 20-day returns volatility to control risk
-    vol_scale = TS_STD(ret, 20)
-    scaled_signal = (filtered_signal * liq_factor) / (vol_scale + 1e-8)
-    
-    # 7. Final cross-sectional rank for market-neutral output
-    return RANK(scaled_signal)+    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
+    return RANK(smoothed)
```

