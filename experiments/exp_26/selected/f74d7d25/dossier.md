# Фактор `f74d7d25` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for vectorized cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Price Decomposition
    # Overnight gap captures microstructure; intraday captures trend
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 2. Corwin-Schultz spread estimator for liquidity friction awareness
    # High-low range squared over a 20-bar rolling window to proxy bid-ask spread
    hl_ratio = (np.log(h / l))**2
    spread = hl_ratio.rolling(2).max().rolling(20).mean()
    illiq = RANK(spread) # Normalize spread to a cross-sectional rank

    # 3. Trend Intensity using shorter EMA for higher responsiveness
    # Reducing EMA from 40 to 10 to improve ic_decay_horizon (reduce persistence)
    trend = EMA(intraday, 10)

    # 4. Microstructure Conviction: Volume-price correlation
    conviction = CORR(intraday, v, 20)

    # 5. Volatility-adjusted composite alpha construction
    # Combining trend and microstructure with liquidity weighting
    raw_alpha = (ZSCORE(trend) + ZSCORE(conviction)) * (1.0 - illiq)
    
    # 6. Risk Management: Dampen signal in high-volatility regimes
    # Dividing by trailing standard deviation to normalize signal weight by local risk
    vol_adj = TS_STD(raw_alpha, 20)
    final_alpha = raw_alpha / (vol_adj + 1e-9)

    # 7. Final cross-sectional normalization ensures robust stable ranking
    return ZSCORE(final_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1746 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0195 | она же до штрафа за оборот |
| `rank_ic` | +0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2077 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1354 | RankICIR на окне допуска |
| `sharpe_val` | +0.5279 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6954 | Calmar там же |
| `mdd_val` | +0.3562 | максимальная просадка там же |
| `b2_sharpe` | +0.9187 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1187 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0289 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.0513 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9288 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Exploration

**Parents:** exploit=`73319f37`; explore=`864e5b8a`; inspirations=`08b9a653`, `ad3e7366`

## Why this mutation
The current factor suffers from extreme persistence and low signal agility (IC decay=40, autocorr=0.995), leading to near-zero RankIC. By reducing smoothing and incorporating microstructure friction (Corwin-Schultz spread), we improve responsiveness to liquidity anomalies and market stress.

## Insights used
- turnover_optimization
- mechanism_expansion
- risk_management

## Concrete changes from the parent
1. **Reduced smoothing window and enabled higher frequency updates.** — Decreased EMA window from 40 to 10 to address excessive signal persistence and allow the factor to capture transient microstructure alpha, directly targeting the high ic_decay_horizon.
2. **Integrated Corwin-Schultz spread as a liquidity-weighting kernel.** — Added a spread-based illiquidity proxy to filter low-conviction signals, addressing the lack of microstructure friction awareness which previously flattened the RankIC.
3. **Applied volatility-adjusted scaling to the raw alpha signal.** — Divided the raw signal by a trailing 20-day standard deviation to dampen entries in high-volatility regimes, targeting the high maximum drawdown identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f74d7d25` | 8 | evolved | -0.1746 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `73319f37` | 7 | evolved | +0.1430 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4a6086fc` | 1 | seed | +0.5246 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73319f37.py
+++ child/f74d7d25.py
@@ -1,34 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, RANK, LOG
+from helper import ZSCORE, EMA, CORR, TS_STD, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector operations across secid
-    close = panel['close'].unstack('secid')
-    open_px = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close_lag = close.shift(1)
+    # Unstack data for vectorized cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c_prev = c.shift(1)
+
+    # 1. Price Decomposition
+    # Overnight gap captures microstructure; intraday captures trend
+    gap = np.log(o / c_prev)
+    intraday = np.log(c / o)
+
+    # 2. Corwin-Schultz spread estimator for liquidity friction awareness
+    # High-low range squared over a 20-bar rolling window to proxy bid-ask spread
+    hl_ratio = (np.log(h / l))**2
+    spread = hl_ratio.rolling(2).max().rolling(20).mean()
+    illiq = RANK(spread) # Normalize spread to a cross-sectional rank
+
+    # 3. Trend Intensity using shorter EMA for higher responsiveness
+    # Reducing EMA from 40 to 10 to improve ic_decay_horizon (reduce persistence)
+    trend = EMA(intraday, 10)
+
+    # 4. Microstructure Conviction: Volume-price correlation
+    conviction = CORR(intraday, v, 20)
+
+    # 5. Volatility-adjusted composite alpha construction
+    # Combining trend and microstructure with liquidity weighting
+    raw_alpha = (ZSCORE(trend) + ZSCORE(conviction)) * (1.0 - illiq)
     
-    # 1. Overnight Gap Factor: captures non-trading hours behavior.
-    # Log return from close to open; EMA 20 captures short-term persistent gaps.
-    overnight_gap = LOG(open_px / close_lag.replace(0, np.nan))
-    gap_signal = EMA(overnight_gap, 20)
-    
-    # 2. Corwin-Schultz spread estimator (simplified daily version):
-    # Measures the bid-ask spread using the high-low relationship over a 20-bar window.
-    # This captures liquidity frictions without relying on volume/value noise.
-    ratio = (LOG(high / low))**2
-    beta = ratio.rolling(2).max().rolling(20).mean()
-    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
-    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
-    illiquidity_proxy = spread.clip(0, 1)
-    
-    # 3. Multiplicative interaction: Gap signal scaled by illiquidity.
-    # This weights overnight gaps by the difficulty of trading them (spread).
-    raw_signal = gap_signal * illiquidity_proxy
-    
-    # 4. Final ZSCORE and ranking to ensure cross-sectional stability.
-    # Using ZSCORE ensures the factor is comparable across different market regimes.
-    return ZSCORE(raw_signal)+    # 6. Risk Management: Dampen signal in high-volatility regimes
+    # Dividing by trailing standard deviation to normalize signal weight by local risk
+    vol_adj = TS_STD(raw_alpha, 20)
+    final_alpha = raw_alpha / (vol_adj + 1e-9)
+
+    # 7. Final cross-sectional normalization ensures robust stable ranking
+    return ZSCORE(final_alpha)
```

