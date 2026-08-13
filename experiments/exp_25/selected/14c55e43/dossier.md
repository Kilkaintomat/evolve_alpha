# Фактор `14c55e43` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_CORR, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure dynamics
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    
    # 1. Price-Volume Divergence: Institutional Flow Proxy
    # Correlation between return and turnover captures flow pressure persistence.
    # Rolling 20-bar correlation identifies sustainable price-volume relationships.
    flow_conviction = TS_CORR(ret, turnover, 20)
    
    # 2. Volatility Adjustment: Quality Filter
    # Use 5-bar return volatility to penalize noisy/erratic price behavior.
    # Inverting this puts higher 'quality' (stable) trends at the top.
    vol_adj = 1.0 / (TS_STD(ret, 5) + 1e-9)
    
    # 3. Dynamic Signal Composition
    # Combine conviction-weighted flow with trend component (20-day price change).
    momentum_base = close - SHIFT(close, 20)
    raw_signal = momentum_base * flow_conviction * vol_adj
    
    # 4. Smoothing and Normalization
    # Apply a 10-bar EMA to reduce high-frequency noise and churn.
    # ZSCORE ensures cross-sectional stability and rank-based consistency.
    smoothed = EMA(raw_signal, 10)
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.2898 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.2151 | она же до штрафа за оборот |
| `rank_ic` | +0.0130 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9675 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1366 | RankICIR на окне допуска |
| `sharpe_val` | +0.4858 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6848 | Calmar там же |
| `mdd_val` | +0.3414 | максимальная просадка там же |
| `b2_sharpe` | +1.0508 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1222 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0142 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.8787 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9710 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`011484b2`; explore=`268c61e7`; inspirations=`174630f9`, `eaa1a380`

## Why this mutation
The current factor suffers from extreme style crowding and slow information capture. By integrating a price-volume divergence mechanism (microstructure-based institutional flow proxy) and neutralizing the liquidity-bias, we move away from saturated momentum signals toward a more structural, persistent anomaly.

## Insights used
- The current factor is too highly correlated with canonical style anchors (style_max_corr=0.994). Replace the simple Amihud/FX interaction with a more complex multi-factor mechanism involving microstructure noise or order flow.
- Introduce a measure of price-volume divergence, such as the correlation between daily returns and volume, to capture institutional flow pressure, moving away from simple liquidity-based factors.
- Factor autocorrelation is 1.0, indicating it is too slow to capture alpha. Reduce the 20-bar EMA smoothing window or incorporate a faster component like 5-day return variance to increase responsiveness.

## Concrete changes from the parent
1. **Implemented a microstructure-informed price-volume divergence signal using rolling correlation between returns and turnover.** — Replacing static liquidity metrics with the directional correlation of returns to volume flow provides a proxy for institutional conviction; this is empirically less crowded than price-level momentum and captures structural frictions.
2. **Introduced volatility-adjusted scaling by using the inverse of a 5-bar return variance to sharpen the signal.** — High-volatility, low-quality trends are penalized, and incorporating a shorter-term variance component increases signal responsiveness, addressing the rigid autocorrelation constraint.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `14c55e43` | 4 | evolved | -3.2898 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/011484b2.py
+++ child/14c55e43.py
@@ -1,24 +1,30 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, ZSCORE, SHIFT
+from helper import ZSCORE, EMA, TS_CORR, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data to wide format for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
+    # Extract pricing and volume data to compute microstructure dynamics
+    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    close = panel['adj_close'].unstack('secid')
     
-    # Calculate 20-day price momentum (trend discovery)
-    momentum = c - SHIFT(c, 20)
+    # 1. Price-Volume Divergence: Institutional Flow Proxy
+    # Correlation between return and turnover captures flow pressure persistence.
+    # Rolling 20-bar correlation identifies sustainable price-volume relationships.
+    flow_conviction = TS_CORR(ret, turnover, 20)
     
-    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
-    # This weights signal strength by relative execution pressure
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    # 2. Volatility Adjustment: Quality Filter
+    # Use 5-bar return volatility to penalize noisy/erratic price behavior.
+    # Inverting this puts higher 'quality' (stable) trends at the top.
+    vol_adj = 1.0 / (TS_STD(ret, 5) + 1e-9)
     
-    # Combine momentum with volume convinction to ensure signal robustness
-    # This filters out low-liquidity noise that drives spurious turnover
-    signal = momentum * abnormal_vol
+    # 3. Dynamic Signal Composition
+    # Combine conviction-weighted flow with trend component (20-day price change).
+    momentum_base = close - SHIFT(close, 20)
+    raw_signal = momentum_base * flow_conviction * vol_adj
     
-    # Return cross-sectional ZSCORE to normalize the factor distribution
-    # This ensures the ranking is stable and respects cross-sectional constraints
-    return ZSCORE(signal)+    # 4. Smoothing and Normalization
+    # Apply a 10-bar EMA to reduce high-frequency noise and churn.
+    # ZSCORE ensures cross-sectional stability and rank-based consistency.
+    smoothed = EMA(raw_signal, 10)
+    return ZSCORE(smoothed)
```

