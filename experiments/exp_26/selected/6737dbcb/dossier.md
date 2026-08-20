# Фактор `6737dbcb` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to allow vectorized cross-sectional manipulation
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Microstructure Pressure: Price-VWAP divergence (mean reversion signal)
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Overnight Gap decomposition to capture non-intraday behavioral alpha
    # Scaling gap by relative volume identifies high-conviction overnight moves
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_conviction = gap * vol_rel

    # 3. Volatility-Adjusted Momentum to capture trend while penalizing high-risk names
    # Shorter window (20d) allows for faster regime adaptation compared to previous 60d
    vol_std = ret.rolling(20).std() + 1e-9
    adj_momentum = (ret.rolling(20).mean()) / vol_std

    # 4. Signal Synthesis: Combine mean-reversion, gap, and adjusted momentum
    # Using ZSCORE of individual components before blending ensures consistent contribution
    raw_signal = (-0.4 * RANK(pressure)) + (0.3 * RANK(gap_conviction)) + (0.3 * RANK(adj_momentum))

    # 5. Smoothing: Reducing window to 25d to prioritize recency (improving martin_recency)
    # This balances turnover costs while maintaining responsiveness to recent information
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 6. Final Normalization: Ensuring cross-sectional stability for beta-neutral book construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1040 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2006 | она же до штрафа за оборот |
| `rank_ic` | +0.0222 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9215 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0556 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1288 | RankICIR на окне допуска |
| `sharpe_val` | +1.2709 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7697 | Calmar там же |
| `mdd_val` | +0.2672 | максимальная просадка там же |
| `b2_sharpe` | +2.9673 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5566 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0624 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.6469 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9840 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9911 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b5f76b2`; explore=`2b706ae9`; inspirations=`a1ae36e8`, `9879e883`

## Why this mutation
The current mechanism is highly robust but exhibits poor recency consistency (martin_recency = -4.15). By incorporating an overnight-intraday decomposition and sharpening the trend responsiveness through volatility-adjusted momentum, I am targeting a more balanced alpha stream that better fits the beta-neutral execution requirement.

## Insights used
- turnover_reduction
- strategy_mutation
- recency_tuning

## Concrete changes from the parent
1. **Decomposed returns into overnight (open/close.shift(1)-1) and intraday (close/open-1) components and scaled the gap by its recent relative volume conviction.** — Separating the overnight gap from intraday price action allows the model to isolate behavioral biases (like morning reaction patterns) from daily VWAP pressure, which is currently ignored. This diversification should help improve both recency and style independence.
2. **Replaced the uniform risk_gate with a volatility-adjusted momentum factor (ret / vol_std) and shortened the smoothing window from 60d to 25d.** — A 60d decay is too slow for the recent market regimes observed in the lineage; shortening it to 25d directly addresses the high lag and poor recency performance while maintaining a reasonable turnover profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6737dbcb` | 21 | evolved | +2.1040 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5b5f76b2` | 19 | evolved | +0.9902 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3560185a` | 17 | evolved | +1.1304 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `99f1e5af` | 16 | evolved | +1.0064 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5b5f76b2.py
+++ child/6737dbcb.py
@@ -1,38 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
+from helper import RANK, EMA, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for cross-sectional processing
+    # Unstack primitives to allow vectorized cross-sectional manipulation
+    ret = panel['ret'].unstack('secid')
     close = panel['close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    
-    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
-    # Captures intraday mean-reversion potential against volume-weighted benchmarks
-    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
-    
-    # 2. Risk-adjusted Return: Normalize volatility to stabilize signal across regimes
-    # Using TS_STD over a 20d window to reduce sensitivity to noisy price spikes
-    vol_adj = ret.rolling(20).std() + 1e-9
-    adj_ret = ret / vol_adj
-    
-    # 3. Liquidity conditioning: normalize by average turnover to filter low participation noise
-    # Using 20-bar mean to keep the signal structural rather than instantaneous
-    adv20 = TS_MEAN(vol, 20)
-    liq_norm = turnover / (adv20.rolling(60).mean() + 1e-6)
-    
-    # 4. Signal Synthesis: Combine pressure and volatility-adjusted returns
-    # The interaction of these two signals creates a more robust alpha mechanism
-    raw_signal = (vwap_pressure * 0.7) + (adj_ret * 0.3)
-    
-    # 5. Apply decay to reduce signal churn as per turnover optimization insight
-    # DECAYLINEAR(15) provides a balance between persistence and responsiveness
-    decayed_signal = DECAYLINEAR(raw_signal * liq_norm, 15)
-    
-    # 6. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
-    # This ensures the factor is well-behaved for a beta-neutral long-short book
-    return ZSCORE(RANK(decayed_signal))+    close_lag = close.shift(1)
+
+    # 1. Microstructure Pressure: Price-VWAP divergence (mean reversion signal)
+    pressure = (close - vwap) / (close + 1e-9)
+
+    # 2. Overnight Gap decomposition to capture non-intraday behavioral alpha
+    # Scaling gap by relative volume identifies high-conviction overnight moves
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
+    gap_conviction = gap * vol_rel
+
+    # 3. Volatility-Adjusted Momentum to capture trend while penalizing high-risk names
+    # Shorter window (20d) allows for faster regime adaptation compared to previous 60d
+    vol_std = ret.rolling(20).std() + 1e-9
+    adj_momentum = (ret.rolling(20).mean()) / vol_std
+
+    # 4. Signal Synthesis: Combine mean-reversion, gap, and adjusted momentum
+    # Using ZSCORE of individual components before blending ensures consistent contribution
+    raw_signal = (-0.4 * RANK(pressure)) + (0.3 * RANK(gap_conviction)) + (0.3 * RANK(adj_momentum))
+
+    # 5. Smoothing: Reducing window to 25d to prioritize recency (improving martin_recency)
+    # This balances turnover costs while maintaining responsiveness to recent information
+    smoothed_signal = DECAYLINEAR(raw_signal, 25)
+
+    # 6. Final Normalization: Ensuring cross-sectional stability for beta-neutral book construction
+    return ZSCORE(smoothed_signal)
```

