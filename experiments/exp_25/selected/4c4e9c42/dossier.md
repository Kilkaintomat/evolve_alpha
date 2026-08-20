# Фактор `4c4e9c42` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SMA_CN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate volume-weighted price pressure anomaly (close vs vwap)
    # This captures liquidity-induced shocks and mean-reversion tendencies
    price_pressure = (c - vw) / c
    
    # Use a longer lookback window (60 days) to smooth out micro-structural noise
    # and improve the information horizon, as per insight on short horizons.
    smoothed_pressure = SMA_CN(price_pressure, 60, 1)
    
    # Rank cross-sectionally to ensure the factor is relative and robust
    # to market-wide regime shifts.
    factor = RANK(smoothed_pressure)
    
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2176 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.1514 | она же до штрафа за оборот |
| `rank_ic` | +0.0207 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8415 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2229 | RankICIR на окне допуска |
| `sharpe_val` | +0.7355 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8170 | Calmar там же |
| `mdd_val` | +0.3642 | максимальная просадка там же |
| `b2_sharpe` | +0.1135 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0128 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0644 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.4825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9912 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcb9c4cf`; explore=`baf48999`; inspirations=`8253c0c7`, `5625b1f8`

## Why this mutation
I am replacing the unstable short-term price-volume correlation with a more robust liquidity-aware price pressure signal. By incorporating a longer lookback window (60 days) and volume-weighted price spreads (close vs vwap), the mechanism improves signal persistence and reduces churn as indicated by the insights.

## Insights used
- [strategy_mutation][harmful][high]: The current price-volume correlation factor (10-bar) has a very short information horizon (ic_decay_horizon_raw=1.0) and high turnover. Shift mechanism toward longer-term structural price-volume patterns to reduce churn.
- [strategy_mutation][harmful][high]: RankIC is near-zero (-0.0042). The correlation of price-volume changes is ineffective as a standalone predictor. Introduce volume-weighted price pressure, e.g., (close - vwap) / close, to capture liquidity shocks.
- [strategy_mutation][fragile][medium]: The 10-bar window for TS_CORR is too short and noisy. Increase the look-back window to 60 or 120 bars to capture more stable, regime-dependent relationships instead of short-term noise.

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator and extended lookback windows.** — Replacing the 10-bar price-volume correlation with a 60-day average of (close-vwap)/close leverages microstructure friction insights. This captures liquidity-induced dislocations while reducing the sensitivity to high-frequency noise, which should improve signal stability and reduce turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c4e9c42` | 2 | evolved | -3.2176 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcb9c4cf.py
+++ child/4c4e9c42.py
@@ -1,14 +1,22 @@
-"""Alpha158 CORD10: correlation of the price ratio with the log volume ratio over 10 bars. qlib Alpha158DL.get_feature_config() feature; change-vs-change price-volume link. Data: close, volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_CORR, LOG, SHIFT
-
+from helper import SMA_CN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    pr = c / SHIFT(c, 1)                # дневное отношение цен
-    vr = LOG(v / SHIFT(v, 1) + 1)       # лог-отношение объёмов
-    return TS_CORR(pr, vr, 10)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and liquidity data
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    
+    # Calculate volume-weighted price pressure anomaly (close vs vwap)
+    # This captures liquidity-induced shocks and mean-reversion tendencies
+    price_pressure = (c - vw) / c
+    
+    # Use a longer lookback window (60 days) to smooth out micro-structural noise
+    # and improve the information horizon, as per insight on short horizons.
+    smoothed_pressure = SMA_CN(price_pressure, 60, 1)
+    
+    # Rank cross-sectionally to ensure the factor is relative and robust
+    # to market-wide regime shifts.
+    factor = RANK(smoothed_pressure)
+    
+    return factor
```

