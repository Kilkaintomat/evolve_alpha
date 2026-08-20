# Фактор `422ec655` — эксперимент exp_22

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
from helper import RANK, IMAX, TS_STD, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Trend: IMAX(h, 30) measures price persistence.
    # Using 30 days provides responsiveness without excessive noise.
    trend_signal = IMAX(h, 30) / 30.0

    # 2. Microstructure Signal: VWAP/Close ratio measures price pressure.
    # Measures execution friction relative to the daily average.
    pressure = (vwap / c.replace(0.0, np.nan)) - 1.0

    # 3. Alpha Component: Market-residualized returns for cleaner idiosyncratic signal.
    # Estimate beta over 252 days to ensure robust market neutrality.
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 4. Volatility Scaling: Dampen high-volatility noise.
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)
    
    # 5. Composite signal synthesis.
    # Combine trend, microstructure pressure, and momentum residual.
    raw_signal = (RANK(trend_signal) - RANK(pressure) + RANK(res_ret)) * vol_scaler

    # 6. Smoothing: Apply EMA with 20-bar window to reduce churn and turnover costs.
    # This stabilizes the ranking and improves rank_ic persistence.
    return EMA(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7081 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8106 | она же до штрафа за оборот |
| `rank_ic` | +0.0281 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0915 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0042 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3293 | RankICIR на окне допуска |
| `sharpe_val` | +1.2788 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6167 | Calmar там же |
| `mdd_val` | +0.2488 | максимальная просадка там же |
| `b2_sharpe` | +2.0089 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3672 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1195 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.9972 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9803 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`05e6332a`; explore=`f0623c6c`; inspirations=`d7b8784c`, `b12ab16d`

## Why this mutation
Combining identified price-volume correlation mechanisms with market-neutral residualization and EMA smoothing to suppress high turnover and signal volatility. This approach preserves the structural momentum identified in the parent while conditioning it on liquidity-driven execution anomalies.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness. The current factor has low autocorrelation (0.446), indicating excessive churning. Increase the smoothing of raw_signal using EMA to reduce turnover and transaction costs.
- The correlation between high and volume captures price-volume interplay. Introduce VWAP-related metrics (e.g., vwap/close ratio) to capture execution-based anomalies, which are currently underexploited in the library.
- Net PnL is positive, but Sharpe is low (0.502). The factor lacks beta-residual strength. Incorporate REGBETA(ret, mkt_ret, 252) to neutralize market exposure at the alpha level.

## Concrete changes from the parent
1. **Integrated market-neutral beta residualization using a 252-bar rolling window.** — Neutralizing market exposure at the alpha level ensures that the factor captures stock-specific skill rather than broad market beta, improving the beta-neutral book performance.
2. **Introduced a liquidity-weighted price pressure signal (VWAP/Close) and increased signal smoothing via EMA window.** — VWAP metrics capture intraday execution friction; increasing the EMA window stabilizes the ranking, directly addressing the high turnover and associated costs observed in previous generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `422ec655` | 5 | evolved | +2.7081 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05e6332a.py
+++ child/422ec655.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD
+from helper import RANK, IMAX, TS_STD, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series for cross-sectional operations
+    # Unpack necessary data components
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # Trend component: Time since the 30-day high (IMAX recency).
-    # Reduced window from 60 to 30 to increase agility/reactivity.
-    # IMAX counts days since the high, /30 normalizes to [0,1].
+    # 1. Structural Trend: IMAX(h, 30) measures price persistence.
+    # Using 30 days provides responsiveness without excessive noise.
     trend_signal = IMAX(h, 30) / 30.0
 
-    # Microstructure component: Close/VWAP ratio captures intraday pressure.
-    # Mean-reverting signal helps smooth out the trend entry points.
-    pressure = c / vwap.replace(0.0, np.nan)
+    # 2. Microstructure Signal: VWAP/Close ratio measures price pressure.
+    # Measures execution friction relative to the daily average.
+    pressure = (vwap / c.replace(0.0, np.nan)) - 1.0
+
+    # 3. Alpha Component: Market-residualized returns for cleaner idiosyncratic signal.
+    # Estimate beta over 252 days to ensure robust market neutrality.
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_ret = ret - beta.shift(1) * mkt_ret
     
-    # Combine trend and pressure to create a hybrid signal.
-    # This balances long-term trend following with short-term reversal.
-    raw_signal = RANK(trend_signal) - RANK(pressure)
-
-    # Volatility scaling: Scale by inverse 20-day realized volatility.
-    # This stabilizes the cross-section by filtering out high-vol noise.
+    # 4. Volatility Scaling: Dampen high-volatility noise.
     vol = TS_STD(ret, 20).replace(0.0, np.nan)
     vol_scaler = 1.0 / (vol + 1e-9)
     
-    # Final ranking for stable cross-sectional positioning.
-    # Multiplying by vol_scaler prioritizes lower-volatility stocks.
-    final_factor = RANK(raw_signal * RANK(vol_scaler))
+    # 5. Composite signal synthesis.
+    # Combine trend, microstructure pressure, and momentum residual.
+    raw_signal = (RANK(trend_signal) - RANK(pressure) + RANK(res_ret)) * vol_scaler
 
-    return final_factor+    # 6. Smoothing: Apply EMA with 20-bar window to reduce churn and turnover costs.
+    # This stabilizes the ranking and improves rank_ic persistence.
+    return EMA(raw_signal, 20)
```

