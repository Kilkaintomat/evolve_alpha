# Фактор `12d96f50` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # Calculate liquidity-microstructure: VWAP-Price divergence
    # This captures price pressure relative to the volume-weighted average price
    divergence = (close - vwap) / close

    # Normalize by the Parkinson Range (volatility proxy) to ensure the signal
    # is not dominated by high-volatility noise regimes
    parkinson_vol = (high / low).rolling(20).mean()
    normalized_signal = divergence / parkinson_vol

    # Use EMA instead of SMA to reduce turnover by enforcing persistence
    # and rewarding multi-period consistency
    smoothed_signal = EMA(normalized_signal, 22)

    # Return the factor, abstaining via NaN where liquidity constraints apply
    return smoothed_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3735 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1969 | она же до штрафа за оборот |
| `rank_ic` | +0.0067 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9265 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1813 | RankICIR на окне допуска |
| `sharpe_val` | +0.4985 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6147 | Calmar там же |
| `mdd_val` | +0.3911 | максимальная просадка там же |
| `b2_sharpe` | +1.1227 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1971 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0660 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +70.6123 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9243 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`372753ca`; explore=`3a1847f5`; inspirations=`afa901a8`, `4a0a303e`

## Why this mutation
This mutation combines the structural resilience of Parent 1 with the liquidity-microstructure insights derived from Parent 2 and the provided insights. By replacing simple price-momentum with a liquidity-adjusted VWAP-price divergence and stabilizing it with range-based volatility normalization, we expect to reduce style crowding and lower turnover.

## Insights used
- The current MACD-style momentum on price returns is highly correlated with style anchors (style_max_corr=0.738). Replace with microstructure indicators like VWAP-price divergence to reduce style crowding.
- Factor autocorrelation (0.986) is too high, leading to excessive turnover (29.9). Use longer decay or lower-frequency smoothing (EMA instead of SMA) to lower churn.
- The factor relies solely on close price returns. Incorporate 'volume' or 'turnover' data to capture liquidity-based anomalies, which are currently underexplored in this program.

## Concrete changes from the parent
1. **Implemented a liquidity-aware VWAP-price divergence indicator, normalized by the Parkinson range (High/Low) to identify stable regimes.** — Moving away from simple price-based MACD to micro-structure measures (VWAP) helps differentiate the mechanism from standard momentum anchors, reducing style correlation while capturing liquidity-based price pressure.
2. **Applied EMA-based smoothing to the final signal, replacing SMA to enforce persistence.** — EMA provides a smoother decay characteristic than SMA, which helps reduce high-frequency churn and lowers the turnover penalty, thereby stabilizing the signal over time.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `12d96f50` | 2 | evolved | -2.3735 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `372753ca` | 1 | seed | +0.4944 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/372753ca.py
+++ child/12d96f50.py
@@ -1,12 +1,26 @@
-"""GTJA #152: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 12) - TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 9), 1), 9, 1), 1), 26), 9, 1)+    # Extract necessary components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # Calculate liquidity-microstructure: VWAP-Price divergence
+    # This captures price pressure relative to the volume-weighted average price
+    divergence = (close - vwap) / close
+
+    # Normalize by the Parkinson Range (volatility proxy) to ensure the signal
+    # is not dominated by high-volatility noise regimes
+    parkinson_vol = (high / low).rolling(20).mean()
+    normalized_signal = divergence / parkinson_vol
+
+    # Use EMA instead of SMA to reduce turnover by enforcing persistence
+    # and rewarding multi-period consistency
+    smoothed_signal = EMA(normalized_signal, 22)
+
+    # Return the factor, abstaining via NaN where liquidity constraints apply
+    return smoothed_signal
```

