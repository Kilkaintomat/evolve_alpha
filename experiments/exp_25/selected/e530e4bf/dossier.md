# Фактор `e530e4bf` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: Prices for technicals, Value for Liquidity, USDRUB for macro regime
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Overnight gap component to capture structural overnight sentiment
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    gap_score = RANK(gap)

    # 2. Standardized Amihud-inspired illiquidity penalty
    # Standardizing across cross-section prevents outliers from dominating
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = ZSCORE(illiquidity)
    
    # 3. Price momentum conditioned on abnormal volume
    # Capture persistence while scaling by liquidity to avoid trapping the book
    adv60 = TS_MEAN(v, 60)
    abn_vol = v / (adv60 + 1e-9)
    price_mom = RANK(c / c.shift(20) - 1.0)
    signal = price_mom * RANK(abn_vol)
    
    # 4. Macro regime conditioning
    # Use directional USDRUB trend for dynamic regime identification
    macro_regime = RANK(DELTA(usdrub, 20))
    
    # 5. Final alpha integration and turnover control
    # Shortened decay window (10) improves responsiveness to microstructure shifts
    raw_alpha = (signal + gap_score) * (1.0 - 0.3 * RANK(liquidity_score)) * macro_regime
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 6. Cross-sectional ranking ensures stable long-only selection
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3466 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1916 | она же до штрафа за оборот |
| `rank_ic` | +0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1617 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1494 | RankICIR на окне допуска |
| `sharpe_val` | +0.8023 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0664 | Calmar там же |
| `mdd_val` | +0.3059 | максимальная просадка там же |
| `b2_sharpe` | +1.6757 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2837 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0854 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.9922 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9540 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9516 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f7a1ba87`; explore=`cd4c1b68`; inspirations=`975c4f25`, `d59bed17`

## Why this mutation
I addressed the excessive persistence by shortening the smoothing window and introduced a more dynamic regime indicator based on USDRUB trends rather than static correlation. These changes aim to balance signal responsiveness with turnover control while better capturing macro-regime interactions.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (autocorr 0.997). The current DECAYLINEAR(60) is too slow. Reduce the decay window to 5-10 bars to capture short-term microstructure shifts and improve turnover efficiency.
- [policy_bias][harmful][high]: The macro_sensitivity (CORR(ret, usdrub, 30)) is static and poorly correlated with forward performance. Replace this with a dynamic regime indicator using the trend of USDRUB (e.g., DELTA(USDRUB, 20)).
- [threshold_tuning][beneficial][medium]: Amihud-inspired illiquidity (h-l)/value is highly noisy. Standardize this metric across the cross-section using ZSCORE before ranking to prevent outliers from dominating the weight allocation.

## Concrete changes from the parent
1. **Reduced smoothing window and replaced static correlation with a directional trend regime indicator; specifically changed DECAYLINEAR window from 60 to 10 and switched macro_sensitivity from 30-day CORR to 20-day DELTA of USDRUB.** — High persistence metrics and poor regime-correlation suggest the old model was too slow and static. Shortening the window improves reactivity, while using a price trend directly (DELTA) provides a clearer signal for macro-regime shifts.
2. **Standardized the illiquidity penalty using cross-sectional ZSCORE to mitigate outlier dominance.** — Original illiquidity measures (h-l)/value are prone to extreme outliers in low-volume names. Applying ZSCORE ensures the penalty is relative to the current cross-sectional distribution, creating a more robust signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e530e4bf` | 13 | evolved | -2.3466 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f7a1ba87` | 11 | evolved | +1.6621 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b35d0c0c` | 9 | evolved | +1.3281 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `29172755` | 1 | seed | -0.6621 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f7a1ba87.py
+++ child/e530e4bf.py
@@ -1,38 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE, DELTA
+from helper import RANK, DECAYLINEAR, TS_MEAN, DELTA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for cross-section
+    # Extract core inputs: Prices for technicals, Value for Liquidity, USDRUB for macro regime
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Overnight gap component to capture structural overnight sentiment
+    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
+    gap_score = RANK(gap)
 
-    # 1. Improved Amihud-like Liquidity/Microstructure Signal
-    # Using ZSCORE on volume denominator reduces sensitivity to outliers
-    price_range = (h - l) / (c + 1e-9)
-    vol_z = ZSCORE(v)
-    liquidity_pressure = price_range / (vol_z + 3.0) 
+    # 2. Standardized Amihud-inspired illiquidity penalty
+    # Standardizing across cross-section prevents outliers from dominating
+    illiquidity = (h - l) / (val + 1e-9)
+    liquidity_score = ZSCORE(illiquidity)
     
-    # 2. Macro Trend Conditioning
-    # Quantify sensitivity to USDRUB regime using rolling correlation
-    macro_beta = TS_CORR(ret, usdrub, 60)
-
-    # 3. Short-term Reversal component to capture liquidity exhaustion
-    # Adding mean-reversion capture helps boost persistent low IC
-    reversal = -DELTA(ret, 5)
-
-    # 4. Factor Construction using additive Z-score arithmetic
-    # Additive combination ensures robust cross-sectional behavior
-    raw_alpha = ZSCORE(liquidity_pressure) + ZSCORE(macro_beta) * 0.5 + ZSCORE(reversal) * 0.5
-
-    # 5. Smoothing for Turnover Control
-    # 25-bar window improves responsiveness compared to 60-bar
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 25)
-
-    # Final cross-sectional output normalized to ranks
+    # 3. Price momentum conditioned on abnormal volume
+    # Capture persistence while scaling by liquidity to avoid trapping the book
+    adv60 = TS_MEAN(v, 60)
+    abn_vol = v / (adv60 + 1e-9)
+    price_mom = RANK(c / c.shift(20) - 1.0)
+    signal = price_mom * RANK(abn_vol)
+    
+    # 4. Macro regime conditioning
+    # Use directional USDRUB trend for dynamic regime identification
+    macro_regime = RANK(DELTA(usdrub, 20))
+    
+    # 5. Final alpha integration and turnover control
+    # Shortened decay window (10) improves responsiveness to microstructure shifts
+    raw_alpha = (signal + gap_score) * (1.0 - 0.3 * RANK(liquidity_score)) * macro_regime
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
+    
+    # 6. Cross-sectional ranking ensures stable long-only selection
     return RANK(smoothed_alpha)
```

