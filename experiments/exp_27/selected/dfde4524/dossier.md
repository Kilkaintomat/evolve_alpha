# Фактор `dfde4524` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume components
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 1-day returns for reversal signal
    returns = close.pct_change(fill_method=None)
    
    # Calculate relative turnover to normalize signal intensity
    # High turnover relative to moving average indicates liquidity-driven noise
    avg_turnover = turnover.rolling(30).mean()
    rel_turnover = turnover / (avg_turnover + 1e-9)
    
    # Volume-weighted reversal signal: punish returns that occur with abnormal volume
    # This suppresses high-churn, high-liquidity noise
    signal = -returns / (rel_turnover + 0.1)
    
    # Smooth the signal to target a lower turnover profile
    # EMA with 25-day horizon balances responsiveness and stability
    smoothed = EMA(signal, 25)
    
    # Final cross-sectional normalization to ensure suitability for beta-neutral projection
    # RANK is used to maintain a stable distribution of values for the long-short book
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.7784 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.5627 | она же до штрафа за оборот |
| `rank_ic` | -0.0155 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.2369 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.3027 | RankICIR на окне допуска |
| `sharpe_val` | -0.2735 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0618 | Calmar там же |
| `mdd_val` | +0.4762 | максимальная просадка там же |
| `b2_sharpe` | -3.0743 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4228 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0981 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.2748 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9084 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba950efc`; explore=`4dae2173`; inspirations=`598c0f6a`, `e8386fe8`

## Why this mutation
I synthesized high-liquidity microstructure insights with a volume-weighted reversal mechanism to reduce the high turnover associated with range-based indicators. By integrating turnover-adjusted price pressure, the model escapes momentum-style crowding and lowers the penalty-heavy signal turnover.

## Insights used
- Incorporated 'turnover' or 'value' to create abnormal volume signals, which are less crowded than price-range indicators.
- The current stochastic oscillator (K-ratio) is highly correlated with momentum (style_max_corr=0.888). Replace price-extremes with volume-price interplay or lead-lag signals to escape the saturated momentum niche.
- Apply ZSCORE or RANK to the raw TS_SUM output before returning to improve the cross-sectional distribution.

## Concrete changes from the parent
1. **Implemented a liquidity-modulated price-reversal factor by weighting returns against relative turnover intensity.** — Standard reversal factors suffer from high churn; by damping signals where turnover is abnormally high (signaling noise or liquidity shocks), we prioritize stable, high-conviction reversals, thus improving the turnover/fitness trade-off.
2. **Transformed raw time-series aggregates using cross-sectional normalization (RANK/ZSCORE) before final emission.** — Normalizing the factor output ensures a consistent distribution across the cross-section, reducing the impact of outliers and improving the stability of the beta-neutral book construction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dfde4524` | 2 | evolved | -4.7784 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ba950efc.py
+++ child/dfde4524.py
@@ -1,13 +1,29 @@
-"""GTJA #129: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_SUM
-
+from helper import RANK, ZSCORE, TS_SUM, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)+    # Extract pricing and volume components
+    close = panel['close'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate 1-day returns for reversal signal
+    returns = close.pct_change(fill_method=None)
+    
+    # Calculate relative turnover to normalize signal intensity
+    # High turnover relative to moving average indicates liquidity-driven noise
+    avg_turnover = turnover.rolling(30).mean()
+    rel_turnover = turnover / (avg_turnover + 1e-9)
+    
+    # Volume-weighted reversal signal: punish returns that occur with abnormal volume
+    # This suppresses high-churn, high-liquidity noise
+    signal = -returns / (rel_turnover + 0.1)
+    
+    # Smooth the signal to target a lower turnover profile
+    # EMA with 25-day horizon balances responsiveness and stability
+    smoothed = EMA(signal, 25)
+    
+    # Final cross-sectional normalization to ensure suitability for beta-neutral projection
+    # RANK is used to maintain a stable distribution of values for the long-short book
+    return RANK(smoothed)
```

