# Фактор `2ab35fb5` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Parkinson Range Volatility for robust intraday noise normalization
    log_range = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
    vwap_pressure = (close / vwap - 1) / vol_adj
    
    # 2. Overnight Gap: microstructure friction at market open
    # Normalize by std to focus on anomalous moves
    raw_gap = (open_p / SHIFT(close, 1)) - 1
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)
    
    # 3. Microstructure: Amihud liquidity measure
    # Captures price impact per unit of volume; higher values imply lower liquidity
    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    
    # 4. Lottery Penalty: subtract max daily return over 20 days
    # Discourages high-beta, speculative junk stocks
    lottery = TS_MAX(ret, 20)
    
    # 5. Combined Signal with Liquidity Filtering
    # Interaction of pressure, gap, and liquidity, penalized by potential for high-beta lottery
    raw_signal = (vwap_pressure + gap) / (1 + amihud + 1e-6) - 0.5 * lottery
    
    # 6. Responsive Smoothing
    # 15-bar window balances responsiveness with signal stability
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # 7. Final ranking ensures stability for Beta-Neutral projection
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0724 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8571 | она же до штрафа за оборот |
| `rank_ic` | +0.0079 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4130 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1505 | RankICIR на окне допуска |
| `sharpe_val` | +0.9064 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1283 | Calmar там же |
| `mdd_val` | +0.3139 | максимальная просадка там же |
| `b2_sharpe` | +2.3789 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3762 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0460 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.1265 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9040 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9938 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e37a0ef4`; explore=`c6ac6be1`; inspirations=`2b40791e`, `00063e26`

## Why this mutation
I am replacing the noisy USDRUB macro interaction with a more stable, microstructure-based liquidity proxy (Amihud measure) to enhance the signal's information content. Additionally, I am shortening the smoothing window to 15 bars to improve responsiveness, while incorporating a lottery-penalty term to filter out high-beta junk and improve beta-neutral book performance as suggested by the insights.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor uses volume-price correlation (flow) with a 20-bar window. Explore replacing this with the Amihud liquidity measure (abs_ret / value) to better capture microstructure-related risk premia.
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.994) confirms the 63-bar DECAYLINEAR creates excessive persistence, leading to high signal turnover (15.4) and regularizer penalties. Replace 63-day smoothing with a more responsive 10-20 bar window.
- [strategy_mutation][beneficial][medium]: The current alpha lacks a 'lottery' penalty (MAX(ret, 20)). Subtracting a term related to the 20-day maximum daily return can suppress high-beta junk and improve beta-neutral book performance.

## Concrete changes from the parent
1. **Replaced the macro-trend interaction with an Amihud-based liquidity factor (abs_ret / value) to capture microstructure risk premia.** — The previous macro interaction proved noisy. Amihud's measure is a robust, direct proxy for liquidity-driven price impact, which is more relevant to the cross-section of liquid names.
2. **Reduced the DECAYLINEAR smoothing window from 63 to 15 bars to improve responsiveness and reduce turnover regularizer penalty.** — The 63-day window was overly persistent. Shortening this enables the signal to react faster to recent microstructure shifts, improving IC decay horizons.
3. **Integrated a 20-day rolling maximum return subtraction to penalize high-beta lottery stocks.** — Suppressing stocks with extreme short-term spikes (lottery assets) improves the quality of the long-short book for the beta-neutral strategy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2ab35fb5` | 8 | evolved | -2.0724 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e37a0ef4` | 7 | evolved | +1.4988 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e37a0ef4.py
+++ child/2ab35fb5.py
@@ -1,44 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, CORR, DECAYLINEAR
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack primitives
     close = panel['close'].unstack('secid')
-    prev_close = close.shift(1)
     open_p = panel['open'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+
+    # 1. Microstructure: VWAP pressure
+    # Parkinson Range Volatility for robust intraday noise normalization
+    log_range = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
+    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
+    vwap_pressure = (close / vwap - 1) / vol_adj
     
-    # 1. Overnight Gap: capture microstructure frictions at market open
-    gap = (open_p / prev_close) - 1
+    # 2. Overnight Gap: microstructure friction at market open
+    # Normalize by std to focus on anomalous moves
+    raw_gap = (open_p / SHIFT(close, 1)) - 1
+    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-6)
     
-    # 2. Intraday Pressure: Price-VWAP divergence
-    # Measures institutional liquidity demand throughout the session
-    pressure = (close / vwap) - 1
+    # 3. Microstructure: Amihud liquidity measure
+    # Captures price impact per unit of volume; higher values imply lower liquidity
+    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
     
-    # 3. Non-linear interaction: Pressure scaled by directional gap sign
-    # Captures regime-specific mean-reversion tendencies
-    alpha_base = pressure * np.sign(gap)
-    
-    # 4. Volatility Normalization: Rank-based Parkinson scaling
-    # Robust measure of intraday dispersion normalized to maintain cross-sectional bounds
-    log_range = (np.log(high / low)**2) / (4 * np.log(2))
-    vol = log_range.rolling(20).mean().pow(0.5)
-    vol_norm = RANK(vol)
+    # 4. Lottery Penalty: subtract max daily return over 20 days
+    # Discourages high-beta, speculative junk stocks
+    lottery = TS_MAX(ret, 20)
     
     # 5. Combined Signal with Liquidity Filtering
-    # Use volume-price correlation to identify sustainable flow regimes
-    ret = close.pct_change()
-    flow = CORR(ret, volume, 20)
-    raw_signal = (alpha_base + flow) / (vol_norm + 1e-6)
+    # Interaction of pressure, gap, and liquidity, penalized by potential for high-beta lottery
+    raw_signal = (vwap_pressure + gap) / (1 + amihud + 1e-6) - 0.5 * lottery
     
-    # 6. Smoothing to reduce turnover regularizer penalty
-    # 63-bar DECAYLINEAR aligns with a quarter-year institutional window
-    smoothed = DECAYLINEAR(raw_signal, 63)
+    # 6. Responsive Smoothing
+    # 15-bar window balances responsiveness with signal stability
+    smoothed = DECAYLINEAR(raw_signal, 15)
     
     # 7. Final ranking ensures stability for Beta-Neutral projection
     return ZSCORE(RANK(smoothed))
```

