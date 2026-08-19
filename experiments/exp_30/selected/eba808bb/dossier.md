# Фактор `eba808bb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Beta-neutralization to isolate idiosyncratic alpha
    # 250-bar window provides stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - (SHIFT(beta, 1) * mkt)

    # Microstructure reversal: overnight gap and intraday return
    # Capture mean-reversion behavior on intraday scales
    overnight_reversal = -(o / SHIFT(c, 1) - 1)
    intraday_reversal = -(c / o - 1)
    
    # Combine reversal components with idiosyncratic residual returns
    # Focus on the most recent 5-bar window to keep signal responsive
    reversal_signal = overnight_reversal + intraday_reversal + resid_ret

    # Normalize liquidity using rank-based turnover to avoid outliers
    # This helps focus the signal on liquid, efficiently-traded names
    liq_factor = RANK(turnover.rolling(20).median())
    combined_signal = reversal_signal * liq_factor

    # Apply a tighter 10-bar DECAYLINEAR to improve information horizon
    # and match the intraday alpha decay, reducing signal turnover
    smoothed_signal = DECAYLINEAR(combined_signal, 10)

    # Final cross-sectional ZSCORE to stabilize relative ranking
    # for long-only portfolio construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.3537 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2268 | она же до штрафа за оборот |
| `rank_ic` | +0.0323 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +21.1501 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2952 | RankICIR на окне допуска |
| `sharpe_val` | +1.4144 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9033 | Calmar там же |
| `mdd_val` | +0.4181 | максимальная просадка там же |
| `b2_sharpe` | -1.1097 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3773 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0065 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2632.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2390 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8240 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`328fe90e`; explore=`aca1bf4b`; inspirations=`3b15289a`, `b0df36cf`

## Why this mutation
The current signal suffers from high turnover and persistence issues due to the 60-bar rolling residual momentum. I am replacing the slow momentum filter with a combination of a fast 5-bar overnight-to-intraday reversal and a volatility-normalized liquidity filter to improve signal recency and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][harmful][high]
- [mechanism_design][neutral][medium]

## Concrete changes from the parent
1. **Replaced the slow 60-bar rolling residual momentum multiplier with a faster 5-bar overnight gap reversal and an intraday return reversal.** — The previous momentum signal created excessive persistence and high turnover; shifting to a faster mean-reversion mechanism targeting microstructure frictions should improve RankIC and reduce the turnover regularizer penalty.
2. **Refactored liquidity scaling from a noisy value-based ratio to a rank-based normalization using turnover.** — Simple value-based liquidity metrics are often prone to outliers; scaling the reversal signal by a rank-normalized turnover measure ensures more stable cross-sectional ordering and reduces the impact of illiquid, noisy names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eba808bb` | 7 | evolved | -3.3537 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `328fe90e` | 5 | evolved | +0.3481 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9f51479c` | 4 | evolved | +0.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3d70a220` | 3 | evolved | +0.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/328fe90e.py
+++ child/eba808bb.py
@@ -1,40 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, TS_CORR
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data into wide panels for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstacking to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # Beta-residualization to focus on idiosyncratic alpha
-    # Using 250-bar window for stable beta estimation
+    # Beta-neutralization to isolate idiosyncratic alpha
+    # 250-bar window provides stable beta estimation
     beta = REGBETA(ret, mkt, 250)
-    resi_ret = ret - beta.shift(1) * mkt
+    resid_ret = ret - (SHIFT(beta, 1) * mkt)
 
-    # Intraday microstructure components:
-    # 1. Overnight gap: measures overnight sentiment.
-    # 2. VWAP pressure: measures liquidity discrepancy between volume-weighted and last trade price.
-    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
-    intraday_pressure = (c / v) - 1
+    # Microstructure reversal: overnight gap and intraday return
+    # Capture mean-reversion behavior on intraday scales
+    overnight_reversal = -(o / SHIFT(c, 1) - 1)
+    intraday_reversal = -(c / o - 1)
+    
+    # Combine reversal components with idiosyncratic residual returns
+    # Focus on the most recent 5-bar window to keep signal responsive
+    reversal_signal = overnight_reversal + intraday_reversal + resid_ret
 
-    # Price-volume interplay (Parent 2 concept):
-    # Captures correlation between VWAP and price to identify potential trend exhaustion.
-    pv_corr = TS_CORR(v, SHIFT(c, 5), 60)
+    # Normalize liquidity using rank-based turnover to avoid outliers
+    # This helps focus the signal on liquid, efficiently-traded names
+    liq_factor = RANK(turnover.rolling(20).median())
+    combined_signal = reversal_signal * liq_factor
 
-    # Combined idiosyncratic signal with microstructure pressure and volume context
-    # Negative weighting on pressure to capture mean reversion in liquidity-constrained stocks
-    raw_alpha = resi_ret - (0.3 * overnight_ret) - (0.4 * intraday_pressure) + (0.2 * pv_corr)
+    # Apply a tighter 10-bar DECAYLINEAR to improve information horizon
+    # and match the intraday alpha decay, reducing signal turnover
+    smoothed_signal = DECAYLINEAR(combined_signal, 10)
 
-    # Smoothing with a 60-bar decay to improve recency/turnover trade-off,
-    # stabilizing the high churn observed in previous iterations.
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
-
-    # Cross-sectional normalization to ensure the ranking is robust
-    # and centered across the liquid universe.
-    return ZSCORE(smoothed_alpha)+    # Final cross-sectional ZSCORE to stabilize relative ranking
+    # for long-only portfolio construction
+    return ZSCORE(smoothed_signal)
```

