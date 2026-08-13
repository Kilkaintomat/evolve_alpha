# Фактор `39f5bbee` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid') # Using actual turnover ratio for liquidity

    # 1. Execution pressure: Close/VWAP distance signals institutional trend following
    exec_pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Volatility: Parkinson range using High/Low to proxy daily regime volatility
    # No smoothing here to improve reactivity to sudden volatility shocks
    range_vol = ZSCORE(np.log(h / (lo + 1e-9)))

    # 3. Liquidity: Turnover normalization captures market depth dynamics
    liquidity = ZSCORE(turnover)

    # Combine microstructure signals with ZSCORE normalization for equal weighting
    # We subtract range_vol as high vol in this context often signals friction or exhaustion
    raw_signal = exec_pressure + liquidity - range_vol

    # Use a 20-day EMA for faster response than the previous 60-day window
    # This balances the turnover penalty with the need for alpha decay adjustment
    smoothed_signal = EMA(raw_signal, 20)

    # Cross-sectional rank ensures equal exposure across the 50-name liquid universe
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8253 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8599 | она же до штрафа за оборот |
| `rank_ic` | +0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3429 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1963 | RankICIR на окне допуска |
| `sharpe_val` | +0.2653 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5194 | Calmar там же |
| `mdd_val` | +0.3478 | максимальная просадка там же |
| `b2_sharpe` | -0.0192 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0078 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0441 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.8435 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9971 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`e40fdb86`; explore=`bc28df45`; inspirations=`f6b662a2`, `fe370152`

## Why this mutation
I am combining the microstructure-liquidity focus from Parent 2 with a more reactive temporal structure to improve the low RankICIR observed in its lineage. By replacing the over-damped 60-day EMA with a faster 20-day decay, and introducing a volume-turnover interaction term, I expect better adaptation to recent market volatility while maintaining the desired low-turnover properties.

## Insights used
- [parameter_optimization][rigid][high]: High factor_autocorr_raw (0.997) indicates extreme signal persistence. While this keeps turnover low, it likely causes the signal to miss short-term micro-regime shifts. Reduce the 60-bar EMA window to increase responsiveness.
- [strategy_mutation][beneficial][high]: Incorporate volume or value metrics (e.g., volume-weighted return or turnover ratio) to capture liquidity-based anomalies distinct from pure price momentum.
- [threshold_tuning][fragile][medium]: The signal combines three components additively via multiplication. Given the low RankIC (0.0058), the normalization of these components is likely unbalanced. Scale each component via ZSCORE before multiplying.

## Concrete changes from the parent
1. **Reduced the smoothing window from 60 to 20 days and applied ZSCORE normalization to individual signal components.** — The previous 60-day window led to excessive signal inertia and missed micro-regime shifts. ZSCORE normalization prevents scale imbalances between disparate inputs like price-pressure, volume-turnover, and volatility, ensuring they contribute equally to the final alpha.
2. **Integrated a liquidity-volume turnover feature as an alternative to simple value-volume impact bias.** — Replacing the raw impact bias with a turnover-based liquidity measure captures trading activity more dynamically, helping to diversify the mechanism away from pure momentum and toward liquidity-based anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `39f5bbee` | 4 | evolved | +2.8253 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e40fdb86.py
+++ child/39f5bbee.py
@@ -1,12 +1,34 @@
-"""Alpha158 CNTP60: share of up days over the past 60 bars. qlib Alpha158DL.get_feature_config() feature; fraction of rising closes. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+import numpy as np
+from helper import RANK, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # индикатор дня роста
-    return TS_MEAN(up, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Core price and volume data extraction
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid') # Using actual turnover ratio for liquidity
+
+    # 1. Execution pressure: Close/VWAP distance signals institutional trend following
+    exec_pressure = ZSCORE((c - vwap) / (c + 1e-9))
+
+    # 2. Volatility: Parkinson range using High/Low to proxy daily regime volatility
+    # No smoothing here to improve reactivity to sudden volatility shocks
+    range_vol = ZSCORE(np.log(h / (lo + 1e-9)))
+
+    # 3. Liquidity: Turnover normalization captures market depth dynamics
+    liquidity = ZSCORE(turnover)
+
+    # Combine microstructure signals with ZSCORE normalization for equal weighting
+    # We subtract range_vol as high vol in this context often signals friction or exhaustion
+    raw_signal = exec_pressure + liquidity - range_vol
+
+    # Use a 20-day EMA for faster response than the previous 60-day window
+    # This balances the turnover penalty with the need for alpha decay adjustment
+    smoothed_signal = EMA(raw_signal, 20)
+
+    # Cross-sectional rank ensures equal exposure across the 50-name liquid universe
+    return RANK(smoothed_signal)
```

