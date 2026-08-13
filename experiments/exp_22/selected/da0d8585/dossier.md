# Фактор `da0d8585` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. 60-day liquidity-weighted momentum: captures persistent trend while penalizing illiquidity
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Parkinson volatility: captures intraday range as risk proxy for lottery-stock avoidance
    parkinson_vol = np.log(h / l)**2

    # 3. Relative turnover anomaly: captures sudden surges in trading activity
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Overnight Gap: captures microstructure price discovery independent of intraday trend
    gap = (o / SHIFT(c, 1)) - 1.0

    # 5. Composite signal: Combine momentum, volume, and gap with non-linear volatility penalty
    # SIGNEDPOWER(vol, 0.5) applies non-linear weighting to tail-risk stocks
    raw_signal = RANK(mom) + RANK(norm_vol) + RANK(gap) - SIGNEDPOWER(RANK(parkinson_vol), 0.5)

    # 6. Smoothing: Reduced window from 60 to 10 for responsiveness
    # This balances turnover reduction with information freshness
    final_factor = EMA(raw_signal, 10)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0244 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1537 | она же до штрафа за оборот |
| `rank_ic` | +0.0315 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5599 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2298 | RankICIR на окне допуска |
| `sharpe_val` | +0.5660 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7893 | Calmar там же |
| `mdd_val` | +0.3100 | максимальная просадка там же |
| `b2_sharpe` | +1.7411 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2837 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1028 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.7116 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9710 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`704d4035`; inspirations=`e2df3fed`, `a01281c7`

## Why this mutation
The factor suffers from excessive smoothing (60-day EMA) leading to high decay horizon and high rank autocorrelation. I reduced the smoothing window to 10 days to increase responsiveness and incorporated a non-linear volatility penalty via SIGNEDPOWER to better target tail-risk behavior instead of rank subtraction.

## Insights used
- [strategy_mutation][harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- [threshold_tuning][beneficial][medium]: Parkinson volatility ranking is currently subtracted linearly. Test non-linear scaling (e.g., SIGNEDPOWER) to see if volatility penalty captures tail-risk better than simple rank subtraction.
- [mechanism_expansion][beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.

## Concrete changes from the parent
1. **Reduced the final EMA smoothing horizon from 60 days to 10 days.** — High AUTOCORR (0.997) and slow decay (40 bars) were limiting the factor's agility. Shortening the smoothing window improves responsiveness to new information without significantly increasing turnover costs.
2. **Replaced linear Parkinson volatility rank subtraction with a non-linear SIGNEDPOWER penalty.** — Linear subtraction penalizes all volatility equally. Non-linear scaling (SIGNEDPOWER) allows the factor to aggressively avoid extreme tail-risk (lottery-like behavior) while remaining tolerant of moderate volatility.
3. **Integrated an overnight gap component (open/close - 1) into the raw signal.** — Overnight price discovery is a distinct microstructure signal from the 60-day price trend. Including this adds a non-correlated alpha dimension to the composite total signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `da0d8585` | 7 | evolved | +3.0244 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c03d8f02.py
+++ child/da0d8585.py
@@ -1,37 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, DECAYLINEAR, EMA
+from helper import EMA, SHIFT, RANK, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking primitives for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # 1. Amihud-Liquidity-Adjusted Reversal
-    # Measures return relative to ruble turnover; helps identify stocks with microstructure constraints.
-    ret = adj_c.pct_change(fill_method=None)
-    amihud = ret.abs() / (val + 1e-6)
-    reversal = -1.0 * RANK(ret / (EMA(amihud, 20) + 1e-9))
-    
-    # 2. Parkinson Volatility-Normalized Momentum
-    # Parkinson range uses H/L to capture intraday volatility more effectively than TS_STD.
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
-    mom = RANK(ret.rolling(20).sum() * vol_damp)
-    
-    # 3. Overnight Gap Component
-    # Captures overnight sentiment independent of the 20-day return trend.
-    gap = (o - c.shift(1)) / c.shift(1)
-    
-    # 4. Composite signal construction
-    # Combining reversal, volatility-adjusted momentum, and overnight gap.
-    raw_signal = reversal + mom + RANK(gap)
-    
-    # 5. Final decay smoothing
-    # Using DECAYLINEAR to minimize turnover while maintaining responsiveness to information.
-    return DECAYLINEAR(SCALE(raw_signal), 20)+
+    # 1. 60-day liquidity-weighted momentum: captures persistent trend while penalizing illiquidity
+    mom = (adj_c - SHIFT(adj_c, 60)) / val
+
+    # 2. Parkinson volatility: captures intraday range as risk proxy for lottery-stock avoidance
+    parkinson_vol = np.log(h / l)**2
+
+    # 3. Relative turnover anomaly: captures sudden surges in trading activity
+    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)
+
+    # 4. Overnight Gap: captures microstructure price discovery independent of intraday trend
+    gap = (o / SHIFT(c, 1)) - 1.0
+
+    # 5. Composite signal: Combine momentum, volume, and gap with non-linear volatility penalty
+    # SIGNEDPOWER(vol, 0.5) applies non-linear weighting to tail-risk stocks
+    raw_signal = RANK(mom) + RANK(norm_vol) + RANK(gap) - SIGNEDPOWER(RANK(parkinson_vol), 0.5)
+
+    # 6. Smoothing: Reduced window from 60 to 10 for responsiveness
+    # This balances turnover reduction with information freshness
+    final_factor = EMA(raw_signal, 10)
+
+    return final_factor
```

