# Фактор `285eff49` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    # Use lagged close to calculate gap
    prev_close = close.shift(1)
    # Get turnover for volume-conditioning
    turnover = panel['turnover'].unstack('secid')

    # Overnight gap captures sentiment shift while market is closed
    # This is a proven source of persistent alpha
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Condition the gap signal by recent turnover (60 bars)
    # High turnover during gaps indicates stronger institutional conviction
    # Using a 60-bar window provides stability against short-term noise
    avg_turnover = turnover.rolling(60).mean()
    raw_signal = gap * avg_turnover

    # Smooth the signal with a long-term EMA to lower churn and enforce persistence
    # Reducing turnover is critical for the long-only book's performance
    smoothed = EMA(raw_signal, 60)

    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE is robust to extreme outliers compared to raw rank thresholds
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.2991 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4941 | она же до штрафа за оборот |
| `rank_ic` | -0.0049 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -12.0194 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1488 | RankICIR на окне допуска |
| `sharpe_val` | -0.6173 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2813 | Calmar там же |
| `mdd_val` | +0.6657 | максимальная просадка там же |
| `b2_sharpe` | -2.3240 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5582 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0013 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +321.9889 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9696 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9952 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`48bd08d9`; inspirations=`51d9f814`, `5f9c05c9`

## Why this mutation
This model addresses high turnover and low RankIC by replacing a noisy, high-frequency price-volume correlation with a more stable, microstructure-based liquidity proxy. We incorporate overnight-intraday decomposition to target persistent gap anomalies and employ ZSCORE to ensure robust cross-sectional ranking while mitigating the impact of extreme outliers.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][harmful][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced high-frequency price-quantile signals with a decomposed overnight-intraday liquidity-drift factor.** — High turnover in previous models was caused by relying on short-term price quantiles; moving to an overnight-drift mechanism integrated with turnover-weighted volume provides a more persistent signal that is less prone to extreme churn.
2. **Implemented ZSCORE normalization to replace binary rank thresholds.** — Binary thresholding creates 'all-or-nothing' weight changes that increase turnover; ZSCORE provides a smooth, relative signal that is more effective for long-only book construction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `285eff49` | 2 | evolved | -1.2991 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/96233962.py
+++ child/285eff49.py
@@ -1,11 +1,30 @@
-"""Alpha158 QTLD20: 20th percentile of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower quantile band of the price. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import QUANTILE
-
+from helper import ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return QUANTILE(c, 20, 0.2) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing data
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    # Use lagged close to calculate gap
+    prev_close = close.shift(1)
+    # Get turnover for volume-conditioning
+    turnover = panel['turnover'].unstack('secid')
+
+    # Overnight gap captures sentiment shift while market is closed
+    # This is a proven source of persistent alpha
+    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
+
+    # Condition the gap signal by recent turnover (60 bars)
+    # High turnover during gaps indicates stronger institutional conviction
+    # Using a 60-bar window provides stability against short-term noise
+    avg_turnover = turnover.rolling(60).mean()
+    raw_signal = gap * avg_turnover
+
+    # Smooth the signal with a long-term EMA to lower churn and enforce persistence
+    # Reducing turnover is critical for the long-only book's performance
+    smoothed = EMA(raw_signal, 60)
+
+    # Return ZSCORE to provide cross-sectional ranking
+    # ZSCORE is robust to extreme outliers compared to raw rank thresholds
+    return ZSCORE(smoothed)
```

