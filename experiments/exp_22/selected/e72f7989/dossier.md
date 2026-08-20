# Фактор `e72f7989` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Use 60-day residual return for regime responsiveness
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    mom = EMA(res_ret, 60)
    
    # 2. Liquidity Shock: Current turnover vs 60-day median
    # Signals regime shifts by highlighting abnormal volume activity
    med_v = TS_MEAN(v, 60)
    liq_shock = v / med_v.replace(0.0, np.nan)
    
    # 3. Volatility Normalization: Parkinson range for structural noise
    parkinson = (np.log(h / l + 1e-6) ** 2)
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 4. Composite Alpha: Interaction term between momentum and liquidity shock
    # Scaling momentum by liquidity shock creates a non-linear alpha component
    raw_signal = RANK(mom * (1.0 + RANK(liq_shock))) * vol_scaler
    
    # 5. Smoothing: DECAYLINEAR(60) reduces churn and prevents signal overfitting
    # Linear decay is more robust than EMA for persistent alpha trends
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5160 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5406 | она же до штрафа за оборот |
| `rank_ic` | +0.0354 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1679 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3609 | RankICIR на окне допуска |
| `sharpe_val` | +1.1387 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4999 | Calmar там же |
| `mdd_val` | +0.2434 | максимальная просадка там же |
| `b2_sharpe` | +2.2360 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3906 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1536 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.8360 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9929 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7fd1e3a`; explore=`6ce92d29`; inspirations=`64a9f372`, `af52efe2`

## Why this mutation
This mutation targets the low Martin recency and high style correlation by introducing a liquidity-aware residual momentum mechanism. By replacing static trend components with a liquidity-shock ratio and volatility-adjusted residuals, the factor reduces reliance on crowded momentum styles while improving regime consistency.

## Insights used
- [style_diversification][harmful][high]
- [mechanism_mutation][beneficial][high]
- [microstructure_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an adaptive liquidity-shock ratio to dynamically weight the momentum signal.** — Replacing static trend components with a ratio of current turnover to 60-day median turnover adds an uncorrelated microstructure signal, reducing style correlation with plain momentum clones.
2. **Shifted to volatility-adjusted idiosyncratic residuals using a 60-day window.** — Replacing long-term 252-day trends with 60-day responsive beta-residuals aligns the factor's 'memory' with market microstructure dynamics, improving the Martin recency and regime robustness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e72f7989` | 11 | evolved | +3.5160 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f7fd1e3a` | 7 | evolved | +3.6530 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ae30a5f4` | 6 | evolved | +1.5113 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f7fd1e3a.py
+++ child/e72f7989.py
@@ -1,33 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_STD
+from helper import RANK, EMA, DECAYLINEAR, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking required data for cross-sectional operations
+    # Unstack core data components
+    c = panel['close'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-
-    # 1. Beta-Residual Return: Isolate idiosyncratic component. Using 250-day window for stable beta estimate.
-    beta = REGBETA(ret, mkt_ret, 250)
+    
+    # 1. Idiosyncratic Momentum: Use 60-day residual return for regime responsiveness
+    beta = REGBETA(ret, mkt_ret, 60)
     res_ret = ret - beta.shift(1) * mkt_ret
-
-    # 2. Parkinson Volatility: Measure structural daily noise. High range often precedes drift reversal.
-    parkinson = np.log(h / l + 1e-6)
+    mom = EMA(res_ret, 60)
     
-    # 3. Structural Momentum Signal: 60-day trend of residual returns normalized by Parkinson vol.
-    # This hybrid captures the 'quality' of the momentum, favoring low-volatility trends.
-    trend = EMA(res_ret, 60) / (EMA(parkinson, 20) + 1e-9)
-
-    # 4. Composite Alpha: Rank-based construction ensures cross-sectional robustness.
-    # Combining trend persistence with a contrarian range-volatility component.
-    raw_signal = RANK(trend) - RANK(parkinson)
-
-    # 5. Temporal Smoothing: Apply 40-day EMA to reduce churn (turnover_reg).
-    # This moves the factor into the 'slow/stable' category to avoid transaction cost penalties.
-    final_factor = EMA(raw_signal, 40)
-
-    return final_factor+    # 2. Liquidity Shock: Current turnover vs 60-day median
+    # Signals regime shifts by highlighting abnormal volume activity
+    med_v = TS_MEAN(v, 60)
+    liq_shock = v / med_v.replace(0.0, np.nan)
+    
+    # 3. Volatility Normalization: Parkinson range for structural noise
+    parkinson = (np.log(h / l + 1e-6) ** 2)
+    vol_scaler = 1.0 / (TS_MEAN(parkinson, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    
+    # 4. Composite Alpha: Interaction term between momentum and liquidity shock
+    # Scaling momentum by liquidity shock creates a non-linear alpha component
+    raw_signal = RANK(mom * (1.0 + RANK(liq_shock))) * vol_scaler
+    
+    # 5. Smoothing: DECAYLINEAR(60) reduces churn and prevents signal overfitting
+    # Linear decay is more robust than EMA for persistent alpha trends
+    return DECAYLINEAR(raw_signal, 60)
```

