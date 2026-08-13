# Фактор `3e11f3ab` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Overnight Gap: Capture overnight price discovery inefficiency
    # This is a direct source of microstructure alpha not captured by intraday volume
    gap = (open_p / prev_close) - 1

    # 2. Parkinson Range Volatility (10-bar):
    # Captures intraday volatility extremes; use to gate the gap signal
    # Parkinson range is a more efficient estimator of vol than standard deviation
    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
    vol_gate = parkinson_vol.rolling(10).mean()
    
    # 3. Inverse Volatility Scaling:
    # Penalize high-volatility regimes where signals are noisy
    # 1e-9 added for numerical stability
    quality_factor = 1.0 / (vol_gate + 1e-9)

    # 4. Interaction-based Composite:
    # Multiply the overnight gap by the quality score to prioritize stable regimes
    # No DECAYLINEAR to avoid damping the short-term signal response
    raw_signal = RANK(gap) * RANK(quality_factor)

    # 5. Final Cross-Sectional ZSCORE:
    # Standardize the output for the beta-neutral book projection engine
    return ZSCORE(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.6212 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.1153 | она же до штрафа за оборот |
| `rank_ic` | +0.0140 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4682 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0052 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2514 | RankICIR на окне допуска |
| `sharpe_val` | +1.0088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3539 | Calmar там же |
| `mdd_val` | +0.2517 | максимальная просадка там же |
| `b2_sharpe` | +1.0827 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1967 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1362 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +202.3539 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4712 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9983 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0871ee5e`; explore=`01d282c5`; inspirations=`e466e03f`, `16cc6f46`

## Why this mutation
The current factor suffers from extreme inertia and poor predictability (RankIC near zero). I am replacing the additive composite with an interaction of overnight gap and volatility-adjusted intraday price drift, using Parkinson Range Volatility as a volatility gate to avoid high-noise periods.

## Insights used
- strategy_mutation[harmful][high]: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- mechanism_shift[harmful][high]: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.
- strategy_mutation[fragile][medium]: The factor relies on raw return-volume correlation which is heavily mined; shift towards path-quality metrics like Parkinson range volatility or high-low spread-based Amihud to better capture microstructure frictions.

## Concrete changes from the parent
1. **Replaced the additive composite of flow/liquidity indicators with an interaction-based signal: Overnight Gap modulated by Inverse Parkinson Range Volatility.** — Previous additive models were too generic and noisy; interacting the gap signal with a volatility-quality metric targets the microstructure regime directly, which is more robust to regime shifts.
2. **Removed DECAYLINEAR smoothing in favor of raw signal construction.** — High persistence (autocorr ~0.99) and the 1.0 IC decay horizon indicate the alpha is purely short-term; removing the smoothing allows the factor to catch ephemeral microstructure alpha before it decays.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3e11f3ab` | 30 | evolved | -4.6212 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0871ee5e` | 28 | evolved | -1.5608 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b304dd98` | 27 | evolved | -1.5831 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3936fa58` | 26 | evolved | +1.6455 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3fd93053` | 11 | evolved | -1.3483 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0871ee5e.py
+++ child/3e11f3ab.py
@@ -1,37 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, CORR
+from helper import RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core primitives for processing
+    # Extract pricing primitives
     close = panel['close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    prev_close = close.shift(1)
 
-    # 1. Microstructure: Intraday price pressure relative to institutional VWAP
-    # Measures institutional execution imbalances which often revert
-    pressure = (close - vwap) / (close + 1e-9)
+    # 1. Overnight Gap: Capture overnight price discovery inefficiency
+    # This is a direct source of microstructure alpha not captured by intraday volume
+    gap = (open_p / prev_close) - 1
 
-    # 2. Flow Signal: Persistent volume-price interaction
-    # Captures institutional accumulation/distribution phases via 20-bar correlation
-    flow = CORR(ret, val, 20)
+    # 2. Parkinson Range Volatility (10-bar):
+    # Captures intraday volatility extremes; use to gate the gap signal
+    # Parkinson range is a more efficient estimator of vol than standard deviation
+    parkinson_vol = np.sqrt(np.log(high / low)**2 / (4 * np.log(2)))
+    vol_gate = parkinson_vol.rolling(10).mean()
+    
+    # 3. Inverse Volatility Scaling:
+    # Penalize high-volatility regimes where signals are noisy
+    # 1e-9 added for numerical stability
+    quality_factor = 1.0 / (vol_gate + 1e-9)
 
-    # 3. Macro Regime Filter: Sign of USDRUB trend (60-bar)
-    # Conditioning alpha on the FX trend improves sign persistence in diverse regimes
-    # Using .shift(1) to ensure macro context is past-only
-    usdrub_trend = np.sign(usdrub - usdrub.shift(60))
+    # 4. Interaction-based Composite:
+    # Multiply the overnight gap by the quality score to prioritize stable regimes
+    # No DECAYLINEAR to avoid damping the short-term signal response
+    raw_signal = RANK(gap) * RANK(quality_factor)
 
-    # 4. Composite Construction
-    # Combined signal filtered by macro context for directional stability
-    raw_signal = (pressure + flow) * usdrub_trend
-
-    # 5. Temporal Smoothing (DECAYLINEAR)
-    # Smoothed over 40 bars to lower signal turnover and align with T+1 execution
-    smoothed = DECAYLINEAR(raw_signal, 40)
-
-    # 6. Cross-sectional Normalization
-    # Standardizes values for the beta-neutral book construction and prevents outliers
-    return ZSCORE(RANK(smoothed))+    # 5. Final Cross-Sectional ZSCORE:
+    # Standardize the output for the beta-neutral book projection engine
+    return ZSCORE(raw_signal)
```

