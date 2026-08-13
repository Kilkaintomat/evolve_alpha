# Фактор `4aadb7c4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 15
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for robust cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Structural Alpha: Overnight Gap component (Log returns Open/Close_prev)
    # Captures overnight news sentiment, less correlated with intraday liquidity
    gap = np.log(open_price / (close_prev + 1e-8))
    
    # 2. Residual Momentum: Idiosyncratic component extraction
    # 60-day beta provides adaptive market-neutrality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 3. Microstructure: VWAP divergence as a mean-reverting signal
    # Damped by EMA to prevent extreme high-frequency spikes
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    micro = EMA(ZSCORE(vwap_div), 21)

    # 4. Multi-scale smoothing to reduce churn
    # Combines short-term trend in residuals with long-term macroeconomic-scale momentum
    momentum = DECAYLINEAR(resid_ret, 120) + 0.5 * gap
    
    # 5. Parkinson-based volatility scaling to manage tail risk
    # Parkinson range provides a more robust estimator than daily standard deviation
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_scale = EMA(park, 60).apply(np.sqrt)
    
    # 6. Liquidity constraint: Amihud proxy using 60-day median
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 7. Composite Alpha Construction
    # Balance macro-momentum, structural gaps, and mean-reversion, scaled by volatility/liquidity
    raw_signal = (momentum - 0.3 * micro) / (vol_scale + 1e-6)
    final_signal = raw_signal * liq_adj

    # 8. Final cross-sectional normalization for stable long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3013 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1138 | она же до штрафа за оборот |
| `rank_ic` | -0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.8008 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2179 | RankICIR на окне допуска |
| `sharpe_val` | -0.1189 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2078 | Calmar там же |
| `mdd_val` | +0.3887 | максимальная просадка там же |
| `b2_sharpe` | -1.9631 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2298 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0738 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.0118 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9124 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9833 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b88f83eb`; explore=`2bee9ca4`; inspirations=`ef50d377`, `f45918e1`

## Why this mutation
I addressed high turnover by introducing a multi-scale smoothing mechanism (EMA + DECAYLINEAR) and added an overnight gap component to capture structural alpha, addressing the volatility-related Martin ratio degradation.

## Insights used
- turnover_reduction
- new_mechanism
- performance_gap

## Concrete changes from the parent
1. **Integrated an overnight gap component (Log(Open/Close_prev)) to capture structural gaps instead of continuous returns.** — Overnight gaps are often influenced by institutional overnight order flow, providing a signal source independent of intraday microstructure noise, potentially improving the information ratio.
2. **Replaced the high-turnover micro signal with a dampened, multi-scale smoothed signal structure.** — Combining 21-day EMA (fast) and 120-day DECAYLINEAR (slow) creates a more stable signal that respects current market trends while filtering out noise, directly addressing the signal turnover penalty.
3. **Applied Parkinson-range volatility scaling to the final alpha structure.** — Scaling by volatility ensures that the factor is not disproportionately influenced by high-volatility regimes, which is critical for improving the Martin ratio and reducing drawdown.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4aadb7c4` | 15 | evolved | -0.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b88f83eb` | 6 | evolved | +1.2709 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `042126ef` | 5 | evolved | +1.8510 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `bd6c82fe` | 4 | evolved | +1.8891 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b88f83eb.py
+++ child/4aadb7c4.py
@@ -1,40 +1,51 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, REGBETA, RANK
+import numpy as np
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    """
-    Calculates a microstructure-based alpha factor with improved stability.
-    - Extracts pricing/volume via unstacking.
-    - Uses 252-day decay for long-term trend persistence.
-    - Beta-neutralizes using 60-day window for adaptive risk management.
-    - Normalizes via RANK to keep cross-sectional distribution uniform.
-    """
+    # Unstack base inputs for robust cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure friction: Price-VWAP divergence
-    # Numerical stability via small epsilon
-    vwap_pressure = (close - vwap) / (vwap + 1e-12)
+    # 1. Structural Alpha: Overnight Gap component (Log returns Open/Close_prev)
+    # Captures overnight news sentiment, less correlated with intraday liquidity
+    gap = np.log(open_price / (close_prev + 1e-8))
+    
+    # 2. Residual Momentum: Idiosyncratic component extraction
+    # 60-day beta provides adaptive market-neutrality
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
 
-    # 2. Smooth signal over 252 days to trade lower turnover
-    # Longer memory increases rank autocorrelation and reduces churn
-    smoothed_signal = DECAYLINEAR(vwap_pressure, 252)
+    # 3. Microstructure: VWAP divergence as a mean-reverting signal
+    # Damped by EMA to prevent extreme high-frequency spikes
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    micro = EMA(ZSCORE(vwap_div), 21)
 
-    # 3. Residualize against market using 60-day adaptive beta
-    # Short window allows the factor to adjust to changing market regimes
-    beta = REGBETA(ret, mkt_ret, 60)
-    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
+    # 4. Multi-scale smoothing to reduce churn
+    # Combines short-term trend in residuals with long-term macroeconomic-scale momentum
+    momentum = DECAYLINEAR(resid_ret, 120) + 0.5 * gap
+    
+    # 5. Parkinson-based volatility scaling to manage tail risk
+    # Parkinson range provides a more robust estimator than daily standard deviation
+    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_scale = EMA(park, 60).apply(np.sqrt)
+    
+    # 6. Liquidity constraint: Amihud proxy using 60-day median
+    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
+    liq_adj = RANK(-amihud)
 
-    # 4. Liquidity dampener using turnover
-    # Rank the turnover to avoid extreme weightings
-    liquid_weight = RANK(turnover.rolling(20).mean())
-    
-    # 5. Final cross-sectional ranking
-    # Normalize result to ensure consistent selection in the long-only book
-    final_factor = RANK(neutralized * liquid_weight)
+    # 7. Composite Alpha Construction
+    # Balance macro-momentum, structural gaps, and mean-reversion, scaled by volatility/liquidity
+    raw_signal = (momentum - 0.3 * micro) / (vol_scale + 1e-6)
+    final_signal = raw_signal * liq_adj
 
-    return final_factor+    # 8. Final cross-sectional normalization for stable long-only book participation
+    return RANK(final_signal)
```

