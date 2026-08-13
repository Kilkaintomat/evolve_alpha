# Фактор `b488b70b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for microstructure calculation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Corwin-Schultz Spread estimation
    # The spread is estimated using the ratio of log-range squares over 2 days vs 1 day.
    # This captures the microstructure cost of liquidity as an alpha factor.
    log_range_2d = np.log(high.rolling(2).max() / low.rolling(2).min())**2
    log_range_1d = np.log(high / (low + 1e-9))**2
    
    # Calculate the spread with a sliding window to represent liquidity stress
    # S = (2 * (exp(beta)-1)) / (1 + exp(beta)), where beta is derived from log ranges
    # We use a smoothed version over 20 days to ensure numerical stability.
    beta = (log_range_2d.rolling(20).mean() / 2.0).apply(np.sqrt) + \
           (log_range_1d.rolling(2).mean() / 2.0).apply(np.sqrt)
    
    gamma = (np.log(3.0) / (np.log(2.0))) * beta
    spread = (2.0 * (np.exp(gamma) - 1.0)) / (1.0 + np.exp(gamma))
    
    # 2. Signal Persistence and Smoothing
    # Using a 120-day decay to prioritize long-term micro-anomalies over short-term noise.
    # This addresses the high turnover penalty seen in previous iterations.
    smoothed_signal = DECAYLINEAR(spread, 120)
    
    # 3. Cross-sectional standardization
    # ZSCORE ensures stable ranking across the 50-stock universe for beta-neutral book construction.
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1256 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1409 | она же до штрафа за оборот |
| `rank_ic` | -0.0192 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.5798 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2574 | RankICIR на окне допуска |
| `sharpe_val` | +0.0114 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1799 | Calmar там же |
| `mdd_val` | +0.5445 | максимальная просадка там же |
| `b2_sharpe` | -0.3484 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0747 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1269 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.0923 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9994 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9672 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`46d91edd`; explore=`91cd8af6`; inspirations=`121487b7`, `3075352a`

## Why this mutation
The previous attempt at a complex multi-factor composite failed due to extreme turnover and short information horizons. This evolution simplifies the signal by replacing momentum-volume interactions with a pure microstructure mechanism (Corwin-Schultz spread), which provides a more robust, style-diverse alpha source.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short, leading to excessive turnover (100.9) and high costs. Increase the DECAYLINEAR smoothing window beyond 90 to prioritize persistent alpha.
- [strategy_mutation][beneficial][high]: The 'conviction' term (CORR(ret, v, 60)) is a classic momentum-volume interaction. Abandoning this 'momentum' family for a 'microstructure' mechanism (e.g., Corwin-Schultz spread) will reduce 'style_max_corr' and improve diversity.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimation to capture microstructure alpha.** — Microstructure spreads are inherently more persistent and less correlated with traditional trend/momentum factors than volume-interaction measures. This shifts the alpha source to a more diverse niche.
2. **Increased signal persistence using a 120-bar DECAYLINEAR smoothing window.** — Based on the high turnover observed in previous iterations, a longer smoothing window is required to filter noise and lower the turnover penalty, ensuring the factor remains robust.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b488b70b` | 10 | evolved | +1.1256 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `46d91edd` | 4 | evolved | +1.5842 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/46d91edd.py
+++ child/b488b70b.py
@@ -1,33 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, REGBETA, DECAYLINEAR, RANK
+import numpy as np
+from helper import RANK, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data into wide frames for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    value = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Idiosyncratic Momentum: Beta-residualized returns isolate firm-specific alpha
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Amihud Liquidity Proxy: Capture liquidity risk premiums
-    # High value/volume ratio relative to return indicates price impact per unit of volume
-    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(30).mean()
-
-    # 3. Macro Regime Gate: Scale signal by USDRUB trend to handle macro-exposure risk
-    # Reducing exposure when USDRUB trends against the market helps drawdown management
-    usr_trend = (usdrub / usdrub.shift(20)) - 1
-    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(60).mean())
-
-    # 4. Integrate Mechanism: Combine Liquidity Risk with Momentum and Regime Gate
-    # Using DECAYLINEAR for persistence and low turnover
-    raw_signal = resid_ret * amihud * regime_gate
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
-
-    # 5. Cross-sectional Ranking: Final alpha generation for the beta-neutral book
-    return RANK(smoothed_signal)+    # Unstacking raw data for microstructure calculation
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    
+    # 1. Corwin-Schultz Spread estimation
+    # The spread is estimated using the ratio of log-range squares over 2 days vs 1 day.
+    # This captures the microstructure cost of liquidity as an alpha factor.
+    log_range_2d = np.log(high.rolling(2).max() / low.rolling(2).min())**2
+    log_range_1d = np.log(high / (low + 1e-9))**2
+    
+    # Calculate the spread with a sliding window to represent liquidity stress
+    # S = (2 * (exp(beta)-1)) / (1 + exp(beta)), where beta is derived from log ranges
+    # We use a smoothed version over 20 days to ensure numerical stability.
+    beta = (log_range_2d.rolling(20).mean() / 2.0).apply(np.sqrt) + \
+           (log_range_1d.rolling(2).mean() / 2.0).apply(np.sqrt)
+    
+    gamma = (np.log(3.0) / (np.log(2.0))) * beta
+    spread = (2.0 * (np.exp(gamma) - 1.0)) / (1.0 + np.exp(gamma))
+    
+    # 2. Signal Persistence and Smoothing
+    # Using a 120-day decay to prioritize long-term micro-anomalies over short-term noise.
+    # This addresses the high turnover penalty seen in previous iterations.
+    smoothed_signal = DECAYLINEAR(spread, 120)
+    
+    # 3. Cross-sectional standardization
+    # ZSCORE ensures stable ranking across the 50-stock universe for beta-neutral book construction.
+    return ZSCORE(smoothed_signal)
```

