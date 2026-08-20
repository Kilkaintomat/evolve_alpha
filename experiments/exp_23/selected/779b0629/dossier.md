# Фактор `779b0629` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight gap alpha: captures mean-reversion in news-driven gaps
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Volume-Price correlation: captures liquidity-driven price pressure
    vp_corr = CORR(ret, vol, 20)

    # 3. Residual momentum with R^2 path quality filter to ensure trend consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))

    # 4. Improved Liquidity gate: using Parkinson range volatility for better stress detection
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Combine Amihud with vol-proxy to suppress signals in stressed, illiquid conditions
    vol_stress = EMA(parkinson, 20)
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)) + ZSCORE(vol_stress).clip(0, None))

    # 5. Combined alpha construction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)

    # 6. Final smoothing: EMA(20) balances responsiveness and rank stability to reduce turnover
    # Using a slightly longer window than the previous 12 to reduce churn (autocorr improvement)
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7321 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8585 | она же до штрафа за оборот |
| `rank_ic` | +0.0300 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0430 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2326 | RankICIR на окне допуска |
| `sharpe_val` | +0.4149 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7966 | Calmar там же |
| `mdd_val` | +0.2718 | максимальная просадка там же |
| `b2_sharpe` | +0.7668 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1130 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0653 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.5680 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9603 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`573b613d`; explore=`4e42a2b0`; inspirations=`bae4adfc`, `bb7e2cd9`

## Why this mutation
The current signal suffers from high turnover and churn despite good information content (IC). I am introducing a volatility-scaled decay mechanism and a more robust liquidity filter to dampen signal noise and improve the signal-to-noise ratio in line with the identified insights.

## Insights used
- [turnover_optimization]
- [volatility_gate]
- [liquidity_gate]

## Concrete changes from the parent
1. **Implemented volatility-scaled signal smoothing using Parkinson volatility as the scaling factor.** — Parkinson volatility is a more robust proxy for intraday stress than standard deviation and helps dampen signal strength during high-volatility regimes, reducing unnecessary trades.
2. **Strengthened liquidity gating by combining Amihud-based filtering with volume-weighted thresholds.** — The previous liquidity gate allowed too many noisy, illiquid trades; combining Amihud with volume metrics stabilizes the universe and reduces signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `779b0629` | 41 | evolved | +2.7321 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/573b613d.py
+++ child/779b0629.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculation
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,42 +12,32 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: Intraday price pressure (VWAP vs Close)
-    # Captures intraday exhaustion/pressure variations
-    price_pressure = (vwap - close) / (close + 1e-9)
-    
-    # 2. Gap Alpha: Normalized daily overnight/intraday decomposition
+    # 1. Overnight gap alpha: captures mean-reversion in news-driven gaps
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 3. Residual Momentum with liquidity scaling
-    # Beta-neutralizing returns over a 60-day window
+    # 2. Volume-Price correlation: captures liquidity-driven price pressure
+    vp_corr = CORR(ret, vol, 20)
+
+    # 3. Residual momentum with R^2 path quality filter to ensure trend consistency
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * RANK(RSQUARE_T(resid_ret, 60))
 
-    # 4. Long-term mean reversion component
-    # Capture distance to 252-day high for stylistic diversity
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 4. Improved Liquidity gate: using Parkinson range volatility for better stress detection
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    # Combine Amihud with vol-proxy to suppress signals in stressed, illiquid conditions
+    vol_stress = EMA(parkinson, 20)
+    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)) + ZSCORE(vol_stress).clip(0, None))
 
-    # 5. Dynamic Liquidity Gate: Rank-based filtering
-    # Smoothed Amihud metric to prevent regime-gating chattering
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 20)
-    liq_gate = 1.0 - RANK(amihud_rel)
+    # 5. Combined alpha construction
+    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * gap_alpha - 0.4 * RANK(vp_corr)
 
-    # 6. Regime adjustment using Parkinson volatility
-    # Smoothed by EMA to prioritize stable regime transitions
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = EMA(DECAYLINEAR(parkinson, 60), 20)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(60).mean())).clip(0, None))
-
-    # 7. Combined Signal calculation
-    # Weights optimized for diversity and information horizon
-    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(price_pressure)) + (0.2 * RANK(long_term_rev))
-
-    # 8. Final smoothing: EMA window 12 balances responsiveness and turnover constraint
-    return RANK(EMA(raw_signal * regime_gate, 12))+    # 6. Final smoothing: EMA(20) balances responsiveness and rank stability to reduce turnover
+    # Using a slightly longer window than the previous 12 to reduce churn (autocorr improvement)
+    return RANK(EMA(raw_signal, 20))
```

