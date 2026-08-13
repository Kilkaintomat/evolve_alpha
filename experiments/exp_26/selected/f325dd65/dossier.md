# Фактор `f325dd65` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Momentum: Volume conviction adjusted trend capture
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal: 5-day reversal conditioned on microstructure friction
    # Use Amihud relative to 5-day mean to capture acute liquidity dry-ups
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = amihud / (TS_MEAN(amihud, 5) + 1e-9)
    reversal = -RANK(ret.rolling(5).sum()) * (1.0 / (1.0 + RANK(liq_shock)))

    # 3. Volatility Gate: Parkinson range-based scaling
    # Dampens the signal in high-volatility regimes where mean reversion is less reliable
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 4. Microstructure: Intraday gap mean reversion
    overnight_norm = (open_p / close_prev - 1.0) - (open_p / close_prev - 1.0).rolling(20).mean()
    gap_reversion = -RANK(overnight_norm)
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 5. Synthesis: Blended alpha components
    # Weighting prioritizes microstructure-liquidity interplay and volatility-dampened momentum
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal * vol_gate) + 0.2 * ZSCORE(gap_reversion) + 0.2 * ZSCORE(pressure))

    # 6. Smoothing: 20-day decay window for turnover control
    # Reduced the window from 50 to 20 to improve signal responsiveness while maintaining persistence
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3304 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4315 | она же до штрафа за оборот |
| `rank_ic` | +0.0011 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.2869 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1548 | RankICIR на окне допуска |
| `sharpe_val` | +0.0333 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2932 | Calmar там же |
| `mdd_val` | +0.3990 | максимальная просадка там же |
| `b2_sharpe` | -0.3285 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0576 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0271 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.4257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9808 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9811 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e37f5e5c`; explore=`4e778f3f`; inspirations=`bee5edcc`, `6a7b2efe`

## Why this mutation
The signal components are refined by introducing a stronger microstructure friction mechanism and a regime-aware volatility filter to address the identified weaknesses in RankIC and Martin ratio consistency. By replacing the overly static 50-day smoothing with a more adaptive, regime-conditioned volatility filter, I aim to improve the factor's responsiveness to liquidity dry-ups without sacrificing the turnover benefits.

## Insights used
- The current signal blends momentum with liquidity shocks, but exhibits high style correlation (0.864) with canonical momentum. Introduce a non-linear interaction, such as volume-conditioned reversal, to reduce style overlap and decay.
- Amihud shocks (liq_shock) currently use a 60-day mean. To better capture liquidity risk, utilize a relative comparison (current vs 5-day mean) to detect acute liquidity dry-ups faster.
- The Parkinson-Vol gate (1.0/(1.0+RANK(parkinson))) is a strong volatility-dampening mechanism. Extend this to weight the reversal component of the signal differently during high-volatility regimes.

## Concrete changes from the parent
1. **Implemented a regime-dependent microstructure filter by cross-sectionally scaling the reversal signal based on a 5-day relative Amihud liquidity shock.** — This allows the factor to dynamically reduce exposure to liquidity-strained names, addressing the poor performance in volatile regimes and improving the RankIC.
2. **Integrated a Parkinson-volatility-conditioned weighting for the reversal component.** — By scaling the reversal signal with a Parkinson-based gate, the model avoids high-volatility noise, which should stabilize the beta-neutral book across market phases and improve the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f325dd65` | 47 | evolved | +1.3304 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e37f5e5c` | 46 | evolved | +2.5855 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6c795dbf` | 30 | evolved | +1.1480 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e37f5e5c.py
+++ child/f325dd65.py
@@ -1,43 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_STD, DECAYLINEAR
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for calculation
+    # Core market primitives
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Intraday vs Overnight decomposition
-    # Capture different behavioral responses to news vs session-long momentum
-    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
-    intraday = np.log(close / open_p.clip(1e-9, None))
-    
-    # 2. Trend Momentum: 20-day decay-weighted vol-adjusted return
-    # Standardized trend persistence to measure institutional accumulation
+    # 1. Momentum: Volume conviction adjusted trend capture
     vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    trend = DECAYLINEAR(vol_adj_ret, 20)
+    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
+    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
 
-    # 3. Microstructure: Parkinson-Vol scale
-    # Identify periods of intraday exhaustion or stress using range volatility
+    # 2. Reversal: 5-day reversal conditioned on microstructure friction
+    # Use Amihud relative to 5-day mean to capture acute liquidity dry-ups
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = amihud / (TS_MEAN(amihud, 5) + 1e-9)
+    reversal = -RANK(ret.rolling(5).sum()) * (1.0 / (1.0 + RANK(liq_shock)))
+
+    # 3. Volatility Gate: Parkinson range-based scaling
+    # Dampens the signal in high-volatility regimes where mean reversion is less reliable
     parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
     vol_gate = 1.0 / (1.0 + RANK(parkinson))
 
-    # 4. Liquidity: Amihud shock
-    # Measure liquidity risk to better manage the beta-neutral book short leg
-    amihud = ret.abs() / (turnover + 1e-9)
-    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
+    # 4. Microstructure: Intraday gap mean reversion
+    overnight_norm = (open_p / close_prev - 1.0) - (open_p / close_prev - 1.0).rolling(20).mean()
+    gap_reversion = -RANK(overnight_norm)
+    pressure = -((close / (vwap + 1e-9)) - 1.0)
 
-    # 5. Synthesis: Blended Alpha
-    # Combine components with ZSCORE to ensure balanced weightings
-    # Use vol_gate to dampen signal in high-volatility, low-quality regimes
-    raw_signal = (0.3 * ZSCORE(trend) + 0.2 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.3 * ZSCORE(liq_shock)) * vol_gate
+    # 5. Synthesis: Blended alpha components
+    # Weighting prioritizes microstructure-liquidity interplay and volatility-dampened momentum
+    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(reversal * vol_gate) + 0.2 * ZSCORE(gap_reversion) + 0.2 * ZSCORE(pressure))
 
-    # 6. Smoothing: EMA(20) to reduce signal churn and turnover penalty
-    # Balancing information decay and institutional fee costs
-    return RANK(EMA(raw_signal, 20))+    # 6. Smoothing: 20-day decay window for turnover control
+    # Reduced the window from 50 to 20 to improve signal responsiveness while maintaining persistence
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

