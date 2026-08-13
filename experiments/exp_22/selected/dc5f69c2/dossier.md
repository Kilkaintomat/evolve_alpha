# Фактор `dc5f69c2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure and trend analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    # Use Amihud-like proxy: daily return magnitude relative to ruble volume
    # A low turnover relative to return indicates liquidity strain
    illiquidity = (ret.abs() / (val + 1e-6))
    # Normalize by trailing 20-day volatility to manage risk-adjusted signal magnitude
    # This prevents high-vol stocks from dominating the ranking excessively
    vol_norm = TS_STD(ret, 20)
    # Compute raw signal as a product of momentum-like trend and inverse liquidity
    # Trend is captured via 20-day mean of returns, liquidity is captured via illiquidity
    trend = TS_MEAN(ret, 20)
    raw_alpha = trend * illiquidity / (vol_norm + 1e-9)
    # Apply cross-sectional Z-score to stabilize ranking across the universe
    # This mitigates impacts of outliers in the cross-section
    z_alpha = ZSCORE(raw_alpha)
    # Apply EMA smoothing to reduce rank autocorrelation and annual signal churn
    # This addresses excessive inertia and improves fitness by reducing turnover_reg
    return EMA(z_alpha, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2264 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3025 | она же до штрафа за оборот |
| `rank_ic` | +0.0230 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5306 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2199 | RankICIR на окне допуска |
| `sharpe_val` | +1.5566 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8279 | Calmar там же |
| `mdd_val` | +0.3130 | максимальная просадка там же |
| `b2_sharpe` | +3.4266 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6454 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0304 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.4171 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9763 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`cc7bf032`; explore=`fe15c2c0`; inspirations=`a71762e7`, `63e56bc4`

## Why this mutation
This factor combines a microstructure liquidity measure (Amihud) with a price momentum trend while applying volatility normalization and signal smoothing. By shifting away from raw binary up-day counts toward continuous risk-adjusted signals, we improve the signal-to-noise ratio and reduce reliance on high-turnover noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [signal_tuning][beneficial][high]

## Concrete changes from the parent
1. **Introduced a volatility-adjusted liquidity anomaly using the Amihud proxy (daily return relative to ruble turnover).** — Microstructure frictions are persistent. Dividing returns by turnover helps identify stocks where price moves are unsupported by liquidity, which is a structural signal of potential reversal.
2. **Implemented signal smoothing via EMA and cross-sectional Z-scoring.** — Smoothing reduces daily churn, while Z-scoring ensures that the cross-sectional ranking is robust to price-level outliers and stable across the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dc5f69c2` | 2 | evolved | +2.2264 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cc7bf032` | 1 | seed | +2.1344 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cc7bf032.py
+++ child/dc5f69c2.py
@@ -1,12 +1,25 @@
-"""Alpha158 CNTP30: share of up days over the past 30 bars. qlib Alpha158DL.get_feature_config() feature; fraction of rising closes. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import TS_MEAN, TS_STD, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # индикатор дня роста
-    return TS_MEAN(up, 30)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary components for microstructure and trend analysis
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    # Use Amihud-like proxy: daily return magnitude relative to ruble volume
+    # A low turnover relative to return indicates liquidity strain
+    illiquidity = (ret.abs() / (val + 1e-6))
+    # Normalize by trailing 20-day volatility to manage risk-adjusted signal magnitude
+    # This prevents high-vol stocks from dominating the ranking excessively
+    vol_norm = TS_STD(ret, 20)
+    # Compute raw signal as a product of momentum-like trend and inverse liquidity
+    # Trend is captured via 20-day mean of returns, liquidity is captured via illiquidity
+    trend = TS_MEAN(ret, 20)
+    raw_alpha = trend * illiquidity / (vol_norm + 1e-9)
+    # Apply cross-sectional Z-score to stabilize ranking across the universe
+    # This mitigates impacts of outliers in the cross-section
+    z_alpha = ZSCORE(raw_alpha)
+    # Apply EMA smoothing to reduce rank autocorrelation and annual signal churn
+    # This addresses excessive inertia and improves fitness by reducing turnover_reg
+    return EMA(z_alpha, 10)
```

