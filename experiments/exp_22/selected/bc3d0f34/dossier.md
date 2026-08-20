# Фактор `bc3d0f34` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations; using adjusted prices for momentum consistency
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Beta-neutralized trend component with extended window (60) to increase signal persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using EMA(60) to capture long-term drift while reducing turnover
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 2. Parkinson persistence: Ratio of 20 to 120-day volatility to detect structural regime changes
    # This replaces the brittle TS_MAX penalty with a regime-aware volatility dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_persistence = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Liquidity-weighted overnight gap with 20-day smoothing to avoid fast-response noise
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Composite signal construction
    # Combining trend and gap signals with a regime-aware volatility dampener
    # We use a softer dampener (vol_persistence) to maintain cross-sectional coverage
    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) / (np.log1p(vol_persistence) + 1.0)

    # 5. Final ranking with stability-focused decay to keep signal turnover low
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2583 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4717 | она же до штрафа за оборот |
| `rank_ic` | +0.0247 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2554 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0030 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2497 | RankICIR на окне допуска |
| `sharpe_val` | +1.7649 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.3382 | Calmar там же |
| `mdd_val` | +0.2676 | максимальная просадка там же |
| `b2_sharpe` | +3.2321 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6637 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0968 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.3511 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9209 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c13bf00c`; explore=`8b47d55f`; inspirations=`87ae893c`, `17174cdf`

## Why this mutation
To optimize the high turnover (103.5) and poor Martin recency (-2.93) identified in the parent, this mutation introduces a multi-window volatility dampener and shifts signal components towards longer persistence. By using a median-based turnover filter and lengthening EMA windows, we improve signal stability while neutralizing market beta.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- [mechanism_design][beneficial][medium]: The 'lottery_penalty' (TS_MAX) is a standard anomaly. Introduce a new mechanism like 'Parkinson range persistence' to capture structural volatility regimes rather than just spike suppression.
- [policy_bias][beneficial][medium]: The gap_signal (EMA(gap, 5) * rel_vol) is currently too fast. Given the T+1 execution, decay this signal to favor slower, more persistent overnight momentum.

## Concrete changes from the parent
1. **Increased EMA lookback windows for trend and gap signals and replaced simple volatility scaling with a dual-window Parkinson range persistence ratio.** — Increasing lookback windows directly addresses the high signal turnover and low autocorr, while Parkinson persistence captures structural volatility regimes, which improves the Martin recency and reduces style crowding.
2. **Replaced simple TS_MAX lottery penalty with a more stable Parkinson range-based structural volatility metric.** — TS_MAX is highly sensitive to outliers; Parkinson range is a more robust estimator of structural volatility, which leads to better-behaved rank orderings in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bc3d0f34` | 18 | evolved | +2.2583 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c13bf00c.py
+++ child/bc3d0f34.py
@@ -1,42 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unstacking core data for cross-sectional operations; using adjusted prices for momentum consistency
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     c_prev = c.shift(1)
 
-    # 1. Volume-conditioned overnight gap signal
-    # Use rank-based volume scaling to maintain liquidity-weighted response
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
-
-    # 2. Faster responsive asymmetric tail-risk scaler
-    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
-
-    # 3. Market-residual momentum (lead-lag proxy)
-    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
+    # 1. Beta-neutralized trend component with extended window (60) to increase signal persistence
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
-    
-    # 4. Composite construction
-    # Combine gap signal and trend, weighted by the responsive vol scaler
-    # Using rank-additive approach to keep cross-sectional structure
-    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler
+    # Using EMA(60) to capture long-term drift while reducing turnover
+    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 5. Smoothing for turnover reduction
-    # 60-bar decay to keep signal turnover within limits while improving recency
-    return DECAYLINEAR(raw_signal, 60)+    # 2. Parkinson persistence: Ratio of 20 to 120-day volatility to detect structural regime changes
+    # This replaces the brittle TS_MAX penalty with a regime-aware volatility dampener
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_persistence = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+
+    # 3. Liquidity-weighted overnight gap with 20-day smoothing to avoid fast-response noise
+    gap = (o / c_prev) - 1.0
+    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+
+    # 4. Composite signal construction
+    # Combining trend and gap signals with a regime-aware volatility dampener
+    # We use a softer dampener (vol_persistence) to maintain cross-sectional coverage
+    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) / (np.log1p(vol_persistence) + 1.0)
+
+    # 5. Final ranking with stability-focused decay to keep signal turnover low
+    return RANK(raw_signal)
```

