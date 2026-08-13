# Фактор `912df488` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Beta-Residual return to isolate stock-specific skill
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-Weighted Price Pressure
    # Measures if the stock is closing significantly above or below its average price
    # A positive signal indicates institutional accumulation
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # 3. Volatility-Adjusted Momentum
    # Multiplicative interaction ensures only high-conviction momentum is captured
    # Volatility (rolling 20-bar STD) acts as a dampener for noisy price moves
    vol = resid_ret.rolling(20).std()
    raw_signal = resid_ret * price_pressure / (vol + 1e-9)
    
    # 4. Volume-Liquidity Interaction
    # Weighting the signal by relative volume to focus on liquid, institutional-grade moves
    # This filters out idiosyncratic small-cap noise that plagues turnover
    rel_vol = value / value.rolling(60).mean()
    signal = raw_signal * rel_vol
    
    # 5. Temporal Smoothing (15-bar EMA)
    # Short-window EMA balances signal decay (3-5 days) with cost-effective turnover
    smoothed = EMA(signal, 15)
    
    # 6. Final Cross-Sectional Ranking
    # Rank-based scaling provides a stable input for the neutral book generator
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5219 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.3879 | она же до штрафа за оборот |
| `rank_ic` | -0.0023 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.1010 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1338 | RankICIR на окне допуска |
| `sharpe_val` | +0.4460 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5383 | Calmar там же |
| `mdd_val` | +0.4424 | максимальная просадка там же |
| `b2_sharpe` | +0.1461 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0167 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0561 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.5746 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9320 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3ee71a4b`; explore=`8686e5da`; inspirations=`81ec65e2`, `e8386fe8`

## Why this mutation
The previous lineage suffered from additive signal saturation and poor turnover control. This approach replaces the additive Z-score structure with a non-linear interaction between volatility-adjusted returns and volume-weighted price pressure, significantly reducing noise and improving decay horizon while maintaining beta-neutrality.

## Insights used
- turnover_optimization
- feature_engineering
- alpha_interaction

## Concrete changes from the parent
1. **Replaced additive Z-score signal construction with multiplicative interaction between volatility-adjusted returns and volume-pressure.** — Additive combinations often wash out signals and amplify noise. Multiplicative interaction forces the factor to only take high-conviction positions where both price momentum and volume flow align.
2. **Implemented volume-weighted average price (VWAP) pressure as a core microstructure signal.** — Comparing price to VWAP captures intra-day exhaustion or aggressive institutional buying, which provides a more robust signal than raw price-range statistics.
3. **Introduced a 15-bar EMA for temporal smoothing.** — Prior factors used 40-60 bar windows which created extreme lag. A 15-bar window balances responsiveness to information with stable turnover, better aligning with the optimal information decay horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `912df488` | 33 | evolved | -2.5219 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ee71a4b.py
+++ child/912df488.py
@@ -1,14 +1,40 @@
-"""Alpha158 KUP2: upper shadow over range. qlib Alpha158DL.get_feature_config() feature; upper wick normalised by the day range. Data: open, high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import GREATER
-
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")    # цены открытия
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (h - GREATER(o, c)) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unpack primitives for microstructure analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    
+    # 1. Beta-Residual return to isolate stock-specific skill
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Volume-Weighted Price Pressure
+    # Measures if the stock is closing significantly above or below its average price
+    # A positive signal indicates institutional accumulation
+    price_pressure = (close - vwap) / (close + 1e-9)
+    
+    # 3. Volatility-Adjusted Momentum
+    # Multiplicative interaction ensures only high-conviction momentum is captured
+    # Volatility (rolling 20-bar STD) acts as a dampener for noisy price moves
+    vol = resid_ret.rolling(20).std()
+    raw_signal = resid_ret * price_pressure / (vol + 1e-9)
+    
+    # 4. Volume-Liquidity Interaction
+    # Weighting the signal by relative volume to focus on liquid, institutional-grade moves
+    # This filters out idiosyncratic small-cap noise that plagues turnover
+    rel_vol = value / value.rolling(60).mean()
+    signal = raw_signal * rel_vol
+    
+    # 5. Temporal Smoothing (15-bar EMA)
+    # Short-window EMA balances signal decay (3-5 days) with cost-effective turnover
+    smoothed = EMA(signal, 15)
+    
+    # 6. Final Cross-Sectional Ranking
+    # Rank-based scaling provides a stable input for the neutral book generator
+    return RANK(smoothed)
```

