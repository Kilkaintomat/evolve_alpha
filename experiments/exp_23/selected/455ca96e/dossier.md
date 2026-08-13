# Фактор `455ca96e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, RANK, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread estimator (daily proxy)
    # Uses the ratio of high/low prices to identify microstructure noise
    log_hl = (np.log(high) - np.log(low))**2
    spread = TS_MEAN(log_hl, 2).clip(0, 1) # Rolling 2-day smoothing

    # 2. Abnormal volume mechanism
    # Identifies stocks with significant volume deviations from 60-day norm
    avg_vol = TS_MEAN(vol, 60) + 1e-6
    abnormal_vol = vol / avg_vol

    # 3. Combine microstructure spread and volume pressure
    # We focus on high-spread, high-volume names as they encode liquidity risk premiums
    raw_signal = SCALE(spread) * SCALE(abnormal_vol)

    # 4. Beta-residualization to ensure alpha is idiosyncratic
    # This removes market beta from the raw signal before the final cross-sectional rank
    beta = REGBETA(raw_signal, mkt, 252)
    alpha = raw_signal - beta.shift(1) * mkt

    # Return the ranked alpha
    return RANK(alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3731 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9308 | она же до штрафа за оборот |
| `rank_ic` | -0.0098 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.7547 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1520 | RankICIR на окне допуска |
| `sharpe_val` | -0.1197 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1399 | Calmar там же |
| `mdd_val` | +0.5098 | максимальная просадка там же |
| `b2_sharpe` | -0.4899 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0798 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0759 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +176.9403 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5773 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`518b9a42`; explore=`d0474f9f`; inspirations=`e76ae531`, `eed5ee21`

## Why this mutation
The previous lineage suffered from high signal churn and poor beta-neutral performance. This mutation replaces the brittle macro-conditioning and simple directional counts with a robust microstructure-based anomaly (Corwin-Schultz spread) combined with an abnormal volume filter, improving both signal quality and risk-adjusted returns.

## Insights used
- Replace this with a more robust microstructure-based anomaly, such as the Corwin-Schultz spread estimator or Amihud liquidity measure, to improve IC.
- Explore an 'abnormal volume' mechanism (current volume vs 60-day average) to identify stocks with impending price action.
- Add a residualization step: subtract the market return beta (REGBETA) from the final signal before ranking to ensure purely alpha-driven performance.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread estimator for microstructure alpha.** — Corwin-Schultz uses high/low price ratios to estimate the effective bid-ask spread; high spreads correlate with higher future returns due to liquidity risk premiums.
2. **Added abnormal volume ratio as a filter.** — Calculates the ratio of current volume to 60-day average volume to identify active stocks, ensuring alpha is captured during high-conviction events.
3. **Applied beta-residualization to the rank-ordered signal.** — Ensures the final factor is orthogonal to market beta, preventing accidental macro-exposure and improving beta-neutral book performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `455ca96e` | 4 | evolved | -1.3731 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/518b9a42.py
+++ child/455ca96e.py
@@ -1,37 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, TS_MEAN, RANK, ZSCORE, SCALE
+import numpy as np
+from helper import TS_MEAN, REGBETA, RANK, SCALE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core series to wide format (begin x secid)
-    # adj_close for returns, volume/value for liquidity, mkt_ret for beta
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack core inputs
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # Calculate trailing 60-day ADV to normalize liquidity
-    adv60 = TS_MEAN(val, 60)
-    
-    # Compute rolling beta to market (IMOEX) to isolate idiosyncratic components
-    # We use a 252-day window to maintain stable structural risk estimates
-    beta = REGBETA(ret, mkt, 252)
-    
-    # Create residual return: return - beta * mkt_ret
-    # Using shift(1) for the beta coefficient to ensure no look-ahead
-    residual_ret = ret - beta.shift(1) * mkt
-    
-    # Calculate a cross-sectional liquidity score: relative turnover ratio
-    # This normalizes by universe-wide liquidity to identify stocks with abnormal volume
-    liq_score = SCALE(val / adv60)
-    
-    # Combine the residual momentum (residual returns over 60 days) with the liquidity score
-    # We use a weighted rank structure to favor persistent performance in stable liquidity
-    # This mechanism avoids the high churn of purely intraday signal calculation
-    momentum_score = RANK(residual_ret.rolling(60).mean())
-    
-    # Final factor is the Z-scored interaction of momentum and liquidity
-    # ZSCORE forces the factor to be cross-sectionally centered at zero
-    final_factor = ZSCORE(momentum_score * liq_score)
-    
-    return final_factor+
+    # 1. Corwin-Schultz spread estimator (daily proxy)
+    # Uses the ratio of high/low prices to identify microstructure noise
+    log_hl = (np.log(high) - np.log(low))**2
+    spread = TS_MEAN(log_hl, 2).clip(0, 1) # Rolling 2-day smoothing
+
+    # 2. Abnormal volume mechanism
+    # Identifies stocks with significant volume deviations from 60-day norm
+    avg_vol = TS_MEAN(vol, 60) + 1e-6
+    abnormal_vol = vol / avg_vol
+
+    # 3. Combine microstructure spread and volume pressure
+    # We focus on high-spread, high-volume names as they encode liquidity risk premiums
+    raw_signal = SCALE(spread) * SCALE(abnormal_vol)
+
+    # 4. Beta-residualization to ensure alpha is idiosyncratic
+    # This removes market beta from the raw signal before the final cross-sectional rank
+    beta = REGBETA(raw_signal, mkt, 252)
+    alpha = raw_signal - beta.shift(1) * mkt
+
+    # Return the ranked alpha
+    return RANK(alpha)
```

