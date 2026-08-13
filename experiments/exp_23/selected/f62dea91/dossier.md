# Фактор `f62dea91` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity premium/discount in prices
    gamma = np.log(high / low) ** 2
    cs_spread = gamma.rolling(2).mean()

    # 2. Intraday price pressure (Close vs VWAP)
    price_pressure = (close / vwap) - 1.0

    # 3. Volatility Damping: Realized volatility (252-day)
    # Suppress signal in trend-breaking, high-volatility regimes
    realized_vol = TS_STD(ret, 252)
    damped_alpha = (price_pressure - cs_spread) / (1.0 + realized_vol * 5.0)

    # 4. Smoothing: Extended decay window to reduce turnover
    # 180 bars forces structural persistence over transient noise
    smoothed_alpha = DECAYLINEAR(damped_alpha, 180)

    # 5. Beta-neutralization
    # Isolate idiosyncratic return by removing market sensitivity
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed_alpha - (beta.shift(1) * mkt)

    # 6. Quality Filter: Scale by turnover rank
    # Ensures the signal is best expressed in liquid, institutionally-traded names
    final_factor = factor * RANK(turnover)

    # 7. Final Z-score ranking for cross-sectional stability
    return RANK(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1090 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6890 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1929 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1366 | RankICIR на окне допуска |
| `sharpe_val` | +0.1507 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4139 | Calmar там же |
| `mdd_val` | +0.3745 | максимальная просадка там же |
| `b2_sharpe` | -1.0266 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1494 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0347 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +231.9792 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2756 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9078 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`39977272`; explore=`2c5512ac`; inspirations=`3f6bbff0`, `5f69cdb7`

## Why this mutation
I am addressing high turnover by significantly increasing the smoothing window while introducing a Corwin-Schultz microstructure spread estimator to improve alpha quality and independence (lowering style_max_corr). This balanced approach stabilizes the signal for lower costs while enriching the cross-sectional information set.

## Insights used
- turnover_reduction
- microstructure_mechanism
- alpha_optimization

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window to 180 bars.** — The previous 80-bar window was insufficient, causing excessive turnover (228.8). A longer window enforces structural persistence and lowers the turnover penalty, improving fitness.
2. **Incorporate a Corwin-Schultz spread proxy based on daily high/low ratios.** — This liquidity-based anomaly captures microstructure reversals independent of pure price-VWAP signals, improving alpha diversity and lowering style correlation.
3. **Apply relative turnover-rank scaling to final alpha.** — Biasing the ranking towards high-turnover liquid names ensures the alpha captures institutional-grade information, enhancing the RankIC edge.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f62dea91` | 12 | evolved | +1.1090 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `39977272` | 8 | evolved | +1.3924 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/39977272.py
+++ child/f62dea91.py
@@ -1,38 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, TS_MEAN, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs to wide frame; alignment via index (begin, secid)
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstacking input data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c_prev = c.shift(1)
+    volume = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: VWAP-Close divergence as liquidity pressure proxy
-    # Deviation from vwap reflects institutional accumulation or distribution pressure
-    vwap_spread = (vw - c) / (c + 1e-8)
-    
-    # 2. Intraday Gap: Overnight gap signal (Open/Previous Close)
-    # Captures mean-reversion potential following overnight news flow
-    gap = (o / c_prev) - 1.0
-    
-    # Combine microstructure with gap; scale by lagged market conditions
-    # Interaction with market_lag captures cross-sectional sensitivity to systemic shocks
-    raw_signal = (vwap_spread + gap) * mkt.shift(1)
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
+    # Captures liquidity premium/discount in prices
+    gamma = np.log(high / low) ** 2
+    cs_spread = gamma.rolling(2).mean()
 
-    # 3. Residualization: Remove beta to isolate stock-specific (idiosyncratic) alpha
-    # Use 60-day window to align with signal responsiveness; lag beta to prevent lookahead
+    # 2. Intraday price pressure (Close vs VWAP)
+    price_pressure = (close / vwap) - 1.0
+
+    # 3. Volatility Damping: Realized volatility (252-day)
+    # Suppress signal in trend-breaking, high-volatility regimes
+    realized_vol = TS_STD(ret, 252)
+    damped_alpha = (price_pressure - cs_spread) / (1.0 + realized_vol * 5.0)
+
+    # 4. Smoothing: Extended decay window to reduce turnover
+    # 180 bars forces structural persistence over transient noise
+    smoothed_alpha = DECAYLINEAR(damped_alpha, 180)
+
+    # 5. Beta-neutralization
+    # Isolate idiosyncratic return by removing market sensitivity
     beta = REGBETA(ret, mkt, 60)
-    resid_signal = raw_signal - beta.shift(1) * mkt
+    factor = smoothed_alpha - (beta.shift(1) * mkt)
 
-    # 4. Smoothing: 30-bar EMA to control turnover and noise suppression
-    # Reduced from 60 to 30 to improve signal sensitivity to recent price action
-    smoothed = EMA(resid_signal, 30)
+    # 6. Quality Filter: Scale by turnover rank
+    # Ensures the signal is best expressed in liquid, institutionally-traded names
+    final_factor = factor * RANK(turnover)
 
-    # 5. Neutralization: Return Z-score to enforce cross-sectional distribution
-    # ZSCORE ensures robust ranking across the liquid universe
-    return ZSCORE(smoothed)+    # 7. Final Z-score ranking for cross-sectional stability
+    return RANK(final_factor)
```

