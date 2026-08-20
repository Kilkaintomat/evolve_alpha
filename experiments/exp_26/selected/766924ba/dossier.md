# Фактор `766924ba` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак -1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized price-vwap divergence
    # Measures intraday liquidity imbalances, ranked to maintain stability
    pressure = RANK((vwap - c) / (c + 1e-9))

    # 2. Liquidity-weighted momentum
    # Captures conviction-based price trends scaled by traded volume
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    mom = RANK(vw_ret)

    # 3. Continuous regime-aware modulation
    # Use a logistic function on the market trend to provide smooth regime gating
    mkt_trend = EMA(mkt_ret, 60)
    regime_mod = 1.0 / (1.0 + np.exp(-10.0 * mkt_trend))

    # 4. Liquidity-beta proxy (Amihud interaction)
    # Identifies stocks with higher price sensitivity to market shocks
    illiquidity = RANK(ret.abs() / (val + 1e-9))

    # 5. Composite signal generation
    # Combine pressure, momentum, and liquidity signals with regime modulation
    # Rank-based components create a stable cross-sectional distribution
    raw_factor = (pressure + mom + illiquidity) * regime_mod

    # 6. Final smoothing (120-day EMA)
    # Deep smoothing reduces signal turnover to align with the <10x target
    smoothed = EMA(raw_factor, 120)

    # Return RANK to force cross-sectional stationarity for the B2 projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9972 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0153 | она же до штрафа за оборот |
| `rank_ic` | -0.0026 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.1602 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1413 | RankICIR на окне допуска |
| `sharpe_val` | +0.4362 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5519 | Calmar там же |
| `mdd_val` | +0.4318 | максимальная просадка там же |
| `b2_sharpe` | +0.8312 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1442 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0077 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.2412 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b641fbef`; explore=`3fedaf29`; inspirations=`3c92e39f`, `9f95a130`

## Why this mutation
The current alpha suffers from aggressive signal turnover and poor regime stability. I introduced a liquidity-weighted momentum mechanism to provide structural alpha and replaced the binary regime flip with a continuous logistic function to improve signal persistence and reduce churn, addressing both the turnover and performance consistency metrics.

## Insights used
- turnover_optimization
- regime_adaptation
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary regime-switching with a continuous logistic gating function applied to the market trend.** — Binary switches introduce discontinuities that destroy signal persistence and inflate turnover. A logistic gate (sigmoid) provides a smooth, differentiable transition that adapts to regime changes without abrupt signals.
2. **Incorporated a cross-sectional liquidity-weighted momentum component.** — Liquidity-weighted momentum filters out low-conviction trends, ensuring the factor focuses on institutional-grade price moves, which is vital for building independent, style-diversified alpha.
3. **Replaced volatile raw signals with rank-based normalization.** — Rank-based normalization is inherently robust to price outliers and heteroskedasticity, preventing extreme market volatility from skewing the cross-sectional ordering and reducing unnecessary signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `766924ba` | 9 | evolved | +0.9972 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b641fbef` | 8 | evolved | +0.4969 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2c5f967` | 7 | evolved | +1.7038 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `19095e48` | 6 | evolved | +1.3213 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b641fbef.py
+++ child/766924ba.py
@@ -1,28 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, ZSCORE, SHIFT
+from helper import EMA, ZSCORE, RANK, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    close = panel['close'].unstack('secid')
-    open_price = panel['open'].unstack('secid')
+    # Unstack base data for cross-sectional operations
+    c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    
-    # 1. Microstructure pressure: Close vs VWAP divergence
-    # Measures intraday price pressure, indicating potential mean reversion
-    pressure = (close - vwap) / (close + 1e-9)
-    
-    # 2. Overnight gap component: (Open_t / Close_t-1) - 1
-    # Captures overnight information flow, normalized via ZSCORE to prevent dominance
-    gap = ZSCORE((open_price / SHIFT(close, 1)) - 1)
-    
-    # 3. Composite logic: Combining gap with intraday price pressure
-    # Longer EMA windows (40 and 60) are used to satisfy turnover_reg constraints
-    # and improve factor_autocorr_raw towards the 0.9 target.
-    raw_signal = (gap * EMA(volume, 40)) - EMA(pressure, 60)
-    
-    # 4. Final normalization: ZSCORE ensures stationarity for B2 projection
-    # Smoothing the final output reduces high-frequency noise sensitivity
-    return ZSCORE(EMA(raw_signal, 40))+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Normalized price-vwap divergence
+    # Measures intraday liquidity imbalances, ranked to maintain stability
+    pressure = RANK((vwap - c) / (c + 1e-9))
+
+    # 2. Liquidity-weighted momentum
+    # Captures conviction-based price trends scaled by traded volume
+    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
+    mom = RANK(vw_ret)
+
+    # 3. Continuous regime-aware modulation
+    # Use a logistic function on the market trend to provide smooth regime gating
+    mkt_trend = EMA(mkt_ret, 60)
+    regime_mod = 1.0 / (1.0 + np.exp(-10.0 * mkt_trend))
+
+    # 4. Liquidity-beta proxy (Amihud interaction)
+    # Identifies stocks with higher price sensitivity to market shocks
+    illiquidity = RANK(ret.abs() / (val + 1e-9))
+
+    # 5. Composite signal generation
+    # Combine pressure, momentum, and liquidity signals with regime modulation
+    # Rank-based components create a stable cross-sectional distribution
+    raw_factor = (pressure + mom + illiquidity) * regime_mod
+
+    # 6. Final smoothing (120-day EMA)
+    # Deep smoothing reduces signal turnover to align with the <10x target
+    smoothed = EMA(raw_factor, 120)
+
+    # Return RANK to force cross-sectional stationarity for the B2 projection
+    return RANK(smoothed)
```

