# Фактор `4dffca05` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data to cross-sectional frames
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Price efficiency score: 60-day recency of high (Aroon-like dynamic)
    # Captures trend persistence in a stable 60-bar window
    price_eff = IMAX(h, 60) / 60.0

    # Abnormal volume: Log-transformed ratio to 60-day moving average
    # Mitigates extreme volume outliers that distort factor rankings
    vol_ma = SMA_CN(v, 60, 1)
    abnormal_vol = np.log((v / vol_ma.replace(0.0, np.nan)).clip(0.1, 10.0))

    # Volatility normalization: 60-day rolling STD of returns
    # Extended window (vs 20-day) prevents sensitivity to short-term spikes
    vol = TS_STD(ret, 60)
    
    # Factor assembly: liquidity-aware price momentum
    # Interaction of trend-efficiency and volume intensity normalized by risk
    raw_signal = RANK(price_eff) * RANK(abnormal_vol) / (vol + 1e-9)

    # Temporal smoothing: 10-day linear decay to reduce churn
    # Addresses high signal turnover (110.3) by enforcing persistence
    return DECAYLINEAR(RANK(raw_signal), 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3371 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4284 | она же до штрафа за оборот |
| `rank_ic` | +0.0243 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7040 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2383 | RankICIR на окне допуска |
| `sharpe_val` | +0.4495 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6941 | Calmar там же |
| `mdd_val` | +0.3166 | максимальная просадка там же |
| `b2_sharpe` | +0.7964 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1127 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0657 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.5082 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9828 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`80fee45f`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `edcfa87a`

## Why this mutation
Used an exploration-heavy mechanism to capture microstructure liquidity shocks through an interaction of price efficiency, abnormal volume, and volatility normalization. Introduced a stronger decay component to mitigate the high turnover identified as a primary performance drag in historical lineages.

## Insights used
- turnover_optimization
- mechanism_expansion
- robustness_check

## Concrete changes from the parent
1. **Extended volatility normalization window from 20 to 60 days to stabilize the inverse-volatility denominator.** — Short-term volatility estimates are prone to noise-driven spikes; a longer 60-day window ensures that the signal weighting remains regime-consistent across changing market conditions.
2. **Integrated a 10-day linear decay window (DECAYLINEAR) on the combined rank-normalized factor.** — High turnover was identified as a major fitness drag; applying temporal smoothing forces the factor to respect momentum persistence, effectively reducing churn while preserving the core mechanism.
3. **Utilized a log-transformed abnormal volume ratio (LOG(v / SMA_CN(v, 60, 1))) to dampen extreme volume outliers.** — Raw volume ratios are sensitive to erratic trades; logarithmic transformation compresses the distribution, preventing individual names from dominating the cross-sectional ranking based solely on technical volume spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4dffca05` | 5 | evolved | +2.3371 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/80fee45f.py
+++ child/4dffca05.py
@@ -1,36 +1,32 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import TS_MEAN, RANK, DECAYLINEAR, REGBETA
+from helper import IMAX, TS_STD, SMA_CN, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs to cross-sectional frame
-    c = panel['adj_close'].unstack('secid')
+    # Unstack core data to cross-sectional frames
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Idiosyncratic Alpha: Beta-residualized return
-    # Use 252-day window to estimate beta and neutralize market influence
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # Price efficiency score: 60-day recency of high (Aroon-like dynamic)
+    # Captures trend persistence in a stable 60-bar window
+    price_eff = IMAX(h, 60) / 60.0
 
-    # 2. Risk scaling: Parkinson range volatility
-    # Capture intraday risk that daily close-to-close returns ignore
-    parkinson = (np.log(h / l)**2).rolling(20).mean()**0.5
+    # Abnormal volume: Log-transformed ratio to 60-day moving average
+    # Mitigates extreme volume outliers that distort factor rankings
+    vol_ma = SMA_CN(v, 60, 1)
+    abnormal_vol = np.log((v / vol_ma.replace(0.0, np.nan)).clip(0.1, 10.0))
 
-    # 3. Microstructure: Abnormal volume conviction
-    # Identifies institutional liquidity shocks
-    vol_ma = TS_MEAN(v, 60)
-    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
+    # Volatility normalization: 60-day rolling STD of returns
+    # Extended window (vs 20-day) prevents sensitivity to short-term spikes
+    vol = TS_STD(ret, 60)
+    
+    # Factor assembly: liquidity-aware price momentum
+    # Interaction of trend-efficiency and volume intensity normalized by risk
+    raw_signal = RANK(price_eff) * RANK(abnormal_vol) / (vol + 1e-9)
 
-    # 4. Signal integration
-    # Combine idiosyncratic return with abnormal volume, scaled by inverse volatility
-    # We use RANK to ensure cross-sectional robustness
-    raw_signal = RANK(resid_ret) * RANK(abnormal_vol) / (parkinson + 1e-9)
-
-    # 5. Temporal stability: Apply decay to smooth the signal
-    # 5-day decay window balances responsiveness and turnover control
-    return DECAYLINEAR(RANK(raw_signal), 5)+    # Temporal smoothing: 10-day linear decay to reduce churn
+    # Addresses high signal turnover (110.3) by enforcing persistence
+    return DECAYLINEAR(RANK(raw_signal), 10)
```

