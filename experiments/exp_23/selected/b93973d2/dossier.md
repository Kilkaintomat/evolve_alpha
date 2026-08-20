# Фактор `b93973d2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; focus on price, volume, and volatility
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Macro-Micro Momentum: Capture trend using multi-scale decay-linear windows
    # Combining 20-day (tactical) and 60-day (structural) momentum to span information horizons
    fast_momentum = DECAYLINEAR(c - c.shift(20), 20)
    slow_momentum = DECAYLINEAR(c - c.shift(60), 60)
    raw_signal = (fast_momentum + slow_momentum) / 2.0
    
    # 2. Risk-adjustment: Use Parkinson range volatility (log(H/L)^2) to filter signals
    # Robustness against high-volatility spikes which often cause poor tail-performance
    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    vol_adj_signal = raw_signal / (parkinson + 1e-6)
    
    # 3. Volume-flow interaction: Normalize signal by relative volume to weigh convictions
    # Identifying abnormal volume helps filter out noise-driven price moves
    avg_vol = TS_MEAN(v, 20)
    rel_vol = v / (avg_vol + 1e-6)
    signal_with_flow = vol_adj_signal * rel_vol
    
    # 4. Beta-neutralization: Use 252-day window for stable residual alpha extraction
    # 252-day window prevents overfitting to transient market beta flips
    beta = REGBETA(signal_with_flow, mkt, 252)
    resid_signal = signal_with_flow - (beta.shift(1) * mkt)
    
    # 5. Final RANKing for consistent cross-sectional tail behavior
    # RANK ensures we are neutral to absolute signal magnitudes, focusing on relative performance
    return RANK(resid_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9999 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1158 | она же до штрафа за оборот |
| `rank_ic` | +0.0248 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7785 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2387 | RankICIR на окне допуска |
| `sharpe_val` | +0.4126 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6836 | Calmar там же |
| `mdd_val` | +0.3099 | максимальная просадка там же |
| `b2_sharpe` | +0.8804 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1098 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0748 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.3856 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9479 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9747 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`7e8ae30a`; explore=`3c0083b5`; inspirations=`7103582c`, `7f0cba76`

## Why this mutation
I am combining the structural momentum from the parent mechanism with volatility-adjusted liquidity flows to increase signal independence. By incorporating Parkinson range volatility and a multi-scale trend component, I aim to improve the Martin ratio and stabilize ranking, addressing the inconsistency observed in historical drawdowns.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [turnover_regularization][fragile][medium]

## Concrete changes from the parent
1. **Integrated Parkinson volatility (log(H/L)^2) for adaptive scaling.** — Volatility-adjustment via the Parkinson range provides a more stable, structural view of intraday dispersion than simple return standards, helping the model adapt to regime changes and reducing drawdown sensitivity.
2. **Transitioned to a multi-scale trend component (combining fast and slow decay).** — Combining different time scales (e.g., 20 and 60 days) captures both short-term tactical information and persistent long-term trends, addressing the rigidity of the single 30-day window.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7e8ae30a.py
+++ child/b93973d2.py
@@ -1,13 +1,39 @@
-"""Alpha158 SUMP30: total gain over the absolute total move across 30 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style up ratio. Data: close."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN
 
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    dc = c - SHIFT(c, 1)                 # дневное приращение close
-    return TS_SUM(GREATER(dc, 0.0), 30) / (TS_SUM(dc.abs(), 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data for cross-sectional operations; focus on price, volume, and volatility
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Macro-Micro Momentum: Capture trend using multi-scale decay-linear windows
+    # Combining 20-day (tactical) and 60-day (structural) momentum to span information horizons
+    fast_momentum = DECAYLINEAR(c - c.shift(20), 20)
+    slow_momentum = DECAYLINEAR(c - c.shift(60), 60)
+    raw_signal = (fast_momentum + slow_momentum) / 2.0
+    
+    # 2. Risk-adjustment: Use Parkinson range volatility (log(H/L)^2) to filter signals
+    # Robustness against high-volatility spikes which often cause poor tail-performance
+    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
+    vol_adj_signal = raw_signal / (parkinson + 1e-6)
+    
+    # 3. Volume-flow interaction: Normalize signal by relative volume to weigh convictions
+    # Identifying abnormal volume helps filter out noise-driven price moves
+    avg_vol = TS_MEAN(v, 20)
+    rel_vol = v / (avg_vol + 1e-6)
+    signal_with_flow = vol_adj_signal * rel_vol
+    
+    # 4. Beta-neutralization: Use 252-day window for stable residual alpha extraction
+    # 252-day window prevents overfitting to transient market beta flips
+    beta = REGBETA(signal_with_flow, mkt, 252)
+    resid_signal = signal_with_flow - (beta.shift(1) * mkt)
+    
+    # 5. Final RANKing for consistent cross-sectional tail behavior
+    # RANK ensures we are neutral to absolute signal magnitudes, focusing on relative performance
+    return RANK(resid_signal)
```

