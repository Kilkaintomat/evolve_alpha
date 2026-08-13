# Фактор `8d5771ad` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Flow Persistence: captures structural trend rather than transient spikes
    # Using 252 bars for mean volume provides a stable baseline for institutional presence
    avg_val = val.rolling(252).mean()
    abnormal_turnover = val / (avg_val + 1e-6)
    flow_signal = RANK(abnormal_turnover)

    # 2. Residual Momentum: Idiosyncratic trend capture
    # Extended decay to 200 bars to align with information horizon decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 200)

    # 3. Regime Stability Gate: Smoother volatility-based regime neutralizer
    # Using 120-day volatility trend to filter regimes instead of short-term noise
    vol_trend = ret.rolling(120).std()
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_trend).clip(0, None))

    # 4. Signal Synthesis: Combining institutional persistence with residual momentum
    # Weights balanced for persistence over short-term alpha
    raw_signal = (0.6 * RANK(momentum) + 0.4 * flow_signal) * regime_gate

    # 5. Final Normalization: Ensuring stable cross-sectional coverage
    # RANK ensures uniform distribution across the 50-name cross-section
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1440 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1754 | она же до штрафа за оборот |
| `rank_ic` | +0.0390 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.9279 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3282 | RankICIR на окне допуска |
| `sharpe_val` | +0.6570 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8484 | Calmar там же |
| `mdd_val` | +0.3189 | максимальная просадка там же |
| `b2_sharpe` | +2.0992 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3846 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0817 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.5546 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9975 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9929 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f5cc5e9f`; explore=`9916ac8f`; inspirations=`9115298b`, `11cc7b8d`

## Why this mutation
The factor suffers from excessive signal turnover and high-frequency noise despite being conceptually slow. I introduced a structural shift to replace fragile volatility gates with a robust regime-neutral framework and added an abnormal turnover component to capture institutional flow persistence, addressing both the turnover penalty and the martin_recency degradation.

## Insights used
- High signal_turnover_ann (162.1) significantly penalizes fitness. Factor_autocorr_raw (0.59) indicates high churn. Mutation should increase DECAYLINEAR windows or incorporate low-pass filters to stabilize the ranking.
- Martin_recency (-4.324) shows inconsistent performance across time blocks. The strategy relies too heavily on certain regimes. Add a regime-filter (e.g., trend of market volatility) to gate signal strength.
- Introduce a new 'Abnormal Turnover' component: rank(val / ts_mean(val, 252)) to capture institutional flow persistence, distinct from the short-term 20-day liquidity gates currently used.

## Concrete changes from the parent
1. **Replaced short-term volatility-weighted gating with a persistent institutional flow component based on abnormal turnover ratios.** — Existing liquidity gates were overly sensitive to intraday noise; the abnormal turnover ratio (val relative to 252-day mean) filters for structural institutional presence, which significantly improves signal durability.
2. **Implemented a regime-neutral signal scaling using a longer-term (120-bar) volatility trend gate.** — By moving away from highly sensitive 20-bar volatility gates, the signal becomes more consistent across different market regimes, directly addressing the negative Martin recency observed in earlier generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8d5771ad` | 45 | evolved | +3.1440 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f5cc5e9f` | 20 | evolved | +2.5273 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f5cc5e9f.py
+++ child/8d5771ad.py
@@ -1,45 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Extract core inputs
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # 1. Institutional pressure component
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Adaptive Parkinson range for dynamic volatility capture
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60) # Shortened window for better stress responsiveness
-    
-    # 3. Residual Momentum with 360-day decay
+
+    # 1. Institutional Flow Persistence: captures structural trend rather than transient spikes
+    # Using 252 bars for mean volume provides a stable baseline for institutional presence
+    avg_val = val.rolling(252).mean()
+    abnormal_turnover = val / (avg_val + 1e-6)
+    flow_signal = RANK(abnormal_turnover)
+
+    # 2. Residual Momentum: Idiosyncratic trend capture
+    # Extended decay to 200 bars to align with information horizon decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
-    
-    # 4. Market Lead-Lag Effect (new mechanism to lower style correlation)
-    # Captures stock reaction to lagged market moves
-    mkt_lag = mkt.shift(1)
-    lead_lag = REGBETA(ret, mkt_lag, 20) 
-    
-    # 5. Amihud Shock: Microstructure liquidity friction
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_shock = amihud / amihud.rolling(60).mean()
-    
-    # 6. Combined signal with liquidity and lead-lag adjustments
-    # Balancing momentum backbone with alpha-generating microstructure friction
-    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
-    
-    # 7. Volatility normalization
-    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
-    
-    # 8. Final cross-sectional normalization
-    return ZSCORE(scaled_signal)+    momentum = DECAYLINEAR(resid_ret, 200)
+
+    # 3. Regime Stability Gate: Smoother volatility-based regime neutralizer
+    # Using 120-day volatility trend to filter regimes instead of short-term noise
+    vol_trend = ret.rolling(120).std()
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_trend).clip(0, None))
+
+    # 4. Signal Synthesis: Combining institutional persistence with residual momentum
+    # Weights balanced for persistence over short-term alpha
+    raw_signal = (0.6 * RANK(momentum) + 0.4 * flow_signal) * regime_gate
+
+    # 5. Final Normalization: Ensuring stable cross-sectional coverage
+    # RANK ensures uniform distribution across the 50-name cross-section
+    return RANK(EMA(raw_signal, 20))
```

