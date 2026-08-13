# Фактор `cb562678` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, EMA, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations per secid
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day trend normalized by trading value for liquidity relevance
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Abnormal Volume: Log-ratio of current volume to 20-day EMA, Z-scored for cross-sectional stability
    avg_vol_20 = EMA(vol, 20)
    abnormal_vol = ZSCORE(np.log(vol / avg_vol_20))

    # 3. Microstructure A: VWAP divergence (mean-reversion signal)
    vwap_divergence = close / vwap - 1

    # 4. Microstructure B: Overnight gap (open/prev_close - 1) captures intraday shift
    gap = (open_p / prev_close) - 1

    # 5. Composite Alpha Construction
    # Combine momentum, abnormal volume, and microstructure features
    # We subtract gap and vwap_divergence to favor mean-reversion in microstructure
    raw_signal = (RANK(mom) * RANK(abnormal_vol)) - RANK(vwap_divergence) - RANK(gap)

    # 6. Scaling and Smoothing
    # Normalize the final signal to broaden distribution (SCALE) and dampen turnover (EMA)
    final_factor = EMA(SCALE(raw_signal), 20)

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5188 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6774 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7469 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1208 | RankICIR на окне допуска |
| `sharpe_val` | +0.0224 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3629 | Calmar там же |
| `mdd_val` | +0.3465 | максимальная просадка там же |
| `b2_sharpe` | -0.3026 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0409 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0376 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.4386 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9533 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`2637fe20`; explore=`abbe9ffa`; inspirations=`900f0de6`, `c318abb5`

## Why this mutation
I integrated an overnight return gap component and applied cross-sectional ZSCORE normalization to the abnormal volume signal to stabilize its impact across the universe. These changes address the identified rigidity and sensitivity issues, aiming to improve RankIC and signal quality by better capturing microstructure information.

## Insights used
- [strategy_mutation][beneficial][medium]: The abnormal volume signal uses log(vol/ema(vol,20)). This is highly sensitive to liquidity spikes. Incorporate a cross-sectional ZSCORE to normalize impact across the universe and prevent outlier dominance.
- [strategy_mutation][beneficial][high]: The current mechanism is a hybrid of momentum and liquidity. Introduce an overnight gap component (open/prev_close) to capture microstructure information, which is currently ignored by the end-of-day close/vwap metrics.
- [threshold_tuning][beneficial][medium]: The factor score distribution likely lacks tails, evidenced by low RankIC (0.019). Apply SCALE(raw_signal) before ranking to broaden the distribution and enhance separation between the top and bottom deciles.

## Concrete changes from the parent
1. **Incorporated an overnight return gap component using (open / prev_close) and normalized the abnormal volume signal using cross-sectional ZSCORE.** — Adding the overnight gap captures microstructure information missing from close-only metrics, while ZSCORE normalization prevents liquidity spikes from disproportionately affecting the cross-sectional ranking.
2. **Applied cross-sectional scaling using the SCALE() helper to the final factor.** — Scaling the final factor broadens the distribution of signal scores, which is intended to increase the separation between top and bottom ranked stocks, directly addressing the low RankIC performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cb562678` | 8 | evolved | +1.5188 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2637fe20.py
+++ child/cb562678.py
@@ -1,32 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, SHIFT, TS_STD
+from helper import RANK, SHIFT, EMA, ZSCORE, SCALE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking relevant data for cross-sectional operations
+    # Unstacking data for cross-sectional operations per secid
     adj_c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = SHIFT(close, 1)
+    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
     vol = panel['volume'].unstack('secid').replace(0, 1e-6)
-    
-    # 1. Momentum: 20-day return to capture persistence, using RANK to handle scaling
-    mom = (adj_c - SHIFT(adj_c, 20)) / SHIFT(adj_c, 20)
-    
-    # 2. Parkinson Volatility: Intraday range as a measure of structural noise
-    # Using log of ratio to standardize volatility across the cross-section
-    parkinson = np.log((h / l) + 1e-6)
-    
-    # 3. Liquidity: Log-normalized volume to mitigate discrete shocks
-    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 20)
-    
-    # 4. Construct composite signal using cross-sectional RANK to enforce robustness
-    # We combine momentum and liquidity while penalizing high Parkinson volatility
-    # This enforces a low-volatility bias which historically performs well on MOEX
-    raw_signal = RANK(mom) + RANK(norm_vol) - RANK(parkinson)
-    
-    # 5. Apply 40-day EMA smoothing to reduce signal churn and turnover regularizer impact
-    # A longer window is chosen to specifically lower factor_autocorr_raw below 0.95
-    smoothed_factor = EMA(raw_signal, 40)
-    
-    return smoothed_factor+
+    # 1. Momentum: 60-day trend normalized by trading value for liquidity relevance
+    mom = (adj_c - SHIFT(adj_c, 60)) / val
+
+    # 2. Abnormal Volume: Log-ratio of current volume to 20-day EMA, Z-scored for cross-sectional stability
+    avg_vol_20 = EMA(vol, 20)
+    abnormal_vol = ZSCORE(np.log(vol / avg_vol_20))
+
+    # 3. Microstructure A: VWAP divergence (mean-reversion signal)
+    vwap_divergence = close / vwap - 1
+
+    # 4. Microstructure B: Overnight gap (open/prev_close - 1) captures intraday shift
+    gap = (open_p / prev_close) - 1
+
+    # 5. Composite Alpha Construction
+    # Combine momentum, abnormal volume, and microstructure features
+    # We subtract gap and vwap_divergence to favor mean-reversion in microstructure
+    raw_signal = (RANK(mom) * RANK(abnormal_vol)) - RANK(vwap_divergence) - RANK(gap)
+
+    # 6. Scaling and Smoothing
+    # Normalize the final signal to broaden distribution (SCALE) and dampen turnover (EMA)
+    final_factor = EMA(SCALE(raw_signal), 20)
+
+    return final_factor
```

