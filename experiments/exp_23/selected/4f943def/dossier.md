# Фактор `4f943def` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Signal: VWAP-relative price pressure.
    # Divergence from VWAP captures mean-reversion or momentum pressure.
    vwap_divergence = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Path Quality: Parkinson Range Volatility.
    # Captures intraday dispersion; more robust to noise than return standard deviation.
    parkinson = (np.log(np.maximum(h / (l + 1e-9), 1.0001))**2).rolling(20).mean()
    
    # 3. Liquidity weighting to filter noise and maintain stable signal quality.
    # Turnover is used as a denominator to scale signal by trade intensity.
    turnover = panel['turnover'].unstack('secid')
    liq_adj = 1.0 / (TS_MEAN(turnover, 20) + 1e-9)
    
    # 4. Multi-scale smoothing: Combine fast and slow signals to diversify capture.
    # DECAYLINEAR balances responsiveness with the turnover regularizer constraint.
    raw_signal = vwap_divergence / (parkinson + 1e-9) * liq_adj
    fast_comp = DECAYLINEAR(raw_signal, 15)
    slow_comp = DECAYLINEAR(raw_signal, 60)
    combined = 0.4 * fast_comp + 0.6 * slow_comp
    
    # 5. Final Z-score normalization for consistent ranking across the cross-section.
    return ZSCORE(combined)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9599 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1013 | она же до штрафа за оборот |
| `rank_ic` | +0.0117 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6617 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1256 | RankICIR на окне допуска |
| `sharpe_val` | +0.2781 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5015 | Calmar там же |
| `mdd_val` | +0.3676 | максимальная просадка там же |
| `b2_sharpe` | -0.0647 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0124 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0365 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.5647 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9241 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9786 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e8ae30a`; explore=`7103582c`; inspirations=`7f0cba76`, `b9591cc2`

## Why this mutation
The current momentum-reliant factor suffers from style crowding and poor consistency. By shifting to a microstructure-based VWAP-relative signal and incorporating a volatility-adjusted path-quality metric, we aim to diversify the style signature and improve the recency-weighted Martin ratio.

## Insights used
- strategy_mutation
- mechanism_design
- policy_bias

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure as a proxy for microstructure-driven price momentum.** — Moving from raw price momentum to VWAP-relative divergence captures liquidity-driven price inefficiencies that are less correlated with standard momentum styles, helping to lower style_max_corr.
2. **Integrated Parkinson range volatility as a scaling factor for signal volatility.** — Parkinson volatility (high/low dispersion) is a more robust estimator of latent volatility than return-based standard deviations, providing a clearer normalization that should stabilize the Martin ratio and enhance consistency through regimes.
3. **Applied multi-scale DECAYLINEAR smoothing to balance signal responsiveness.** — Combining signals across different time horizons improves capture of disparate regimes, reducing the reliance on a single rigid window and improving information decay characteristics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f943def` | 6 | evolved | +0.9599 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7e8ae30a.py
+++ child/4f943def.py
@@ -1,13 +1,34 @@
-"""Alpha158 SUMP30: total gain over the absolute total move across 30 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style up ratio. Data: close."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    dc = c - SHIFT(c, 1)                 # дневное приращение close
-    return TS_SUM(GREATER(dc, 0.0), 30) / (TS_SUM(dc.abs(), 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data into wide format for cross-sectional operations.
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # 1. Microstructure Signal: VWAP-relative price pressure.
+    # Divergence from VWAP captures mean-reversion or momentum pressure.
+    vwap_divergence = (c / (vwap + 1e-9)) - 1.0
+    
+    # 2. Path Quality: Parkinson Range Volatility.
+    # Captures intraday dispersion; more robust to noise than return standard deviation.
+    parkinson = (np.log(np.maximum(h / (l + 1e-9), 1.0001))**2).rolling(20).mean()
+    
+    # 3. Liquidity weighting to filter noise and maintain stable signal quality.
+    # Turnover is used as a denominator to scale signal by trade intensity.
+    turnover = panel['turnover'].unstack('secid')
+    liq_adj = 1.0 / (TS_MEAN(turnover, 20) + 1e-9)
+    
+    # 4. Multi-scale smoothing: Combine fast and slow signals to diversify capture.
+    # DECAYLINEAR balances responsiveness with the turnover regularizer constraint.
+    raw_signal = vwap_divergence / (parkinson + 1e-9) * liq_adj
+    fast_comp = DECAYLINEAR(raw_signal, 15)
+    slow_comp = DECAYLINEAR(raw_signal, 60)
+    combined = 0.4 * fast_comp + 0.6 * slow_comp
+    
+    # 5. Final Z-score normalization for consistent ranking across the cross-section.
+    return ZSCORE(combined)
```

