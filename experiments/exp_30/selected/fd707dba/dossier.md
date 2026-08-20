# Фактор `fd707dba` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Capture Microstructure Anomaly: Price-Volume Divergence
    # Divergence between close and vwap captures liquidity-sensitive execution frictions
    micro_divergence = (close - vwap) / (close + 1e-9)
    
    # 2. Capture Structural Anomaly: Overnight Gap Reversal
    # Normalized by recent volume to filter noise and focus on institutional-driven gaps
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
    avg_vol = TS_MEAN(volume, 60)
    volume_ratio = volume / (avg_vol + 1e-9)
    gap_signal = -1.0 * gap / (1.0 + volume_ratio)
    
    # 3. Combine and Smooth
    # Combining features adds signal diversity while DECAYLINEAR reduces turnover
    combined = gap_signal - 0.5 * micro_divergence
    smoothed_signal = DECAYLINEAR(combined, 150)
    
    # 4. Final Ranking
    # ZSCORE ensures stable cross-sectional distribution for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0017 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6622 | она же до штрафа за оборот |
| `rank_ic` | +0.0066 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.3655 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1071 | RankICIR на окне допуска |
| `sharpe_val` | +0.4058 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1749 | Calmar там же |
| `mdd_val` | +0.3824 | максимальная просадка там же |
| `b2_sharpe` | -0.7169 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2237 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0320 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +264.2311 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9895 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6565 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ebbd9cde`; explore=`2ac23c54`; inspirations=`62137944`, `9160d41e`

## Why this mutation
The signal turnover was excessively high (591.9), largely due to the 60-bar EMA reversion. By replacing the EMA with a non-linear volume-conditioned overnight gap signal and using a long-horizon DECAYLINEAR smoothing (150 bars), we stabilize the ranking, reduce transaction costs, and incorporate a structural intraday microstructure anomaly.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness. Reduce the smoothing window or switch to an adaptive decaying weight to lower churn while maintaining signal persistence.
- Current residual momentum/reversion is a saturated style. Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.
- Expand beyond the opening gap mechanism by incorporating intraday session momentum (e.g., last-hour vs first-hour returns) to capture structural intraday persistent patterns that survive the overnight period.

## Concrete changes from the parent
1. **Replaced the high-turnover 60-bar EMA with a non-linear volume-conditioned gap signal combined with a 150-bar DECAYLINEAR smoother.** — High turnover (591.9) was the primary fitness killer; increasing the smoothing horizon to 150 bars significantly reduces churn while preserving the signal's information decay.
2. **Incorporated a microstructure-based price-volume divergence feature (close/vwap).** — Pure return-based reversal is a saturated style. Adding microstructure metrics like close/vwap divergence provides independent alpha that captures liquidity-sensitive mispricing.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fd707dba` | 7 | evolved | +0.0017 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ebbd9cde` | 4 | evolved | -0.1089 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `24897946` | 3 | evolved | -0.4571 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ebbd9cde.py
+++ child/fd707dba.py
@@ -3,30 +3,29 @@
 from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional analysis
+    # Unstack data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     volume = panel['volume'].unstack('secid')
-
-    # Calculate overnight gap: (open - prev_close) / prev_close
-    # This captures the price dislocation occurring during the non-trading session
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Capture Microstructure Anomaly: Price-Volume Divergence
+    # Divergence between close and vwap captures liquidity-sensitive execution frictions
+    micro_divergence = (close - vwap) / (close + 1e-9)
+    
+    # 2. Capture Structural Anomaly: Overnight Gap Reversal
+    # Normalized by recent volume to filter noise and focus on institutional-driven gaps
     prev_close = SHIFT(close, 1)
     gap = (open_p - prev_close) / prev_close.replace(0, 1e-6)
-
-    # Normalize volume to identify abnormal trading intensity
-    # A high ZSCORE of volume suggests high institutional involvement or liquidity events
     avg_vol = TS_MEAN(volume, 60)
     volume_ratio = volume / (avg_vol + 1e-9)
+    gap_signal = -1.0 * gap / (1.0 + volume_ratio)
     
-    # Mechanism: Reversal of overnight gap conditioned by volume-based liquidity
-    # We bet against the gap, penalizing the signal when volume is abnormally high
-    # This targets mean reversion while avoiding noise-heavy, high-volume regimes
-    raw_signal = -1.0 * gap / (1.0 + volume_ratio)
-
-    # Smooth the signal with a long-horizon DECAYLINEAR to improve persistence
-    # Longer windows help address the 1.0-bar decay horizon problem and reduce turnover
-    smoothed_signal = DECAYLINEAR(raw_signal, 90)
-
-    # Normalize via ZSCORE for cross-sectional ranking
-    # Essential for stable portfolio construction in a 50-stock long-only universe
+    # 3. Combine and Smooth
+    # Combining features adds signal diversity while DECAYLINEAR reduces turnover
+    combined = gap_signal - 0.5 * micro_divergence
+    smoothed_signal = DECAYLINEAR(combined, 150)
+    
+    # 4. Final Ranking
+    # ZSCORE ensures stable cross-sectional distribution for the long-only book
     return ZSCORE(smoothed_signal)
```

