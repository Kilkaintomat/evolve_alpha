# Фактор `9f82eab4` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP pressure normalized by volatility
    # Measures institutional price pressure relative to execution efficiency
    vol_20 = TS_STD(close, 20) + 1e-9
    vwap_pressure = (close / vwap - 1) / vol_20

    # 2. Overnight Gap Reversion: Conditioned by market trend intensity
    # Captures sentiment/information leakage at open, scaled to market conviction
    gap = (open_p / close.shift(1)) - 1
    regime_conviction = EMA(mkt, 20)
    gap_signal = gap * (-1 * regime_conviction)

    # 3. Liquidity/Noise Filter: Amihud illiquidity proxy
    # Prioritize names where price movement is not just liquidity-driven noise
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    noise_gate = 1.0 / (amihud + 1e-9)

    # 4. Composite Alpha Mechanism
    # Interaction of microstructure and gap reversion, filtered by liquidity quality
    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)

    # 5. Temporal Adaptive Scaling
    # Parkinson Volatility normalization (10d) as a dynamic risk-gating mechanism
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    adaptive_scale = 1.0 / (parkinson.rolling(10).mean() + 1e-9)
    
    # 6. Final Smoothing and Normalization
    # 40-day EMA strikes balance between churn reduction and alpha retention
    smoothed = EMA(raw_signal * adaptive_scale, 40)

    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8088 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.6906 | она же до штрафа за оборот |
| `rank_ic` | +0.0121 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6774 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1707 | RankICIR на окне допуска |
| `sharpe_val` | +0.6522 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9310 | Calmar там же |
| `mdd_val` | +0.2941 | максимальная просадка там же |
| `b2_sharpe` | +0.2495 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0319 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0368 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.2562 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9242 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`4c251666`; explore=`5d671900`; inspirations=`a5e18336`, `16cc6f46`

## Why this mutation
I am combining the microstructure resilience of the current parent with a new liquidity-alpha interaction principle to address the high-turnover/noise issue. By adding an Amihud-based liquidity filter and replacing the rigid EMA smoothing with adaptive trend-volatility scaling, I expect to improve signal quality.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity gate to prioritize names with stable, noise-free participation; specifically added (ret.abs() / (turnover + 1e-9)).rolling(20).mean() as a noise filter.** — High turnover metrics suggested the signal was capturing noise rather than alpha. Filtering by liquidity quality helps isolate genuine trade-driven price movements.
2. **Replaced rigid EMA smoothing with a volatility-normalized trend measure; specifically scaled the composite signal by an inverse Parkinson-volatility term.** — Rigid smoothing caused lag and missed alpha. Volatility scaling allows the signal to be more aggressive when price movement is conviction-driven and more conservative during high-volatility noise regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9f82eab4` | 41 | evolved | -2.8088 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4c251666` | 40 | evolved | +1.5544 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4c251666.py
+++ child/9f82eab4.py
@@ -1,49 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE
+from helper import ZSCORE, RANK, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives for cross-sectional operations
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unstack primitives for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
 
-    # Parkinson volatility (20d) for responsive microstructure scaling
-    # Uses high/low to capture intraday noise
-    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
-    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    # 1. Microstructure: VWAP pressure normalized by volatility
+    # Measures institutional price pressure relative to execution efficiency
+    vol_20 = TS_STD(close, 20) + 1e-9
+    vwap_pressure = (close / vwap - 1) / vol_20
 
-    # Relative volume: rank-based to detect abnormal trading activity
-    # Using rank reduces sensitivity to specific outliers compared to raw ratios
-    med_turnover = turnover.rolling(60).median()
-    rel_vol = RANK(turnover / (med_turnover + 1e-6))
+    # 2. Overnight Gap Reversion: Conditioned by market trend intensity
+    # Captures sentiment/information leakage at open, scaled to market conviction
+    gap = (open_p / close.shift(1)) - 1
+    regime_conviction = EMA(mkt, 20)
+    gap_signal = gap * (-1 * regime_conviction)
 
-    # Intraday pressure (c-o) normalized to isolate directional bias
-    # Captures institutional demand imbalance relative to daily range
-    intraday_pressure = (c - o) / (vol_adj + 1e-6)
+    # 3. Liquidity/Noise Filter: Amihud illiquidity proxy
+    # Prioritize names where price movement is not just liquidity-driven noise
+    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
+    noise_gate = 1.0 / (amihud + 1e-9)
 
-    # Idiosyncratic component: Beta residual using 250d window
-    # Using RANK of residual to neutralize extreme beta-estimation errors
-    beta = REGBETA(ret, mkt, 250)
-    residual = ret - beta.shift(1) * mkt
-    res_rank = RANK(residual)
+    # 4. Composite Alpha Mechanism
+    # Interaction of microstructure and gap reversion, filtered by liquidity quality
+    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)
 
-    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
-    # Confirms strength of the identified price movement
-    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)
+    # 5. Temporal Adaptive Scaling
+    # Parkinson Volatility normalization (10d) as a dynamic risk-gating mechanism
+    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
+    adaptive_scale = 1.0 / (parkinson.rolling(10).mean() + 1e-9)
+    
+    # 6. Final Smoothing and Normalization
+    # 40-day EMA strikes balance between churn reduction and alpha retention
+    smoothed = EMA(raw_signal * adaptive_scale, 40)
 
-    # Composite Alpha: Combine microstructure pressure, residual, and trend
-    # Multiplicative interaction ensures signal only triggers when all conditions meet
-    raw_signal = (intraday_pressure + ZSCORE(res_rank)) * rel_vol * trend_consistency
-    
-    # Temporal Smoothing: Extend decay to 60 bars to reduce churn
-    # 60-bar window balances responsiveness with turnover regularizer penalty
-    smoothed = DECAYLINEAR(raw_signal, 60)
-
-    # Final cross-sectional rank for stable beta-neutral book construction
-    return RANK(smoothed)+    return ZSCORE(smoothed)
```

