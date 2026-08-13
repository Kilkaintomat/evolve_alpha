# Фактор `a1d442fd` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_SUM, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Price Momentum: 20-day return to capture medium-term trends
    returns = (close / SHIFT(close, 20)) - 1
    
    # 2. Abnormal Volume: Isolate institutional flow from secular growth
    vol_sma = volume.rolling(60).mean()
    abnormal_vol = volume / (vol_sma + 1e-12)
    
    # 3. Risk-scaling: Parkinson range captures intraday noise (volatility)
    # Normalized to the 20-day mean to focus on relative shifts in volatility
    parkinson = (high / (low + 1e-12)).apply(lambda x: x**2 / 4 / 0.693).rolling(20).mean()
    vol_scaler = 1.0 / (parkinson + 0.1)
    
    # Combine: Rank momentum in high-conviction (abnormal volume) and low-noise environments
    # The multiplication targets the interaction of liquidity and price strength
    factor = returns * abnormal_vol * vol_scaler
    
    # 4. Smoothing: EMA reduces signal churn and turnover costs
    # ZSCORE ensures stable cross-sectional ranking
    smoothed = EMA(factor, span=10)
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3267 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4027 | она же до штрафа за оборот |
| `rank_ic` | +0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7273 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1757 | RankICIR на окне допуска |
| `sharpe_val` | +0.7337 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8581 | Calmar там же |
| `mdd_val` | +0.3606 | максимальная просадка там же |
| `b2_sharpe` | +2.5201 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5184 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0906 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.4246 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9822 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4acd96ac`; explore=`b24f90c2`; inspirations=`3549d991`, `26a44490`

## Why this mutation
I have replaced the basic volume-direction accumulation with a liquidity-adjusted, volatility-scaled momentum signal. This new mechanism incorporates an 'abnormal' volume factor to isolate institutional flow and a Parkinson volatility scaler to dampen risk, aiming to reduce the high MDD and style correlation identified in the original mechanism.

## Insights used
- mechanism_expansion
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced cumulative volume direction with a volatility-normalized, volume-weighted momentum score.** — By scaling price momentum by 'abnormal' volume and dividing by Parkinson volatility, we target institutional quality and risk-adjusted alpha, moving away from simple and highly correlated volume-sum mechanisms.
2. **Introduced a volatility-scaling term using Parkinson range.** — This addresses the high MDD and instability observed in previous iterations by dampening signals from highly volatile, noisy regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a1d442fd` | 3 | evolved | +1.3267 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4acd96ac.py
+++ child/a1d442fd.py
@@ -1,28 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_MEAN
+from helper import TS_SUM, EMA, ZSCORE, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data into wide format
+    # Extract raw data into wide format for calculation
     close = panel['close'].unstack('secid')
-    value = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     
-    # Calculate 20-day return for momentum component
-    price_momentum = close / close.shift(20) - 1
+    # 1. Price Momentum: 20-day return to capture medium-term trends
+    returns = (close / SHIFT(close, 20)) - 1
     
-    # Calculate 20-day average daily turnover to estimate liquidity
-    avg_value = TS_MEAN(value, 20)
+    # 2. Abnormal Volume: Isolate institutional flow from secular growth
+    vol_sma = volume.rolling(60).mean()
+    abnormal_vol = volume / (vol_sma + 1e-12)
     
-    # Define raw anomaly: Volume-weighted price momentum
-    # Higher volume during trends implies stronger institutional backing
-    raw_signal = price_momentum * (avg_value / avg_value.rolling(252).mean())
+    # 3. Risk-scaling: Parkinson range captures intraday noise (volatility)
+    # Normalized to the 20-day mean to focus on relative shifts in volatility
+    parkinson = (high / (low + 1e-12)).apply(lambda x: x**2 / 4 / 0.693).rolling(20).mean()
+    vol_scaler = 1.0 / (parkinson + 0.1)
     
-    # Macro-tilt: Multiply by USDRUB trend to account for currency-induced market regime shifts
-    # USDRUB acts as a proxy for systemic risk in the Russian market
-    macro_tilt = usdrub / usdrub.shift(60) - 1
-    factor = raw_signal.multiply(macro_tilt, axis=0)
+    # Combine: Rank momentum in high-conviction (abnormal volume) and low-noise environments
+    # The multiplication targets the interaction of liquidity and price strength
+    factor = returns * abnormal_vol * vol_scaler
     
-    # Smooth the resulting factor with EMA to improve signal stability and reduce churn
-    # This addresses the high turnover issue noted in the exploration lineage
-    return EMA(factor, 10)+    # 4. Smoothing: EMA reduces signal churn and turnover costs
+    # ZSCORE ensures stable cross-sectional ranking
+    smoothed = EMA(factor, span=10)
+    return ZSCORE(smoothed)
```

