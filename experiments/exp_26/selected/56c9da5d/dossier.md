# Фактор `56c9da5d` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decomposition: Overnight vs Intraday for behavioral isolation
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    
    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Captured to measure institutional persistence
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Volume-Conditioned Reversal: Interaction between intraday moves and volume spikes
    # Detects exhaustion when price moves correlate with extreme relative volume
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    volume_shock = (rel_vol > 1.5).astype(float)
    reversal = -intraday * volume_shock

    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
    # Used to gate the reversal signal during high-stress periods
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Liquidity: Amihud shock (relative liquidity dry-up measure)
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 6. Synthesis: Blended Alpha with non-linear reversal component
    # Dampened by vol_gate to maintain risk-adjusted reliability in tail states
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) + 0.2 * ZSCORE(overnight) + 0.2 * ZSCORE(liq_shock)) * vol_gate

    # 7. Smoothing: EMA(10) to improve responsiveness and capture faster microstructure alpha
    # Increased turnover is expected and justified by higher RankIC target
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8954 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0450 | она же до штрафа за оборот |
| `rank_ic` | +0.0274 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1096 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0717 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1888 | RankICIR на окне допуска |
| `sharpe_val` | +1.2362 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5355 | Calmar там же |
| `mdd_val` | +0.2787 | максимальная просадка там же |
| `b2_sharpe` | +2.7392 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4621 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0736 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +59.8578 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9494 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4e778f3f`; explore=`e37f5e5c`; inspirations=`bee5edcc`, `6a7b2efe`

## Why this mutation
The current signal suffers from high style correlation and excessive stability due to over-smoothing (EMA 20). I am introducing a volume-conditioned reversal mechanism to capture faster microstructure opportunities and using a shorter 10-day smoothing window to increase responsiveness, while utilizing the proven Parkinson volatility gate to maintain risk-adjusted reliability.

## Insights used
- strategy_mutation[beneficial][high]
- turnover_optimization[rigid][medium]
- mechanism_design[beneficial][medium]

## Concrete changes from the parent
1. **Introduced a volume-conditioned reversal component using intraday return and volume surge detection.** — Adding a non-linear interaction between intraday returns and volume shocks helps identify mean-reverting institutional exhaustion, improving decay and reducing style correlation with pure momentum.
2. **Reduced signal smoothing window from EMA(20) to EMA(10).** — A shorter window increases responsiveness to fast-moving microstructure signals, directly addressing the low RankIC and high autocorrelation identified in the parent metrics.
3. **Enhanced volatility gating by applying the Parkinson-Vol range measure to the reversal component.** — Scaling the reversal signal by inverse Parkinson volatility dampens trade activity during high-noise, high-volatility regimes, protecting the short leg of the beta-neutral book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `56c9da5d` | 47 | evolved | +1.8954 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4e778f3f` | 46 | evolved | +2.6021 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `623b3342` | 45 | evolved | +1.8205 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `557e9a8c` | 42 | evolved | +2.5176 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8f6d4011` | 31 | evolved | +1.6923 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9f98c5bd` | 30 | evolved | +1.4618 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `bee5edcc` | 29 | evolved | +2.3033 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4e778f3f.py
+++ child/56c9da5d.py
@@ -1,41 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core market primitives for cross-sectional calculation
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    close_prev = close.shift(1)
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     turnover = panel['turnover'].unstack('secid')
 
-    # 1. Momentum: 40-day trend capture with volume conviction
+    # 1. Decomposition: Overnight vs Intraday for behavioral isolation
+    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
+    intraday = np.log(close / open_p.clip(1e-9, None))
+    
+    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
+    # Captured to measure institutional persistence
     vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 2. Reversal: 5-day reversal for short-term mean reversion
-    reversal = -RANK(ret.rolling(5).sum())
+    # 3. Volume-Conditioned Reversal: Interaction between intraday moves and volume spikes
+    # Detects exhaustion when price moves correlate with extreme relative volume
+    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
+    volume_shock = (rel_vol > 1.5).astype(float)
+    reversal = -intraday * volume_shock
 
-    # 3. Microstructure: Intraday gap mean reversion
-    # Captured as the difference between open and yesterday close to exploit overnight sentiment decay
-    overnight_norm = (open_p / close_prev - 1.0) - (open_p / close_prev - 1.0).rolling(20).mean()
-    gap_reversion = -RANK(overnight_norm)
+    # 4. Parkinson-Vol Scale for idiosyncratic risk dampening
+    # Used to gate the reversal signal during high-stress periods
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
+    vol_gate = 1.0 / (1.0 + RANK(parkinson))
 
-    # 4. Liquidity Interaction: Microstructure-friction reversal
-    # Replaces Parkinson gate with Amihud impact-cost sensitivity
+    # 5. Liquidity: Amihud shock (relative liquidity dry-up measure)
     amihud = ret.abs() / (turnover + 1e-9)
-    liq_tilt = -RANK(amihud / (TS_MEAN(amihud, 60) + 1e-9))
-    pressure = -((close / (vwap + 1e-9)) - 1.0)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
 
-    # 5. Signal Synthesis: Combined components with weight optimization
-    # Weighted to prioritize microstructure-liquidity interplay over raw momentum
-    raw_signal = (0.3 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.25 * ZSCORE(pressure) + 0.2 * ZSCORE(liq_tilt))
+    # 6. Synthesis: Blended Alpha with non-linear reversal component
+    # Dampened by vol_gate to maintain risk-adjusted reliability in tail states
+    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) + 0.2 * ZSCORE(overnight) + 0.2 * ZSCORE(liq_shock)) * vol_gate
 
-    # 6. Smoothing: 50-day DECAYLINEAR window to optimize turnover and persistence
-    # Increased window length to lower signal turnover and stabilize the rank-series
-    return RANK(DECAYLINEAR(raw_signal, 50))+    # 7. Smoothing: EMA(10) to improve responsiveness and capture faster microstructure alpha
+    # Increased turnover is expected and justified by higher RankIC target
+    return RANK(EMA(raw_signal, 10))
```

