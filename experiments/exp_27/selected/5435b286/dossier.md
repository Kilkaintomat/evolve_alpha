# Фактор `5435b286` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Intraday VWAP pressure
    # Captures liquidity imbalance; faster and more responsive than return correlation
    vwap_pressure = (close / vwap) - 1
    
    # 2. Volume-weighted price trend
    # Captures liquidity-backed price pressure, filtering out low-volume noise.
    # Rolling mean volume dampens day-to-day spikes.
    vol_ma = volume.rolling(20).mean()
    price_trend = close.pct_change() * vol_ma
    
    # 3. Volatility scaling: normalize to prevent high-vol junk dominating the rank
    # Use 60-day window to capture stable regime volatility.
    vol_norm = TS_STD(close, 60) + 1e-9
    raw_signal = (vwap_pressure + price_trend) / vol_norm
    
    # 4. Temporal smoothing
    # DECAYLINEAR (60 bars) significantly reduces turnover (target < 10x)
    # and improves signal persistence for the t+1 execution lag.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 5. Cross-sectional stabilization
    # ZSCORE ensures a standard normal distribution, which is optimal for the 
    # cross-sectional beta-neutral projection mechanism.
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.0178 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9094 | она же до штрафа за оборот |
| `rank_ic` | +0.0141 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0085 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1532 | RankICIR на окне допуска |
| `sharpe_val` | +0.8576 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1164 | Calmar там же |
| `mdd_val` | +0.3082 | максимальная просадка там же |
| `b2_sharpe` | +2.2250 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3445 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0099 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.3523 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9312 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9804 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`0e060ded`; inspirations=`731c41a7`, `ab7dba7b`

## Why this mutation
I introduced a regime-aware microstructure signal by combining VWAP-pressure (for liquidity) with a volume-weighted return trend. I stabilized the signal using a longer decay window to address the harmful high turnover found in recent lineage and introduced volume-weighted momentum to align with institutional trends, addressing the low rank_icir.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [feature_engineering]

## Concrete changes from the parent
1. **Replaced simple price momentum with a volume-weighted price pressure metric, calculated as the product of daily returns and rolling 20-day mean volume.** — Volume-weighting filters out low-conviction price movements, ensuring the signal captures institutional activity; this improves the alignment with liquidity flows.
2. **Increased the signal decay window from 10 to 60 days using DECAYLINEAR.** — Short windows contribute to excessive churn and turnover costs. A 60-bar window provides the necessary persistence for the signal to survive the t+1 execution lag and reduces the turnover penalty.
3. **Applied cross-sectional ZSCORE after scaling by a 60-day volatility normalizer.** — Normalizing by stable 60-day volatility prevents high-volatility, low-information names from dominating the cross-section, which stabilizes the beta-neutral book construction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5435b286` | 10 | evolved | -1.0178 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3ee71a4b.py
+++ child/5435b286.py
@@ -1,14 +1,35 @@
-"""Alpha158 KUP2: upper shadow over range. qlib Alpha158DL.get_feature_config() feature; upper wick normalised by the day range. Data: open, high, low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import GREATER
-
+import numpy as np
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")    # цены открытия
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return (h - GREATER(o, c)) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack primitives for per-security processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: Intraday VWAP pressure
+    # Captures liquidity imbalance; faster and more responsive than return correlation
+    vwap_pressure = (close / vwap) - 1
+    
+    # 2. Volume-weighted price trend
+    # Captures liquidity-backed price pressure, filtering out low-volume noise.
+    # Rolling mean volume dampens day-to-day spikes.
+    vol_ma = volume.rolling(20).mean()
+    price_trend = close.pct_change() * vol_ma
+    
+    # 3. Volatility scaling: normalize to prevent high-vol junk dominating the rank
+    # Use 60-day window to capture stable regime volatility.
+    vol_norm = TS_STD(close, 60) + 1e-9
+    raw_signal = (vwap_pressure + price_trend) / vol_norm
+    
+    # 4. Temporal smoothing
+    # DECAYLINEAR (60 bars) significantly reduces turnover (target < 10x)
+    # and improves signal persistence for the t+1 execution lag.
+    smoothed = DECAYLINEAR(raw_signal, 60)
+    
+    # 5. Cross-sectional stabilization
+    # ZSCORE ensures a standard normal distribution, which is optimal for the 
+    # cross-sectional beta-neutral projection mechanism.
+    return ZSCORE(smoothed)
```

