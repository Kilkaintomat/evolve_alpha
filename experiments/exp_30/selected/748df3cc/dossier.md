# Фактор `748df3cc` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # VWAP-based liquidity pressure proxy: relative cost
    vwap = val / (vol + 1e-9)
    liquidity_pressure = vwap / adj_c
    
    # Parkinson volatility proxy (20-bar) for faster noise scaling
    parkinson_vol = (hi / lo).rolling(20).mean()
    
    # Beta-neutralized returns to isolate idiosyncratic component
    ret = adj_c / SHIFT(adj_c, 1) - 1
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # 5-bar return jump component to capture microstructure reversal/momentum
    ret_5 = adj_c / SHIFT(adj_c, 5) - 1
    
    # Combine idiosyncratic reversal (60-bar min) with short-term jump dynamics
    # Scaling by liquidity pressure and volatility to normalize signal impact
    reversal_raw = beta_neutral_ret.rolling(60).min()
    raw_signal = (reversal_raw + 0.5 * ret_5) / (liquidity_pressure * parkinson_vol + 1e-6)
    
    # Smoothed signal using 15-bar DECAYLINEAR to improve agility and reduce turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 15)
    
    # Cross-sectional ZSCORE to stabilize relative ranking for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7752 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3938 | она же до штрафа за оборот |
| `rank_ic` | +0.0139 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9946 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0648 | RankICIR на окне допуска |
| `sharpe_val` | +1.4714 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8428 | Calmar там же |
| `mdd_val` | +0.3701 | максимальная просадка там же |
| `b2_sharpe` | -0.4440 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1351 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0405 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +247.4485 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9912 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7300 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ab9b9cc9`; explore=`d0adbe5d`; inspirations=`b65b2140`, `fb52ac52`

## Why this mutation
The current factor suffers from high signal turnover despite slow rank autocorrelation. I am reducing the smoothing window and introducing an intraday momentum jump component to improve responsiveness and capture faster microstructure alpha, while keeping the beta-residualization to maintain style neutrality.

## Insights used
- [turnover_reduction][harmful][high]
- [signal_refinement][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 60 to 15 bars.** — High signal turnover (73.3) indicates the previous 60-bar window was too rigid for the market environment. Reducing this window improves signal agility and responsiveness, directly addressing the turnover penalty while maintaining rank stability.
2. **Added a short-term 5-bar return momentum component to the reversal signal.** — Integrating a faster return jump (5-bar) allows the factor to catch short-term microstructure anomalies that the existing long-term 60-bar reversal missed, improving the information horizon and predictive power.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `748df3cc` | 6 | evolved | +0.7752 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ab9b9cc9` | 2 | evolved | -0.2171 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ab9b9cc9.py
+++ child/748df3cc.py
@@ -1,27 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
+    # Unstack data to wide format for cross-sectional operations
+    adj_c = panel['adj_close'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    hi = panel['high'].unstack('secid')
     val = panel['value'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # VWAP estimation: value / volume, handle potential zero volume with fillna
-    vwap = val / vol.replace(0, float('nan'))
+    # VWAP-based liquidity pressure proxy: relative cost
+    vwap = val / (vol + 1e-9)
+    liquidity_pressure = vwap / adj_c
     
-    # Divergence signal: (VWAP - Close) / Close captures immediate liquidity pressure
-    divergence = (vwap - c) / c
+    # Parkinson volatility proxy (20-bar) for faster noise scaling
+    parkinson_vol = (hi / lo).rolling(20).mean()
     
-    # Residualize against market returns to isolate idiosyncratic component
-    beta = REGBETA(divergence, mkt, 250)
-    residual_signal = divergence - (SHIFT(beta, 1) * mkt)
+    # Beta-neutralized returns to isolate idiosyncratic component
+    ret = adj_c / SHIFT(adj_c, 1) - 1
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
     
-    # Apply 60-bar decay to force persistence and reduce turnover cost
-    # This addresses the high-frequency churn identified in previous iterations
-    smoothed_signal = DECAYLINEAR(residual_signal, 60)
+    # 5-bar return jump component to capture microstructure reversal/momentum
+    ret_5 = adj_c / SHIFT(adj_c, 5) - 1
     
-    # Cross-sectional ZSCORE to normalize cross-section for the long-only book
+    # Combine idiosyncratic reversal (60-bar min) with short-term jump dynamics
+    # Scaling by liquidity pressure and volatility to normalize signal impact
+    reversal_raw = beta_neutral_ret.rolling(60).min()
+    raw_signal = (reversal_raw + 0.5 * ret_5) / (liquidity_pressure * parkinson_vol + 1e-6)
+    
+    # Smoothed signal using 15-bar DECAYLINEAR to improve agility and reduce turnover
+    smoothed_signal = DECAYLINEAR(raw_signal, 15)
+    
+    # Cross-sectional ZSCORE to stabilize relative ranking for the long-only book
     return ZSCORE(smoothed_signal)
```

