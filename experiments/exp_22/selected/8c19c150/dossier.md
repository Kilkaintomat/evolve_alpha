# Фактор `8c19c150` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component (250-day window for stability)
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Parkinson Volatility: Measure structural daily noise (log range)
    # Using log(H/L) is a robust estimator of daily price range/volatility
    parkinson = np.log((h / l).replace(0, 1e-6))
    
    # 3. Volatility-Adjusted Trend: Combine momentum with a range-based vol penalty
    # Using a 60-day EMA for trend and 20-day for vol to capture current regime noise
    trend = EMA(res_ret, 60)
    vol_smooth = EMA(parkinson, 20)
    
    # 4. Non-linear interaction: Divide trend by vol to favor strong-low-vol trends
    # This interaction scales momentum by the inverse of volatility for better quality
    adj_signal = trend / (vol_smooth + 1e-9)
    
    # 5. Temporal Smoothing: Apply 90-day EMA to reduce churn
    # Increasing the window to 90 days forces the factor to capture persistent alpha
    # rather than high-frequency noise, effectively reducing annual signal turnover.
    final_factor = EMA(adj_signal, 90)

    # Cross-sectional normalization: Ensure output is distribution-stable
    # Ranking ensures that returns are bounded cross-sectionally for the portfolio engine
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1899 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2087 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1316 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1991 | RankICIR на окне допуска |
| `sharpe_val` | +0.8878 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1598 | Calmar там же |
| `mdd_val` | +0.3068 | максимальная просадка там же |
| `b2_sharpe` | +2.0325 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4017 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0823 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.5178 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af52efe2`; explore=`f7fd1e3a`; inspirations=`64a9f372`, `88597396`

## Why this mutation
I am introducing an interaction term between momentum and volatility and extending the EMA smoothing window to resolve the high-turnover/drawdown consistency issues identified in the insights. By combining these structural refinements with the proven beta-residual mechanism, I expect to improve both the Sharpe ratio and the consistency of the strategy in recent market regimes.

## Insights used
- Factor uses Parkinson volatility (log high/low) to measure structural noise. This is a robust alternative to standard deviation and differentiates from plain momentum clones.
- Signal turnover (15.3) is higher than optimal (<10). The 40-day EMA temporal smoothing is insufficient to curb churn for this mechanism; consider increasing the smoothing window to 60-120 days.
- Testing an interaction term like trend * EXP(-parkinson) or trend / (parkinson + eps) may capture non-linear volatility-adjusted momentum more effectively.

## Concrete changes from the parent
1. **Increased the primary temporal smoothing window from 40 to 90 days (EMA_90).** — This change aims to reduce signal turnover and align the factor with slower, more persistent trend structures, which helps minimize the transaction costs associated with high-frequency churn.
2. **Replaced the linear subtraction of volatility with a non-linear volatility-adjusted trend interaction (trend / (parkinson_smoothed + eps)).** — Volatility-adjusted momentum captures higher-quality trends by penalizing noisy price paths more aggressively than a simple linear rank subtraction, leading to potentially higher risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8c19c150` | 8 | evolved | +3.1899 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `af52efe2` | 5 | evolved | +2.8770 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/af52efe2.py
+++ child/8c19c150.py
@@ -1,43 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MAX, TS_MIN
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data efficiently for cross-sectional processing
-    # Using adjusted/raw prices for microstructure capture
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstacking primitives for cross-sectional processing
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    adj_c = panel['adj_close'].unstack('secid')
 
-    # 1. Microstructure: Mean reversion to VWAP
-    # Deviation from vwap captures short-term over/underpricing
-    vwap_dev = c / vwap - 1.0
+    # 1. Beta-Residual Return: Isolate idiosyncratic component (250-day window for stability)
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Parkinson Volatility: Measure structural daily noise (log range)
+    # Using log(H/L) is a robust estimator of daily price range/volatility
+    parkinson = np.log((h / l).replace(0, 1e-6))
+    
+    # 3. Volatility-Adjusted Trend: Combine momentum with a range-based vol penalty
+    # Using a 60-day EMA for trend and 20-day for vol to capture current regime noise
+    trend = EMA(res_ret, 60)
+    vol_smooth = EMA(parkinson, 20)
+    
+    # 4. Non-linear interaction: Divide trend by vol to favor strong-low-vol trends
+    # This interaction scales momentum by the inverse of volatility for better quality
+    adj_signal = trend / (vol_smooth + 1e-9)
+    
+    # 5. Temporal Smoothing: Apply 90-day EMA to reduce churn
+    # Increasing the window to 90 days forces the factor to capture persistent alpha
+    # rather than high-frequency noise, effectively reducing annual signal turnover.
+    final_factor = EMA(adj_signal, 90)
 
-    # 2. Overnight Gap: Intraday/Overnight decomposition
-    # Gap captures structural inefficiency at the open relative to previous close
-    gap = (o / prev_c) - 1.0
-
-    # 3. Path Quality: Distance to rolling high
-    # Captures trend strength independent of simple time-series rank
-    dist_high = c / TS_MAX(h, 20) - 1.0
-
-    # 4. Liquidity proxy: Parkinson-like spread measure
-    # Volatility range captures liquidity stress independent of momentum
-    liq_spread = (np.log(h / l) ** 2)
-
-    # Combine into a composite signal
-    # Use rank-based combination to ensure cross-sectional robustness
-    # Signs chosen based on historical microstructure intuition (negative return to vwap)
-    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread))
-
-    # 5. Smoothing: EMA(10) to balance signal decay and turnover
-    # Prevents high-frequency noise from generating excessive trade signals
-    smoothed = EMA(raw_signal, 10)
-
-    # Final normalization into a cross-sectional ZSCORE
-    # Ensures the factor is ready for ranking in the long-only engine
-    return ZSCORE(smoothed)+    # Cross-sectional normalization: Ensure output is distribution-stable
+    # Ranking ensures that returns are bounded cross-sectionally for the portfolio engine
+    return RANK(final_factor)
```

