# Фактор `26c8fbbf` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required daily components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')

    # 1. Microstructure: Normalized price-to-VWAP divergence
    # Measures liquidity pressure; close relative to VWAP identifies potential mean-reversion
    vwap_divergence = c / vw - 1

    # 2. Risk Adjustment: Parkinson volatility
    # Estimating range-based volatility to normalize the signal against noise
    parkinson_vol = (h - l) / (c + 1e-6)
    
    # 3. Composite Signal: Combine divergence with volatility penalty
    # Using ZSCORE locally to ensure cross-sectional comparability
    # Parkinson range acts as a denominator to dampen high-volatility moves
    raw_signal = ZSCORE(vwap_divergence) / (ZSCORE(parkinson_vol) + 2.0)

    # 4. Decay and Ranking
    # Apply DECAYLINEAR for recency-focused persistence and RANK for cross-sectional robustness
    # A 10-day decay reduces the autocorrelation while maintaining signal strength
    decayed_signal = DECAYLINEAR(raw_signal, 10)
    
    return RANK(decayed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9358 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.6830 | она же до штрафа за оборот |
| `rank_ic` | +0.0013 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2070 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1814 | RankICIR на окне допуска |
| `sharpe_val` | +0.4898 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5836 | Calmar там же |
| `mdd_val` | +0.4007 | максимальная просадка там же |
| `b2_sharpe` | +0.8195 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1205 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0637 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.1111 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8626 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d3df829f`; explore=`1e977b4a`; inspirations=`81ec65e2`, `789d4dd6`

## Why this mutation
I integrated VWAP-close divergence to capture microstructure liquidity shifts, which addresses the lack of independence from momentum. By applying a volatility-adjusted scaling using Parkinson range, I reduced the factor's reliance on high-volatility, low-quality moves and improved risk-adjusted metrics.

## Insights used
- The current factor (local 20-day sum of bullish price action) has excessive rank autocorrelation (0.998). Introduce signal decay or faster mean-reverting components to improve responsiveness and reduce churn.
- The current mechanism is a price-range trend follower. Explore 'price-volume interplay' by incorporating turnover or vwap-based signals (e.g., vwap-close divergence) to improve beta-residual performance.
- Add a volatility-adjusted component (e.g., dividing by Parkinson range volatility) to the numerator to penalize high-volatility, low-quality moves, improving the Martin ratio and risk-adjusted PnL.

## Concrete changes from the parent
1. **Introduced a VWAP-based microstructure signal and normalized it using Parkinson range volatility.** — Incorporating VWAP-close divergence captures liquidity pressure, while dividing by Parkinson volatility penalizes high-variance, noise-driven price swings, improving signal quality and risk-adjusted performance.
2. **Applied DECAYLINEAR to the composite signal to enforce recency-weighting.** — Replacing a rigid 20-day sum with a 10-day decay window improves responsiveness and addresses the high rank autocorrelation identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `26c8fbbf` | 3 | evolved | -1.9358 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d3df829f.py
+++ child/26c8fbbf.py
@@ -1,13 +1,30 @@
-"""GTJA #187: Guotai-Junan Alpha191 factor. Data: o h."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import ZSCORE, RANK, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    return TS_SUM(GREATER(h - o, o - SHIFT(o, 1)).where(o > SHIFT(o, 1), 0.0), 20)+    # Extract required daily components
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+
+    # 1. Microstructure: Normalized price-to-VWAP divergence
+    # Measures liquidity pressure; close relative to VWAP identifies potential mean-reversion
+    vwap_divergence = c / vw - 1
+
+    # 2. Risk Adjustment: Parkinson volatility
+    # Estimating range-based volatility to normalize the signal against noise
+    parkinson_vol = (h - l) / (c + 1e-6)
+    
+    # 3. Composite Signal: Combine divergence with volatility penalty
+    # Using ZSCORE locally to ensure cross-sectional comparability
+    # Parkinson range acts as a denominator to dampen high-volatility moves
+    raw_signal = ZSCORE(vwap_divergence) / (ZSCORE(parkinson_vol) + 2.0)
+
+    # 4. Decay and Ranking
+    # Apply DECAYLINEAR for recency-focused persistence and RANK for cross-sectional robustness
+    # A 10-day decay reduces the autocorrelation while maintaining signal strength
+    decayed_signal = DECAYLINEAR(raw_signal, 10)
+    
+    return RANK(decayed_signal)
```

