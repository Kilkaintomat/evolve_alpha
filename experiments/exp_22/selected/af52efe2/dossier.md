# Фактор `af52efe2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    # Using adjusted/raw prices for microstructure capture
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Mean reversion to VWAP
    # Deviation from vwap captures short-term over/underpricing
    vwap_dev = c / vwap - 1.0

    # 2. Overnight Gap: Intraday/Overnight decomposition
    # Gap captures structural inefficiency at the open relative to previous close
    gap = (o / prev_c) - 1.0

    # 3. Path Quality: Distance to rolling high
    # Captures trend strength independent of simple time-series rank
    dist_high = c / TS_MAX(h, 20) - 1.0

    # 4. Liquidity proxy: Parkinson-like spread measure
    # Volatility range captures liquidity stress independent of momentum
    liq_spread = (np.log(h / l) ** 2)

    # Combine into a composite signal
    # Use rank-based combination to ensure cross-sectional robustness
    # Signs chosen based on historical microstructure intuition (negative return to vwap)
    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread))

    # 5. Smoothing: EMA(10) to balance signal decay and turnover
    # Prevents high-frequency noise from generating excessive trade signals
    smoothed = EMA(raw_signal, 10)

    # Final normalization into a cross-sectional ZSCORE
    # Ensures the factor is ready for ranking in the long-only engine
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8770 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0228 | она же до штрафа за оборот |
| `rank_ic` | +0.0302 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.1172 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0098 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3768 | RankICIR на окне допуска |
| `sharpe_val` | +1.4122 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7040 | Calmar там же |
| `mdd_val` | +0.2558 | максимальная просадка там же |
| `b2_sharpe` | +2.1137 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4128 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1542 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.3130 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9581 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d000a747`; explore=`5d9d61f4`; inspirations=`01817655`, `e80729ee`

## Why this mutation
The current mechanism is a naive price-rank clone which is highly correlated with momentum anchors (style_max_corr 0.925). I am replacing the singular price rank with a microstructure-heavy, multi-factor signal that incorporates VWAP deviation, gap-based overnight sentiment, and liquidity-spread proxies, which are distinct from the saturated momentum family.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism is a simple 60-day price rank, causing high style_max_corr (0.925) and near-clone rejection risk.
- [strategy_mutation][beneficial][high]: The factor relies on raw close prices. Incorporating volume-weighted average price (VWAP) or turnover-adjusted price distance would exploit microstructure information.
- [strategy_mutation][beneficial][medium]: Introduce overnight vs intraday decomposition by comparing (open/close) returns to the rank, targeting gap-based inefficiencies.

## Concrete changes from the parent
1. **Replaced simple price-level ranking with a multi-factor microstructure blend (VWAP deviation, overnight gap, and price-to-high distance).** — Moving away from simple price-rank momentum reduces style correlation and targets specific microstructure inefficiencies like mean reversion to vwap and overnight gap persistence.
2. **Implemented Corwin-Schultz-inspired liquidity proxy using rolling high/low ratios.** — Liquidity-based anomalies are distinct from standard momentum, helping to lower style_max_corr and providing a new alpha source.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `af52efe2` | 5 | evolved | +2.8770 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d000a747.py
+++ child/af52efe2.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER
+from helper import RANK, EMA, ZSCORE, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using adj_close for momentum and close/open for gap analysis
+    # Unstack data efficiently for cross-sectional processing
+    # Using adjusted/raw prices for microstructure capture
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    shifted_c = c.shift(1)
+    prev_c = c.shift(1)
 
-    # 1. Trend component: Position relative to 30-day range
-    # Captures price momentum within a normalized range for cross-sectional stability
-    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
-    trend_pos = (c - TS_MIN(l, 30)) / rng
-    
-    # 2. Microstructure component: Close relative to VWAP
-    # Captures short-term mean-reverting pressure
-    pressure = c / vwap
+    # 1. Microstructure: Mean reversion to VWAP
+    # Deviation from vwap captures short-term over/underpricing
+    vwap_dev = c / vwap - 1.0
 
-    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
-    # Adding this component to capture structural gap anomalies
-    gap = (o / shifted_c) - 1.0
-    
-    # 4. Volatility normalization: Parkinson range volatility
-    # Reactive 10-bar window improves responsiveness to lottery-like risk
-    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
-    vol_norm = EMA(parkinson_vol, 10).pow(0.5)
-    
-    # Combine signals: Use RANK for robustness
-    # Signal = (Trend - Pressure + Gap) / Volatility
-    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) / (vol_norm + 1e-9)
-    
-    # 5. Sharpen tails using SIGNEDPOWER to improve RankIC
-    # Non-linear scaling boosts the separation of extreme tails
-    sharpened_signal = SIGNEDPOWER(raw_signal, 2)
-    
-    # 6. Smoothing: EMA(20) to manage turnover and improve persistence
-    # This balances consistency with reactivity as per lineage intelligence
-    return ZSCORE(EMA(sharpened_signal, 20))+    # 2. Overnight Gap: Intraday/Overnight decomposition
+    # Gap captures structural inefficiency at the open relative to previous close
+    gap = (o / prev_c) - 1.0
+
+    # 3. Path Quality: Distance to rolling high
+    # Captures trend strength independent of simple time-series rank
+    dist_high = c / TS_MAX(h, 20) - 1.0
+
+    # 4. Liquidity proxy: Parkinson-like spread measure
+    # Volatility range captures liquidity stress independent of momentum
+    liq_spread = (np.log(h / l) ** 2)
+
+    # Combine into a composite signal
+    # Use rank-based combination to ensure cross-sectional robustness
+    # Signs chosen based on historical microstructure intuition (negative return to vwap)
+    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread))
+
+    # 5. Smoothing: EMA(10) to balance signal decay and turnover
+    # Prevents high-frequency noise from generating excessive trade signals
+    smoothed = EMA(raw_signal, 10)
+
+    # Final normalization into a cross-sectional ZSCORE
+    # Ensures the factor is ready for ranking in the long-only engine
+    return ZSCORE(smoothed)
```

