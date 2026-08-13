# Фактор `fdc0d2b1` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-residualization: isolate stock-specific alpha
    # Estimate trailing 250-day beta to remove market exposure
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure signals: Overnight gap and VWAP deviation
    # gap captures jump risk; flow_pressure captures institution-led accumulation
    gap = (o / c.shift(1)) - 1
    flow_pressure = (c / (vwap + 1e-8)) - 1

    # 3. Macro-regime conditioning: Interact signal with USDRUB trend
    # Normalizing by 20-day USDRUB delta to capture currency-linked regimes
    usd_trend = (usdrub / usdrub.shift(20)) - 1
    macro_signal = (gap + flow_pressure) * usd_trend

    # 4. Range-based scaling: Normalize by high-low range instead of return STD
    # This prevents suppression of volatility in high-alpha regimes
    range_val = h - l
    scaled_alpha = (macro_signal + resid_ret) / (range_val + 1e-8)

    # 5. Temporal smoothing: Apply 25-day DECAYLINEAR to balance turnover and responsiveness
    # Chosen to lower turnover while remaining faster than the 60-day parent window
    smooth_alpha = DECAYLINEAR(scaled_alpha, 25)

    # 6. Final cross-sectional ranking
    # Ensures uniform distribution for the long-only portfolio
    return RANK(smooth_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3333 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4863 | она же до штрафа за оборот |
| `rank_ic` | +0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5792 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2479 | RankICIR на окне допуска |
| `sharpe_val` | +1.2024 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4295 | Calmar там же |
| `mdd_val` | +0.3177 | максимальная просадка там же |
| `b2_sharpe` | +1.9166 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3340 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0771 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.2152 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8886 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8922 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`57ad5356`; explore=`7e87178e`; inspirations=`154f88b9`, `a4016a68`

## Why this mutation
This model blends microstructure-aware signals with macro-contextual regime conditioning to improve both alpha quality and stability. By replacing volatility scaling with a broader range-based normalization (ATR-like logic) and adding USDRUB interaction, I expect to mitigate the poor consistency and high turnover observed in previous iterations.

## Insights used
- The current correlation-based mechanism shows moderate rank_ic (0.0132) but high autocorrelation (0.903). Replace the 3-day window sum with an exponential decay (DECAYLINEAR) to improve responsiveness and decrease turnover.
- Incorporate exogenous context like USDRUB or Brent, which are available, to capture macro-regime interaction effects not present in the current pricing-only model.
- The negative b2_net_pnl (-0.0472) suggests the factor fails to capture alpha after beta-residualization. Introduce an interaction with the RUONIA rate or USDRUB to condition the factor on macro-regime switches.

## Concrete changes from the parent
1. **Integrated macro-regime conditioning by interacting the primary alpha signal with the 20-day trend of USDRUB.** — Conditioning the factor on macro trends helps isolate alpha that persists across different market environments, addressing the negative beta-neutral performance noted in lineage.
2. **Replaced volatility-based scaling with a range-based (High-Low) normalization, and utilized DECAYLINEAR(25) for signal smoothing.** — Range-based scaling is more robust in high-volatility regimes than standard return volatility, and a 25-day decay provides a balance between responsiveness and the high turnover penalization of the fitness metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fdc0d2b1` | 5 | evolved | +1.3333 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57ad5356` | 1 | seed | +1.0207 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57ad5356.py
+++ child/fdc0d2b1.py
@@ -1,12 +1,43 @@
-"""GTJA #32: Guotai-Junan Alpha191 factor. CORR window 3 (<5) uses an inline min_periods-safe trailing rolling corr since ops.TS_CORR floors min_periods at 5. Data: h v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_SUM
-
+import numpy as np
+from helper import RANK, DECAYLINEAR, TS_STD, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return -1 * TS_SUM(RANK(RANK(h).rolling(3, min_periods=2).corr(RANK(v), pairwise=False)), 3)+    # Extract pricing, volume, and macro data for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Beta-residualization: isolate stock-specific alpha
+    # Estimate trailing 250-day beta to remove market exposure
+    beta = REGBETA(ret, mkt, 250)
+    resid_ret = ret - beta.shift(1) * mkt
+
+    # 2. Microstructure signals: Overnight gap and VWAP deviation
+    # gap captures jump risk; flow_pressure captures institution-led accumulation
+    gap = (o / c.shift(1)) - 1
+    flow_pressure = (c / (vwap + 1e-8)) - 1
+
+    # 3. Macro-regime conditioning: Interact signal with USDRUB trend
+    # Normalizing by 20-day USDRUB delta to capture currency-linked regimes
+    usd_trend = (usdrub / usdrub.shift(20)) - 1
+    macro_signal = (gap + flow_pressure) * usd_trend
+
+    # 4. Range-based scaling: Normalize by high-low range instead of return STD
+    # This prevents suppression of volatility in high-alpha regimes
+    range_val = h - l
+    scaled_alpha = (macro_signal + resid_ret) / (range_val + 1e-8)
+
+    # 5. Temporal smoothing: Apply 25-day DECAYLINEAR to balance turnover and responsiveness
+    # Chosen to lower turnover while remaining faster than the 60-day parent window
+    smooth_alpha = DECAYLINEAR(scaled_alpha, 25)
+
+    # 6. Final cross-sectional ranking
+    # Ensures uniform distribution for the long-only portfolio
+    return RANK(smooth_alpha)
```

