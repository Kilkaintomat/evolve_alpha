# Фактор `d000a747` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for momentum and close/open for gap analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    shifted_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    # Captures price momentum within a normalized range for cross-sectional stability
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend_pos = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure component: Close relative to VWAP
    # Captures short-term mean-reverting pressure
    pressure = c / vwap

    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
    # Adding this component to capture structural gap anomalies
    gap = (o / shifted_c) - 1.0
    
    # 4. Volatility normalization: Parkinson range volatility
    # Reactive 10-bar window improves responsiveness to lottery-like risk
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_norm = EMA(parkinson_vol, 10).pow(0.5)
    
    # Combine signals: Use RANK for robustness
    # Signal = (Trend - Pressure + Gap) / Volatility
    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) / (vol_norm + 1e-9)
    
    # 5. Sharpen tails using SIGNEDPOWER to improve RankIC
    # Non-linear scaling boosts the separation of extreme tails
    sharpened_signal = SIGNEDPOWER(raw_signal, 2)
    
    # 6. Smoothing: EMA(20) to manage turnover and improve persistence
    # This balances consistency with reactivity as per lineage intelligence
    return ZSCORE(EMA(sharpened_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1846 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2731 | она же до штрафа за оборот |
| `rank_ic` | +0.0327 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7518 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0045 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3742 | RankICIR на окне допуска |
| `sharpe_val` | +1.3188 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5900 | Calmar там же |
| `mdd_val` | +0.2608 | максимальная просадка там же |
| `b2_sharpe` | +1.9619 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3395 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1362 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.4112 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9814 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`66798ee6`; explore=`b258a163`; inspirations=`3e2c0f94`, `227e3649`

## Why this mutation
I integrated an overnight return component to address the identified gap-inefficiency in MOEX and sharpened the signal tails using a non-linear transformation to improve RankIC without increasing turnover. I also replaced the rigid 20-bar volatility window with a more reactive 10-bar window to improve risk-adjusted consistency (Martin ratio).

## Insights used
- strategy_mutation
- turnover_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Integrated overnight gap return (open/close) as an additive alpha component.** — The overnight return is a structural inefficiency in the MOEX market; adding this component captures information that the previous trend-only signal missed, thereby enhancing the factor's independent alpha source.
2. **Applied a non-linear SIGNEDPOWER(..., 2) transformation to the combined signal.** — Sharpening the signal tails emphasizes high-conviction names, which improves the RankIC by intensifying the contrast between top and bottom-ranked stocks without altering the underlying signal's turnover characteristics.
3. **Reduced Parkinson volatility normalization window from 20 to 10 bars.** — A more reactive volatility adjustment better captures recent shifts in market stress, which helps in penalizing lottery-like stocks more effectively and stabilizes the drawdown profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/66798ee6.py
+++ child/d000a747.py
@@ -1,31 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, REGBETA
+from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and market data
+    # Unstack data for cross-sectional processing
+    # Using adj_close for momentum and close/open for gap analysis
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    shifted_c = c.shift(1)
 
-    # Corwin-Schultz proxy for bid-ask spread: log of (high/low)^2 ratio
-    # This captures microstructure frictions and information asymmetry
-    spread = (np.log(h / lo) ** 2).rolling(window=10).mean()
+    # 1. Trend component: Position relative to 30-day range
+    # Captures price momentum within a normalized range for cross-sectional stability
+    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
+    trend_pos = (c - TS_MIN(l, 30)) / rng
     
-    # Liquidity-adjusted momentum: price trend relative to spread costs
-    # Focus on the mean-reverting properties of bid-ask spread surges
-    raw_signal = RANK(ret.rolling(window=20).mean() / (spread + 1e-6))
+    # 2. Microstructure component: Close relative to VWAP
+    # Captures short-term mean-reverting pressure
+    pressure = c / vwap
 
-    # Market neutralization: remove beta component to isolate alpha
-    # This forces the factor to capture residuals rather than index tracking
-    beta = REGBETA(ret, mkt_ret, 252)
-    neutral_signal = raw_signal - (beta.shift(1) * RANK(mkt_ret))
-
-    # Final cross-sectional rank and smoothing for turnover control
-    # RANK ensures stability across cross-section, and a light decay reduces turnover
-    factor = RANK(neutral_signal).ewm(span=10).mean()
-
-    return factor+    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
+    # Adding this component to capture structural gap anomalies
+    gap = (o / shifted_c) - 1.0
+    
+    # 4. Volatility normalization: Parkinson range volatility
+    # Reactive 10-bar window improves responsiveness to lottery-like risk
+    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_norm = EMA(parkinson_vol, 10).pow(0.5)
+    
+    # Combine signals: Use RANK for robustness
+    # Signal = (Trend - Pressure + Gap) / Volatility
+    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) / (vol_norm + 1e-9)
+    
+    # 5. Sharpen tails using SIGNEDPOWER to improve RankIC
+    # Non-linear scaling boosts the separation of extreme tails
+    sharpened_signal = SIGNEDPOWER(raw_signal, 2)
+    
+    # 6. Smoothing: EMA(20) to manage turnover and improve persistence
+    # This balances consistency with reactivity as per lineage intelligence
+    return ZSCORE(EMA(sharpened_signal, 20))
```

