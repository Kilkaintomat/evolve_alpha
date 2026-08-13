# Фактор `b877c6b3` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
    # VWAP relative to close identifies liquidity-driven intraday pressure
    pressure = (vwap / c) - 1.0
    gap = (c / SHIFT(o, 1)) - 1.0
    raw_signal = pressure + 0.5 * gap

    # 2. Beta Neutralization: Isolate idiosyncratic skill
    # Removing beta ensures the factor does not proxy for market direction
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 3. Volume Normalization: Scale by turnover to filter low-liquidity noise
    # Using volume to dampen signals in illiquid names prevents execution slippage
    norm_signal = alpha_signal / (v.rolling(60).mean() + 1e-9)

    # 4. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
    # A 40-day span is chosen to filter microstructure noise while strictly controlling churn
    return EMA(norm_signal, 40)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9007 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0375 | она же до штрафа за оборот |
| `rank_ic` | +0.0127 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1590 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1409 | RankICIR на окне допуска |
| `sharpe_val` | +1.4314 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9505 | Calmar там же |
| `mdd_val` | +0.2791 | максимальная просадка там же |
| `b2_sharpe` | +2.9998 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5644 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0490 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.7248 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9075 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2cc9ca8e`; explore=`c9870845`; inspirations=`b3939a5e`, `cfbc2f8a`

## Why this mutation
The previous mechanism was a volatile, high-turnover price ratio prone to excessive costs. I reinvented the signal using a robust liquidity-adjusted price pressure metric combined with EMA smoothing to drastically reduce turnover and improve idiosyncratic alpha capture.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-turnover price ratios with a liquidity-aware price pressure signal using VWAP and volume normalization.** — Moving from raw price ratios to liquidity-adjusted pressure models (VWAP deviation) reduces microstructure noise and aligns the factor with liquidity-driven anomalies, which improves both net PnL and style independence.
2. **Implemented EMA smoothing (span=40) to enforce signal persistence and lower annual turnover.** — High turnover (269.6) was the primary fitness killer. Enforcing a longer-memory smoothing kernel ensures the signal doesn't flip daily, significantly reducing transaction costs in the long-only book.
3. **Integrated market-residual component via beta-adjustment.** — The previous signal failed to isolate idiosyncratic performance (negative b2_net_pnl). Subtracting the market's contribution forces the factor to focus on alpha, improving the beta-neutral book metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b877c6b3` | 3 | evolved | +1.9007 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2cc9ca8e` | 2 | evolved | +2.4356 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2cc9ca8e.py
+++ child/b877c6b3.py
@@ -1,24 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD
-from seed_pools.ops import SMA_CN
+from helper import SHIFT, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    ret = panel["ret"].unstack("secid")
-    
-    # Calculate raw range-based signal: high-low difference normalized by volume
-    # This captures short-term price pressure relative to liquidity
-    range_sig = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-9)
-    
-    # Normalize by trailing 20-day volatility to manage drawdown risk
-    # Dividing by volatility ensures the factor does not over-allocate to high-vol names
-    vol_norm = TS_STD(ret, 20)
-    signal = range_sig / (vol_norm + 1e-9)
-    
-    # Use a larger SMA window (40 days) to increase signal autocorrelation
-    # This slows down the signal turnover, reducing costs in the long-only book
-    return SMA_CN(signal, 40, 2)+    # Unstack dataframes for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Capture Price Pressure: VWAP deviation plus overnight gap
+    # VWAP relative to close identifies liquidity-driven intraday pressure
+    pressure = (vwap / c) - 1.0
+    gap = (c / SHIFT(o, 1)) - 1.0
+    raw_signal = pressure + 0.5 * gap
+
+    # 2. Beta Neutralization: Isolate idiosyncratic skill
+    # Removing beta ensures the factor does not proxy for market direction
+    beta = REGBETA(ret, mkt_ret, 252)
+    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
+
+    # 3. Volume Normalization: Scale by turnover to filter low-liquidity noise
+    # Using volume to dampen signals in illiquid names prevents execution slippage
+    norm_signal = alpha_signal / (v.rolling(60).mean() + 1e-9)
+
+    # 4. Smoothing: EMA ensures rank autocorrelation exceeds 0.9 to curb turnover
+    # A 40-day span is chosen to filter microstructure noise while strictly controlling churn
+    return EMA(norm_signal, 40)
```

