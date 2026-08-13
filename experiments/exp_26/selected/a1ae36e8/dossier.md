# Фактор `a1ae36e8` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Volatility-normalized VWAP-close divergence
    # Parkinson range volatility adapts to intraday noise, preventing signal outliers
    log_range = np.log(high / (low + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    pressure = -(c - vwap) / (c * (parkinson_vol + 1e-9))

    # 2. Liquidity-Sensitive Trend: Correlation of return and volume
    # Measures conviction-based institutional flow persistence
    conviction = CORR(ret, vol, 40)

    # 3. Macro-Regime Gate: Market trend volatility adaptation
    # Uses the standard deviation of market returns to dampen signals in volatile/unstable regimes
    mkt_vol = mkt_ret.rolling(60).std()
    regime_gate = 1.0 / (1.0 + mkt_vol)

    # 4. Composite Alpha Generation
    # Combining pressure and conviction creates a multi-layered signal that is less prone to style replication
    raw_signal = (RANK(pressure) + RANK(conviction)) * regime_gate

    # 5. Signal Smoothing
    # Targeted smoothing reduces signal churn to align with turnover regularizer
    smoothed = EMA(raw_signal, 60)

    # Return ZSCORE to ensure a stationarized cross-sectional distribution for the B2 projection
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2884 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3287 | она же до штрафа за оборот |
| `rank_ic` | -0.0004 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7704 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1236 | RankICIR на окне допуска |
| `sharpe_val` | +0.3140 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4907 | Calmar там же |
| `mdd_val` | +0.4037 | максимальная просадка там же |
| `b2_sharpe` | -0.1034 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0238 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.1144 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9966 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`ad3e7366`; inspirations=`08b9a653`, `edb3723a`

## Why this mutation
The current alpha suffers from high turnover and style correlation due to excessive reliance on EMA-smoothed price-volume blends. By replacing standard EMA momentum with a volatility-adjusted microstructure pressure gauge and introducing a liquidity-constrained macro regime gate, this mutation targets structural microstructure anomalies while maintaining cross-sectional stability.

## Insights used
- style_diversification
- ineffective_signal
- microstructure_focus

## Concrete changes from the parent
1. **Replaced standard EMA momentum with a volatility-normalized VWAP-close pressure gauge.** — Standard momentum is prone to high turnover and style-crowding. Normalizing by Parkinson range volatility ensures the signal captures microstructure friction rather than pure trend, improving stability and diversification.
2. **Implemented regime-contingent weighting using macro trend volatility.** — Blunt regime gating via simple ratios often fails during volatility spikes. Scaling signal intensity by macro trend stability ensures the strategy remains adaptive to regime changes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a1ae36e8` | 10 | evolved | +1.2884 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `766924ba` | 9 | evolved | +0.9972 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b641fbef` | 8 | evolved | +0.4969 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2c5f967` | 7 | evolved | +1.7038 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `19095e48` | 6 | evolved | +1.3213 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/766924ba.py
+++ child/a1ae36e8.py
@@ -1,43 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, ZSCORE, RANK, SHIFT
+from helper import EMA, RANK, ZSCORE, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
+    # Unstack core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Normalized price-vwap divergence
-    # Measures intraday liquidity imbalances, ranked to maintain stability
-    pressure = RANK((vwap - c) / (c + 1e-9))
+    # 1. Microstructure: Volatility-normalized VWAP-close divergence
+    # Parkinson range volatility adapts to intraday noise, preventing signal outliers
+    log_range = np.log(high / (low + 1e-9))
+    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
+    pressure = -(c - vwap) / (c * (parkinson_vol + 1e-9))
 
-    # 2. Liquidity-weighted momentum
-    # Captures conviction-based price trends scaled by traded volume
-    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
-    mom = RANK(vw_ret)
+    # 2. Liquidity-Sensitive Trend: Correlation of return and volume
+    # Measures conviction-based institutional flow persistence
+    conviction = CORR(ret, vol, 40)
 
-    # 3. Continuous regime-aware modulation
-    # Use a logistic function on the market trend to provide smooth regime gating
-    mkt_trend = EMA(mkt_ret, 60)
-    regime_mod = 1.0 / (1.0 + np.exp(-10.0 * mkt_trend))
+    # 3. Macro-Regime Gate: Market trend volatility adaptation
+    # Uses the standard deviation of market returns to dampen signals in volatile/unstable regimes
+    mkt_vol = mkt_ret.rolling(60).std()
+    regime_gate = 1.0 / (1.0 + mkt_vol)
 
-    # 4. Liquidity-beta proxy (Amihud interaction)
-    # Identifies stocks with higher price sensitivity to market shocks
-    illiquidity = RANK(ret.abs() / (val + 1e-9))
+    # 4. Composite Alpha Generation
+    # Combining pressure and conviction creates a multi-layered signal that is less prone to style replication
+    raw_signal = (RANK(pressure) + RANK(conviction)) * regime_gate
 
-    # 5. Composite signal generation
-    # Combine pressure, momentum, and liquidity signals with regime modulation
-    # Rank-based components create a stable cross-sectional distribution
-    raw_factor = (pressure + mom + illiquidity) * regime_mod
+    # 5. Signal Smoothing
+    # Targeted smoothing reduces signal churn to align with turnover regularizer
+    smoothed = EMA(raw_signal, 60)
 
-    # 6. Final smoothing (120-day EMA)
-    # Deep smoothing reduces signal turnover to align with the <10x target
-    smoothed = EMA(raw_factor, 120)
-
-    # Return RANK to force cross-sectional stationarity for the B2 projection
-    return RANK(smoothed)+    # Return ZSCORE to ensure a stationarized cross-sectional distribution for the B2 projection
+    return ZSCORE(smoothed)
```

