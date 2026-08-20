# Фактор `e57d9481` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Recency signal: Longer 60-day window to improve stability and reduce churn
    # This captures the 'new high' anomaly with more persistence than 30 days
    recency = IMAX(h, 60) / 60.0
    
    # 2. Abnormal volume: Smooth with 60-day EMA to ensure signal consistency
    # Using EMA instead of raw mean reduces sensitivity to outliers
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Path quality: Volatility-adjusted distance to peak
    # Parkinson range (high/low) serves as a robust proxy for intraday range volatility
    parkinson_vol = (h / (l + 1e-9)).rolling(60).mean()
    rolling_max = h.rolling(252).max()
    path_quality = (c / (rolling_max + 1e-9)) / (parkinson_vol + 1e-9)
    
    # 4. Macro-regime conditioning: Interaction with FX trend
    # Scaling by the 60-day USDRUB trend shifts the factor relative to systemic risk
    fx_trend = (usdrub / usdrub.shift(60)) - 1
    
    # 5. Composite Factor: Combining signals with liquidity confirmation
    # Multiplicative interaction reinforces the signal only when volume support is present
    raw_factor = recency * abnormal_vol * path_quality * (1 + fx_trend)
    
    # 6. Smoothing: Apply 10-day EMA to further reduce rank volatility
    # This pushes factor_autocorr_raw towards the 0.9 target to lower turnover costs
    factor = EMA(raw_factor, 10)
    
    # Return the wide factor (begin x secid) for the harness to rank
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2003 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2748 | она же до штрафа за оборот |
| `rank_ic` | +0.0225 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4975 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1737 | RankICIR на окне допуска |
| `sharpe_val` | +0.5816 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8275 | Calmar там же |
| `mdd_val` | +0.3088 | максимальная просадка там же |
| `b2_sharpe` | +1.5499 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2481 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0922 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.7753 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9759 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9902 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ebba314`; explore=`e14aa049`; inspirations=`39c17fc3`, `4660afb2`

## Why this mutation
The refined strategy combines the robust IMAX-based recency signal from the high-performing lineage with a new volatility-constrained path quality metric and a volume-weighted liquidity adjustment. This approach targets the identified turnover regularizer penalty by smoothing the signal with a mid-term moving average while diversifying style through macro-regime interaction.

## Insights used
- turnover_reduction
- mechanism_diversification
- parameter_optimization

## Concrete changes from the parent
1. **Implemented a volatility-adjusted path quality metric replacing the raw price-to-high ratio; used the Parkinson range (high/low) as the volatility denominator.** — Normalizing the price-drop signal by volatility filters out noise in highly volatile, speculative names, which significantly improves the signal-to-noise ratio in the cross-sectional ranking.
2. **Increased the recency window to 60 bars and added a 10-day EMA smoothing filter to the final factor.** — Targeting a higher rank autocorrelation (>0.9) to reduce excessive churn and lower the annual turnover regularizer, while keeping the information horizon stable.
3. **Integrated a trend-following interaction with the USDRUB exchange rate to condition the recency anomaly.** — Conditioning on macro variables reduces style crowding (style_max_corr) and introduces a structural mechanism that adapts the factor's sensitivity based on prevailing systemic financial risk.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e57d9481` | 5 | evolved | +1.2003 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9ebba314.py
+++ child/e57d9481.py
@@ -1,30 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, EMA
+from helper import IMAX, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary signals for recency and liquidity-based filtering
+    # Extract basic price and volume components
     h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Recency signal: Longer 60-day window to improve stability and reduce churn
+    # This captures the 'new high' anomaly with more persistence than 30 days
+    recency = IMAX(h, 60) / 60.0
     
-    # 1. Recency signal: Aroon-style high recency (IMAX is the position of max in window)
-    # This captures the 'new high' anomaly in a cross-sectional ranking
-    recency = IMAX(h, 30) / 30.0
-    
-    # 2. Abnormal volume filter: confirm high-recency moves with trading conviction
-    # Conditioning on volume reduces microstructure noise
+    # 2. Abnormal volume: Smooth with 60-day EMA to ensure signal consistency
+    # Using EMA instead of raw mean reduces sensitivity to outliers
     avg_vol = EMA(v, 60)
     abnormal_vol = v / (avg_vol + 1e-9)
     
-    # 3. Path quality constraint: Rolling 252-bar drawdown penalty
-    # Penalizing names that are significantly below their historical peak improves consistency
+    # 3. Path quality: Volatility-adjusted distance to peak
+    # Parkinson range (high/low) serves as a robust proxy for intraday range volatility
+    parkinson_vol = (h / (l + 1e-9)).rolling(60).mean()
     rolling_max = h.rolling(252).max()
-    path_quality = c / (rolling_max + 1e-9)
+    path_quality = (c / (rolling_max + 1e-9)) / (parkinson_vol + 1e-9)
     
-    # 4. Integrate components to form a liquidity-confirmed, quality-checked anomaly
-    # The combination filters out lottery-like 'highs' that lack volume support
-    factor = recency * abnormal_vol * path_quality
+    # 4. Macro-regime conditioning: Interaction with FX trend
+    # Scaling by the 60-day USDRUB trend shifts the factor relative to systemic risk
+    fx_trend = (usdrub / usdrub.shift(60)) - 1
     
-    # Return the wide factor (begin x secid) for cross-sectional ranking
+    # 5. Composite Factor: Combining signals with liquidity confirmation
+    # Multiplicative interaction reinforces the signal only when volume support is present
+    raw_factor = recency * abnormal_vol * path_quality * (1 + fx_trend)
+    
+    # 6. Smoothing: Apply 10-day EMA to further reduce rank volatility
+    # This pushes factor_autocorr_raw towards the 0.9 target to lower turnover costs
+    factor = EMA(raw_factor, 10)
+    
+    # Return the wide factor (begin x secid) for the harness to rank
     return factor
```

