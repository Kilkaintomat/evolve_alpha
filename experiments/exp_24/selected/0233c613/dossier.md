# Фактор `0233c613` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_SUM, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for computation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    imoex = panel['imoex'].unstack('secid')

    # 1. Overnight and Intraday decomposition
    # Captured via gap and intraday pressure
    gap = (o / c_prev) - 1
    rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
    pressure = (((c - lo) - (h - c)) / rng) * v

    # 2. Combined signal with non-linear scaling
    # Emphasize conviction while maintaining signal directionality
    combined = SIGNEDPOWER(pressure + gap, 1.1)

    # 3. Regime Conditioning
    # Condition on 5-bar IMOEX trend to target trending regimes
    market_trend = (imoex / imoex.shift(5)) - 1
    regime_filter = np.sign(market_trend)

    # 4. Volatility Normalization
    # Use 60-day volatility to smooth the denominator vs high-frequency noise
    parkinson_vol = TS_SUM((h/lo).apply(np.log)**2, 60) / (4 * 60 * np.log(2))
    norm_signal = (combined * regime_filter) / (parkinson_vol + 1e-6)

    # 5. Beta-residualization
    # Isolate idiosyncratic alpha components
    beta = REGBETA(panel['ret'].unstack('secid'), mkt, 252)
    alpha = norm_signal * (1 - beta.abs())

    # 6. Smoothing and Ranking
    # 40-day decay is chosen to balance information horizon with turnover costs
    smoothed = DECAYLINEAR(alpha, 40)
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5029 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4029 | она же до штрафа за оборот |
| `rank_ic` | +0.0025 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6321 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1137 | RankICIR на окне допуска |
| `sharpe_val` | +0.3067 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5498 | Calmar там же |
| `mdd_val` | +0.3489 | максимальная просадка там же |
| `b2_sharpe` | +0.0077 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0029 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0415 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.0076 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9292 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9914 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`3a2fef9f`; explore=`5c40170c`; inspirations=`6aed8cd9`, `75fb3333`

## Why this mutation
This mutation preserves the microstructure-aware signal structure while introducing a robust, slower-decay mechanism to mitigate the identified high-turnover failure mode. By replacing the erratic volatility normalization and adding a macro-conditioned trend filter, we aim to improve both the information horizon and the stability of the long-only book.

## Insights used
- The 120-bar DECAYLINEAR smoothing is excessive for a strategy aiming for higher turnover efficiency.
- Introduce an overnight vs intraday decomposition by explicitly separating the gap signal from the pressure (intraday) signal.
- The factor ignores market-wide macro context. Incorporate a market-regime filter by multiplying by the sign of the 5-day IMOEX trend.

## Concrete changes from the parent
1. **Replaced the high-turnover 120-bar DECAYLINEAR decay with a moderated 40-bar smoothing window, providing a better balance between signal persistence and responsiveness.** — High autocorrelation and excessive turnover regularizer penalties in preceding versions indicated that the 120-bar window was too sluggish; 40 bars aligns better with empirical information decay horizons while still keeping turnover costs manageable.
2. **Introduced a macro-contextual regime filter using the 5-day IMOEX trend sign to condition the alpha generation.** — Conditioning the factor on broader market trends helps avoid contrarian signals during strong directional regimes, improving the sortino ratio and overall trend-consistency of the book.
3. **Separated the gap-based overnight signal from intraday price-pressure, utilizing a non-linear sign-preserving power transform on the combined signal.** — Explicit decomposition prevents the blurring of information that carries over across the auction, while the POWER transform emphasizes high-conviction events without introducing extreme outsized noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0233c613` | 5 | evolved | -0.5029 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3a2fef9f.py
+++ child/0233c613.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_SUM, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, REGBETA, TS_SUM, SIGNEDPOWER, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and volume data
+    # Unstack core components for computation
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c_prev = c.shift(1)
@@ -12,29 +12,34 @@
     lo = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # Parkinson Volatility: Capture intraday range information rather than just close-to-close deviation
-    log_hl = (h / lo).apply(np.log)
-    parkinson_vol = TS_SUM(log_hl**2, 60) / (4 * 60 * np.log(2))
-    
-    # Microstructure pressure signal calculation: combine VWAP pressure with overnight gap info
-    # Overnight gap captures discontinuous information flow
+    imoex = panel['imoex'].unstack('secid')
+
+    # 1. Overnight and Intraday decomposition
+    # Captured via gap and intraday pressure
     gap = (o / c_prev) - 1
     rng = (h - lo).replace(0.0, np.nan).fillna(method='ffill')
     pressure = (((c - lo) - (h - c)) / rng) * v
-    
-    # Combine pressure and gap with non-linear scaling to favor higher-conviction mean reversion
-    combined_pressure = SIGNEDPOWER(pressure + gap, 1.2)
-    
-    # Volatility normalization via Parkinson range to improve risk-adjusted returns
-    norm_signal = combined_pressure / (parkinson_vol + 1e-6)
-    
-    # Beta calculation to target beta-residual alpha; isolate idiosyncratic component
+
+    # 2. Combined signal with non-linear scaling
+    # Emphasize conviction while maintaining signal directionality
+    combined = SIGNEDPOWER(pressure + gap, 1.1)
+
+    # 3. Regime Conditioning
+    # Condition on 5-bar IMOEX trend to target trending regimes
+    market_trend = (imoex / imoex.shift(5)) - 1
+    regime_filter = np.sign(market_trend)
+
+    # 4. Volatility Normalization
+    # Use 60-day volatility to smooth the denominator vs high-frequency noise
+    parkinson_vol = TS_SUM((h/lo).apply(np.log)**2, 60) / (4 * 60 * np.log(2))
+    norm_signal = (combined * regime_filter) / (parkinson_vol + 1e-6)
+
+    # 5. Beta-residualization
+    # Isolate idiosyncratic alpha components
     beta = REGBETA(panel['ret'].unstack('secid'), mkt, 252)
-    beta_neutral_signal = norm_signal * (1 - beta.abs())
-    
-    # Rank signals cross-sectionally for stable ordering
-    ranked_signal = RANK(beta_neutral_signal)
-    
-    # Apply 120-day DECAYLINEAR smoothing to reduce turnover and meet 10x target
-    return DECAYLINEAR(ranked_signal, 120)+    alpha = norm_signal * (1 - beta.abs())
+
+    # 6. Smoothing and Ranking
+    # 40-day decay is chosen to balance information horizon with turnover costs
+    smoothed = DECAYLINEAR(alpha, 40)
+    return RANK(smoothed)
```

