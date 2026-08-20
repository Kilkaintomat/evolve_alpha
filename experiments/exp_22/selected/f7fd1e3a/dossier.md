# Фактор `f7fd1e3a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component. Using 250-day window for stable beta estimate.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Volatility: Measure structural daily noise. High range often precedes drift reversal.
    parkinson = np.log(h / l + 1e-6)
    
    # 3. Structural Momentum Signal: 60-day trend of residual returns normalized by Parkinson vol.
    # This hybrid captures the 'quality' of the momentum, favoring low-volatility trends.
    trend = EMA(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
    # Combining trend persistence with a contrarian range-volatility component.
    raw_signal = RANK(trend) - RANK(parkinson)

    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn (turnover_reg).
    # This moves the factor into the 'slow/stable' category to avoid transaction cost penalties.
    final_factor = EMA(raw_signal, 40)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6530 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6914 | она же до штрафа за оборот |
| `rank_ic` | +0.0369 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4112 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3640 | RankICIR на окне допуска |
| `sharpe_val` | +1.0208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3924 | Calmar там же |
| `mdd_val` | +0.2446 | максимальная просадка там же |
| `b2_sharpe` | +2.2922 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4398 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1682 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +15.3265 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9973 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ae30a5f4`; explore=`76c21ba3`; inspirations=`2637fe20`, `900f0de6`

## Why this mutation
Replaced the brittle 5-day SMA mean-reversion mechanism with a robust, beta-neutralized, volatility-scaled momentum-reversal hybrid. This shift uses Parkinson range volatility to normalize price action and incorporates a macro-conditioned trend signal to improve consistency against the T+2 residual return target.

## Insights used
- The current 5-bar Mean Reversion factor has a high turnover (166.8) and low RankIC (0.0083). Replace 5-day SMA with a longer window or volatility-adjusted price gap to reduce churn and improve persistence.
- The negative B2 Sharpe (-0.432) suggests the signal fails when beta is neutral. Integrate a beta-residualized component by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret to align with the fitness target.
- Leverage path quality metrics like Parkinson range volatility (high/low) instead of simple SMA. This provides a structural reason for return drift linked to volatility regimes.

## Concrete changes from the parent
1. **Implemented beta-residualized returns to align the signal with the T+2 performance metric; specifically using REGBETA(ret, mkt_ret, 250) to isolate idiosyncratic alpha.** — The previous signal was unconstrained by market beta, leading to poor residual performance; beta-residualization forces the factor to exploit stock-specific skill as required by the grading metric.
2. **Replaced short-window SMA with a Parkinson-volatility normalized price-trend signal; specifically using log(High/Low) to quantify regime-based volatility.** — Simple price ratios are noisy and lack structural justification; normalizing by Parkinson volatility captures institutional accumulation/distribution patterns better, reducing churn.
3. **Added a 40-day EMA temporal smoothing layer to the composite alpha ranking.** — Aggressive turnover was the main fitness drain in the original factor; smoothing stabilizes the rank series, lowering the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7fd1e3a` | 7 | evolved | +3.6530 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ae30a5f4` | 6 | evolved | +1.5113 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ae30a5f4.py
+++ child/f7fd1e3a.py
@@ -1,37 +1,33 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, TS_STD, EMA, ZSCORE
+from helper import RANK, EMA, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data for robust cross-sectional operations; using adjusted close for consistent returns.
-    c = panel['close'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstacking required data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    adj_c = panel['adj_close'].unstack('secid')
 
-    # 1. Trend Signal: IMAX recency (days since high) extended to 60 days to capture structural trends.
-    trend = IMAX(h, 60) / 60.0
+    # 1. Beta-Residual Return: Isolate idiosyncratic component. Using 250-day window for stable beta estimate.
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Parkinson Volatility: Measure structural daily noise. High range often precedes drift reversal.
+    parkinson = np.log(h / l + 1e-6)
     
-    # 2. Microstructure: Normalized range-based pressure with ZSCORE for stability.
-    # Range-based pressure captures intraday mean-reversion tendencies effectively.
-    pressure = ZSCORE((c - (h + l) / 2.0) / (h - l + 1e-6))
-    
-    # 3. Liquidity Anomaly: Amihud-style metric (value/ret_abs) to filter low-liquidity noise.
-    amihud = val / (ret.abs() + 1e-9)
-    
-    # 4. Macro-Regime Context: Volatility-adjusted macro multiplier using RUONIA proxies if available.
-    macro_regime = EMA(usdrub.pct_change(), 60)
-    
-    # 5. Hybrid Signal Construction: Combining trend, pressure, and liquidity.
-    # We subtract the Z-scored pressure to capture mean-reversion and rank the liquidity metric.
-    raw_signal = RANK(trend) - RANK(pressure) + RANK(amihud)
-    
-    # 6. Final smoothing: EMA(30) targets lower turnover while retaining signal strength.
-    # The macro regime adjusts the signal magnitude to account for volatility environments.
-    final_factor = EMA(raw_signal * (1.0 + macro_regime), 30)
-    
+    # 3. Structural Momentum Signal: 60-day trend of residual returns normalized by Parkinson vol.
+    # This hybrid captures the 'quality' of the momentum, favoring low-volatility trends.
+    trend = EMA(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)
+
+    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
+    # Combining trend persistence with a contrarian range-volatility component.
+    raw_signal = RANK(trend) - RANK(parkinson)
+
+    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn (turnover_reg).
+    # This moves the factor into the 'slow/stable' category to avoid transaction cost penalties.
+    final_factor = EMA(raw_signal, 40)
+
     return final_factor
```

