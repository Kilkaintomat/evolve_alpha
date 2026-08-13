# Фактор `573354cd` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Overnight Gap with Parkinson-range volatility adjustment
    # Normalizing with range-based volatility helps compare gap significance across regime shifts
    range_vol = (high - low) / (close + 1e-9)
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_normalized = gap / (TS_MEAN(range_vol, 40) + 1e-9)

    # 2. VWAP divergence filtered by abnormal volume
    # Multiplicative filter: only trust divergence if supported by volume deviation
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    vwap_divergence = ((close - vwap) / (vwap + 1e-9)) * abn_vol

    # 3. Apply decay to components separately using 35-day window
    # 35 matches the observed IC decay horizon to minimize signal diffusion
    gap_signal = DECAYLINEAR(gap_normalized, 35)
    pressure_signal = DECAYLINEAR(vwap_divergence, 35)

    # 4. Integrate components using additive rank to ensure robustness
    # Rank summation protects against idiosyncratic outliers dominating the cross-section
    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)

    # 5. Return the cross-sectional rank of the combined signal
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2955 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4478 | она же до штрафа за оборот |
| `rank_ic` | +0.0149 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7090 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1609 | RankICIR на окне допуска |
| `sharpe_val` | +0.7586 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8338 | Calmar там же |
| `mdd_val` | +0.3740 | максимальная просадка там же |
| `b2_sharpe` | +2.2033 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3410 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0643 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.9169 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9364 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9904 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0bd4c3e5`; explore=`0546b62d`; inspirations=`b35d0c0c`, `37d047de`

## Why this mutation
I am merging the structural robustness of additive rank signals with a multiplicative abnormal volume filter to improve the signal-to-noise ratio. By aligning the decay windows with the observed information horizon, I aim to reduce unnecessary turnover while maintaining momentum-reversal effectiveness.

## Insights used
- Factor displays high autocorrelation (0.924) and high turnover (69.8), suggesting redundant churn. Current mechanism blends two signals (gap, vwap) additively; shift to multiplicative or conditional logic to improve ICIR.
- Current price-volume signal (VWAP divergence) is basic. Introduce an abnormal volume component (e.g., volume/TS_MEAN(volume, 60)) to filter divergence, improving the signal-to-noise ratio.

## Concrete changes from the parent
1. **Implemented a multiplicative abnormal volume filter for the VWAP divergence signal.** — By scaling the micro-friction signal by relative trading activity, the alpha focuses on high-conviction institutional moves rather than transient low-volume noise, reducing signal churn.
2. **Aligned decay horizons to the 35-day observed IC decay horizon.** — Shortening the decay from 60 days to a more adaptive window improves the signal's responsiveness to recent microstructure shifts, helping to stabilize the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `573354cd` | 10 | evolved | +2.2955 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0bd4c3e5` | 9 | evolved | -1.2107 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0bd4c3e5.py
+++ child/573354cd.py
@@ -1,36 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Extract pricing components for microstructure analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Capture overnight information (Gap) with non-linear tail amplification
-    # SIGNEDPOWER amplifies extreme gap moves to signal stronger reversal potential
+
+    # 1. Overnight Gap with Parkinson-range volatility adjustment
+    # Normalizing with range-based volatility helps compare gap significance across regime shifts
+    range_vol = (high - low) / (close + 1e-9)
     gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
-    gap_ranked = SIGNEDPOWER(RANK(gap), 2.0)
-    
-    # 2. Abnormal volume calculation to condition on liquidity
-    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
-    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
-    
-    # 3. Execution pressure from VWAP-close divergence
-    # Captures transient micro-friction; deviation from VWAP as a reversal indicator
-    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
-    
-    # 4. Construct signals using longer 60-bar decay-weighted windows
-    # Lengthening decay to 60 bars stabilizes the factor and reduces turnover costs
-    # Decoupling components: use separate decay scales for gap-flow and price-pressure
-    gap_signal = DECAYLINEAR(CORR(gap_ranked, RANK(abn_vol), 60), 60)
-    pressure_signal = RANK(vwap_pressure)
-    
-    # 5. Integrate components for reversal exploitation with weighted influence
-    # Combining the decoupled signals into the final alpha score
-    raw_factor = gap_signal - (0.5 * pressure_signal)
-    
-    # 6. Final cross-sectional normalization ensures stability and market neutrality
-    return ZSCORE(raw_factor)+    gap_normalized = gap / (TS_MEAN(range_vol, 40) + 1e-9)
+
+    # 2. VWAP divergence filtered by abnormal volume
+    # Multiplicative filter: only trust divergence if supported by volume deviation
+    adv60 = TS_MEAN(volume, 60)
+    abn_vol = volume / (adv60 + 1e-9)
+    vwap_divergence = ((close - vwap) / (vwap + 1e-9)) * abn_vol
+
+    # 3. Apply decay to components separately using 35-day window
+    # 35 matches the observed IC decay horizon to minimize signal diffusion
+    gap_signal = DECAYLINEAR(gap_normalized, 35)
+    pressure_signal = DECAYLINEAR(vwap_divergence, 35)
+
+    # 4. Integrate components using additive rank to ensure robustness
+    # Rank summation protects against idiosyncratic outliers dominating the cross-section
+    raw_alpha = RANK(gap_signal) + RANK(pressure_signal)
+
+    # 5. Return the cross-sectional rank of the combined signal
+    return RANK(raw_alpha)
```

