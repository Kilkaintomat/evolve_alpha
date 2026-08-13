# Фактор `628f8741` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK to keep influence relative and dampen extreme outliers
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency
    # 60 day window provides structural stability over noisy short-term price moves
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Regime Filter: Market volatility normalization
    # Provides stability against rapid market-wide reversals
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 4. Signal Synthesis: Combine gap and trend with long decay profiles
    # Increased gap decay to 240 to reduce high-frequency churn and turnover costs
    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 240) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
    
    # 5. Risk Adjustment: Parkinson volatility dampener
    # Replaced reactive std with range-based vol to better capture intraday tail risks
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Return final cross-sectional rank for stable long-only participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9817 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0745 | она же до штрафа за оборот |
| `rank_ic` | +0.0129 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7227 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1802 | RankICIR на окне допуска |
| `sharpe_val` | +0.1698 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3810 | Calmar там же |
| `mdd_val` | +0.4148 | максимальная просадка там же |
| `b2_sharpe` | -0.5206 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0843 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0293 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.1257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9439 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9342 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e083dec7`; explore=`0ce8174a`; inspirations=`19db83bc`, `a5ab777b`

## Why this mutation
Increased the DECAYLINEAR window for the overnight gap to improve signal persistence and reduce turnover. Replaced the 20-day standard deviation with Parkinson range volatility to provide a more stable, consistent risk-dampening mechanism, addressing drawdown consistency and Martin ratio concerns.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window for the overnight gap component from 60 to 240 days.** — High turnover (59.7) was driven by the fast-moving gap signal. Lengthening the decay profile stabilizes rank autocorrelation and reduces the turnover regularizer penalty.
2. **Replaced the 20-day return volatility penalty with a 60-day Parkinson range volatility dampener.** — Standard return volatility is too reactive; Parkinson volatility captures intraday range risk more effectively, improving the Martin ratio and drawdown consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e083dec7.py
+++ child/628f8741.py
@@ -1,42 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_STD
+from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for cross-sectional processing
+    # Unstack inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
+    c_prev = c.shift(1)
+
     # 1. Microstructure: Normalized overnight gap signal
-    # Log-return ensures linearity; RANK handles cross-sectional robustness better than ZSCORE here
-    overnight_gap = RANK(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+    # Use RANK to keep influence relative and dampen extreme outliers
+    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # Extended window to 60 for structural stability
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    # 2. Trend: Parkinson-vol-normalized consistency
+    # 60 day window provides structural stability over noisy short-term price moves
+    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
+    parkinson = log_range.rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. Fast Volatility Dampener
-    # 20-day realized volatility used to penalize sudden instability immediately
-    realized_vol = ret.rolling(20, min_periods=5).std() + 1e-9
-    vol_dampener = 1.0 / (1.0 + RANK(realized_vol))
+    # 3. Regime Filter: Market volatility normalization
+    # Provides stability against rapid market-wide reversals
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)
 
-    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
-    # Tanh provides a smooth transition to dampen signal in high-vol regimes
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
-
-    # 5. Signal Synthesis: Weighted combination using RANK for robustness
-    raw_signal = (0.5 * trend_consistency + 0.5 * overnight_gap) * vol_dampener
+    # 4. Signal Synthesis: Combine gap and trend with long decay profiles
+    # Increased gap decay to 240 to reduce high-frequency churn and turnover costs
+    raw_signal = (0.4 * DECAYLINEAR(overnight_gap, 240) + 0.6 * DECAYLINEAR(trend_consistency, 240)) * regime_mask
     
-    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
-    # Using 240/480 bars to aggressively lower annual turnover and improve autocorrelation
-    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 240) + 0.5 * DECAYLINEAR(raw_signal, 480)) * regime_mask
+    # 5. Risk Adjustment: Parkinson volatility dampener
+    # Replaced reactive std with range-based vol to better capture intraday tail risks
+    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
+    final_signal = raw_signal * dampener
     
-    # 7. Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_signal)+    # Return final cross-sectional rank for stable long-only participation
+    return RANK(final_signal)
```

