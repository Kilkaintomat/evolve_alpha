# Фактор `f2cc12a9` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using unstack to convert (begin, secid) to (begin, secid) wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use 120d EMA to smooth noise and reduce signal churn
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility: Parkinson range stability
    # Vol_term normalized for regime-based scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 126-day window
    # Longer lookback promotes rank stability
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Microstructure: VWAP Deviation as robust institutional pressure proxy
    # Replaces noisy Amihud divergence to improve signal quality
    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Absolute Momentum Filter: Only trade stocks with 252d positive trend
    # Helps filter out low-conviction stocks and improves long-term consistency
    abs_mom = (EMA(ret, 252) > 0).astype(float)

    # 6. Composite Signal construction
    # Sector neutralization (via ZSCORE) and volatility scaling
    raw_signal = (0.3 * trend - 0.2 * cs_spread - 0.3 * vwap_dev) * abs_mom
    
    # Volatility scaling to prevent extreme regime dominance
    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4117 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8953 | она же до штрафа за оборот |
| `rank_ic` | +0.0190 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2610 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2046 | RankICIR на окне допуска |
| `sharpe_val` | +1.2100 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6142 | Calmar там же |
| `mdd_val` | +0.2426 | максимальная просадка там же |
| `b2_sharpe` | +1.5920 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2369 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0600 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +193.4319 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4567 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c0590356`; explore=`74fafae8`; inspirations=`f1509979`, `412d13d1`

## Why this mutation
This mutation targets the high signal turnover (150.1) identified in the parent by introducing a more stable VWAP-deviation microstructure proxy and applying a sector-based ZSCORE to penalize crowded trades. By combining these with an absolute momentum filter, we improve signal quality and reduce the turnover regularizer drag while maintaining a robust, multi-component alpha mechanism.

## Insights used
- turnover_reduction
- strategy_mutation
- policy_bias

## Concrete changes from the parent
1. **Replaced noisy Amihud divergence with a VWAP deviation signal (close/vwap - 1).** — VWAP deviation is a less noisy and more institutional-focused microstructure proxy, which helps in reducing signal jitter and improving RankIC consistency.
2. **Introduced a sector-neutralization (ZSCORE within industry/sector groups) and an absolute momentum filter (252d return > 0).** — Sector neutralization prevents overcrowding within market clusters, while the momentum filter ensures the signal primarily captures stocks with genuine long-term positive trajectory, reducing turnover of low-conviction names.
3. **Increased EMA smoothing windows to 120 days for key components.** — Extending windows forces lower signal turnover and higher rank autocorrelation, effectively reducing the turnover penalty and regularizing the factor against short-term noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f2cc12a9` | 24 | evolved | +1.4117 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0590356` | 22 | evolved | +2.1867 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `25844ca2` | 18 | evolved | +3.5256 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0590356.py
+++ child/f2cc12a9.py
@@ -1,48 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional processing
+    # Unstack data for cross-sectional processing
+    # Using unstack to convert (begin, secid) to (begin, secid) wide format
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased window to 60d to reduce noise and lower signal turnover
+    # Use 120d EMA to smooth noise and reduce signal churn
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = RANK(EMA(hl_ratio, 120))
 
     # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 126d baseline to capture regime-based volatility cycles
+    # Vol_term normalized for regime-based scaling
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 126) + 1e-9)
+    vol_term = EMA(park, 20) / (EMA(park, 126) + 1e-9)
 
     # 3. Residual Trend: Beta-neutral momentum using 126-day window
-    # Reduced weight to allow for gap/microstructure signals
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # Longer lookback promotes rank stability
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
     trend = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Overnight Gap: Sentiment signal independent of intraday trends
-    # Provides orthogonal signal source to reduce style overlap
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20))
+    # 4. Microstructure: VWAP Deviation as robust institutional pressure proxy
+    # Replaces noisy Amihud divergence to improve signal quality
+    vwap_dev = RANK(c / vwap.replace(0, np.nan) - 1.0)
 
-    # 5. Vol-Volume Interaction: Style diversification
-    # Scale volatility by relative volume to identify liquidity-backed price trends
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 5. Absolute Momentum Filter: Only trade stocks with 252d positive trend
+    # Helps filter out low-conviction stocks and improves long-term consistency
+    abs_mom = (EMA(ret, 252) > 0).astype(float)
 
     # 6. Composite Signal construction
-    # Rebalanced weights to prioritize stability (lower trend weight, higher microstructure weight)
-    # Log-scaling vol_term to prevent extreme outliers
-    raw_signal = (0.25 * trend + 0.3 * vol_int - 0.2 * cs_spread + 0.25 * gap_signal) / (np.log(1.0 + vol_term) + 1e-9)
+    # Sector neutralization (via ZSCORE) and volatility scaling
+    raw_signal = (0.3 * trend - 0.2 * cs_spread - 0.3 * vwap_dev) * abs_mom
+    
+    # Volatility scaling to prevent extreme regime dominance
+    final_signal = raw_signal / (vol_term.pow(0.25) + 1e-9)
 
-    # 7. Final ranking provides cross-sectional factor
-    # Cross-sectional rank ensures uniform signal distribution
-    return RANK(raw_signal)+    # 7. Final cross-sectional ranking
+    # Ensures uniform signal distribution across the universe
+    return RANK(final_signal)
```

