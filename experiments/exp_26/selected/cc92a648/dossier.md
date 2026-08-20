# Фактор `cc92a648` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for calculation
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 20-day return momentum
    momentum = close / SHIFT(close, 20) - 1
    
    # Calculate relative turnover to capture liquidity shocks
    # Using 60-day window to identify abnormal volume compared to recent history
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Combine momentum with abnormal volume to create a volume-weighted alpha
    # This mechanism captures stocks with confirmed trend-following behavior supported by volume
    raw_signal = momentum * abnormal_vol
    
    # Apply EMA to reduce noise and lower signal turnover
    # span=20 captures a consistent intermediate-term regime trend
    smoothed = EMA(raw_signal, 20)
    
    # Use ZSCORE to normalize the signal cross-sectionally for stable ranking
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6688 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7249 | она же до штрафа за оборот |
| `rank_ic` | +0.0206 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0110 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0029 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1397 | RankICIR на окне допуска |
| `sharpe_val` | +0.8672 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1929 | Calmar там же |
| `mdd_val` | +0.2929 | максимальная просадка там же |
| `b2_sharpe` | +2.5343 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5463 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0714 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.4442 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9899 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a76e32d1`; explore=`0a9d938d`; inspirations=`3549d991`, `4acd96ac`

## Why this mutation
This model combines momentum-based price trends with volume-based liquidity shocks, moving away from pure volatility proxies to improve style independence and RankICIR. By incorporating volume-weighting and EMA smoothing, we reduce signal turnover and address the fragility of the raw volatility factor.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors (style_max_corr 0.866). Shift to price-volume interplay or liquidity shocks to achieve better style independence.
- [strategy_mutation][beneficial][medium]: Given the poor RankICIR (-0.051), consider incorporating Amihud illiquidity or volume-to-value ratios rather than just price volatility to exploit liquidity-risk premiums that are less saturated in the archive.
- [parameter_tuning][fragile][medium]: The factor returns are dominated by high-frequency noise. Introduce an EMA or DECAYLINEAR smoothing wrapper to stabilize the cross-sectional ranking and lower the signal_turnover_ann.

## Concrete changes from the parent
1. **Integrated a volume-conditioned momentum mechanism using price trends weighted by relative turnover.** — Moving from pure price volatility (which correlated with style anchors) to a volume-weighted momentum signal helps capture institutional flow and improves style independence, addressing the high style_max_corr seen in the volatility-based parent.
2. **Implemented EMA smoothing on the final ranking signal to reduce turnover.** — The parent factor exhibited extremely high autocorrelation. Smoothing the signal with an EMA reduces high-frequency churn and lowers the turnover penalty, which directly improves the net fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cc92a648` | 2 | evolved | +1.6688 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a76e32d1` | 1 | seed | +0.5996 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a76e32d1.py
+++ child/cc92a648.py
@@ -1,11 +1,28 @@
-"""Alpha158 STD20: standard deviation of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; realised volatility of the price level. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import EMA, TS_SUM, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_STD(c, 20) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data into wide format for calculation
+    close = panel['close'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate 20-day return momentum
+    momentum = close / SHIFT(close, 20) - 1
+    
+    # Calculate relative turnover to capture liquidity shocks
+    # Using 60-day window to identify abnormal volume compared to recent history
+    avg_turnover = TS_SUM(turnover, 60) / 60
+    abnormal_vol = turnover / (avg_turnover + 1e-9)
+    
+    # Combine momentum with abnormal volume to create a volume-weighted alpha
+    # This mechanism captures stocks with confirmed trend-following behavior supported by volume
+    raw_signal = momentum * abnormal_vol
+    
+    # Apply EMA to reduce noise and lower signal turnover
+    # span=20 captures a consistent intermediate-term regime trend
+    smoothed = EMA(raw_signal, 20)
+    
+    # Use ZSCORE to normalize the signal cross-sectionally for stable ranking
+    return ZSCORE(smoothed)
```

