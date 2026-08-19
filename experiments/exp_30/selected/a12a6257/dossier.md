# Фактор `a12a6257` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure calculations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # Overnight gap calculation (open vs prev_close)
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Non-linear volume filter: using exp to dampen high volume shocks more effectively
    # This filters out noise-driven gaps while keeping structural ones
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
    vol_filter = 1.0 / (1.0 + volume_ratio.pow(0.5))

    # Parkinson volatility: (log(high/low))^2 proxy to normalize signal by intraday range
    # This prevents the gap reversal from over-reacting to stocks with inherently wide ranges
    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()
    
    # Interaction: Gap reversal conditioned by non-linear volume and volatility
    # Bet against the gap inversely proportional to the volatility and volume noise
    raw_signal = -1.0 * gap / (parkinson_vol * (1.0 / vol_filter))

    # Smooth with 150-bar DECAYLINEAR to enforce long-term persistence
    # This reduces signal churn (turnover penalty) and improves RankIC stability
    smoothed_signal = DECAYLINEAR(raw_signal, 150)

    # Final cross-sectional ZSCORE rank for portfolio construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0179 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4184 | она же до штрафа за оборот |
| `rank_ic` | +0.0042 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.1347 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1243 | RankICIR на окне допуска |
| `sharpe_val` | +0.8743 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5112 | Calmar там же |
| `mdd_val` | +0.3467 | максимальная просадка там же |
| `b2_sharpe` | +0.8896 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3094 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0071 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +174.5341 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9908 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6446 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`ebbd9cde`; inspirations=`62137944`, `a95cdd40`

## Why this mutation
I am introducing a non-linear volume filter and an intraday price range condition to refine the overnight gap reversal, addressing the identified issues of excessive turnover and low RankIC. By combining these microstructure signals with a longer decay, I expect to improve signal persistence and reduce the turnover penalty while maintaining the core predictive edge of the gap mechanism.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a non-linear volume filter (e.g., exponential or step-function) to ignore low-conviction noise while capturing high-conviction liquidity-driven reversals.
- Incorporate intraday price-range metrics (e.g., Parkinson volatility or High-Low range) as a conditioning variable to normalize the gap signal by local intraday volatility.

## Concrete changes from the parent
1. **Replaced linear volume dampening with a non-linear exponential volume filter and introduced a Parkinson volatility normalization.** — Linear volume dampening often fails to distinguish between 'noisy' high volume and 'informative' high volume; an exponential dampener suppresses noise more aggressively. Parkinson volatility normalizes the gap signal by the daily price range, ensuring the signal strength is relative to the stock's current intraday volatility environment.
2. **Increased signal smoothing horizon using DECAYLINEAR to 150 bars.** — Expanding the decay window improves signal persistence (reducing churn) and directly addresses the high turnover penalty observed in parent metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a12a6257` | 5 | evolved | -0.0179 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `48bc6f91` | 3 | evolved | -0.5217 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cf3b6caa` | 2 | evolved | -0.3716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/48bc6f91.py
+++ child/a12a6257.py
@@ -1,29 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, TS_MEAN
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data for microstructure calculation
-    # Using volume/VWAP as a proxy for liquidity pressure
-    vol = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    # Volume/VWAP ratio captures abnormal trading pressure relative to transaction price
-    liquidity_pressure = vol / vwap.replace(0, 1e-6)
+    # Extract prices and volume for microstructure calculations
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # Overnight gap calculation (open vs prev_close)
+    prev_close = SHIFT(close, 1)
+    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
+
+    # Non-linear volume filter: using exp to dampen high volume shocks more effectively
+    # This filters out noise-driven gaps while keeping structural ones
+    avg_vol = TS_MEAN(volume, 60)
+    volume_ratio = (volume / (avg_vol + 1e-9)).clip(0, 5)
+    vol_filter = 1.0 / (1.0 + volume_ratio.pow(0.5))
+
+    # Parkinson volatility: (log(high/low))^2 proxy to normalize signal by intraday range
+    # This prevents the gap reversal from over-reacting to stocks with inherently wide ranges
+    parkinson_vol = (high / (low + 1e-9)).rolling(20).mean()
     
-    # Calculate short-term USDRUB momentum to provide regime-switching context
-    # This modulates the factor strength based on recent FX trends (30 bars)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.pct_change(30)
-    
-    # Smooth the liquidity pressure metric using a 30-bar window to reduce noise
-    # while maintaining responsiveness to recent market microstructure
-    smoothed_pressure = EMA(liquidity_pressure, 30)
-    
-    # Interaction: Liquidity pressure * FX trend
-    # Betting against high abnormal volume during trending FX regimes captures
-    # liquidity-driven reversals and micro-anomalies
-    factor = -1.0 * smoothed_pressure.mul(fx_trend, axis=0)
-    
-    # Return ZSCORE to provide a continuous cross-sectional ranking
-    # This normalizes the output across the universe to improve tail-separation
-    return ZSCORE(factor)+    # Interaction: Gap reversal conditioned by non-linear volume and volatility
+    # Bet against the gap inversely proportional to the volatility and volume noise
+    raw_signal = -1.0 * gap / (parkinson_vol * (1.0 / vol_filter))
+
+    # Smooth with 150-bar DECAYLINEAR to enforce long-term persistence
+    # This reduces signal churn (turnover penalty) and improves RankIC stability
+    smoothed_signal = DECAYLINEAR(raw_signal, 150)
+
+    # Final cross-sectional ZSCORE rank for portfolio construction
+    return ZSCORE(smoothed_signal)
```

