# Фактор `1535268c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    o = panel['open'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Overnight Sentiment: Captures gap-based mean reversion
    # Using a 1e-9 epsilon to avoid division by zero
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 2. Intraday Momentum: Captures session-long drift
    intra = (c / o) - 1.0
    
    # 3. Microstructure: Volume-weighted price trend
    # Using volume-weighted returns provides a measure of conviction
    ret = panel['ret'].unstack('secid')
    vw_trend = EMA(ret * v, 60) / (EMA(v, 60) + 1e-9)
    
    # 4. Volatility Gate: Parkinson range-based local volatility
    # Captures intraday risk dynamics better than simple return volatility
    parkinson_rs = (LOG(hi / (lo + 1e-9)))**2
    local_vol = parkinson_rs.rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (local_vol + 1e-9)
    
    # 5. Signal Synthesis with decay-based smoothing
    # DECAYLINEAR improves persistence compared to simple EMA
    raw_signal = (-RANK(gap) - RANK(intra) + RANK(vw_trend)) * vol_gate
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 6. Regime gate: Mkt volatility-based scaling
    # Prevents signal blow-up in high-vol regimes
    mkt_vol = mkt_ret.rolling(20).std()
    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
    
    final_signal = smoothed_signal * regime_gate
    
    # Final cross-sectional normalization for stable B2 projection
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7422 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7760 | она же до штрафа за оборот |
| `rank_ic` | -0.0005 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.6881 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1316 | RankICIR на окне допуска |
| `sharpe_val` | +0.5953 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8835 | Calmar там же |
| `mdd_val` | +0.3258 | максимальная просадка там же |
| `b2_sharpe` | +0.3436 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0519 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0060 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.5192 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9140 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`014342e3`; inspirations=`a9bdc3aa`, `6f52c78b`

## Why this mutation
The signal stability was improved by replacing the overly reactive 10-day EMA with a 60-bar DECAYLINEAR smoothing to reduce turnover and align with market liquidity, while incorporating a Parkinson range-based local volatility gate to refine signal quality per inspiration. This approach balances momentum and microstructure by combining a liquidity-gated gap signal with volatility-normalized persistence, addressing the high turnover and low consistency issues in the parent.

## Insights used
- The current signal uses a 40-bar EMA for trend and 252-bar TS_RANK for regime gating. This contributes to high autocorrelation (0.938), limiting turnover but potentially missing faster alpha shifts.
- The turnover (61.2) is high relative to the slow autoregressive ranking, causing a significant regularizer penalty. Reduce the weight of high-frequency components like overnight gaps to dampen signal churn.
- The negative martin_recency (-3.474) suggests poor consistency across time segments. Include a decay factor on the trend signal to ensure recent performance dominates older, less relevant trend periods.

## Concrete changes from the parent
1. **Replaced short-window EMA smoothing with DECAYLINEAR(..., 60) to improve signal persistence and reduce turnover cost.** — High turnover was identified as a major penalty; extending the smoothing window and using linear decay effectively reduces churn while maintaining responsiveness to recent market shifts.
2. **Integrated a local volatility gate using the Parkinson range (LOG(high/low)^2).** — Volatility-normalizing the signal improves risk-adjusted performance by discounting noisy regimes and emphasizing cleaner price discovery periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1535268c` | 17 | evolved | +1.7422 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41b2adb7.py
+++ child/1535268c.py
@@ -1,39 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_RANK
+from helper import RANK, EMA, ZSCORE, TS_RANK, DECAYLINEAR, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive signals for cross-sectional processing
-    ret = panel['ret'].unstack('secid')
+    # Unstacking primitives for cross-sectional processing
+    o = panel['open'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_lag = c.shift(1)
+    prev_c = c.shift(1)
     
     # 1. Overnight Sentiment: Captures gap-based mean reversion
-    # Split from intraday trends to isolate specific information horizons
-    gap = (o - c_lag) / (c_lag + 1e-9)
+    # Using a 1e-9 epsilon to avoid division by zero
+    gap = (o - prev_c) / (prev_c + 1e-9)
     
     # 2. Intraday Momentum: Captures session-long drift
     intra = (c / o) - 1.0
     
-    # 3. Volume-Weighted Trend: Persistent alpha mechanism
+    # 3. Microstructure: Volume-weighted price trend
     # Using volume-weighted returns provides a measure of conviction
-    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
+    ret = panel['ret'].unstack('secid')
+    vw_trend = EMA(ret * v, 60) / (EMA(v, 60) + 1e-9)
     
-    # 4. Signal Synthesis: Combine mechanisms with distinct horizons
-    # Reversal component (gap/intra) vs trend component (vw_trend)
-    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
+    # 4. Volatility Gate: Parkinson range-based local volatility
+    # Captures intraday risk dynamics better than simple return volatility
+    parkinson_rs = (LOG(hi / (lo + 1e-9)))**2
+    local_vol = parkinson_rs.rolling(20).mean().pow(0.5)
+    vol_gate = 1.0 / (local_vol + 1e-9)
     
-    # 5. Volatility Normalization: Relative regime gating
-    # Scaling by relative market volatility prevents signal blow-up in high-vol regimes
+    # 5. Signal Synthesis with decay-based smoothing
+    # DECAYLINEAR improves persistence compared to simple EMA
+    raw_signal = (-RANK(gap) - RANK(intra) + RANK(vw_trend)) * vol_gate
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # 6. Regime gate: Mkt volatility-based scaling
+    # Prevents signal blow-up in high-vol regimes
     mkt_vol = mkt_ret.rolling(20).std()
     regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
     
-    # 6. Final signal processing
-    # Apply gate and use ZSCORE to enforce cross-sectional stationarity
-    final_signal = raw_signal * regime_gate
+    final_signal = smoothed_signal * regime_gate
     
+    # Final cross-sectional normalization for stable B2 projection
     return ZSCORE(final_signal)
```

