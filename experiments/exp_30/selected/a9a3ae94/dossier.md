# Фактор `a9a3ae94` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')

    # Calculate overnight gap: (open - prev_close) / prev_close
    # Captures price dislocation during non-trading hours
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)

    # Normalize volume for abnormal institutional intensity
    # 60-bar window provides a stable baseline for liquidity events
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    
    # Distance-to-high component: captures medium-term momentum/reversal anchor
    # This helps break reliance on noisy overnight gaps alone
    dist_to_high = close / TS_MAX(high, 252).replace(0, 1e-6)

    # Mechanism: Combine gap reversal with trend-relative momentum
    # We bet against the gap, modulated by liquidity, and add a trend anchor
    raw_signal = -1.0 * gap / (1.0 + volume_ratio) + 0.5 * dist_to_high

    # Smooth with an expanded 120-bar DECAYLINEAR window
    # This addresses high signal turnover (parent turnover was 230+)
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # Return ZSCORE to provide a stable, cross-sectionally ranked signal
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9967 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1486 | она же до штрафа за оборот |
| `rank_ic` | +0.0115 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.5092 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.1777 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1527 | RankICIR на окне допуска |
| `sharpe_val` | +2.7253 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.7263 | Calmar там же |
| `mdd_val` | +0.2249 | максимальная просадка там же |
| `b2_sharpe` | +1.3664 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4468 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0546 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.7720 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6799 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`ebbd9cde`; explore=`48bc6f91`; inspirations=`62137944`, `958ea781`

## Why this mutation
I am combining the liquidity-reversal mechanism from the parent with a new 'distance-to-high' momentum anchor to improve RankIC, while simultaneously increasing the smoothing window to 120 bars to aggressively reduce the high turnover that plagued previous generations. This balances the structural strength of the liquidity-volatility interplay with a longer-term momentum trend follower to stabilize the signal.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness. Reduce the smoothing window or switch to an adaptive decaying weight to lower churn while maintaining signal persistence.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Use a shorter, non-linear decay or a thresholded signal update to lock in positions longer and reduce execution churn.

## Concrete changes from the parent
1. **Increased signal smoothing horizon to 120 bars using DECAYLINEAR to stabilize position churn.** — High annual turnover was identified as a major fitness drag; extending the smoothing window directly mitigates this cost while preserving the signal's information persistence.
2. **Added a 'distance-to-high' momentum component (close / TS_MAX(high, 252)) as a secondary signal factor.** — Previous versions relied too heavily on short-term microstructure noise. Incorporating a longer-term trend/momentum anchor diversifies the signal source and improves RankIC stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a9a3ae94` | 5 | evolved | +0.9967 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ebbd9cde` | 4 | evolved | -0.1089 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `24897946` | 3 | evolved | -0.4571 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ebbd9cde.py
+++ child/a9a3ae94.py
@@ -1,32 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
 
     # Calculate overnight gap: (open - prev_close) / prev_close
-    # This captures the price dislocation occurring during the non-trading session
+    # Captures price dislocation during non-trading hours
     prev_close = SHIFT(close, 1)
     gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
 
-    # Normalize volume to identify abnormal trading intensity
-    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
+    # Normalize volume for abnormal institutional intensity
+    # 60-bar window provides a stable baseline for liquidity events
     avg_vol = TS_MEAN(volume, 60)
     volume_ratio = volume / (avg_vol + 1e-9)
     
-    # Mechanism: Reversal of overnight gap conditioned by volume-based liquidity
-    # We bet against the gap, penalizing the signal when volume is abnormally high
-    # This targets mean reversion while avoiding noise-heavy, high-volume regimes
-    raw_signal = -1.0 * gap / (1.0 + volume_ratio)
+    # Distance-to-high component: captures medium-term momentum/reversal anchor
+    # This helps break reliance on noisy overnight gaps alone
+    dist_to_high = close / TS_MAX(high, 252).replace(0, 1e-6)
 
-    # Smooth the signal with a long-horizon DECAYLINEAR to improve persistence
-    # Longer windows help address the 1.0-bar decay horizon problem and reduce turnover
-    smoothed_signal = DECAYLINEAR(raw_signal, 90)
+    # Mechanism: Combine gap reversal with trend-relative momentum
+    # We bet against the gap, modulated by liquidity, and add a trend anchor
+    raw_signal = -1.0 * gap / (1.0 + volume_ratio) + 0.5 * dist_to_high
 
-    # Normalize via ZSCORE for cross-sectional ranking
-    # Essential for stable portfolio construction in a 50-stock long-only universe
+    # Smooth with an expanded 120-bar DECAYLINEAR window
+    # This addresses high signal turnover (parent turnover was 230+)
+    smoothed_signal = DECAYLINEAR(raw_signal, 120)
+
+    # Return ZSCORE to provide a stable, cross-sectionally ranked signal
     return ZSCORE(smoothed_signal)
```

