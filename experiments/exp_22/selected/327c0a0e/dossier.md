# Фактор `327c0a0e` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    
    # 1. Amihud Liquidity Factor: |ret| / value
    # Higher values indicate lower liquidity (illiquid). We want to avoid these.
    amihud = (ret.abs() / val).rolling(20).mean()
    
    # 2. Microstructure: Gap vs Daily range ratio
    # Measures gap relative to recent volatility; normalized via ZSCORE
    gap = (o / c.shift(1)) - 1.0
    gap_rel = ZSCORE(gap / (ret.abs().rolling(20).mean() + 1e-9))

    # 3. Momentum trend: Use 60-day DECAYLINEAR to catch persistent trends
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 60)

    # 4. Composite signal creation
    # Combine anomalies and penalize illiquid names
    raw_signal = ZSCORE(trend_signal + gap_rel - RANK(amihud))
    
    # 5. Robustness: Dynamic quantile-based clipping
    # Winsorize to [0.05, 0.95] to adapt to changing cross-sectional distributions
    q_low = raw_signal.quantile(0.05, axis=1)
    q_high = raw_signal.quantile(0.95, axis=1)
    final_factor = raw_signal.clip(q_low, q_high, axis=0)

    # 6. Risk-management: Scale factor by inverse 60-day trailing volatility
    # Faster window (60-day) helps adapt to regime shifts better than 252-day
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    
    # Final return smoothed by EMA to reduce immediate churn
    return EMA(final_factor / (hist_vol + 1e-9), 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4423 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6283 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2802 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2010 | RankICIR на окне допуска |
| `sharpe_val` | +0.7585 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1381 | Calmar там же |
| `mdd_val` | +0.2515 | максимальная просадка там же |
| `b2_sharpe` | +0.6686 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0787 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0763 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.3786 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9023 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d000a747`; explore=`6b616117`; inspirations=`01817655`, `e80729ee`

## Why this mutation
The current factor suffers from high turnover and low IC due to aggressive, unweighted component summation and rigid outlier clipping. I am introducing a liquidity-weighted mechanism and a smoother, risk-adaptive scaling to improve signal persistence and reduce turnover-related friction.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][rigid][low]

## Concrete changes from the parent
1. **Introduce an Amihud-style liquidity filter to the factor construction.** — High transaction costs penalize net performance; by penalizing illiquid names (high Amihud), the book focuses on names where the alpha signal is more likely to be captured net of slippage, which will improve the Sharpe ratio.
2. **Replace static clipping with a dynamic quantile-based winsorization.** — Static +/- 3 sigma clipping is rigid to changing market volatility regimes; quantile-based clipping (e.g., [0.05, 0.95]) adapts the signal distribution to current market conditions, reducing tail noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `327c0a0e` | 7 | evolved | +1.4423 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d000a747.py
+++ child/327c0a0e.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER
+from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    # Using adj_close for momentum and close/open for gap analysis
+    # Unstack to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    shifted_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-9)
+    
+    # 1. Amihud Liquidity Factor: |ret| / value
+    # Higher values indicate lower liquidity (illiquid). We want to avoid these.
+    amihud = (ret.abs() / val).rolling(20).mean()
+    
+    # 2. Microstructure: Gap vs Daily range ratio
+    # Measures gap relative to recent volatility; normalized via ZSCORE
+    gap = (o / c.shift(1)) - 1.0
+    gap_rel = ZSCORE(gap / (ret.abs().rolling(20).mean() + 1e-9))
 
-    # 1. Trend component: Position relative to 30-day range
-    # Captures price momentum within a normalized range for cross-sectional stability
-    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
-    trend_pos = (c - TS_MIN(l, 30)) / rng
+    # 3. Momentum trend: Use 60-day DECAYLINEAR to catch persistent trends
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    trend_signal = DECAYLINEAR(up_day - dn_day, 60)
+
+    # 4. Composite signal creation
+    # Combine anomalies and penalize illiquid names
+    raw_signal = ZSCORE(trend_signal + gap_rel - RANK(amihud))
     
-    # 2. Microstructure component: Close relative to VWAP
-    # Captures short-term mean-reverting pressure
-    pressure = c / vwap
+    # 5. Robustness: Dynamic quantile-based clipping
+    # Winsorize to [0.05, 0.95] to adapt to changing cross-sectional distributions
+    q_low = raw_signal.quantile(0.05, axis=1)
+    q_high = raw_signal.quantile(0.95, axis=1)
+    final_factor = raw_signal.clip(q_low, q_high, axis=0)
 
-    # 3. Overnight Gap Component: Capture the open-to-close inefficiency
-    # Adding this component to capture structural gap anomalies
-    gap = (o / shifted_c) - 1.0
+    # 6. Risk-management: Scale factor by inverse 60-day trailing volatility
+    # Faster window (60-day) helps adapt to regime shifts better than 252-day
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
     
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
-    return ZSCORE(EMA(sharpened_signal, 20))+    # Final return smoothed by EMA to reduce immediate churn
+    return EMA(final_factor / (hist_vol + 1e-9), 10)
```

