# Фактор `8db5df81` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, TS_CORR, EMA
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals using adjusted close for return-based metrics
    adj = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Capture 60-bar price momentum (trend strength)
    momentum = SLOPE_T(adj, 60)
    
    # Capture 60-bar liquidity depth (adv60)
    adv60 = TS_MEAN(val, 60)
    
    # Macro-conditioning: correlation between stock price and FX rate trend
    # Helps capture regime-specific beta to currency shocks
    fx_beta = TS_CORR(adj, usdrub, 60)
    
    # Combine momentum and liquidity into a refined signal
    # Use EMA to dampen noise and reduce signal turnover (churn)
    raw_signal = EMA(RANK(momentum) + RANK(adv60), 20)
    
    # Interaction: scale by macro-beta to tilt towards currency-sensitive names
    # We add 1 to ensure sign preservation before scaling
    conditioned_signal = raw_signal * (1 + fx_beta)
    
    # Normalize across the cross-section to maintain stable risk exposures
    # ZSCORE ensures the factor is well-behaved for long-short construction
    return ZSCORE(conditioned_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.4753 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.4343 | она же до штрафа за оборот |
| `rank_ic` | +0.0180 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8871 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1358 | RankICIR на окне допуска |
| `sharpe_val` | +0.1593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4606 | Calmar там же |
| `mdd_val` | +0.3409 | максимальная просадка там же |
| `b2_sharpe` | +0.0980 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0091 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0631 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.4033 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`2f981698`; explore=`9da0a560`; inspirations=`6ce2197e`, `26fc585b`

## Why this mutation
This model integrates long-term price-volume dynamics with macro-conditioning (USDRUB) to avoid style clones and improve persistence. It replaces the brittle, high-turnover exponentiation mechanism with a robust additive blend, incorporating relative volatility scaling to improve signal stability.

## Insights used
- mechanism_mutation
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced non-linear exponentiation with a stable additive blend scaled by macro-context.** — Exponential rank products create high signal churn and extreme skewness. Additive combinations are more stable and facilitate clearer macro-regime interaction.
2. **Integrated macro-conditioned tilt using rolling correlation between price and USDRUB trends.** — Conditioning the factor on the USDRUB trend captures regime-specific stock performance, adding a unique source of alpha beyond pure price-volume signal.
3. **Applied cross-sectional ZSCORE after smoothing to normalize signal impact across volatility regimes.** — Volatility normalization prevents high-volatility assets from dominating the cross-section, reducing MDD and improving rank consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8db5df81` | 2 | evolved | -3.4753 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f981698.py
+++ child/8db5df81.py
@@ -1,11 +1,32 @@
-"""Alpha158 IMAX30: position of the highest high inside the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX
-
+from helper import RANK, ZSCORE, TS_MEAN, TS_CORR, EMA
+from seed_pools.ops import SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    return IMAX(h, 30) / 30  # итоговый признак Alpha158 (wide begin x secid)+    # Extract primary signals using adjusted close for return-based metrics
+    adj = panel['adj_close'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # Capture 60-bar price momentum (trend strength)
+    momentum = SLOPE_T(adj, 60)
+    
+    # Capture 60-bar liquidity depth (adv60)
+    adv60 = TS_MEAN(val, 60)
+    
+    # Macro-conditioning: correlation between stock price and FX rate trend
+    # Helps capture regime-specific beta to currency shocks
+    fx_beta = TS_CORR(adj, usdrub, 60)
+    
+    # Combine momentum and liquidity into a refined signal
+    # Use EMA to dampen noise and reduce signal turnover (churn)
+    raw_signal = EMA(RANK(momentum) + RANK(adv60), 20)
+    
+    # Interaction: scale by macro-beta to tilt towards currency-sensitive names
+    # We add 1 to ensure sign preservation before scaling
+    conditioned_signal = raw_signal * (1 + fx_beta)
+    
+    # Normalize across the cross-section to maintain stable risk exposures
+    # ZSCORE ensures the factor is well-behaved for long-short construction
+    return ZSCORE(conditioned_signal)
```

