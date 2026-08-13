# Фактор `7103582c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; use adj_close for momentum and high/low for vol
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate return momentum: 20-day trend as per established lineage success
    momentum = c - c.shift(20)
    
    # Parkinson range volatility: (ln(H/L))^2 to capture intraday dispersion
    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    
    # Liquidity-adjusted momentum: uses turnover as a robustness proxy
    avg_turnover = TS_MEAN(turnover_ratio, 20)
    liquidity_signal = momentum / (avg_turnover + 1e-9)
    
    # Risk-adjust by Parkinson volatility instead of simple return standard deviation
    # This provides a more structural view of regimes compared to historical returns
    scaled_signal = liquidity_signal / (parkinson + 1e-9)
    
    # Smooth the signal using a 24-bar DECAYLINEAR to lower turnover and churn
    # Balancing the responsiveness of the momentum with the cost of execution
    smoothed_signal = DECAYLINEAR(scaled_signal, 24)
    
    # Neutralize the signal against market returns using a rolling regression
    # Captures idiosyncratic alpha by removing systemic beta exposure
    beta = REGBETA(smoothed_signal, mkt, 60)
    neutral_signal = smoothed_signal - (beta * mkt)
    
    # Return the Z-scored signal for consistent cross-sectional ranking
    return ZSCORE(neutral_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9060 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0034 | она же до штрафа за оборот |
| `rank_ic` | +0.0229 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2858 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2198 | RankICIR на окне допуска |
| `sharpe_val` | +0.5945 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8261 | Calmar там же |
| `mdd_val` | +0.3063 | максимальная просадка там же |
| `b2_sharpe` | +1.1222 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1386 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0752 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.9448 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9490 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9844 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`35729aec`; explore=`69548b5d`; inspirations=`8cd9bb86`, `cb7fde20`

## Why this mutation
The current factor suffers from high signal turnover due to a responsive but noisy momentum-liquidity mechanism. I am introducing a Parkinson-range volatility scalar to refine the risk adjustment beyond simple standard deviation and extending the smoothing window to lower signal turnover, thereby improving the fitness score by reducing the turnover regularizer.

## Insights used
- [mechanism_mutation][beneficial][high]
- [turnover_optimization][rigid][high]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a Parkinson-range volatility scalar for risk-adjusted ranking.** — Replacing simple return-based standard deviation with the Parkinson range (High/Low) captures intraday volatility dispersion more accurately, which reduces signal noise and improves robustness across market regimes.
2. **Increased signal smoothing window (DECAYLINEAR) from 12 to 24 bars.** — Extending the decay window directly addresses high signal turnover (originally 40.8) by dampening daily oscillations, lowering the turnover regularizer penalty without sacrificing the underlying alpha signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7103582c` | 5 | evolved | +1.9060 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `35729aec` | 1 | seed | +0.6787 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/35729aec.py
+++ child/7103582c.py
@@ -1,11 +1,38 @@
-"""Alpha158 RSQR30: R-squared of close on the time ramp over 30 bars. qlib Alpha158DL.get_feature_config() feature; how linear the trend is over the window. Data: close."""
 from __future__ import annotations
-
+import numpy as np
 import pandas as pd
-
-from seed_pools.ops import RSQUARE_T
-
+from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return RSQUARE_T(c, 30)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking data to wide format; use adj_close for momentum and high/low for vol
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    turnover_ratio = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    
+    # Calculate return momentum: 20-day trend as per established lineage success
+    momentum = c - c.shift(20)
+    
+    # Parkinson range volatility: (ln(H/L))^2 to capture intraday dispersion
+    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
+    
+    # Liquidity-adjusted momentum: uses turnover as a robustness proxy
+    avg_turnover = TS_MEAN(turnover_ratio, 20)
+    liquidity_signal = momentum / (avg_turnover + 1e-9)
+    
+    # Risk-adjust by Parkinson volatility instead of simple return standard deviation
+    # This provides a more structural view of regimes compared to historical returns
+    scaled_signal = liquidity_signal / (parkinson + 1e-9)
+    
+    # Smooth the signal using a 24-bar DECAYLINEAR to lower turnover and churn
+    # Balancing the responsiveness of the momentum with the cost of execution
+    smoothed_signal = DECAYLINEAR(scaled_signal, 24)
+    
+    # Neutralize the signal against market returns using a rolling regression
+    # Captures idiosyncratic alpha by removing systemic beta exposure
+    beta = REGBETA(smoothed_signal, mkt, 60)
+    neutral_signal = smoothed_signal - (beta * mkt)
+    
+    # Return the Z-scored signal for consistent cross-sectional ranking
+    return ZSCORE(neutral_signal)
```

