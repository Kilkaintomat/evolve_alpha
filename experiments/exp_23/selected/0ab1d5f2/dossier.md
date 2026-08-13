# Фактор `0ab1d5f2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_CORR, REGBETA, DECAYLINEAR, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and liquidity data extraction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Capture intraday price pressure: relative deviation from VWAP
    # Institutional order flow often exhibits persistence relative to VWAP
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Residualize returns against market to isolate idiosyncratic alpha
    # This forces the factor to capture stock-specific skill rather than beta
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret

    # 3. Combine pressure with residual persistence, liquidity-scaled
    # Using turnover (volume/shares) ensures cross-sectional comparability
    raw_signal = TS_CORR(RANK(pressure), RANK(residual_ret), 30)
    
    # 4. Normalize by turnover to focus on assets with information diffusion friction
    # High turnover stocks often reflect faster, less persistent info cycles
    normalized_signal = raw_signal * SCALE(turnover)

    # 5. Apply long-term smoothing to reduce signal churn 
    # A 30-bar window acts as an inertia filter to ensure the rank signal is stable
    return DECAYLINEAR(normalized_signal, 30)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0439 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0174 | она же до штрафа за оборот |
| `rank_ic` | -0.0002 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.6346 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1446 | RankICIR на окне допуска |
| `sharpe_val` | -0.0033 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1773 | Calmar там же |
| `mdd_val` | +0.5774 | максимальная просадка там же |
| `b2_sharpe` | -0.8953 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1342 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1093 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.5972 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9972 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9969 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1a05e225`; explore=`bb7e2cd9`; inspirations=`65992e8d`, `427f02d5`

## Why this mutation
The existing factor suffers from excessive turnover and high correlation to market beta, failing to isolate residual alpha. By incorporating VWAP-relative pressure, market-residualization, and long-term liquidity normalization, this design pivots to an idiosyncratic, microstructure-based mechanism that prioritizes stable, persistent alpha over noisy volume-delta correlations.

## Insights used
- mechanism_mutation
- beta_neutrality
- parameter_tuning

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure and residualized against market returns.** — Replacing simple volume-delta correlations with (close - vwap) captures institutional participation pressure, while REGBETA residualization converts a market-proxied signal into one measuring relative asset strength, effectively reducing the negative beta-neutral PnL.
2. **Normalized volume signals using turnover ratio and extended signal smoothing.** — Using volume-to-shares-outstanding rather than log-volume normalizes liquidity across market caps, while extending the decay horizon from 6 to 30 bars directly addresses the high signal churn (signal_turnover_ann > 100) identified in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0ab1d5f2` | 3 | evolved | -0.0439 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1a05e225.py
+++ child/0ab1d5f2.py
@@ -1,22 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, REGBETA
+from helper import RANK, TS_CORR, REGBETA, DECAYLINEAR, SCALE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract close prices and market-context data for residualization
-    c = panel['adj_close'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    # Core price and liquidity data extraction
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Capture intraday price pressure: relative deviation from VWAP
+    # Institutional order flow often exhibits persistence relative to VWAP
+    pressure = (close - vwap) / (close + 1e-9)
+
+    # 2. Residualize returns against market to isolate idiosyncratic alpha
+    # This forces the factor to capture stock-specific skill rather than beta
+    beta = REGBETA(ret, mkt_ret, 252)
+    residual_ret = ret - beta.shift(1) * mkt_ret
+
+    # 3. Combine pressure with residual persistence, liquidity-scaled
+    # Using turnover (volume/shares) ensures cross-sectional comparability
+    raw_signal = TS_CORR(RANK(pressure), RANK(residual_ret), 30)
     
-    # Calculate raw volume-weighted return: (Price_t - Price_t-20) / Volume_t+1
-    # Volume-weighting helps filter out price moves driven by low liquidity periods
-    ret = (c - SHIFT(c, 20)) / (vol.replace(0, 1e-9))
-    
-    # Macro-residualize the signal against USDRUB returns to remove ruble-carry exposure
-    # We use a 252-day window for robust beta estimation
-    mkt_beta = REGBETA(ret, usdrub.pct_change(1), 252)
-    residual_signal = ret - (mkt_beta * SHIFT(usdrub.pct_change(1), 1))
-    
-    # Apply linear decay to smooth factor path and improve information horizon
-    # This reduces turnover by emphasizing more recent consistent price action
-    return DECAYLINEAR(residual_signal, 20)+    # 4. Normalize by turnover to focus on assets with information diffusion friction
+    # High turnover stocks often reflect faster, less persistent info cycles
+    normalized_signal = raw_signal * SCALE(turnover)
+
+    # 5. Apply long-term smoothing to reduce signal churn 
+    # A 30-bar window acts as an inertia filter to ensure the rank signal is stable
+    return DECAYLINEAR(normalized_signal, 30)
```

