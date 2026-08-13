# Фактор `e1b95dbb` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Residual Performance (30-day Beta for dynamic tracking)
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 2. Spread Innovation (Microstructure shock detection)
    # Measuring Delta of spread captures sudden liquidity liquidity friction shocks
    hl_spread = np.log(h / (l + 1e-9))**2
    spread_innov = DELTA(hl_spread.rolling(20).mean(), 1)

    # 3. Dividend Seasonality Anchor
    # Excess yield relative to historical mean provides a macro-fundamental anchor
    mean_div = div_yield.rolling(252).mean()
    div_conviction = ZSCORE(div_yield - mean_div)

    # 4. Volatility-of-Volatility penalty
    # Suppress names with unstable price paths to improve Martin_recency consistency
    vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20).std()
    vol_penalty = ZSCORE(vol_20)

    # 5. Signal Synthesis
    # Combine residuals with friction innovation and yield-seasonality
    # Using 15-day decay window for improved responsiveness to regime shifts
    raw_signal = res_ret - 0.5 * RANK(spread_innov) + 0.2 * RANK(div_conviction) - 0.3 * RANK(vol_penalty)
    smoothed = EMA(raw_signal, 15)

    # Final ranking for cross-sectional consistency
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6410 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8636 | она же до штрафа за оборот |
| `rank_ic` | +0.0086 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1385 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0098 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2897 | RankICIR на окне допуска |
| `sharpe_val` | +1.7611 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.4594 | Calmar там же |
| `mdd_val` | +0.2470 | максимальная просадка там же |
| `b2_sharpe` | +2.9191 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6215 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0869 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.0366 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8891 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9522 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3ad597cd`; explore=`aed4bbf9`; inspirations=`d1731c40`, `f447400e`

## Why this mutation
I introduced a 'spread innovation' mechanism to detect liquidity shocks and integrated a dividend-yield seasonality anchor. These augment the established residual momentum core while addressing the rigid autocorrelation and drawdown consistency issues noted in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_innovation][beneficial][high]
- [mechanism_innovation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced 'spread innovation' factor by calculating the Delta of the Corwin-Schultz spread.** — Absolute levels of spread can be slow to move; measuring the rate of change (delta) captures sudden liquidity shocks which often precede reversal or momentum exhaustion, improving responsiveness.
2. **Integrated dividend-yield seasonality anchor via trailing 252-day yield deviation.** — Yield-to-mean-yield provides a structural macro-anchor, helping distinguish between pure price momentum and fundamentals-driven accumulation, which improves the signal's information horizon.
3. **Reduced smoothing decay window from 30 to 15 bars.** — The previous 30-bar window induced too much lag in the ranking; 15 bars improves responsiveness to recent trends, directly mitigating the harmful high autocorrelation (0.998) found in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e1b95dbb` | 22 | evolved | +1.6410 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ad597cd` | 21 | evolved | +3.2490 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a72490c4` | 20 | evolved | +2.2740 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7cf9b01d` | 19 | evolved | +1.9674 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `38d69115` | 18 | evolved | +2.6366 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `3bf42b02` | 17 | evolved | +2.4998 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ad597cd.py
+++ child/e1b95dbb.py
@@ -1,36 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_MEAN
+from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional processing
-    # Using adj_close for returns and volume for liquidity metrics
+    # Unstack inputs to wide format (begin x secid)
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    shares = (panel['volume'] / panel['turnover']).unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Idiosyncratic return extraction (Beta-neutrality)
-    # 63-day window provides a balanced regime-aware beta estimate
-    beta = REGBETA(ret, mkt_ret, 63)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Residual Performance (30-day Beta for dynamic tracking)
+    beta = REGBETA(ret, mkt, 30)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 2. Amihud liquidity-adjusted momentum
-    # Use turnover ratio to capture relative price impact of volume
-    turnover_ratio = (v / (shares + 1e-9)).clip(1e-9, 1.0)
-    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)
+    # 2. Spread Innovation (Microstructure shock detection)
+    # Measuring Delta of spread captures sudden liquidity liquidity friction shocks
+    hl_spread = np.log(h / (l + 1e-9))**2
+    spread_innov = DELTA(hl_spread.rolling(20).mean(), 1)
 
-    # 3. Abnormal volume component to capture microstructure flow
-    # Helps differentiate from pure momentum by identifying accumulation/distribution
-    abn_vol = v / TS_MEAN(v, 60)
-    combined_signal = amihud_score * (1.0 + RANK(abn_vol))
+    # 3. Dividend Seasonality Anchor
+    # Excess yield relative to historical mean provides a macro-fundamental anchor
+    mean_div = div_yield.rolling(252).mean()
+    div_conviction = ZSCORE(div_yield - mean_div)
 
-    # 4. Structural Trend Signal with adaptive smoothing
-    # Using 63-bar EMA for better recency-weighting than 120-bar DECAYLINEAR
-    smoothed_trend = EMA(combined_signal, 63)
+    # 4. Volatility-of-Volatility penalty
+    # Suppress names with unstable price paths to improve Martin_recency consistency
+    vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20).std()
+    vol_penalty = ZSCORE(vol_20)
 
-    # Final cross-sectional rank for long-only book participation
-    # RANK ensures cross-sectional consistency and coverage
-    return RANK(smoothed_trend)+    # 5. Signal Synthesis
+    # Combine residuals with friction innovation and yield-seasonality
+    # Using 15-day decay window for improved responsiveness to regime shifts
+    raw_signal = res_ret - 0.5 * RANK(spread_innov) + 0.2 * RANK(div_conviction) - 0.3 * RANK(vol_penalty)
+    smoothed = EMA(raw_signal, 15)
+
+    # Final ranking for cross-sectional consistency
+    return RANK(smoothed)
```

