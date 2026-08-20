# Фактор `623b3342` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Improved overnight vs Intraday decomposition
    # Uses log returns for additive properties and clip for robustness against fat tails
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))
    # Capture VWAP pressure as an additional microstructure indicator
    vwap_pressure = (close / vwap.clip(1e-9, None)) - 1.0
    
    # 2. Trend Momentum: Vol-adjusted trend persistence
    # Use 20-day window to remain responsive to short-term trends
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 3. Dynamic Liquidity Interaction: Amihud shock transformation
    # Identifies liquidity-stressed periods to manage the alpha signal
    amihud = ret.abs() / (turnover + 1e-9)
    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liquidity_tilt = -RANK(norm_amihud) # Tilt away from high-impact liquidity shocks

    # 4. Volatility Scaling: Suppression of high-volatility regimes
    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))

    # 5. Synthesis: Combined alpha signal
    # Apply additive interaction to maintain alpha-depth through liquidity regimes
    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.2 * ZSCORE(vwap_pressure)) * vol_gate + 0.1 * ZSCORE(liquidity_tilt)

    # 6. Smoothing: Faster 10-day EMA to improve recency-weighted metrics
    # Optimization for information horizon vs signal churning
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8205 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9653 | она же до штрафа за оборот |
| `rank_ic` | +0.0252 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1245 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0384 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1928 | RankICIR на окне допуска |
| `sharpe_val` | +1.1682 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5794 | Calmar там же |
| `mdd_val` | +0.2638 | максимальная просадка там же |
| `b2_sharpe` | +2.7069 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4712 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0800 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.9456 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9551 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`557e9a8c`; explore=`f26cad8d`; inspirations=`9678f328`, `b7a60a2a`

## Why this mutation
The current factor suffers from style crowding and poor Martin ratio due to its over-reliance on a static 20-day EMA and a rigid microstructure weight. By introducing a dynamic liquidity interaction between Amihud shocks and price-volume divergence, and replacing the rigid 20-day EMA with a more responsive 10-day filter, we aim to improve recency-weighted metrics and reduce the style_max_corr while maintaining signal quality.

## Insights used
- strategy_mutation[beneficial][medium]
- mechanism_expansion[fragile][high]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Introduced an additive interaction between liquidity-constrained Amihud shocks and VWAP divergence.** — Previous versions multiplied gating terms, which dampened alpha too heavily. Adding the components allows the microstructure signal to maintain strength while the liquidity shock dynamically tilts the cross-section toward more robust names.
2. **Adjusted signal smoothing from a 20-day EMA to a 10-day EMA window.** — Improving the signal responsiveness aligns with the need for better recency-weighted IC metrics and helps the factor adapt faster to regime shifts, addressing the poor Martin ratio observed in recent generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `623b3342` | 45 | evolved | +1.8205 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `557e9a8c` | 42 | evolved | +2.5176 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8f6d4011` | 31 | evolved | +1.6923 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9f98c5bd` | 30 | evolved | +1.4618 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `bee5edcc` | 29 | evolved | +2.3033 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1a86bfb5` | 25 | evolved | +1.1183 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5e0d4de5` | 23 | evolved | +1.3068 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `1ed12cfa` | 6 | evolved | +2.2702 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/557e9a8c.py
+++ child/623b3342.py
@@ -4,37 +4,39 @@
 from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market primitives for cross-sectional calculation
+    # Unstack core primitives for daily processing
     close = panel['close'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    value = panel['value'].unstack('secid')
+    
+    # 1. Microstructure: Improved overnight vs Intraday decomposition
+    # Uses log returns for additive properties and clip for robustness against fat tails
+    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
+    intraday = np.log(close / open_p.clip(1e-9, None))
+    # Capture VWAP pressure as an additional microstructure indicator
+    vwap_pressure = (close / vwap.clip(1e-9, None)) - 1.0
+    
+    # 2. Trend Momentum: Vol-adjusted trend persistence
+    # Use 20-day window to remain responsive to short-term trends
+    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
+    trend = DECAYLINEAR(vol_adj_ret, 20)
 
-    # 1. Momentum Component: 40-day decay window with volume-adj return for stability
-    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
-    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
-    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)
+    # 3. Dynamic Liquidity Interaction: Amihud shock transformation
+    # Identifies liquidity-stressed periods to manage the alpha signal
+    amihud = ret.abs() / (turnover + 1e-9)
+    norm_amihud = amihud / (TS_MEAN(amihud, 60) + 1e-9)
+    liquidity_tilt = -RANK(norm_amihud) # Tilt away from high-impact liquidity shocks
 
-    # 2. Mean-Reversion Component: 5-day reversal for short-term alpha balance
-    reversal = -RANK(ret.rolling(5).sum())
+    # 4. Volatility Scaling: Suppression of high-volatility regimes
+    vol_gate = 1.0 / (1.0 + RANK(TS_STD(ret, 60)))
 
-    # 3. Microstructure Pressure: Amihud-liquidity adjusted VWAP divergence
-    # Use Amihud proxy to condition the reversion strength based on liquidity reliability
-    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
-    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
-    # Divergence from VWAP weighted by liquidity quality (inverse Amihud)
-    pressure = -((close / (vwap + 1e-9)) - 1.0) / (parkinson + 1e-9) * (1.0 / (1.0 + RANK(amihud)))
+    # 5. Synthesis: Combined alpha signal
+    # Apply additive interaction to maintain alpha-depth through liquidity regimes
+    raw_signal = (0.3 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.2 * ZSCORE(intraday) + 0.2 * ZSCORE(vwap_pressure)) * vol_gate + 0.1 * ZSCORE(liquidity_tilt)
 
-    # 4. Adaptive Volatility Gate: Regime-switching filter using rolling range volatility
-    # This replaces the static Parkinson filter to handle market regime shifts better
-    vol_regime = parkinson.rolling(60).std()
-    vol_gate = 1.0 / (1.0 + RANK(vol_regime))
-
-    # 5. Signal Synthesis: Combined components with adaptive volatility gating
-    raw_signal = (0.45 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.3 * ZSCORE(pressure)) * vol_gate
-
-    # 6. Smoothing: 30-day EMA to curb excessive annual turnover and align decay dynamics
-    return RANK(EMA(raw_signal, 30))+    # 6. Smoothing: Faster 10-day EMA to improve recency-weighted metrics
+    # Optimization for information horizon vs signal churning
+    return RANK(EMA(raw_signal, 10))
```

