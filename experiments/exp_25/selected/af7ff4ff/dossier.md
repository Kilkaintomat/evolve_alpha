# Фактор `af7ff4ff` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives needed for microstructure and macro-context
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy: Use the log ratio of high/low as a liquidity measure
    # Higher spread indicates higher transaction costs/liquidity risk
    spread = np.log(h / (l + 1e-9))
    
    # 2. Smooth the spread over a long horizon to identify structural liquidity regimes
    # Expansion to 60 days improves stability over the previous 12-bar window
    avg_spread = EMA(spread, 60)

    # 3. Macro-trend conditioning: Calculate the local trend in USDRUB FX
    # FX movements often drive institutional flows on MOEX
    fx_trend = (fx - SHIFT(fx, 20)) / (SHIFT(fx, 20) + 1e-9)

    # 4. Synthesize alpha: Inverse liquidity-spread (lower spread = higher alpha) 
    # conditioned by the macro-regime trend
    # This captures a 'quality' alpha that favors liquid, macro-aligned stocks
    alpha = (1.0 / (avg_spread + 1e-9)) * fx_trend

    # 5. Decay-linear smoothing to enforce high rank autocorrelation (>0.9)
    # Reduces turnover significantly, addressing the high turnover regularizer penalty
    smoothed_alpha = DECAYLINEAR(alpha, 120)

    # 6. Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0123 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9923 | она же до штрафа за оборот |
| `rank_ic` | +0.0087 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1003 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1977 | RankICIR на окне допуска |
| `sharpe_val` | +0.1216 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3608 | Calmar там же |
| `mdd_val` | +0.4048 | максимальная просадка там же |
| `b2_sharpe` | -0.4941 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1095 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0117 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.9995 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9978 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6815 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2570b99c`; explore=`b1dcc58a`; inspirations=`3adc06e7`, `29172755`

## Why this mutation
The prior mechanism was overly sensitive and noisy, leading to high turnover and poor decay. By integrating exogenous macro-trends (USDRUB) and long-horizon price-range persistence (Corwin-Schultz spread proxy), we shift the mechanism toward structural anomalies and away from high-frequency noise, which should improve rank persistence and lower the turnover penalty.

## Insights used
- [strategy_mutation][harmful][high]: Current signal relies on a 6-bar correlation of rank-transformed price range and volume, causing high turnover (145.8) and poor IC decay (1.0). Mutation should switch to slower, decay-based mechanisms.
- [new_mechanism][beneficial][high]: Integrate liquidity-based metrics like Amihud or Corwin-Schultz spread estimates using high/low, as the current volume-price correlation signal yields negative RankIC (-0.0085).
- [policy_bias][beneficial][medium]: Factor autocorrelation (0.71) is too low for the provided turnover penalty. Introduce an EMA or decay-linear smoothing to force autocorrelation > 0.9 and reduce trading costs.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread proxy as a liquidity-risk factor, combined with macro-trend conditioning via USDRUB.** — Moving from high-frequency correlation to a structural liquidity measure (spread) makes the signal more robust to MOEX microstructure quirks and provides a structural reason for return differentials.
2. **Applied long-horizon DECAYLINEAR smoothing to the final alpha signal.** — Increasing the memory of the alpha signal forces the rank autocorrelation above 0.9, drastically reducing turnover costs and moving the signal out of the high-turnover noise regime.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `af7ff4ff` | 6 | evolved | -3.0123 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2570b99c.py
+++ child/af7ff4ff.py
@@ -1,33 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, ZSCORE, EMA
+from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstack primitives needed for microstructure and macro-context
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    prev_c = SHIFT(c, 1)
+    c = panel['close'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
 
-    # Calculate overnight gap (open/prev_close) vs intraday displacement (close/open)
-    # Overnight gaps capture microstructure information gaps often overlooked by daily momentum
-    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
-    intraday_ret = (c - o) / (o + 1e-9)
+    # 1. Corwin-Schultz spread proxy: Use the log ratio of high/low as a liquidity measure
+    # Higher spread indicates higher transaction costs/liquidity risk
+    spread = np.log(h / (l + 1e-9))
+    
+    # 2. Smooth the spread over a long horizon to identify structural liquidity regimes
+    # Expansion to 60 days improves stability over the previous 12-bar window
+    avg_spread = EMA(spread, 60)
 
-    # Use Parkinson range as volatility scalar to favor stable trends over noisy ones
-    # Parkinson range proxy: ln(H/L)^2
-    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9)
+    # 3. Macro-trend conditioning: Calculate the local trend in USDRUB FX
+    # FX movements often drive institutional flows on MOEX
+    fx_trend = (fx - SHIFT(fx, 20)) / (SHIFT(fx, 20) + 1e-9)
 
-    # Combine gap and momentum relative to volatility
-    # This interaction prioritizes trends with high conviction (price move) relative to intraday noise
-    signal = (overnight_gap + intraday_ret) / (parkinson + 1e-9)
+    # 4. Synthesize alpha: Inverse liquidity-spread (lower spread = higher alpha) 
+    # conditioned by the macro-regime trend
+    # This captures a 'quality' alpha that favors liquid, macro-aligned stocks
+    alpha = (1.0 / (avg_spread + 1e-9)) * fx_trend
 
-    # EMA(8) window is chosen to balance signal responsiveness with turnover costs
-    # A shorter window captures alpha faster, reducing the lag in the T+1 execution model
-    smoothed_signal = EMA(signal, 8)
+    # 5. Decay-linear smoothing to enforce high rank autocorrelation (>0.9)
+    # Reduces turnover significantly, addressing the high turnover regularizer penalty
+    smoothed_alpha = DECAYLINEAR(alpha, 120)
 
-    # Return cross-sectional ZSCORE to normalize the factor distribution
-    # This ensures the ranking is stable and respects cross-sectional constraints without liquidity bias
-    return ZSCORE(smoothed_signal)+    # 6. Final cross-sectional ranking to produce the alpha factor
+    return RANK(smoothed_alpha)
```

