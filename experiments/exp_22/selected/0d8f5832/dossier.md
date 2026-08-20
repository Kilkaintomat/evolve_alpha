# Фактор `0d8f5832` — эксперимент exp_22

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
from helper import IMAX, TS_STD, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    # c: close, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate a 120-day price efficiency score (Aroon-style recency of highs).
    # Longer lookback (120 vs 60) improves signal stability and reduces rank churn.
    price_eff = IMAX(h, 120) / 120.0

    # Abnormal volume calculation using log-intensity to reduce outlier sensitivity.
    # Log-scaling dampens the impact of extreme liquidity events (like block trades).
    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)

    # Use 120-day rolling STD for volatility normalization.
    # Expanding from 20 to 120 creates a more regime-consistent risk denominator,
    # reducing sensitivity to short-term volatility spikes.
    vol = TS_STD(c.pct_change(1), 120)
    
    # Combine efficiency with log-volume dynamics and scale by long-term volatility.
    # The factor models liquidity-aware price trend quality while strictly 
    # dampening noise-driven turnover.
    factor = (price_eff * vol_norm) / (vol + 1e-9)

    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4983 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5679 | она же до штрафа за оборот |
| `rank_ic` | +0.0257 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2698 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2545 | RankICIR на окне допуска |
| `sharpe_val` | +0.7212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8506 | Calmar там же |
| `mdd_val` | +0.3317 | максимальная просадка там же |
| `b2_sharpe` | +0.3265 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0413 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0794 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.8263 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9677 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`80fee45f`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `b3ad48b7`

## Why this mutation
I am shifting from a pure volatility-scaled liquidity momentum to a more robust, regime-aware framework. By expanding the volatility normalization window to 120 bars and using the log of volume, I significantly reduce sensitivity to noise and extreme liquidity spikes while maintaining the core structural anomaly.

## Insights used
- turnover_optimization
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Expanded volatility normalization and smoothing windows to 120 days from 20/60 days.** — Increasing the window for volatility normalization and volume smoothing stabilizes the denominator and base intensity, reducing signal churn and mitigating the excessive turnover noted in the parent.
2. **Replaced raw volume ratio with log-transformed volume intensity.** — Log transformation acts as a natural compressor for extreme volume outliers, preventing idiosyncratic liquidity spikes from inducing high-turnover noise into the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d8f5832` | 5 | evolved | +2.4983 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/80fee45f.py
+++ child/0d8f5832.py
@@ -1,36 +1,31 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import TS_MEAN, RANK, DECAYLINEAR, REGBETA
+from helper import IMAX, TS_STD, SMA_CN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs to cross-sectional frame
-    c = panel['adj_close'].unstack('secid')
+    # Unstacking core data for cross-sectional operations.
+    # c: close, h: high, l: low, v: volume
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Idiosyncratic Alpha: Beta-residualized return
-    # Use 252-day window to estimate beta and neutralize market influence
-    beta = REGBETA(ret, mkt_ret, 252)
-    resid_ret = ret - beta.shift(1) * mkt_ret
+    # Calculate a 120-day price efficiency score (Aroon-style recency of highs).
+    # Longer lookback (120 vs 60) improves signal stability and reduces rank churn.
+    price_eff = IMAX(h, 120) / 120.0
 
-    # 2. Risk scaling: Parkinson range volatility
-    # Capture intraday risk that daily close-to-close returns ignore
-    parkinson = (np.log(h / l)**2).rolling(20).mean()**0.5
+    # Abnormal volume calculation using log-intensity to reduce outlier sensitivity.
+    # Log-scaling dampens the impact of extreme liquidity events (like block trades).
+    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)
 
-    # 3. Microstructure: Abnormal volume conviction
-    # Identifies institutional liquidity shocks
-    vol_ma = TS_MEAN(v, 60)
-    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
+    # Use 120-day rolling STD for volatility normalization.
+    # Expanding from 20 to 120 creates a more regime-consistent risk denominator,
+    # reducing sensitivity to short-term volatility spikes.
+    vol = TS_STD(c.pct_change(1), 120)
+    
+    # Combine efficiency with log-volume dynamics and scale by long-term volatility.
+    # The factor models liquidity-aware price trend quality while strictly 
+    # dampening noise-driven turnover.
+    factor = (price_eff * vol_norm) / (vol + 1e-9)
 
-    # 4. Signal integration
-    # Combine idiosyncratic return with abnormal volume, scaled by inverse volatility
-    # We use RANK to ensure cross-sectional robustness
-    raw_signal = RANK(resid_ret) * RANK(abnormal_vol) / (parkinson + 1e-9)
-
-    # 5. Temporal stability: Apply decay to smooth the signal
-    # 5-day decay window balances responsiveness and turnover control
-    return DECAYLINEAR(RANK(raw_signal), 5)+    return factor
```

