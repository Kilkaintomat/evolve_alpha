# Фактор `1c9c0b08` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    # Using shift to get previous close for overnight gap calculation
    prev_c = c.shift(1)
    
    # Amihud illiquidity: abs(return) / value traded
    # This measures price impact per unit of volume
    amihud = ret.abs() / (val.replace(0, 1e-6) + 1e-6)
    
    # Overnight gap calculation (open/prev_close - 1)
    # This captures overnight structural noise or news-driven movement
    gap = (op / prev_c.replace(0, 1e-6)) - 1
    
    # Combined signal: liquidity friction relative to overnight gap direction
    # We want to bet against overnight gaps in illiquid names as a reversal signal
    raw_signal = -1.0 * amihud * gap
    
    # Smoothing the signal using DECAYLINEAR over 60 bars
    # This significantly reduces turnover relative to the raw signal
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final output is ZSCORE-normalized across the cross-section
    # to ensure stable ranking for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1079 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3938 | она же до штрафа за оборот |
| `rank_ic` | +0.0039 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.6079 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1124 | RankICIR на окне допуска |
| `sharpe_val` | +0.7511 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3836 | Calmar там же |
| `mdd_val` | +0.3961 | максимальная просадка там же |
| `b2_sharpe` | +0.1914 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0364 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0012 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +200.6978 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9792 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7511 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`48bc6f91`; explore=`a95cdd40`; inspirations=`62137944`, `0a53e439`

## Why this mutation
I am replacing the high-turnover, low-IC price-volume correlation mechanism with a structural liquidity-based anomaly using Amihud illiquidity and overnight gap information. This new approach targets microstructure frictions directly and incorporates smoothing to address the turnover regularizer penalty.

## Insights used
- The current price-volume correlation factor (TS_CORR) shows poor IC (-0.0008) and high turnover (546.1). Abandon this approach; shift to liquidity-based mechanisms like Amihud illiquidity or volume-price divergence.
- Factor signal turnover is excessive (546.1). Introduce DECAYLINEAR or EMA to smooth the ranking, as the current raw TS_CORR produces high-churn signals that destroy fitness through the turnover regularizer.
- Introduce intraday structure by using the 'open' and 'close' legs. Current usage of daily 'close' ignores overnight gaps, which contain significant structural information in the MOEX dataset.

## Concrete changes from the parent
1. **Implemented a combined liquidity and overnight-gap signal using Amihud illiquidity (abs(ret)/value) normalized by volume-weighted turnover.** — Amihud illiquidity is a robust measure of microstructure friction. Combining this with the overnight gap captures information missed by daily-close-only signals, and using a decay function reduces turnover.
2. **Applied DECAYLINEAR (60 bars) to the liquidity signal.** — Smoothing the signal reduces extreme position changes, which directly lowers the turnover regularizer penalty and improves the signal's information persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1c9c0b08` | 4 | evolved | -0.1079 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `48bc6f91` | 3 | evolved | -0.5217 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/48bc6f91.py
+++ child/1c9c0b08.py
@@ -1,29 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import ZSCORE, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data for microstructure calculation
-    # Using volume/VWAP as a proxy for liquidity pressure
-    vol = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
-    liquidity_pressure = vol / vwap.replace(0, 1e-6)
+    # Unstacking relevant columns for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    op = panel['open'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    # Using shift to get previous close for overnight gap calculation
+    prev_c = c.shift(1)
     
-    # Calculate short-term USDRUB momentum to provide regime-switching context
-    # This modulates the factor strength based on recent FX trends (30 bars)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.pct_change(30)
+    # Amihud illiquidity: abs(return) / value traded
+    # This measures price impact per unit of volume
+    amihud = ret.abs() / (val.replace(0, 1e-6) + 1e-6)
     
-    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
-    # while maintaining responsiveness to recent market microstructure
-    smoothed_pressure = EMA(liquidity_pressure, 30)
+    # Overnight gap calculation (open/prev_close - 1)
+    # This captures overnight structural noise or news-driven movement
+    gap = (op / prev_c.replace(0, 1e-6)) - 1
     
-    # Interaction: Liquidity pressure * FX trend
-    # Betting against high abnormal volume during trending FX regimes captures
-    # liquidity-driven reversals and micro-anomalies
-    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
+    # Combined signal: liquidity friction relative to overnight gap direction
+    # We want to bet against overnight gaps in illiquid names as a reversal signal
+    raw_signal = -1.0 * amihud * gap
     
-    # Return ZSCORE to provide a continuous cross-sectional ranking
-    # This normalizes the output across the universe to improve tail-separation
-    return ZSCORE(factor)+    # Smoothing the signal using DECAYLINEAR over 60 bars
+    # This significantly reduces turnover relative to the raw signal
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # Final output is ZSCORE-normalized across the cross-section
+    # to ensure stable ranking for the long-only book
+    return ZSCORE(smoothed_signal)
```

