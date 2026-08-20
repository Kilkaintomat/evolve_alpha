# Фактор `e7894003` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate relative price position in the H-L range (0 to 1)
    # Normalization prevents division by zero in flat ranges
    range_pos = (c - lo) / (h - lo + 1e-6)
    
    # Normalize volume by its recent mean to identify abnormal liquidity activity
    # Uses a 20-bar lookback for dynamic liquidity baseline
    vol_norm = v / v.rolling(20, min_periods=10).mean()
    
    # Combine price action with liquidity pressure
    # This captures momentum that is backed by abnormal volume
    liquidity_momentum = range_pos * vol_norm
    
    # Smooth the factor to reduce churn (autocorrelation improvement)
    # 30-day DECAYLINEAR filters out ephemeral microstructure noise
    smoothed = DECAYLINEAR(liquidity_momentum, 30)
    
    # Incorporate volatility regime as a dampening factor to avoid high-risk assets
    # Prevents exposure to extreme, non-linear volatility regimes
    vol_regime = TS_STD(c.pct_change(fill_method=None), 20)
    factor = smoothed / (vol_regime + 1e-6)
    
    # Return ZSCORE to standardize across the cross-section
    # This centers the signal and enhances rank stability
    return ZSCORE(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8213 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9288 | она же до штрафа за оборот |
| `rank_ic` | +0.0219 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9816 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2605 | RankICIR на окне допуска |
| `sharpe_val` | +0.2109 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5656 | Calmar там же |
| `mdd_val` | +0.2964 | максимальная просадка там же |
| `b2_sharpe` | +0.1987 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0271 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1258 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.9619 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9747 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`28d7400d`; explore=`0b0f0fe0`; inspirations=`775da7c4`, `e9672d33`

## Why this mutation
This model blends the volatility-conditioning of Parent 1 with the volume-liquidity mechanism suggested by insights to replace the fragile squared terms. It incorporates a volume-price interplay to create a more robust, liquidity-aware alpha factor, while using decay functions to manage signal persistence and turnover.

## Insights used
- [mechanism_expansion][beneficial][high]
- [policy_bias_reduction][beneficial][medium]
- [threshold_tuning][rigid][low]

## Concrete changes from the parent
1. **Integrated a liquidity-adjusted price momentum term by multiplying price relative position with volume turnover.** — Conditioning price trends by volume-based liquidity (turnover) improves factor robustness by de-weighting noise, a transferrable pattern for microstructure signals.
2. **Replaced squared price terms with a linear decay-smoothed rank to reduce outliers.** — Squared terms in volatility regimes create extreme rank dominance that hurts stability; smoothing via DECAYLINEAR and using rank-based scaling improves cross-sectional consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7894003` | 2 | evolved | +1.8213 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/28d7400d.py
+++ child/e7894003.py
@@ -1,12 +1,35 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Extract core data components
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # Calculate relative price position in the H-L range (0 to 1)
+    # Normalization prevents division by zero in flat ranges
+    range_pos = (c - lo) / (h - lo + 1e-6)
+    
+    # Normalize volume by its recent mean to identify abnormal liquidity activity
+    # Uses a 20-bar lookback for dynamic liquidity baseline
+    vol_norm = v / v.rolling(20, min_periods=10).mean()
+    
+    # Combine price action with liquidity pressure
+    # This captures momentum that is backed by abnormal volume
+    liquidity_momentum = range_pos * vol_norm
+    
+    # Smooth the factor to reduce churn (autocorrelation improvement)
+    # 30-day DECAYLINEAR filters out ephemeral microstructure noise
+    smoothed = DECAYLINEAR(liquidity_momentum, 30)
+    
+    # Incorporate volatility regime as a dampening factor to avoid high-risk assets
+    # Prevents exposure to extreme, non-linear volatility regimes
+    vol_regime = TS_STD(c.pct_change(fill_method=None), 20)
+    factor = smoothed / (vol_regime + 1e-6)
+    
+    # Return ZSCORE to standardize across the cross-section
+    # This centers the signal and enhances rank stability
+    return ZSCORE(factor)
```

