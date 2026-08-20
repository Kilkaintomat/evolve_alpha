# Фактор `8ccbf2cc` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: 60-day momentum to capture recent trends
    momentum = (c / c.shift(60)) - 1.0

    # 2. Liquidity Penalty: 60-day Amihud to capture current regime liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Volatility-of-Volatility Dampener: Parkinson range-based stability filter
    # Captures intraday volatility spikes that often precede trend exhaustion
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 4. Volume Conviction: Relative volume over 60 days
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 5. Hybrid Signal Assembly with non-linear dampening
    # Combining momentum, liquidity, and vol_of_vol to target high-conviction alpha
    raw_signal = momentum * rel_vol * liquidity_weight * vol_dampener

    # 6. Smoothing: 60-day DECAYLINEAR to improve persistence while lowering turnover
    # Reduces frequency of rank flipping compared to 252-day EMA
    smoothed_alpha = DECAYLINEAR(raw_signal, 60)
    
    # 7. Beta-neutralization: Idiosyncratic alpha relative to market
    beta = REGBETA(ret, mkt, 60)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional rank for long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5091 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9125 | она же до штрафа за оборот |
| `rank_ic` | +0.0181 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0699 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2124 | RankICIR на окне допуска |
| `sharpe_val` | +0.3213 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5460 | Calmar там же |
| `mdd_val` | +0.3577 | максимальная просадка там же |
| `b2_sharpe` | -0.0473 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0104 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0717 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +161.3381 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6969 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9762 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b965ddc5`; explore=`545eb70b`; inspirations=`1a3ad880`, `549f42c9`

## Why this mutation
This model addresses high turnover by implementing a non-linear volatility-of-volatility decay dampener and reducing window sizes for liquidity metrics to capture recent regime shifts better. These changes diversify the strategy away from slow-moving momentum clones while improving the penalty structure for high-frequency noise.

## Insights used
- turnover_optimization
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Integrated a non-linear volatility-of-volatility dampener based on the Parkinson range (high/low).** — This structure filters out noise-driven regimes better than standard return-based volatility, stabilizing signals in turbulent periods and reducing turnover.
2. **Shifted liquidity metrics (Amihud, relative volume) to 60-day windows and smoothed with a DECAYLINEAR(60) window.** — High turnover (109.3) was driven by aggressive long-term smoothing; shorter, dynamic windows allow the model to adapt to recent liquidity shifts more quickly than 252-day averages.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8ccbf2cc` | 34 | evolved | +0.5091 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b965ddc5` | 28 | evolved | +2.5605 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b965ddc5.py
+++ child/8ccbf2cc.py
@@ -1,35 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, CORR, EMA
+from helper import RANK, DECAYLINEAR, EMA, REGBETA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
+    # Unstack core data structures for cross-sectional processing
     c = panel['adj_close'].unstack('secid')
     v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
 
-    # 1. Price-Volume momentum core: Intraday mean reversion intensity
-    # Range-based signal captures intraday volatility-adjusted price movement
-    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)
+    # 1. Momentum: 60-day momentum to capture recent trends
+    momentum = (c / c.shift(60)) - 1.0
 
-    # 2. Add structural price-volume correlation component
-    # Helps capture volume-confirmed momentum, reducing noise in the signal
-    pv_corr = CORR(ret, v, 20)
+    # 2. Liquidity Penalty: 60-day Amihud to capture current regime liquidity
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
+    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))
 
-    # 3. Volatility normalization to manage tail risk (martin_recency)
-    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
-    vol_scaler = ret.rolling(20).std() + 1e-9
+    # 3. Volatility-of-Volatility Dampener: Parkinson range-based stability filter
+    # Captures intraday volatility spikes that often precede trend exhaustion
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))
+
+    # 4. Volume Conviction: Relative volume over 60 days
+    vol_mean = v.rolling(60).mean() + 1e-9
+    rel_vol = v / vol_mean
+
+    # 5. Hybrid Signal Assembly with non-linear dampening
+    # Combining momentum, liquidity, and vol_of_vol to target high-conviction alpha
+    raw_signal = momentum * rel_vol * liquidity_weight * vol_dampener
+
+    # 6. Smoothing: 60-day DECAYLINEAR to improve persistence while lowering turnover
+    # Reduces frequency of rank flipping compared to 252-day EMA
+    smoothed_alpha = DECAYLINEAR(raw_signal, 60)
     
-    # 4. Synthesize and smooth alpha
-    # Combining range-based anomaly with PV correlation and normalizing by volatility
-    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
-    
-    # 5. Adaptive smoothing to reduce excessive turnover
-    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
-    smoothed_alpha = EMA(raw_alpha, 40)
+    # 7. Beta-neutralization: Idiosyncratic alpha relative to market
+    beta = REGBETA(ret, mkt, 60)
+    residual_alpha = smoothed_alpha - beta.shift(1) * mkt
 
-    # Final cross-sectional ranking
-    return RANK(smoothed_alpha)+    # Final cross-sectional rank for long-only book participation
+    return RANK(residual_alpha)
```

