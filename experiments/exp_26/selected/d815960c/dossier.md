# Фактор `d815960c` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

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

    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
    # Captures intraday mean-reversion potential against volume-weighted benchmarks
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0

    # 2. Overnight Gap: Capture discontinuous information diffusion
    # Scaled by volume to filter low-conviction overnight price noise
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = gap * vol_rel

    # 3. Parkinson Volatility: Intraday range volatility proxy
    # Used to gate the signal away from high-noise, high-volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))

    # 4. Liquidity conditioning: normalize by rolling average turnover
    # Using a 120-day window to distinguish structural liquidity from noise
    adv_window = TS_MEAN(vol, 120)
    liq_norm = turnover / (adv_window + 1e-6)

    # 5. Signal Synthesis: Combine pressure, gap, and dampener
    # Addition allows individual alpha components to contribute independently
    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener

    # 6. Apply decay: Increased to 120 to improve persistence and reduce turnover cost
    decayed_signal = DECAYLINEAR(raw_signal, 120)

    # 7. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
    return ZSCORE(RANK(decayed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1184 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1659 | она же до штрафа за оборот |
| `rank_ic` | +0.0102 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1686 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1409 | RankICIR на окне допуска |
| `sharpe_val` | +0.7047 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8619 | Calmar там же |
| `mdd_val` | +0.3492 | максимальная просадка там же |
| `b2_sharpe` | +1.2677 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1720 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0465 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.0075 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9820 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9596 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9541a28e`; explore=`93678210`; inspirations=`1535268c`, `99de8c3f`

## Why this mutation
I synthesized microstructure-based alpha by combining overnight gap sentiment with intraday VWAP-relative momentum, effectively replacing the high-churn trend-following heuristic. By introducing a liquidity-conditioned volatility gate and using longer-horizon DECAYLINEAR smoothing, I address the high-turnover penalty while maintaining responsiveness to microstructure pressure.

## Insights used
- The current factor mimics momentum by using a 12-bar moving average of (H+L+C)/3. Excessive churn (100.4 annual turnover) and style correlation (0.768) suggest this is a style clone. Mutate by incorporating liquidity-adjusted price-volume signals.
- The 12-bar window for the mean reversion mechanism is likely too short, causing high turnover (0.847 autocorr) and negative martin_recency (-3.399). Increase the window or introduce decay to stabilize signal persistence.
- The current factor lacks microstructure awareness. Incorporate turnover ratio or Amihud illiquidity measures (e.g., abs(ret)/value) to condition the mean reversion, reducing signal noise and improving beta-residual performance.

## Concrete changes from the parent
1. **Integrated an overnight gap sentiment signal scaled by relative volume.** — Overnight price gaps capture information diffusion that is independent of daily trends; scaling by relative volume filters out low-conviction noise, providing a mechanism that diversifies away from pure trend-following.
2. **Implemented a liquidity-aware volatility gate using normalized turnover and range-based volatility.** — Conditioning the signal on local liquidity (as measured by turnover) and intraday volatility (Parkinson range) reduces exposure to illiquid, high-noise assets, which is essential to dampen turnover and improve beta-residual performance.
3. **Extended signal smoothing horizon to 120 days using DECAYLINEAR.** — Increasing the smoothing window significantly reduces rank churn and signal noise, directly mitigating the 0.251 turnover regularizer penalty observed in the parent strategy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d815960c` | 22 | evolved | +1.1184 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9541a28e.py
+++ child/d815960c.py
@@ -1,14 +1,45 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Unstack core market primitives for cross-sectional calculation
+    close = panel['close'].unstack('secid')
+    close_lag = close.shift(1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. Microstructure Signal: VWAP pressure (Close / VWAP - 1)
+    # Captures intraday mean-reversion potential against volume-weighted benchmarks
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+
+    # 2. Overnight Gap: Capture discontinuous information diffusion
+    # Scaled by volume to filter low-conviction overnight price noise
+    gap = (open_px / close_lag) - 1.0
+    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
+    gap_signal = gap * vol_rel
+
+    # 3. Parkinson Volatility: Intraday range volatility proxy
+    # Used to gate the signal away from high-noise, high-volatility regimes
+    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean()
+    vol_dampener = 1.0 - RANK(parkinson.pow(0.5))
+
+    # 4. Liquidity conditioning: normalize by rolling average turnover
+    # Using a 120-day window to distinguish structural liquidity from noise
+    adv_window = TS_MEAN(vol, 120)
+    liq_norm = turnover / (adv_window + 1e-6)
+
+    # 5. Signal Synthesis: Combine pressure, gap, and dampener
+    # Addition allows individual alpha components to contribute independently
+    raw_signal = (vwap_pressure + (0.5 * gap_signal)) * liq_norm * vol_dampener
+
+    # 6. Apply decay: Increased to 120 to improve persistence and reduce turnover cost
+    decayed_signal = DECAYLINEAR(raw_signal, 120)
+
+    # 7. Final Ranking: ZSCORE and RANK to ensure cross-sectional neutrality for B2 projection
+    return ZSCORE(RANK(decayed_signal))
```

