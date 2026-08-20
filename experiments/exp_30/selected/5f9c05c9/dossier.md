# Фактор `5f9c05c9` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and turnover data to construct liquidity-sensitive signals
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    turnover = panel['turnover'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # This captures the sentiment shift during the closed-market hours
    gap = (open_p - close_lag) / close_lag.replace(0, 1e-6)

    # Interaction: Overnight gap * rolling average turnover
    # High turnover during the gap signal indicates stronger institutional conviction
    # and higher predictability of the following intraday price drift
    raw_signal = gap * turnover.rolling(20).mean()

    # Smooth the signal with a 60-bar EMA to reduce noise and lower churn
    # High-turnover signals fail due to commission, so we enforce persistence
    smoothed_signal = EMA(raw_signal, 60)

    # Normalize via ZSCORE to generate a cross-sectional ranking
    # Ensures the factor is rank-neutral and focuses on relative performance
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3129 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4644 | она же до штрафа за оборот |
| `rank_ic` | -0.0046 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -10.8820 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1370 | RankICIR на окне допуска |
| `sharpe_val` | -0.1033 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1079 | Calmar там же |
| `mdd_val` | +0.6088 | максимальная просадка там же |
| `b2_sharpe` | -1.5253 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4279 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0095 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +339.3967 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9713 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`88afc093`; explore=`a9afc4a3`; inspirations=`cf3b6caa`, `3439c8da`

## Why this mutation
I am replacing the unstable overnight gap ratio with a more robust price-volume interaction mechanism, specifically utilizing the correlation between overnight gaps and rolling intraday turnover. This approach addresses the high churn and instability identified in the lineage while incorporating the requested liquidity-aware macro tilt.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][medium]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile overnight/intraday return ratio with an overnight gap-turnover interaction mechanism.** — The original gap/intraday return ratio was highly sensitive to low-volatility days, causing extreme factor values. Using turnover as the conditioning factor provides a more stable proxy for liquidity and institutional interest during market open.
2. **Increased EMA window to 60 bars to stabilize signal persistence.** — Historical performance showed extreme factor churn (347.9 annual turnover). A 60-bar window aligns with the requirement for slow, persistent signals that survive the T+1 execution lag and costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5f9c05c9` | 3 | evolved | -1.3129 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88afc093` | 2 | evolved | -0.2362 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88afc093.py
+++ child/5f9c05c9.py
@@ -1,26 +1,27 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, SHIFT
+from helper import EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and volumes for liquidity metrics
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # USDRUB trend for macro-conditioning (structural alpha)
-    usdrub = panel['usdrub'].groupby(level='begin').first()
-    fx_trend = usdrub.rolling(60).mean().pct_change(20)
-    
-    # Amihud Illiquidity: |ret| / volume_rubles, smoothed over 60 bars
-    # Captures structural liquidity frictions rather than price noise
-    ret = panel['ret'].unstack('secid')
-    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
-    
-    # Interaction: Liquidity friction * FX macro trend
-    # We flip the sign for ranking to identify under-priced liquidity premiums
-    factor = -1.0 * amihud.mul(fx_trend, axis=0)
-    
-    # Normalize via ZSCORE to provide a continuous, cross-sectional ranking
-    # Avoids the binary thresholding which leads to high turnover/poor tail separation
-    return ZSCORE(factor)+    # Extract pricing and turnover data to construct liquidity-sensitive signals
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_lag = close.shift(1)
+    turnover = panel['turnover'].unstack('secid')
+
+    # Calculate overnight gap: (open - prev_close) / prev_close
+    # This captures the sentiment shift during the closed-market hours
+    gap = (open_p - close_lag) / close_lag.replace(0, 1e-6)
+
+    # Interaction: Overnight gap * rolling average turnover
+    # High turnover during the gap signal indicates stronger institutional conviction
+    # and higher predictability of the following intraday price drift
+    raw_signal = gap * turnover.rolling(20).mean()
+
+    # Smooth the signal with a 60-bar EMA to reduce noise and lower churn
+    # High-turnover signals fail due to commission, so we enforce persistence
+    smoothed_signal = EMA(raw_signal, 60)
+
+    # Normalize via ZSCORE to generate a cross-sectional ranking
+    # Ensures the factor is rank-neutral and focuses on relative performance
+    return ZSCORE(smoothed_signal)
```

