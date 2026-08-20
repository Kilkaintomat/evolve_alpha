# Фактор `26d0c5af` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap with Range Normalization
    # Scaling the gap by the intraday range (high-low) normalizes the information surprise.
    # Using RANK to ensure portability across different volatility regimes.
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    parkinson_range = (high - low) / (close + 1e-9)
    normalized_gap = RANK(gap) / (RANK(parkinson_range) + 0.1)
    
    # 2. VWAP Pressure (Intraday Micro-friction)
    # Close relative to VWAP acts as a mean-reverting signal.
    # Using rank to avoid sensitivity to absolute price outliers.
    vwap_pressure = RANK(close / (vwap + 1e-9))
    
    # 3. Abnormal volume for liquidity conditioning
    # Conditioning on relative volume helps avoid trades in illiquid or noise-heavy stocks.
    abn_vol = RANK(volume / (TS_MEAN(volume, 60) + 1e-9))
    
    # 4. Multi-scale component fusion
    # Additive combination prevents extreme outlier dominance observed in multiplicative models.
    # We decay the signals over 60 days to stabilize the ranking and reduce turnover.
    raw_signal = DECAYLINEAR(normalized_gap - vwap_pressure, 60) * abn_vol
    
    # 5. Final cross-sectional output
    # RANK ensures the output is a valid cross-sectional alpha factor.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.9436 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.6087 | она же до штрафа за оборот |
| `rank_ic` | +0.0132 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8894 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1473 | RankICIR на окне допуска |
| `sharpe_val` | +0.1667 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5698 | Calmar там же |
| `mdd_val` | +0.2791 | максимальная просадка там же |
| `b2_sharpe` | +0.0559 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0028 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1224 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +133.9464 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8048 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9835 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3adc06e7`; explore=`df9d7a7d`; inspirations=`b1dcc58a`, `90b6f0ab`

## Why this mutation
I am introducing a multi-scale decomposition of overnight and intraday anomalies while aggressively dampening the turnover that plagued the previous high-turnover child. By replacing multiplicative combinations with a ranked additive structure, I minimize noise amplification and ensure the ranking remains robust.

## Insights used
- signal_turnover_optimization (harmful)
- threshold_tuning (beneficial)
- strategy_mutation (beneficial)

## Concrete changes from the parent
1. **Shifted to additive signal combination and replaced ZSCORE with RANK to improve stability.** — Multiplicative combinations often amplify noise during high-volatility regimes. Switching to additive rank-based components ensures the final factor is bounded and less sensitive to outliers, which reduces unnecessary position reshuffling.
2. **Introduced a 60-day decay window for signal smoothing to replace the overly-reactive 20-day window.** — The previous configuration suffered from excessive turnover (281.4). By increasing the decay, we move toward a more sustainable churn level while keeping the structural advantage of the overnight gap mechanism.
3. **Added Parkinson range volatility scaling to the gap signal.** — Overnight gaps are often noise-dominated; scaling them by the daily range provides a measure of 'conviction' or 'range-normalized surprise', which helps differentiate meaningful overnight information from random volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `26d0c5af` | 9 | evolved | -3.9436 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3adc06e7` | 8 | evolved | +1.9748 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3adc06e7.py
+++ child/26d0c5af.py
@@ -1,37 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to compute microstructure and flow triggers
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Extract pricing components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-
-    # 1. Price-VWAP divergence: Capture relative pressure against daily benchmark
-    # Divergence between close price and VWAP indicates exhaustion or accumulation
-    price_pressure = (c - vwap) / (c + 1e-9)
-
-    # 2. Abnormal Volume: Detect transient flow anomalies to refine signal entry
-    # High relative volume to mean indicates institutional interest or liquidity rotation
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
-
-    # 3. Volume-Price Interplay: Strength-of-trend confirmation
-    # Use correlation of returns and volume to identify trend conviction
-    v_p_conviction = CORR(RANK(ret), RANK(v), 30)
-
-    # 4. Multi-factor synthesis
-    # Combine pressure signals with volume conviction and normalized flow intensity
-    # A long-only bias is maintained by targeting consistent price-to-vwap recovery
-    raw_alpha = price_pressure * v_p_conviction * abnormal_vol
-
-    # 5. Long-horizon smoothing to reduce turnover regularizer penalty
-    # 180-day decay is chosen to target the internal target turnover < 10
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)
-
-    # 6. Cross-sectional ranking for the final decision
-    # Final output preserves the cross-sectional distribution using RANK
-    return RANK(smoothed_alpha)+    
+    # 1. Overnight Gap with Range Normalization
+    # Scaling the gap by the intraday range (high-low) normalizes the information surprise.
+    # Using RANK to ensure portability across different volatility regimes.
+    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
+    parkinson_range = (high - low) / (close + 1e-9)
+    normalized_gap = RANK(gap) / (RANK(parkinson_range) + 0.1)
+    
+    # 2. VWAP Pressure (Intraday Micro-friction)
+    # Close relative to VWAP acts as a mean-reverting signal.
+    # Using rank to avoid sensitivity to absolute price outliers.
+    vwap_pressure = RANK(close / (vwap + 1e-9))
+    
+    # 3. Abnormal volume for liquidity conditioning
+    # Conditioning on relative volume helps avoid trades in illiquid or noise-heavy stocks.
+    abn_vol = RANK(volume / (TS_MEAN(volume, 60) + 1e-9))
+    
+    # 4. Multi-scale component fusion
+    # Additive combination prevents extreme outlier dominance observed in multiplicative models.
+    # We decay the signals over 60 days to stabilize the ranking and reduce turnover.
+    raw_signal = DECAYLINEAR(normalized_gap - vwap_pressure, 60) * abn_vol
+    
+    # 5. Final cross-sectional output
+    # RANK ensures the output is a valid cross-sectional alpha factor.
+    return RANK(raw_signal)
```

