# Фактор `5fc6066c` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price/volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
    
    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
    vwap_dev = DECAYLINEAR(c / vw - 1, 20)
    
    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret
    
    # 3. Macro Regime Filter: Condition signal on FX trend behavior
    # Interacting the microstructure alpha with the 20-day FX trend intensity.
    # This forces the signal to only activate when FX regimes align with momentum.
    fx_trend = DECAYLINEAR(fx_ret, 20)
    combined_signal = residual_alpha * fx_trend
    
    # 4. Cross-sectional Normalization: Use SCALE to maintain cross-sectional consistency
    # and ensure non-NaN output for valid liquid names.
    return SCALE(ZSCORE(combined_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.9404 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4756 | она же до штрафа за оборот |
| `rank_ic` | +0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5288 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2016 | RankICIR на окне допуска |
| `sharpe_val` | +0.7056 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8719 | Calmar там же |
| `mdd_val` | +0.3491 | максимальная просадка там же |
| `b2_sharpe` | +0.6964 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1136 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0519 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +185.9224 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5708 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9498 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`edb9f7ce`; explore=`75aa5809`; inspirations=`0a3de27e`, `d199cb3a`

## Why this mutation
I am combining the persistent microstructure alpha from the VWAP deviation with a macro-conditioned regime filter using USDRUB returns to reduce the style-clone correlation. This hybrid approach addresses the excessive turnover and lack of residual edge by smoothing the signal with a decay function and injecting structural diversity.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][harmful][high]
- [performance_bottleneck][harmful][high]

## Concrete changes from the parent
1. **Introduced macro-conditioned alpha by scaling microstructure signals with the trailing 20-day trend of USDRUB returns.** — This breaks the style-clone cycle by capturing regime-dependent behavior (sensitivity to FX volatility) which is not captured by simple mean-reversion, improving residual predictive power.
2. **Replaced simple arithmetic mean-reversion with a DECAYLINEAR(20) smoothed price-to-VWAP deviation.** — Smoothing historical price divergence reduces erratic churn (turnover penalty) and improves the information horizon (signal-to-noise ratio), which historically yielded better Martin ratios.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5fc6066c` | 3 | evolved | -2.9404 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `edb9f7ce` | 1 | seed | -2.0526 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/edb9f7ce.py
+++ child/5fc6066c.py
@@ -1,12 +1,29 @@
-"""Alpha158 IMXD5: signed gap between the high and low positions in the 5-bar window over 5. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX, IMIN
-
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    return (IMAX(h, 5) - IMIN(lo, 5)) / 5  # итоговый признак Alpha158 (wide begin x secid)+    # Extract core price/volume data
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
+    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
+    
+    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
+    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
+    vwap_dev = DECAYLINEAR(c / vw - 1, 20)
+    
+    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
+    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
+    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
+    residual_alpha = vwap_dev - beta * mkt_ret
+    
+    # 3. Macro Regime Filter: Condition signal on FX trend behavior
+    # Interacting the microstructure alpha with the 20-day FX trend intensity.
+    # This forces the signal to only activate when FX regimes align with momentum.
+    fx_trend = DECAYLINEAR(fx_ret, 20)
+    combined_signal = residual_alpha * fx_trend
+    
+    # 4. Cross-sectional Normalization: Use SCALE to maintain cross-sectional consistency
+    # and ensure non-NaN output for valid liquid names.
+    return SCALE(ZSCORE(combined_signal))
```

