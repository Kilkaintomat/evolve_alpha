# Фактор `699b8d04` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures and ensure liquidity focus
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Corwin-Schultz Spread Proxy: captures microstructure volatility (high/low ratio)
    # This provides a more robust liquidity measure than raw Amihud.
    spread_proxy = (np.log(h / l + 1e-9))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 3. Relative Volume: Identify structural volume growth over recent 60-day window
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 4. Hybrid Signal: Momentum * Volume Conviction * Microstructure Liquidity Quality
    raw_signal = momentum * rel_vol * liquidity_quality

    # 5. Trend Consistency: Synchronized to 60 days to align with signal lookback
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 60-day EMA to maximize recent signal persistence while maintaining reactivity
    ema_smooth = EMA(signal_filtered, 60)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using 252-day beta window
    # Stable beta estimation avoids capturing excessive transient market noise.
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9863 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2878 | она же до штрафа за оборот |
| `rank_ic` | +0.0219 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4041 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2384 | RankICIR на окне допуска |
| `sharpe_val` | +0.3650 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7268 | Calmar там же |
| `mdd_val` | +0.2759 | максимальная просадка там же |
| `b2_sharpe` | -0.1147 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0228 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0560 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +120.5898 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9560 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`545eb70b`; inspirations=`1a3ad880`, `18df6185`

## Why this mutation
I am replacing the excessive 252-day EMA with a more reactive 60-day window to reduce signal lag, while simultaneously introducing a Corwin-Schultz spread estimator to better condition liquidity. These changes address the harmful high-turnover/low-autocorrelation issues while diversifying the alpha mechanism away from pure price momentum.

## Insights used
- Factor uses 252-day EMA smoothing, driving factor_autocorr_raw to 0.998. This excessive persistence locks the ranking, reducing reaction to new information and increasing style_max_corr to 0.883 (high crowding). Reduce EMA window.
- Add a microstructure component like the Corwin-Schultz spread estimator (high/low ratios) to better condition the liquidity weight, as current Amihud is too correlated with pure price momentum.
- The 252-day Amihud and rel_vol windows are too long, diluting sensitivity to recent liquidity regime shifts. Reduce these to 60-day windows to match the liquidity criteria used in sector selection.

## Concrete changes from the parent
1. **Reduced smoothing and lookback windows for microstructure components to improve signal reactivity; specifically reduced EMA from 252 to 60 days and Amihud/Volume windows from 252 to 60 days.** — High-persistence (252-day) windows were causing overfitting to obsolete regimes and excessive turnover. Shortening these windows allows the signal to capture contemporary liquidity and price-volume shifts faster.
2. **Integrated a Corwin-Schultz spread proxy (based on High/Low price ratio) into the liquidity conditioning weight.** — The original Amihud proxy was highly correlated with momentum. Adding a pure microstructure proxy (spread) diversifies the alpha source and improves the style-distinctiveness of the factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `699b8d04` | 34 | evolved | +1.9863 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `619733cd` | 4 | evolved | +3.0075 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/619733cd.py
+++ child/699b8d04.py
@@ -1,37 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD
+import numpy as np
+from helper import RANK, EMA, REGBETA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional operations;
-    # adj_close is preferred for return calculations.
-    c = panel['close'].unstack('secid')
+    # Unstack core data structures and ensure liquidity focus
+    c = panel['adj_close'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
+
+    # 2. Corwin-Schultz Spread Proxy: captures microstructure volatility (high/low ratio)
+    # This provides a more robust liquidity measure than raw Amihud.
+    spread_proxy = (np.log(h / l + 1e-9))**2
+    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))
+
+    # 3. Relative Volume: Identify structural volume growth over recent 60-day window
+    vol_mean = v.rolling(60).mean() + 1e-9
+    rel_vol = v / vol_mean
+
+    # 4. Hybrid Signal: Momentum * Volume Conviction * Microstructure Liquidity Quality
+    raw_signal = momentum * rel_vol * liquidity_quality
+
+    # 5. Trend Consistency: Synchronized to 60 days to align with signal lookback
+    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
+    signal_filtered = raw_signal * trend_consistency
+
+    # 6. Smoothing: 60-day EMA to maximize recent signal persistence while maintaining reactivity
+    ema_smooth = EMA(signal_filtered, 60)
     
-    # 1. Microstructure Signal: Volume-weighted return impact
-    # Amihud proxy (abs_ret / dollar_value) identifies liquidity-strained price movement;
-    # SIGNEDPOWER(..., 0.5) dampens extreme liquidity impacts to reduce signal noise.
-    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
-    
-    # 2. Market Neutralization: Estimate and strip idiosyncratic beta risk;
-    # 250-day window provides a stable estimate of stock-specific sensitivity.
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_signal = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Volatility Normalization: Scale signal by recent price volatility;
-    # This prevents high-volatility liquidity shocks from overpowering the alpha.
-    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
-    
-    # Combine neutralized return with liquidity strain and volatility scaling.
-    signal = neutral_signal * raw_liquidity * vol_scaler
-    
-    # 4. Multi-Stage Smoothing:
-    # Stage A: Decay-linear prioritizes recent shocks (10 days).
-    decayed = DECAYLINEAR(signal, 10)
-    
-    # Stage B: Rank cross-sectionally, then apply a 250-day EMA for persistence.
-    # A long window (250) enforces low turnover and structural stability.
-    ranked = RANK(decayed)
-    return EMA(ranked, 250)+    # 7. Beta-neutralization: Isolate idiosyncratic alpha using 252-day beta window
+    # Stable beta estimation avoids capturing excessive transient market noise.
+    beta = REGBETA(ret, mkt, 252)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
+
+    # Final cross-sectional ranking for orderly long-only book participation
+    return RANK(residual_alpha)
```

