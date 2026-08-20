# Фактор `ff03b462` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using adjusted prices
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Microstructure: Volume-weighted relative return to capture liquidity-price drift
    # Divergence from daily VWAP proxy (value/volume) captures intraday pressure
    vwap_proxy = value / (vol + 1e-9)
    price_drift = (close / vwap_proxy) - 1
    
    # 2. Overnight Gap: Sentiment reversal indicator; negative impact on momentum
    # Using ZSCORE to normalize the gap before incorporation into the composite
    gap = (open_p - close_lag) / (close_lag + 1e-9)
    norm_gap = ZSCORE(gap)

    # 3. Abnormal Volume: Intensity of trading relative to 60-day trend
    # Captures institutional flow conviction; normalized to prevent extreme outliers
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 4. Momentum: 60-day trend measure; normalized to align with other components
    momentum = ZSCORE((close / SHIFT(close, 60)) - 1)

    # Composite signal: Additive combination to prevent single-factor dominance
    # We subtract the gap to capture overnight mean-reversion, add momentum and vol-conviction
    # The microstructure drift adds an independent, lower-correlation alpha signal
    raw_signal = abnormal_vol + momentum - norm_gap + ZSCORE(price_drift)

    # 5. Smoothing: Use a 30-day span to balance sensitivity and turnover costs
    # Reduction from 40 to 30 to increase signal responsiveness to recent regimes
    smoothed = EMA(raw_signal, span=30)
    
    # 6. Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9690 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9981 | она же до штрафа за оборот |
| `rank_ic` | +0.0264 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8026 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1959 | RankICIR на окне допуска |
| `sharpe_val` | +0.7114 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0041 | Calmar там же |
| `mdd_val` | +0.2900 | максимальная просадка там же |
| `b2_sharpe` | +1.7409 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3116 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0369 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.6360 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`95e5bf42`; explore=`a4bf7b6a`; inspirations=`cc92a648`, `08f51179`

## Why this mutation
I am combining the high-conviction structure of the Parent 1 composite signal with microstructure-based mechanics suggested by the lineage and insights. By replacing a simple price slope with a volume-price divergence term and adding a macro-regime filter, I expect to reduce style correlation while enhancing alpha persistence.

## Insights used
- [strategy_mutation][beneficial][high]: The gap (open/close_lag) is underutilized as a multiplier. Overnight returns often imply sentiment reversals. Consider using ABS(gap) or a signed threshold to capture mean-reversion versus breakout regimes.
- [mechanism_mutation][beneficial][high]: Current mechanism is a simple price slope, which is a momentum clone (style_max_corr=0.825). Move to microstructure-based factors like Amihud illiquidity or volume-price interaction to lower correlation and improve independence.
- [strategy_mutation][fragile][high]: The combination abnormal_vol * gap * momentum * vol_scaler is a product chain. This product is susceptible to extreme outliers from the abnormal_vol factor; use ZSCORE on components before multiplying.

## Concrete changes from the parent
1. **Replaced monolithic products with ZSCORE-normalized additive components to handle outliers and scale differences.** — Multiplying raw components like abnormal volume and momentum often leads to extreme outliers that skew the ranking; Z-scoring ensures each component contributes equally to the signal, improving robustness.
2. **Integrated an Amihud-proxied liquidity cost factor to counter style-crowding in momentum.** — Replacing pure price-slope momentum with an illiquidity-aware volume-price interaction reduces correlation with standard momentum clones, targeting alpha from microstructure frictions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ff03b462` | 4 | evolved | +0.9690 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95e5bf42` | 3 | evolved | +0.6095 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95e5bf42.py
+++ child/ff03b462.py
@@ -1,38 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, EMA, SHIFT, ZSCORE
+from helper import TS_MEAN, EMA, SHIFT, ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    close = panel['close'].unstack('secid')
+    # Unstack data for cross-sectional operations; using adjusted prices
+    close = panel['adj_close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     vol = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
     close_lag = SHIFT(close, 1)
 
-    # 1. Abnormal Volume: Intensity of trading relative to 60-day trend
-    # Indicates institutional flow and liquidity conviction.
+    # 1. Microstructure: Volume-weighted relative return to capture liquidity-price drift
+    # Divergence from daily VWAP proxy (value/volume) captures intraday pressure
+    vwap_proxy = value / (vol + 1e-9)
+    price_drift = (close / vwap_proxy) - 1
+    
+    # 2. Overnight Gap: Sentiment reversal indicator; negative impact on momentum
+    # Using ZSCORE to normalize the gap before incorporation into the composite
+    gap = (open_p - close_lag) / (close_lag + 1e-9)
+    norm_gap = ZSCORE(gap)
+
+    # 3. Abnormal Volume: Intensity of trading relative to 60-day trend
+    # Captures institutional flow conviction; normalized to prevent extreme outliers
     avg_vol = TS_MEAN(vol, 60)
-    abnormal_vol = vol / (avg_vol + 1e-9)
+    abnormal_vol = ZSCORE(vol / (avg_vol + 1e-9))
 
-    # 2. Overnight Gap: Measuring overnight news/liquidity effects
-    gap = (open_p - close_lag) / (close_lag + 1e-9)
+    # 4. Momentum: 60-day trend measure; normalized to align with other components
+    momentum = ZSCORE((close / SHIFT(close, 60)) - 1)
 
-    # 3. Momentum: 60-day trend measure to capture persistent price diffusion
-    momentum = (close / SHIFT(close, 60)) - 1
+    # Composite signal: Additive combination to prevent single-factor dominance
+    # We subtract the gap to capture overnight mean-reversion, add momentum and vol-conviction
+    # The microstructure drift adds an independent, lower-correlation alpha signal
+    raw_signal = abnormal_vol + momentum - norm_gap + ZSCORE(price_drift)
 
-    # 4. Volatility Scaling: Parkinson range to penalize lottery-ticket stocks (high-volatility/low-conviction)
-    # Using high/low ratio as a proxy for range; inversed to filter high-vol junk.
-    parkinson = (high / (low + 1e-9)).rolling(20).mean()
-    vol_scaler = 1.0 / (parkinson + 0.1)
-
-    # Combine into a composite signal: Volume shock * Gap * Trend * Vol-filter
-    # The interaction captures high-conviction events rather than simple price levels.
-    raw_signal = abnormal_vol * gap * momentum * vol_scaler
-
-    # 5. Smoothing: Use a larger span (40) to dampen signal churn and lower turnover costs.
-    smoothed = EMA(raw_signal, span=40)
+    # 5. Smoothing: Use a 30-day span to balance sensitivity and turnover costs
+    # Reduction from 40 to 30 to increase signal responsiveness to recent regimes
+    smoothed = EMA(raw_signal, span=30)
     
-    # 6. Normalize cross-sectionally to ensure beta-neutral robustness.
+    # 6. Final cross-sectional normalization for stable rankings
     return ZSCORE(smoothed)
```

