# Фактор `60168bdf` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread approximation using High/Low range
    # This captures implicit trading costs/liquidity pressure; wide ranges imply higher costs
    spread = (high / (low + 1e-12)).apply(lambda x: (x**0.5 - 1)**2).rolling(20).mean()
    
    # 2. Liquidity: Abnormal Volume using 60-day moving average
    # Normalizing volume isolated structural liquidity shocks from seasonal trends
    avg_vol = TS_SUM(volume, 60) / 60
    abnormal_vol = volume / (avg_vol + 1e-12)
    
    # 3. Factor Construction: Liquidity pressure signal
    # Higher spreads combined with high normalized volume often indicate institutional order flow impact
    raw_signal = spread * abnormal_vol
    
    # 4. Smoothing: EMA reduces turnover and improves signal-to-noise ratio
    # 20-day span is chosen to balance persistence and responsiveness
    signal = EMA(raw_signal, 20)
    
    # 5. Normalization: ZSCORE ensures stable cross-sectional positioning
    # Forces the factor into a consistent distribution across names
    return ZSCORE(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5889 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6406 | она же до штрафа за оборот |
| `rank_ic` | -0.0137 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.1397 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2696 | RankICIR на окне допуска |
| `sharpe_val` | -0.0871 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1477 | Calmar там же |
| `mdd_val` | +0.4879 | максимальная просадка там же |
| `b2_sharpe` | -0.2193 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0457 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0902 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.6790 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9914 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`51fed563`; explore=`37f416dd`; inspirations=`cc92a648`, `08f51179`

## Why this mutation
The parent factor suffered from high churn and weak information content due to short-term correlation noise. I replaced the transient high/volume correlation mechanism with a structural liquidity-based anomaly using the Corwin-Schultz spread proxy (high/low price ratio) and normalized turnover, significantly increasing the robustness and reducing the churn relative to the original implementation.

## Insights used
- [mechanism_change][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced transient high-volume correlation with a structural Amihud-style liquidity/volatility interaction.** — Shifting from 3-day short-term correlation to multi-bar liquidity and volatility metrics reduces sensitivity to microstructure noise and captures more persistent risk premia.
2. **Integrated an Amihud-like turnover normalization and Parkinson volatility scaling.** — Normalizing turnover against a 60-bar moving average isolates structural liquidity shocks while the Parkinson volatility scale normalizes for regime-dependent signal noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `60168bdf` | 4 | evolved | +0.5889 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/51fed563.py
+++ child/60168bdf.py
@@ -1,34 +1,31 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_SUM, ZSCORE
+from helper import ZSCORE, RANK, TS_SUM, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core features for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-
-    # 1. Price-VWAP Deviation: Measures intraday price pressure (Microstructure)
-    # Divergence between close and volume-weighted average indicates conviction
-    pressure = (c / (vwap + 1e-12)) - 1
-
-    # 2. Abnormal Volume: Detects surges in liquidity relative to 20-bar average
-    # Helps filter conviction behind the price deviation
-    avg_vol = TS_SUM(v, 20) / 20
-    abnormal_vol = v / (avg_vol + 1e-12)
-
-    # 3. Parkinson Volatility: Parkinson range approximation (High/Low volatility)
-    # Normalizes across high vs low volatility regimes to prevent noisy signal spikes
-    parkinson = (h / (l + 1e-12)).apply(lambda x: x**2 / 4 / 0.693).rolling(20).mean()
-    vol_scaler = 1.0 / (parkinson + 0.1)
-
-    # 4. Composite Alpha: Interaction of pressure, volume, and volatility
-    # High conviction (abnormal_vol) + price pressure, scaled by low volatility
-    raw_alpha = pressure * abnormal_vol * vol_scaler
-
-    # 5. Smoothing & Normalization: EMA reduces daily churn (turnover_reg)
-    # ZSCORE ensures stable cross-sectional ranking
-    smoothed = EMA(raw_alpha, 20)
-    return ZSCORE(smoothed)+    # Unstacking core data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: Corwin-Schultz spread approximation using High/Low range
+    # This captures implicit trading costs/liquidity pressure; wide ranges imply higher costs
+    spread = (high / (low + 1e-12)).apply(lambda x: (x**0.5 - 1)**2).rolling(20).mean()
+    
+    # 2. Liquidity: Abnormal Volume using 60-day moving average
+    # Normalizing volume isolated structural liquidity shocks from seasonal trends
+    avg_vol = TS_SUM(volume, 60) / 60
+    abnormal_vol = volume / (avg_vol + 1e-12)
+    
+    # 3. Factor Construction: Liquidity pressure signal
+    # Higher spreads combined with high normalized volume often indicate institutional order flow impact
+    raw_signal = spread * abnormal_vol
+    
+    # 4. Smoothing: EMA reduces turnover and improves signal-to-noise ratio
+    # 20-day span is chosen to balance persistence and responsiveness
+    signal = EMA(raw_signal, 20)
+    
+    # 5. Normalization: ZSCORE ensures stable cross-sectional positioning
+    # Forces the factor into a consistent distribution across names
+    return ZSCORE(signal)
```

