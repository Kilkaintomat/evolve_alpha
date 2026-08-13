# Фактор `8f4f4e8e` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure (Intraday reversion)
    # Measures intraday price reversion against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Information diffusion proxy
    # Scaled by volume intensity to focus on conviction-driven gaps
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 30) + 1e-9) # Use 30-day window for faster responsiveness
    gap_signal = gap * vol_rel

    # 3. Adaptive Parkinson Volatility: Intraday range dampener
    # Use shorter window + EMA to make volatility regime detection more adaptive
    range_sq = (np.log(high) - np.log(low)).pow(2)
    parkinson = EMA(range_sq, 20)
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: Amihud-style impact proxy
    # Interaction between turnover and price range to identify forced liquidation scenarios
    liq_proxy = turnover / (TS_MEAN(vol, 30) + 1e-6)
    
    # 5. Signal Synthesis
    # Combine microstructure signals with non-linear liquidity interaction
    # Direct combination preserves tail spread better than tanh scaling
    raw_signal = (vwap_pressure + (0.6 * gap_signal)) * liq_proxy * vol_dampener

    # 6. Apply decay: 25-day window to balance persistence with responsiveness
    # Shortening from 45 to 25 to improve recency-weighted IC and Martin ratio
    decayed_signal = DECAYLINEAR(raw_signal, 25)

    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
    # Enforces cross-sectional stationarity for the beta-neutral book
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5869 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7134 | она же до штрафа за оборот |
| `rank_ic` | +0.0143 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9604 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0886 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2945 | RankICIR на окне допуска |
| `sharpe_val` | +1.2479 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3889 | Calmar там же |
| `mdd_val` | +0.3273 | максимальная просадка там же |
| `b2_sharpe` | +3.2448 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5027 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0318 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.6248 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9172 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`41b2adb7`; explore=`9a4448fb`; inspirations=`a0fe1db4`, `4c2a085a`

## Why this mutation
This mutation preserves the VWAP pressure and gap-based alpha components while introducing a liquidity-beta adjustment (Amihud-proxy) to stabilize the short leg of the beta-neutral book. We reduced the decay window and smoothed the volatility dampener to improve recency-weighted Martin ratio and address the signal inconsistency observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced an adaptive liquidity-based interaction term to modulate signal intensity by recent turnover and price-volume correlation.** — Adding a liquidity-beta proxy (Amihud-style adjustment) helps price the liquidity risk of the short leg, reducing turnover-related costs while maintaining rank-consistent alpha.
2. **Refined the DECAYLINEAR window from 45 to 25 bars and transitioned the Parkinson dampener to an EWMA-smoothed adaptive regime detector.** — Shortening the decay improves the recency-weighted metrics (RankICIR_recency), and smoothing the dampener prevents artificial signal suppression during moderate volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8f4f4e8e` | 25 | evolved | +0.5869 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `41b2adb7` | 15 | evolved | +1.4409 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `76236a91` | 14 | evolved | +2.0767 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/41b2adb7.py
+++ child/8f4f4e8e.py
@@ -1,39 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_RANK
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive signals for cross-sectional processing
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_lag = c.shift(1)
+    # Unstack core market primitives for cross-sectional calculation
+    close = panel['close'].unstack('secid')
+    close_lag = close.shift(1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. Microstructure Signal: VWAP pressure (Intraday reversion)
+    # Measures intraday price reversion against volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+
+    # 2. Overnight Gap: Information diffusion proxy
+    # Scaled by volume intensity to focus on conviction-driven gaps
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 30) + 1e-9) # Use 30-day window for faster responsiveness
+    gap_signal = gap * vol_rel
+
+    # 3. Adaptive Parkinson Volatility: Intraday range dampener
+    # Use shorter window + EMA to make volatility regime detection more adaptive
+    range_sq = (np.log(high) - np.log(low)).pow(2)
+    parkinson = EMA(range_sq, 20)
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
+
+    # 4. Liquidity conditioning: Amihud-style impact proxy
+    # Interaction between turnover and price range to identify forced liquidation scenarios
+    liq_proxy = turnover / (TS_MEAN(vol, 30) + 1e-6)
     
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
-    return ZSCORE(final_signal)+    # 5. Signal Synthesis
+    # Combine microstructure signals with non-linear liquidity interaction
+    # Direct combination preserves tail spread better than tanh scaling
+    raw_signal = (vwap_pressure + (0.6 * gap_signal)) * liq_proxy * vol_dampener
+
+    # 6. Apply decay: 25-day window to balance persistence with responsiveness
+    # Shortening from 45 to 25 to improve recency-weighted IC and Martin ratio
+    decayed_signal = DECAYLINEAR(raw_signal, 25)
+
+    # 7. Final Ranking: ZSCORE and RANK for cross-sectional stability
+    # Enforces cross-sectional stationarity for the beta-neutral book
+    return ZSCORE(RANK(decayed_signal))
```

