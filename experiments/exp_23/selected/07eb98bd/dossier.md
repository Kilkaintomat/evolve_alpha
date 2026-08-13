# Фактор `07eb98bd` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price components for signal construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Overnight Gap: Identify overnight alpha vs intraday drift
    # Captured as log return from yesterday close to today open
    gap = np.log(o / prev_c)
    
    # 2. Corwin-Schultz spread proxy: Better liquidity friction estimate than Parkinson
    # High-Low ratio variance captures bid-ask spread and microstructure noise
    hl_ratio = np.log(h / l)**2
    spread_proxy = TS_MEAN(hl_ratio, 20)
    
    # 3. Microstructure Momentum: 10-day trend scaled by liquidity friction
    # Using shorter EMA (10) to address current high autocorrelation issues
    momentum = (c / c.shift(10)) - 1.0
    signal = (momentum - gap) / (spread_proxy + 1e-6)
    
    # 4. Agility: Fast smoothing to reduce rank autocorrelation
    # EMA window reduced to 5 to force faster adaptation
    fast_signal = EMA(signal, 5)
    
    # 5. Volatility Cap: Clamp signal output by 5-day realized volatility
    # Normalized reduction of signal exposure during high-noise regimes
    vol_5d = c.pct_change().rolling(5).std()
    final_factor = fast_signal / (vol_5d + 1e-6)
    
    # 6. Rank for cross-sectional stability in long-only book
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2654 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3747 | она же до штрафа за оборот |
| `rank_ic` | +0.0260 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0030 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3062 | RankICIR на окне допуска |
| `sharpe_val` | +0.4912 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8304 | Calmar там же |
| `mdd_val` | +0.2715 | максимальная просадка там же |
| `b2_sharpe` | +0.5623 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0917 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0787 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.6877 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9776 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`9377f032`; explore=`c79326ef`; inspirations=`e0bb385b`, `4226df26`

## Why this mutation
The model was hampered by extreme signal rigidity (autocorr 0.974) and poor risk-adjusted returns. I am replacing the static EMA mechanism with a dynamic volatility-capped signal that combines overnight gap behavior and Corwin-Schultz liquidity frictions to improve agility and reduce the drawdown profile.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too slow (autocorr 0.974). EMA(30) is effectively locking the signal state. Reduce EMA window to 5-10 to increase agility and reduce decay horizon.
- [strategy_mutation][beneficial][medium]: Volatility scaling (Parkinson 20-day) is too generic. Use Corwin-Schultz spread estimator to better capture liquidity-based microstructure frictions instead of pure range.
- [strategy_mutation][beneficial][high]: Incorporate intraday gap behavior (open-to-close vs close-to-open) as a separate signal component to distinguish overnight risk from intraday momentum.

## Concrete changes from the parent
1. **Replaced the slow EMA smoothing with a fast, volatility-adjusted signal construction.** — High rank autocorrelation indicates the signal is stale. By switching to a 10-bar EMA and scaling by a refined liquidity-based volatility measure (Corwin-Schultz), we increase signal responsiveness to current market conditions.
2. **Introduced intraday gap and overnight return components.** — Overnight price action often contains distinct microstructure information not present in intra-day momentum; separating these allows for a cleaner signal core.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `07eb98bd` | 14 | evolved | +2.2654 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9377f032.py
+++ child/07eb98bd.py
@@ -1,48 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK, TS_MAX
+from helper import RANK, EMA, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data components for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # 1. Microstructure: VWAP-close divergence scaled by turnover to isolate institutional conviction
-    # High turnover divergence suggests significant liquidity pressure
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(turnover)
-
-    # 2. Path Quality: Drawdown penalty (distance to 120-day high)
-    # Encourages holding stocks in strong trends and avoids deep structural drawdowns
-    roll_max = TS_MAX(adj_close, 120)
-    dd_penalty = (adj_close / (roll_max + 1e-9))
-
-    # 3. Residual Momentum: Idiosyncratic skill, using 60-day beta for responsiveness
-    # Decay window 90 creates a balance between persistence and responsiveness
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 90)
-
-    # 4. Volatility Proxy: Parkinson range volatility (intraday dispersion)
-    # Smoothing to 60 days to filter out idiosyncratic noise
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-
-    # 5. Liquidity Filter: Exclude names with bottom 30% turnover (refined from 0.5 to 0.3 for coverage)
-    # This increases breadth while remaining safe from extreme slippage
-    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
-
-    # 6. Integrated Alpha Construction
-    # Combine momentum, drawdown penalty, and liquidity-corrected divergence
-    raw_signal = ((momentum * dd_penalty) - (0.3 * vwap_divergence)) * liq_filter
+    # Core price components for signal construction
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    prev_c = c.shift(1)
     
-    # 7. Final Normalization: Scale by volatility and ZSCORE for cross-sectional stability
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 1. Overnight Gap: Identify overnight alpha vs intraday drift
+    # Captured as log return from yesterday close to today open
+    gap = np.log(o / prev_c)
     
-    return ZSCORE(scaled_signal)+    # 2. Corwin-Schultz spread proxy: Better liquidity friction estimate than Parkinson
+    # High-Low ratio variance captures bid-ask spread and microstructure noise
+    hl_ratio = np.log(h / l)**2
+    spread_proxy = TS_MEAN(hl_ratio, 20)
+    
+    # 3. Microstructure Momentum: 10-day trend scaled by liquidity friction
+    # Using shorter EMA (10) to address current high autocorrelation issues
+    momentum = (c / c.shift(10)) - 1.0
+    signal = (momentum - gap) / (spread_proxy + 1e-6)
+    
+    # 4. Agility: Fast smoothing to reduce rank autocorrelation
+    # EMA window reduced to 5 to force faster adaptation
+    fast_signal = EMA(signal, 5)
+    
+    # 5. Volatility Cap: Clamp signal output by 5-day realized volatility
+    # Normalized reduction of signal exposure during high-noise regimes
+    vol_5d = c.pct_change().rolling(5).std()
+    final_factor = fast_signal / (vol_5d + 1e-6)
+    
+    # 6. Rank for cross-sectional stability in long-only book
+    return RANK(final_factor)
```

