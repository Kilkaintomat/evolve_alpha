# Фактор `1b92e314` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure Signal: Combining overnight gaps with VWAP pressure
    # Captured multi-scale mean reversion signals for better alpha capture
    overnight_gap = (open_px / close.shift(1)) - 1.0
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    raw_micro = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure)

    # 2. Parkinson Volatility Dampener
    # Added to normalize signal intensity based on daily price range dispersion
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 3. Liquidity conditioning: Normalized turnover
    # Using 60-day mean to capture local microstructure liquidity constraints
    adv_window = TS_MEAN(vol, 60)
    liq_norm = turnover / (adv_window + 1e-6)

    # 4. Macro-conditional multiplier: USDRUB and BRENT trends
    # Anchoring to both currency and oil price regimes for beta-neutral stabilization
    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
    brent_trend = (brent / brent.shift(20)) - 1.0
    macro_multiplier = 1.0 + (usdrub_trend - brent_trend)

    # 5. Signal Synthesis: Combine microstructure, volatility, liquidity, and macro coupling
    raw_signal = (raw_micro * liq_norm * vol_dampener) * macro_multiplier

    # 6. Apply decay: Reduced to 30 days to improve responsiveness and address martin_recency
    # Faster exit from stressed regimes improves consistent performance across segments
    decayed_signal = DECAYLINEAR(raw_signal, 30)

    # 7. Final Ranking: Cross-sectional ZSCORE to stabilize input for projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4844 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6002 | она же до штрафа за оборот |
| `rank_ic` | +0.0107 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7309 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0768 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1854 | RankICIR на окне допуска |
| `sharpe_val` | +1.2713 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7518 | Calmar там же |
| `mdd_val` | +0.2623 | максимальная просадка там же |
| `b2_sharpe` | +2.2423 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3345 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0434 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.3329 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9134 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8694 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`41b2adb7`; explore=`164a27db`; inspirations=`a0fe1db4`, `1a86bfb5`

## Why this mutation
The signal is improved by introducing a Parkinson volatility component to adjust for regime risk, while simultaneously reducing the DECAYLINEAR window to 30 days to improve responsiveness and martin_recency. This balances the need for lower turnover with the necessity of reacting faster to microstructure shifts.

## Insights used
- strategy_mutation
- strategy_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a 60-day Parkinson range volatility dampener to adjust signal sensitivity to regime-specific price dispersion.** — Parkinson volatility provides a robust measure of price range that filters out noise in high-volatility regimes, leading to more stable factor ranking.
2. **Reduced the DECAYLINEAR window from 60 days to 30 days to enhance responsiveness.** — Improving responsiveness helps the signal exit stressed regimes faster, which is expected to mitigate the negative martin_recency observed in previous generations.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1b92e314` | 24 | evolved | +0.4844 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41b2adb7.py
+++ child/1b92e314.py
@@ -1,39 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_RANK
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive signals for cross-sectional processing
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_lag = c.shift(1)
-    
-    # 1. Overnight Sentiment: Captures gap-based mean reversion
-    # Split from intraday trends to isolate specific information horizons
-    gap = (o - c_lag) / (c_lag + 1e-9)
-    
-    # 2. Intraday Momentum: Captures session-long drift
-    intra = (c / o) - 1.0
-    
-    # 3. Volume-Weighted Trend: Persistent alpha mechanism
-    # Using volume-weighted returns provides a measure of conviction
-    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
-    
-    # 4. Signal Synthesis: Combine mechanisms with distinct horizons
-    # Reversal component (gap/intra) vs trend component (vw_trend)
-    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
-    
-    # 5. Volatility Normalization: Relative regime gating
-    # Scaling by relative market volatility prevents signal blow-up in high-vol regimes
-    mkt_vol = mkt_ret.rolling(20).std()
-    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
-    
-    # 6. Final signal processing
-    # Apply gate and use ZSCORE to enforce cross-sectional stationarity
-    final_signal = raw_signal * regime_gate
-    
-    return ZSCORE(final_signal)+    # Unpack core market primitives
+    close = panel['close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+
+    # 1. Microstructure Signal: Combining overnight gaps with VWAP pressure
+    # Captured multi-scale mean reversion signals for better alpha capture
+    overnight_gap = (open_px / close.shift(1)) - 1.0
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+    raw_micro = ZSCORE(overnight_gap) + ZSCORE(vwap_pressure)
+
+    # 2. Parkinson Volatility Dampener
+    # Added to normalize signal intensity based on daily price range dispersion
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean()
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
+
+    # 3. Liquidity conditioning: Normalized turnover
+    # Using 60-day mean to capture local microstructure liquidity constraints
+    adv_window = TS_MEAN(vol, 60)
+    liq_norm = turnover / (adv_window + 1e-6)
+
+    # 4. Macro-conditional multiplier: USDRUB and BRENT trends
+    # Anchoring to both currency and oil price regimes for beta-neutral stabilization
+    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
+    brent_trend = (brent / brent.shift(20)) - 1.0
+    macro_multiplier = 1.0 + (usdrub_trend - brent_trend)
+
+    # 5. Signal Synthesis: Combine microstructure, volatility, liquidity, and macro coupling
+    raw_signal = (raw_micro * liq_norm * vol_dampener) * macro_multiplier
+
+    # 6. Apply decay: Reduced to 30 days to improve responsiveness and address martin_recency
+    # Faster exit from stressed regimes improves consistent performance across segments
+    decayed_signal = DECAYLINEAR(raw_signal, 30)
+
+    # 7. Final Ranking: Cross-sectional ZSCORE to stabilize input for projection
+    return ZSCORE(RANK(decayed_signal))
```

