# Фактор `2a81fce6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Smoothed Macro-Regime Indicator (Tanh normalization for stability)
    # Captured as a target scaling factor instead of binary addition
    usd_delta = usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9)
    oil_delta = brent.diff(126) / (brent.rolling(126).std() + 1e-9)
    macro_regime = np.tanh(usd_delta + oil_delta)

    # 2. Responsive Beta-neutral momentum
    # Shortened window to 63 days for better signal decay alignment
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9))

    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Used to penalize fragmentation; positive ranking implies friction-reversal
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 4. Institutional Accumulation: Volume trends
    vol_trend = RANK(vol / TS_MEAN(vol, 126))

    # 5. Composite signal construction with macro multiplicative mask
    # Multiplicative regime adjustment reduces signal noise compared to addition
    raw_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + 0.2 * macro_regime)

    # 6. Final signal smoothing with DECAYLINEAR for turnover reduction
    # Balances signal responsiveness with rank stability
    return RANK(DECAYLINEAR(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.2722 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.3050 | она же до штрафа за оборот |
| `rank_ic` | +0.0430 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3294 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2611 | RankICIR на окне допуска |
| `sharpe_val` | +0.4972 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7662 | Calmar там же |
| `mdd_val` | +0.2989 | максимальная просадка там же |
| `b2_sharpe` | -0.1756 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0386 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1515 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.1347 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9962 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6681 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`561138df`; explore=`451aef62`; inspirations=`ba8d40c3`, `e57e528e`

## Why this mutation
The current mechanism is strong but suffers from high turnover and style overlap. I am optimizing the signal persistence by introducing linear decay smoothing and refining the trend window to improve responsiveness and IC t-stats.

## Insights used
- strategy_mutation
- turnover_optimization
- matrix_reinitialization

## Concrete changes from the parent
1. **Apply DECAYLINEAR to the final signal composite and refine the trend window.** — DECAYLINEAR reduces signal volatility by giving more weight to recent information while allowing previous states to fade, which helps decrease the high turnover (67.5) and improve rank autocorrelation. Reducing the trend window from 126 to 63 days better aligns with the 40-bar decay horizon to capture MOEX-specific regime shifts faster.
2. **Replace the macro-regime additive scaling with a normalized multiplicative mask.** — The additive (1.0 + macro_regime) often leads to signal instability; a multiplicative mask ensures the macro context directly modulates signal magnitude without shifting the mean, preserving the cross-sectional ranking distribution.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2a81fce6` | 34 | evolved | +4.2722 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `561138df` | 33 | evolved | +3.6322 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/561138df.py
+++ child/2a81fce6.py
@@ -1,45 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Extract primitives
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
 
-    # 1. Macro-Regime Indicator: Smoothed trend using tanh to prevent regime noise
-    # Extended window to 180d to capture structural rather than tactical pivots
-    usd_smooth = np.tanh(usdrub.diff(180) / (usdrub.rolling(180).std() + 1e-9))
-    oil_smooth = np.tanh(brent.diff(180) / (brent.rolling(180).std() + 1e-9))
-    macro_regime = (usd_smooth + oil_smooth) / 2.0
+    # 1. Smoothed Macro-Regime Indicator (Tanh normalization for stability)
+    # Captured as a target scaling factor instead of binary addition
+    usd_delta = usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9)
+    oil_delta = brent.diff(126) / (brent.rolling(126).std() + 1e-9)
+    macro_regime = np.tanh(usd_delta + oil_delta)
 
-    # 2. Beta-Neutral Momentum: Persistence-focused alpha
-    # Neutralize market movement to extract genuine cross-sectional trend
-    beta = REGBETA(ret, mkt_ret, 126).shift(1)
+    # 2. Responsive Beta-neutral momentum
+    # Shortened window to 63 days for better signal decay alignment
+    beta = REGBETA(ret, mkt_ret, 63).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9))
 
-    # 3. Microstructure Anomaly: Corwin-Schultz proxy for liquidity friction
-    # Target microstructure stress which often precedes volatility regime shifts
+    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Used to penalize fragmentation; positive ranking implies friction-reversal
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    micro_friction = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 4. Liquidity-weighted Volume Trend to identify institutional accumulation
-    # Use volume relative to a long-term baseline to ensure it's a trend-following signal
-    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))
+    # 4. Institutional Accumulation: Volume trends
+    vol_trend = RANK(vol / TS_MEAN(vol, 126))
 
-    # 5. Composite Construction: Blend Alpha and Microstructure Quality
-    # Weight factors independently to limit crowding, dampening by macro regime
-    alpha_core = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * micro_friction)
-    raw_signal = alpha_core * (1.0 + macro_regime)
+    # 5. Composite signal construction with macro multiplicative mask
+    # Multiplicative regime adjustment reduces signal noise compared to addition
+    raw_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + 0.2 * macro_regime)
 
-    # 6. Final Ranking: Continuous cross-sectional ordering
-    # The rank ensures stable, actionable cross-sectional signal for long-only book
-    return RANK(raw_signal)+    # 6. Final signal smoothing with DECAYLINEAR for turnover reduction
+    # Balances signal responsiveness with rank stability
+    return RANK(DECAYLINEAR(raw_signal, 20))
```

