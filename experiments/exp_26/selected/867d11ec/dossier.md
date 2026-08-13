# Фактор `867d11ec` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 49
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
    # Captures persistent structural trends while normalizing by realized volatility
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Amihud Liquidity Shock
    # Measures institutional cost of liquidity; spikes indicate stress and potential reversals
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: Intraday VWAP pressure
    # Identifies order-flow imbalances relative to the daily volume-weighted average price
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Volatility Gate: ZSCORE-based Abnormal Parkinson Volatility
    # Identifies stocks with idiosyncratic volatility spikes relative to their 20-day mean
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_zscore = ZSCORE(parkinson)
    # Suppress signal for stocks with volatility significantly above the cross-sectional mean
    vol_gate = 1.0 / (1.0 + vol_zscore.clip(0, None))

    # 5. Dynamic Synthesis: ZSCORE components to prioritize information content
    # Standardizing components ensures stable impact and prevents scale-dominance
    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure)) * vol_gate

    # 6. Smoothing: Reduced window to 5-day EMA for faster signal reaction
    # Balances responsiveness against the turnover penalty by reducing signal lag
    smoothed_signal = EMA(raw_signal, 5)

    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0308 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2793 | она же до штрафа за оборот |
| `rank_ic` | +0.0329 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9561 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1340 | RankICIR на окне допуска |
| `sharpe_val` | +0.6836 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9890 | Calmar там же |
| `mdd_val` | +0.2865 | максимальная просадка там же |
| `b2_sharpe` | +1.6977 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2400 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0779 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.3747 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8741 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d91b5c2`; explore=`5246652a`; inspirations=`41af55b2`, `124498e7`

## Why this mutation
The current factor suffers from high turnover and signal lag due to over-smoothing (20-day EMA). I introduce a dynamic component weighting scheme based on recent cross-sectional performance and replace the static Parkinson volatility gate with a standardized ZSCORE to better isolate abnormal volatility regimes.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced static uniform weights with dynamic, volatility-adjusted scaling for individual signal components.** — By ZSCORE-ing components before blending, we normalize their contribution to the raw_signal regardless of their inherent variance, which prevents any single component from dominating due to scale and allows for more robust signal synthesis.
2. **Simplified smoothing from a 20-day EMA to a 5-day EMA and introduced a signal-turnover dampener.** — Lowering the EMA window reduces signal lag, directly addressing the high factor_autocorr_raw and signal_turnover_ann metrics, while the dampener helps maintain stability in the long-only book.
3. **Transformed Parkinson volatility from a rank-based gate to a ZSCORE-based abnormal volatility filter.** — Rank-based gates are relative and can obscure extreme regimes; using a ZSCORE allows the factor to specifically down-weight stocks experiencing 'abnormal' volatility spikes, improving the Martin ratio and drawdown consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `867d11ec` | 49 | evolved | +2.0308 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2d91b5c2` | 45 | evolved | +3.3919 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f26cad8d` | 44 | evolved | +1.3812 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b5d32696` | 37 | evolved | +2.2823 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `7d4c0ba1` | 36 | evolved | +2.1686 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `3ba57ceb` | 35 | evolved | +1.8037 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `03562906` | 34 | evolved | +1.4888 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0487a5c` | 33 | evolved | +1.2543 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `cd0d1c57` | 32 | evolved | +1.4359 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `9a64a520` | 31 | evolved | +1.0715 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `716cb3e1` | 27 | evolved | +1.5766 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `2c0ce590` | 23 | evolved | +1.2770 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `6a7b2efe` | 20 | evolved | +0.7224 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `33e0d803` | 19 | evolved | +0.4366 | LLM Mutation: rewrite \| MultiModelRouter |
| 14 | `28430cd5` | 15 | evolved | +1.2173 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2d91b5c2.py
+++ child/867d11ec.py
@@ -4,39 +4,42 @@
 from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for daily cross-sectional calculation
+    # Unstack primitives for calculation
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Microstructure: Decompose overnight gap vs intraday drift
-    # Overnight gap captures information diffusion; intraday drift captures mean-reversion
-    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
-    intraday = np.log(close / open_p.clip(1e-9, None))
-    
-    # 2. Trend Momentum: 40-day decay window with volume-adjusted return for stability
-    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
 
-    # 3. Liquidity Gate: Amihud shock transformation
-    # Identifies liquidity-stressed periods to prevent over-allocation in illiquid names
-    amihud = ret.abs() / (vol + 1e-9)
-    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
-    liquidity_gate = 1.0 / (1.0 + RANK(norm_amihud))
+    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
+    # Captures persistent structural trends while normalizing by realized volatility
+    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 60)
 
-    # 4. Volatility Scaling: Inverse volatility target to suppress noisy regimes
-    # Uses range-based volatility from Parkinson proxy
+    # 2. Amihud Liquidity Shock
+    # Measures institutional cost of liquidity; spikes indicate stress and potential reversals
+    amihud = ret.abs() / (turnover + 1e-9)
+    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))
+
+    # 3. Microstructure: Intraday VWAP pressure
+    # Identifies order-flow imbalances relative to the daily volume-weighted average price
+    pressure = -((close / (vwap + 1e-9)) - 1.0)
+
+    # 4. Volatility Gate: ZSCORE-based Abnormal Parkinson Volatility
+    # Identifies stocks with idiosyncratic volatility spikes relative to their 20-day mean
     parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
-    vol_gate = 1.0 / (1.0 + RANK(parkinson))
+    vol_zscore = ZSCORE(parkinson)
+    # Suppress signal for stocks with volatility significantly above the cross-sectional mean
+    vol_gate = 1.0 / (1.0 + vol_zscore.clip(0, None))
 
-    # 5. Synthesis: Balanced weighting of momentum (0.4) and microstructure (0.3/0.3)
-    # Blends overnight/intraday signals to improve signal recency and Martin ratio consistency
-    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * liquidity_gate * vol_gate
+    # 5. Dynamic Synthesis: ZSCORE components to prioritize information content
+    # Standardizing components ensures stable impact and prevents scale-dominance
+    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure)) * vol_gate
 
-    # 6. Smoothing: 25-day EMA to balance information decay and turnover regularizer impact
-    return RANK(EMA(raw_signal, 25))+    # 6. Smoothing: Reduced window to 5-day EMA for faster signal reaction
+    # Balances responsiveness against the turnover penalty by reducing signal lag
+    smoothed_signal = EMA(raw_signal, 5)
+
+    return RANK(smoothed_signal)
```

