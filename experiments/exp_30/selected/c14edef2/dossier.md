# Фактор `c14edef2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Liquidity pressure proxy: VWAP deviation from close, signaling short-term imbalance
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / adj_c
    
    # Idiosyncratic return calculation (beta-neutral)
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Short-term reversal component (5-bar) to capture microstructure mean-reversion
    short_reversal = -1.0 * (adj_c / SHIFT(adj_c, 5) - 1)
    
    # Volatility normalization (20-bar Parkinson) to scale signal by intraday noise
    parkinson_vol = LOG(hi / (lo + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # Hybrid alpha: momentum component (beta-neutral, smoothed) + short-term microstructure reversal
    # Liquidity pressure acts as a dampener on momentum if price deviates too far from VWAP
    momentum_alpha = beta_neutral_ret.rolling(60).mean() * vol_scaler
    raw_alpha = (momentum_alpha / (liquidity_pressure + 1e-6)) + (short_reversal * 0.5)
    
    # Apply DECAYLINEAR(40) to force persistence and lower turnover penalty
    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
    
    # Rank cross-section for the long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2518 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5739 | она же до штрафа за оборот |
| `rank_ic` | +0.0057 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1358 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0016 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0563 | RankICIR на окне допуска |
| `sharpe_val` | +1.4723 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8917 | Calmar там же |
| `mdd_val` | +0.3520 | максимальная просадка там же |
| `b2_sharpe` | +0.1940 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0321 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0312 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +128.8495 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9967 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7002 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b65b2140`; explore=`d0adbe5d`; inspirations=`ab9b9cc9`, `472761d5`

## Why this mutation
I am shifting from a pure 60-day rolling minimum reversal, which was prone to noise and poor tail-performance, to a combination of short-term (5-bar) microstructure reversal and a volatility-normalized idiosyncratic momentum component. This hybridizes the existing liquidity-pressure mechanism with a faster reversal signal to improve Martin recency and responsiveness, addressing the high signal turnover and poor tail-performance observed in the parent.

## Insights used
- turnover_reduction
- anomaly_mechanism
- signal_refinement

## Concrete changes from the parent
1. **Introduced a 5-bar short-term return reversal component to capture microstructure mean-reversion, combined with the existing 60-bar idiosyncratic momentum.** — The 60-bar window alone was too sluggish to capture short-term microstructure alpha; adding a 5-bar component improves signal responsiveness while maintaining the stability of the 60-bar trend.
2. **Replaced the simple 60-bar rolling minimum with a volatility-normalized idiosyncratic momentum signal and a separate short-term reversal term.** — Directly addressing the poor Martin recency by moving away from volatility-sensitive min-based reversal, replacing it with a more robust idiosyncratic signal normalized by 20-bar Parkinson volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c14edef2` | 6 | evolved | +0.2518 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b65b2140` | 4 | evolved | +0.1981 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `dc22626e` | 3 | evolved | +0.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b65b2140.py
+++ child/c14edef2.py
@@ -1,41 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data into wide format for cross-sectional operations
     adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate beta-residual returns (idiosyncratic momentum)
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
-    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
+    # Liquidity pressure proxy: VWAP deviation from close, signaling short-term imbalance
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = vwap / adj_c
     
-    # Macro-conditioned regime tilt: trend of USDRUB
-    # Using 10-bar trend to condition momentum intensity
-    usd_trend = (usdrub / SHIFT(usdrub, 10)) - 1
+    # Idiosyncratic return calculation (beta-neutral)
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Parkinson Volatility to normalize momentum intensity
-    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
-    vol_scaler = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
+    # Short-term reversal component (5-bar) to capture microstructure mean-reversion
+    short_reversal = -1.0 * (adj_c / SHIFT(adj_c, 5) - 1)
     
-    # Momentum: 10-bar idiosyncratic trend, volatility-scaled
-    momentum = EMA(res_ret, 10) * vol_scaler
+    # Volatility normalization (20-bar Parkinson) to scale signal by intraday noise
+    parkinson_vol = LOG(hi / (lo + 1e-9)) ** 2
+    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
     
-    # Overnight gap reversal: microstructure mean-reversion
-    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
+    # Hybrid alpha: momentum component (beta-neutral, smoothed) + short-term microstructure reversal
+    # Liquidity pressure acts as a dampener on momentum if price deviates too far from VWAP
+    momentum_alpha = beta_neutral_ret.rolling(60).mean() * vol_scaler
+    raw_alpha = (momentum_alpha / (liquidity_pressure + 1e-6)) + (short_reversal * 0.5)
     
-    # Combined signal with dynamic macro-tilt (usd_trend)
-    # Momentum is reinforced when USD is trending positively
-    raw_alpha = (momentum * (1 + usd_trend)) - overnight_gap
+    # Apply DECAYLINEAR(40) to force persistence and lower turnover penalty
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 40)
     
-    # Smoothed signal using DECAYLINEAR(10) to reduce turnover while remaining agile
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
-    
-    # Return ZSCORE to ensure consistent cross-sectional ranking
+    # Rank cross-section for the long-only book
     return ZSCORE(smoothed_alpha)
```

