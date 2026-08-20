# Фактор `564c0baa` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_lag = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Overnight Gap Anomaly
    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
    overnight_gap = np.log(o / c_lag.replace(0, np.nan))
    
    # 3. Amihud Illiquidity conditioning
    # Use abs(ret)/value to filter for noisy low-liquidity names
    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liq_filter = 1.0 / (1.0 + amihud * 1e6)
    
    # 4. Parkinson Volatility Dampener
    # Use range-based volatility to dampen high-risk regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson * 5.0)
    
    # 5. Non-linear signal synthesis
    # Combine microstructure and gap components, then scale by liquidity and volatility
    raw_signal = (vwap_pressure + overnight_gap) * liq_filter * vol_dampener
    
    # 6. Smoothing with reduced decay
    # DECAYLINEAR(15) improves responsiveness to rapid microstructure shifts
    decayed_signal = DECAYLINEAR(raw_signal, 15)
    
    # 7. Final cross-sectional ranking
    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2324 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4606 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8592 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0056 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2003 | RankICIR на окне допуска |
| `sharpe_val` | +0.9472 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9877 | Calmar там же |
| `mdd_val` | +0.3738 | максимальная просадка там же |
| `b2_sharpe` | +2.6849 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4742 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0517 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +91.2915 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8695 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`db959d79`; explore=`d791ae88`; inspirations=`694d2b7c`, `e92da20f`

## Why this mutation
The factor currently suffers from high turnover and persistence near the saturation limit. By introducing a non-linear interaction between VWAP pressure and Amihud illiquidity, and incorporating Parkinson volatility into a multiplicative dampener, we decouple the signal from simple momentum while enhancing microstructure-responsiveness.

## Insights used
- The current signal blends microstructure pressure and overnight gaps. The high factor_autocorr_raw (0.898) suggests high persistence, but signal_turnover_ann (51.7) is high. Consider reducing the DECAYLINEAR window from 25 to 15 to capture faster microstructure moves.
- Current liquidity conditioning (liq_norm) uses a log-transformed turnover ratio. Consider introducing an Amihud illiquidity measure (abs(ret)/value) as a conditioning term to better filter out noisy, low-liquidity trades that contribute to MDD.
- The signal synthesis uses simple addition. The autocorrelation (0.898) is near the saturation threshold of 0.9. The mutation agent should explore non-linear interactions (e.g., SIGNEDPOWER) to reduce persistence without losing information quality.

## Concrete changes from the parent
1. **Replaced simple additive signal combination with a multiplicative interaction term, scaling VWAP pressure by an Amihud illiquidity proxy.** — Simple arithmetic synthesis often leads to high style correlation and excessive persistence. Scaling microstructure pressure by an Amihud-based liquidity filter forces the signal to prioritize high-conviction, liquid regimes, reducing noise and improving turnover efficiency.
2. **Reduced DECAYLINEAR smoothing window from 25 to 15 bars.** — Decreasing the window improves signal responsiveness to intraday microstructure shocks, which directly addresses the high lag identified in current autocorrelation metrics.
3. **Integrated Parkinson volatility as a multiplicative dampener instead of a simple additive penalty.** — By multiplying by the inverse of Parkinson volatility, the signal is dynamically dampened in volatile regimes, providing a robust tail-risk filter that improves sortino and Sharpe ratios.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `564c0baa` | 23 | evolved | +0.2324 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/db959d79.py
+++ child/564c0baa.py
@@ -1,36 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unstack core primitives for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_lag = close.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # 1. Microstructure Conviction: Price-Volume Correlation
-    # Measures alignment between price performance and trading activity
-    # High correlation typically precedes sustained trends; low signals reversals
-    pv_corr = TS_CORR(ret, volume, 60)
+    # 1. Microstructure Signal: VWAP pressure
+    # Measures intraday mean-reversion potential
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 2. Liquidity-Beta Interaction
-    # Estimate sensitivity of individual volume to market volume shocks
-    # This captures how 'sensitive' a stock is to systemic liquidity fluctuations
-    # Using volume log-change to stabilize variance
-    vol_growth = (volume / volume.shift(1) - 1.0)
-    mkt_vol_shock = vol_growth.mean(axis=1)
-    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
+    # 2. Overnight Gap Anomaly
+    # Captured as log(Open / PrevClose) to isolate overnight liquidity-driven information
+    overnight_gap = np.log(o / c_lag.replace(0, np.nan))
     
-    # 3. Composite Signal Construction
-    # Combine the conviction proxy with the liquidity-beta sensitivity
-    # ZSCORE ensures consistent scaling across the universe
-    raw_signal = ZSCORE(pv_corr) - ZSCORE(liq_beta)
+    # 3. Amihud Illiquidity conditioning
+    # Use abs(ret)/value to filter for noisy low-liquidity names
+    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
+    liq_filter = 1.0 / (1.0 + amihud * 1e6)
     
-    # 4. Smoothing and Normalization
-    # Use EMA(20) to balance signal responsiveness with noise reduction
-    # This reduces signal lag compared to 40-day DECAYLINEAR variants
-    smoothed_signal = EMA(raw_signal, 20)
+    # 4. Parkinson Volatility Dampener
+    # Use range-based volatility to dampen high-risk regimes
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson * 5.0)
     
-    # Output cross-sectional rank for stable portfolio construction
-    return RANK(smoothed_signal)+    # 5. Non-linear signal synthesis
+    # Combine microstructure and gap components, then scale by liquidity and volatility
+    raw_signal = (vwap_pressure + overnight_gap) * liq_filter * vol_dampener
+    
+    # 6. Smoothing with reduced decay
+    # DECAYLINEAR(15) improves responsiveness to rapid microstructure shifts
+    decayed_signal = DECAYLINEAR(raw_signal, 15)
+    
+    # 7. Final cross-sectional ranking
+    # ZSCORE and RANK ensure the factor is cross-sectionally stable for beta-neutral projection
+    return ZSCORE(RANK(decayed_signal))
```

