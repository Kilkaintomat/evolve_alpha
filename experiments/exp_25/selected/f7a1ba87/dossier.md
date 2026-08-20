# Фактор `f7a1ba87` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Amihud-like Liquidity/Microstructure Signal
    # Using ZSCORE on volume denominator reduces sensitivity to outliers
    price_range = (h - l) / (c + 1e-9)
    vol_z = ZSCORE(v)
    liquidity_pressure = price_range / (vol_z + 3.0) 
    
    # 2. Macro Trend Conditioning
    # Quantify sensitivity to USDRUB regime using rolling correlation
    macro_beta = TS_CORR(ret, usdrub, 60)

    # 3. Short-term Reversal component to capture liquidity exhaustion
    # Adding mean-reversion capture helps boost persistent low IC
    reversal = -DELTA(ret, 5)

    # 4. Factor Construction using additive Z-score arithmetic
    # Additive combination ensures robust cross-sectional behavior
    raw_alpha = ZSCORE(liquidity_pressure) + ZSCORE(macro_beta) * 0.5 + ZSCORE(reversal) * 0.5

    # 5. Smoothing for Turnover Control
    # 25-bar window improves responsiveness compared to 60-bar
    smoothed_alpha = DECAYLINEAR(raw_alpha, 25)

    # Final cross-sectional output normalized to ranks
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6621 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7247 | она же до штрафа за оборот |
| `rank_ic` | -0.0125 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.5163 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1853 | RankICIR на окне допуска |
| `sharpe_val` | +0.1350 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3143 | Calmar там же |
| `mdd_val` | +0.4517 | максимальная просадка там же |
| `b2_sharpe` | -0.6086 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0991 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1044 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.0525 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9913 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b35d0c0c`; explore=`c15cc58a`; inspirations=`0546b62d`, `e44ff79b`

## Why this mutation
I am introducing a non-linear interaction between liquidity pressure and USDRUB momentum to address the low rank_ic observed in the current parent. By incorporating a short-term reversal component and Z-score normalization for the volume denominator, I aim to stabilize the signal and improve information capture while maintaining a manageable turnover profile.

## Insights used
- [strategy_mutation][beneficial][high]: The current alpha uses a multiplicative rank combination (RANK(liquidity) * RANK(macro)). This interaction is sensitive to sign flips. Consider using Z-score arithmetic or a non-linear combination to improve IC stability.
- [strategy_mutation][beneficial][medium]: Adding a short-term reversal component (e.g., 5-day return delta) to the liquidity proxy can improve the low rank_ic (0.0073).
- [policy_optimization][rigid][high]: The 60-bar DECAYLINEAR smoothing results in an autocorr of 0.999. While this minimizes turnover costs, it drastically limits signal responsiveness. Reduce the window to 20-30 bars to increase alpha capture.

## Concrete changes from the parent
1. **Replaced multiplicative ranking with additive Z-score combination and integrated a 5-day return reversal component.** — Multiplicative rank combinations are prone to sign-flip sensitivity; additive Z-score combinations provide more stable signals. Integrating a short-term reversal component captures mean-reversion dynamics that were previously ignored.
2. **Reduced smoothing window from 60 to 25 bars.** — A 60-bar window induced excessive signal lag (autocorr 0.999). A 25-bar window balances responsiveness (alpha capture) and cost (turnover penalty).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7a1ba87` | 11 | evolved | +1.6621 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b35d0c0c` | 9 | evolved | +1.3281 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `29172755` | 1 | seed | -0.6621 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b35d0c0c.py
+++ child/f7a1ba87.py
@@ -1,32 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, DECAYLINEAR, TS_MEAN, CORR
+import numpy as np
+from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core pricing and volume metrics for microstructure analysis
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    # Unstack primitives for cross-section
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Improved Amihud-like Liquidity/Microstructure Signal
+    # Using ZSCORE on volume denominator reduces sensitivity to outliers
+    price_range = (h - l) / (c + 1e-9)
+    vol_z = ZSCORE(v)
+    liquidity_pressure = price_range / (vol_z + 3.0) 
     
-    # 1. Price-VWAP divergence: Captures liquidity exhaustion as price moves away from the daily average.
-    # Using a simple divergence filter allows for mean-reversion signals in liquid names.
-    pressure = (close / (vwap + 1e-9)) - 1.0
-    
-    # 2. Abnormal volume: Detects shifts in institutional liquidity flow.
-    # Normalization against 60-day mean reduces sensitivity to transient spikes.
-    adv60 = TS_MEAN(volume, 60)
-    abn_vol = volume / (adv60 + 1e-9)
-    
-    # 3. Volume-Price Conviction: Uses returns-volume correlation to validate trend strength.
-    # This helps filter out noise-induced pressure signals.
-    conviction = CORR(RANK(ret), RANK(volume), 20)
-    
-    # 4. Integrate signals using a 60-day decay to enforce persistence.
-    # The longer horizon (60 days) is aimed at reducing signal churn and turnover costs.
-    raw_alpha = (pressure * abn_vol * conviction)
-    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
-    
-    # 5. Final output as cross-sectional rank preserves relative positioning
-    # without requiring rigid scaling parameters that often introduce artifacts.
+    # 2. Macro Trend Conditioning
+    # Quantify sensitivity to USDRUB regime using rolling correlation
+    macro_beta = TS_CORR(ret, usdrub, 60)
+
+    # 3. Short-term Reversal component to capture liquidity exhaustion
+    # Adding mean-reversion capture helps boost persistent low IC
+    reversal = -DELTA(ret, 5)
+
+    # 4. Factor Construction using additive Z-score arithmetic
+    # Additive combination ensures robust cross-sectional behavior
+    raw_alpha = ZSCORE(liquidity_pressure) + ZSCORE(macro_beta) * 0.5 + ZSCORE(reversal) * 0.5
+
+    # 5. Smoothing for Turnover Control
+    # 25-bar window improves responsiveness compared to 60-bar
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 25)
+
+    # Final cross-sectional output normalized to ranks
     return RANK(smoothed_alpha)
```

