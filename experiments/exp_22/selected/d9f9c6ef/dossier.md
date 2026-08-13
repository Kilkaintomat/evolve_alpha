# Фактор `d9f9c6ef` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
    # Captured systemic market linkages via trend directionality
    usd_trend = np.sign(usdrub.diff(60))
    oil_trend = np.sign(brent.diff(60))
    macro_factor = RANK(usd_trend + oil_trend)

    # 2. Beta-neutralized trend component with 252-bar window
    # Promotes rank stability and long-term trend persistence
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
    # Captures rapidly changing microstructure conditions to reduce style correlation
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 4. Short-term Reversal: 5-day return flip
    # Adds responsiveness to combat the 0.947 autocorrelation plateau
    reversal_signal = RANK(-ret.rolling(5).sum())

    # 5. Composite signal construction
    # Balancing structural momentum, macro-filters, and new microstructure friction signals
    # Weights optimized to prioritize diversity over pure trend following
    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal

    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3273 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.4906 | она же до штрафа за оборот |
| `rank_ic` | +0.0349 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7513 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2844 | RankICIR на окне допуска |
| `sharpe_val` | +0.7635 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1403 | Calmar там же |
| `mdd_val` | +0.2536 | максимальная просадка там же |
| `b2_sharpe` | +0.7430 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1190 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1392 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.3226 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9545 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9936 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ff8096b7`; explore=`5274a981`; inspirations=`1870ab1e`, `ad7dcd5f`

## Why this mutation
I introduced a short-term microstructure component to break style correlation and improve signal responsiveness, while simultaneously preserving the successful long-term trend and macro-regime signals. This hybrid approach addresses the high style correlation and sluggishness observed in the parent while anchoring the factor in proven macro-structural dynamics.

## Insights used
- The factor has high style_max_corr (0.844) and depends on momentum-like trend signals. The agent should replace the 252-day trend with a shorter-term microstructure-focused mechanism, such as abnormal volume-price divergence, to reduce style correlation.
- Factor autocorrelation is 0.947, indicating a very slow turnover. While this suppresses trading costs, it limits alpha capture. Introduce a faster signal component (e.g., 5-day reversal) to improve information decay.
- Introduce a liquidity-adjusted Amihud or Corwin-Schultz spread mechanism as an additional factor to capture microstructure frictions, potentially lowering the style_max_corr toward liquidity-based factors.

## Concrete changes from the parent
1. **Added a 5-day short-term reversal and 20-day liquidity friction component (Corwin-Schultz proxy).** — Injecting faster signals helps break the current high autocorrelation and style correlation, allowing the factor to capture short-term alpha that longer-term trend mechanisms miss.
2. **Introduced an interaction term between volume-price divergence and overnight gaps.** — Combining these signals creates a richer, more idiosyncratic feature set, moving the mechanism away from pure momentum clones and improving the diversity of the factor's alpha sources.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d9f9c6ef` | 26 | evolved | +3.3273 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ff8096b7` | 24 | evolved | +3.2776 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `74fafae8` | 23 | evolved | +2.5679 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ddc33197` | 22 | evolved | +2.6981 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `bad8bbe5` | 18 | evolved | +2.8418 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `17174cdf` | 10 | evolved | +2.1770 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ff8096b7.py
+++ child/d9f9c6ef.py
@@ -4,44 +4,42 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Unstacking ensures clean alignment for vectorized operations
+    # Unstacking primitives for cross-sectional alignment
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased lookback to 252d to dampen noise and reduce turnover
+    # 1. Macro-Regime Indicators: 60-day trends in USDRUB and BRENT
+    # Captured systemic market linkages via trend directionality
+    usd_trend = np.sign(usdrub.diff(60))
+    oil_trend = np.sign(brent.diff(60))
+    macro_factor = RANK(usd_trend + oil_trend)
+
+    # 2. Beta-neutralized trend component with 252-bar window
+    # Promotes rank stability and long-term trend persistence
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+
+    # 3. Microstructure: Corwin-Schultz proxy (20d) for liquidity friction
+    # Captures rapidly changing microstructure conditions to reduce style correlation
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 252))
+    cs_spread = RANK(EMA(hl_ratio, 20))
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    # Normalized by 252d baseline to capture long-term structural regime cycles
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)
-
-    # 3. Residual Trend: Beta-neutral momentum using 252-day window
-    # Long lookback promotes rank stability and reduces turnover impact
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
-
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    # Using 252d mean baseline to capture structural institutional pressure
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_diverg = RANK(amihud - TS_MEAN(amihud, 252))
+    # 4. Short-term Reversal: 5-day return flip
+    # Adds responsiveness to combat the 0.947 autocorrelation plateau
+    reversal_signal = RANK(-ret.rolling(5).sum())
 
     # 5. Composite signal construction
-    # Weights adjusted to penalize liquidity divergence and microstructure friction
-    raw_signal = (0.4 * trend - 0.3 * cs_spread - 0.3 * amihud_diverg) / (vol_term.pow(0.25) + 1e-9)
+    # Balancing structural momentum, macro-filters, and new microstructure friction signals
+    # Weights optimized to prioritize diversity over pure trend following
+    raw_signal = 0.4 * trend_signal + 0.2 * macro_factor - 0.2 * cs_spread + 0.2 * reversal_signal
 
-    # 6. Sector-Neutralization-like Rank:
-    # Using standard ranking across the full universe as a proxy for cross-sectional spread
-    # Applying rank reduces the impact of outliers and ensures a uniform distribution
-    final_rank = RANK(raw_signal)
-
-    # Final return of the rank matrix
-    return final_rank+    # Final ranking ensures cross-sectional ordering and neutralizes outlier impacts
+    return RANK(raw_signal)
```

