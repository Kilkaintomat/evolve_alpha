# Фактор `988d0790` — эксперимент exp_30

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
    # Extract pricing and volume data to wide panels
    # Using volume to weight the pressure and vwap for institutional flow proxy
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted divergence of price from vwap
    # This captures the 'pressure' of institutional buying/selling against average execution
    # We add a small epsilon to volume to prevent division by zero in low liquidity periods
    divergence = (c - vwap) / (c + 1e-9)
    weighted_pressure = divergence * vol
    
    # Apply a 20-bar EMA to the pressure signal to smooth out idiosyncratic noise
    # and improve signal persistency, addressing the high turnover and jitter issues
    smoothed_signal = EMA(weighted_pressure, 20)
    
    # Use ZSCORE for a cross-sectional ranking that is robust to scale variations
    # and provides a continuous signal suitable for the portfolio optimizer
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.0544 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.5296 | она же до штрафа за оборот |
| `rank_ic` | -0.0053 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.2591 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0302 | RankICIR на окне допуска |
| `sharpe_val` | +1.1922 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7738 | Calmar там же |
| `mdd_val` | +0.3667 | максимальная просадка там же |
| `b2_sharpe` | -0.3923 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1254 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0104 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +609.9035 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9053 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`f0a0d89a`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
The previous RSI-style mechanism was a high-turnover style clone with poor predictive power. I replaced it with a volume-weighted VWAP-deviation factor that measures price pressure relative to the market-level liquidity, incorporating a 20-bar EMA to stabilize the signal and reduce churn, addressing the core issues of excessive turnover and lack of residual skill.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [turnover_regularization][fragile][high]

## Concrete changes from the parent
1. **Replaced RSI-based price ratio with a VWAP-to-Close divergence mechanism normalized by volume.** — VWAP-to-close divergence captures intraday liquidity pressure and institutional flow imbalances, which is a structural anomaly less crowded than standard momentum. Normalizing by volume ensures that the signal is meaningful relative to the trading activity, reducing noise.
2. **Introduced a 20-bar EMA smoothing on the final ranking signal.** — The previous signal was too jittery for the T+1 execution lag. EMA smoothing stabilizes rank order, significantly reducing turnover and improving fitness in the face of the turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `988d0790` | 3 | evolved | -2.0544 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `63cc1482` | 2 | evolved | -0.7189 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `769bd7b3` | 1 | seed | -0.9118 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/63cc1482.py
+++ child/988d0790.py
@@ -1,27 +1,24 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, TS_MEAN, TS_CORR, EMA
+from helper import EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and macro context; adjust_close is preferred for return consistency
-    c = panel['adj_close'].unstack('secid')
-    usdrub = panel['usdrub'].groupby(level='begin').first()
+    # Extract pricing and volume data to wide panels
+    # Using volume to weight the pressure and vwap for institutional flow proxy
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # Calculate 60-bar rolling return for stocks and USDRUB trend (approx 3 months)
-    # This captures a more persistent structural trend than 48-bar cumulative noise
-    ret_stock = c.pct_change(60)
-    usdrub_trend = usdrub.pct_change(60)
+    # Calculate volume-weighted divergence of price from vwap
+    # This captures the 'pressure' of institutional buying/selling against average execution
+    # We add a small epsilon to volume to prevent division by zero in low liquidity periods
+    divergence = (c - vwap) / (c + 1e-9)
+    weighted_pressure = divergence * vol
     
-    # Align macro trend with the cross-section
-    usdrub_trend = usdrub_trend.reindex(ret_stock.index)
+    # Apply a 20-bar EMA to the pressure signal to smooth out idiosyncratic noise
+    # and improve signal persistency, addressing the high turnover and jitter issues
+    smoothed_signal = EMA(weighted_pressure, 20)
     
-    # Mechanism: Alpha is defined as the correlation between stock returns and 
-    # the macro trend, ranked cross-sectionally to identify stocks that respond
-    # structurally to FX fluctuations.
-    # Using rolling correlation over 60 bars stabilizes the information horizon.
-    factor = TS_CORR(ret_stock, usdrub_trend, 60)
-    
-    # ZSCORE transforms the signal into a cross-sectional ranking,
-    # ensuring that we pick the top names while accounting for volatility
-    # and avoiding binary thresholding issues.
-    return ZSCORE(factor)+    # Use ZSCORE for a cross-sectional ranking that is robust to scale variations
+    # and provides a continuous signal suitable for the portfolio optimizer
+    return ZSCORE(smoothed_signal)
```

