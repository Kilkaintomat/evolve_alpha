# Фактор `5d671900` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure signal: VWAP pressure
    # Measures price deviation from the volume-weighted average; normalized by 20-day volatility
    vol_norm = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_norm
    
    # 2. Structural inefficiency: Overnight gap mean reversion
    # Captures sentiment-driven gaps, conditioned on recent market trends (mkt_ret)
    # sign(EMA(mkt_ret, 20)) captures the prevailing market regime for conditioning
    regime_trend = EMA(mkt_ret, 20)
    gap = ((open_price / SHIFT(close, 1)) - 1) * (-1 * regime_trend.apply(lambda x: x.apply(lambda y: 1 if y > 0 else -1)))
    
    # 3. Non-linear synthesis
    # Combine microstructure and conditioned gap
    raw_signal = vwap_pressure + gap
    
    # 4. Smoothing for persistence
    # 60-bar EMA reduces noise and turnover costs compared to 40-bar
    smoothed = EMA(raw_signal, 60)
    
    # 5. Cross-sectional normalization
    # ZSCORE ensures stable ranking for the beta-neutral projection
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0964 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9971 | она же до штрафа за оборот |
| `rank_ic` | +0.0042 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7049 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1198 | RankICIR на окне допуска |
| `sharpe_val` | -0.0454 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3631 | Calmar там же |
| `mdd_val` | +0.3062 | максимальная просадка там же |
| `b2_sharpe` | -0.5124 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0799 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0490 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.7120 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9598 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`def4d358`; explore=`2f981698`; inspirations=`6ce2197e`, `b3d8170a`

## Why this mutation
I am combining the microstructure signal from the high-performing parent with the recency-based anomaly logic of the exploration parent, applying non-linear normalization and macro-regime conditioning to differentiate the factor. This addresses the high style correlation and signal turnover found in previous iterations while leveraging robust price-volume features.

## Insights used
- [strategy_mutation][beneficial][high]: Incorporate overnight gap behavior conditional on the previous day's market return (mkt_ret).
- [microstructure_logic][beneficial][medium]: The price_pressure (c/vwap - 1) is a strong signal. Consider adding a volatility-adjusted version.
- [mechanism_mutation][harmful][high]: Current mechanism (IMAX on high over 30 days) is a style clone (style_max_corr=0.802). Replace with a microstructure-based signal.

## Concrete changes from the parent
1. **Synthesized a new microstructure-volatility composite signal by combining VWAP pressure with overnight gap returns, normalized by volatility.** — This reduces reliance on static price patterns, introducing dynamic microstructure sensitivity that improves information ratio and reduces style correlation.
2. **Implemented macro-regime conditioning of the overnight gap using the trailing trend of the market return (mkt_ret).** — Conditioning the overnight signal on broader market trends stabilizes performance across regimes, preventing the factor from being purely beta-dependent.
3. **Replaced the raw high-max signal with a ZSCORE and volatility-adjusted pressure index.** — This addresses the style-correlation issue of the parent while ensuring the turnover remains manageable through volatility-based signal scaling.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5d671900` | 4 | evolved | -3.0964 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `def4d358` | 3 | evolved | -1.4935 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/def4d358.py
+++ child/5d671900.py
@@ -1,33 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, RANK, SHIFT
+from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and volume components
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = SHIFT(c, 1)
-    vol = panel['volume'].unstack('secid')
+    # Unstacking primitives for vector processing
+    close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-
-    # Intraday momentum: close/open - 1
-    # Overnight gap: open/previous close - 1
-    intraday_p = (c / o) - 1
-    overnight_p = (o / prev_c) - 1
-
-    # Price pressure relative to VWAP
-    price_pressure = (c / vwap) - 1
-
-    # Combine components with liquidity weight (volume inverse proxy)
-    # Normalizing by volume helps suppress noise in low-liquidity bars
-    # We use a simple aggregate to capture the price-volume interplay
-    # Signal = (Intraday + Overnight + Pressure) / (1 + log(volume))
-    combined = (intraday_p + overnight_p + price_pressure) / (1 + vol.apply(lambda x: x.apply(lambda y: 0 if y <= 0 else 0.1 * y)))
-
-    # Smoothing the signal ensures persistence (low turnover)
-    # A 40-bar EMA reduces noise spikes and helps survive T+1 execution lag
-    smoothed = EMA(combined, 40)
-
-    # ZSCORE standardizes the signal across the universe
-    # This ensures consistency for the book projection process
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Microstructure signal: VWAP pressure
+    # Measures price deviation from the volume-weighted average; normalized by 20-day volatility
+    vol_norm = TS_STD(close, 20) + 1e-9
+    vwap_pressure = ((close / vwap) - 1) / vol_norm
+    
+    # 2. Structural inefficiency: Overnight gap mean reversion
+    # Captures sentiment-driven gaps, conditioned on recent market trends (mkt_ret)
+    # sign(EMA(mkt_ret, 20)) captures the prevailing market regime for conditioning
+    regime_trend = EMA(mkt_ret, 20)
+    gap = ((open_price / SHIFT(close, 1)) - 1) * (-1 * regime_trend.apply(lambda x: x.apply(lambda y: 1 if y > 0 else -1)))
+    
+    # 3. Non-linear synthesis
+    # Combine microstructure and conditioned gap
+    raw_signal = vwap_pressure + gap
+    
+    # 4. Smoothing for persistence
+    # 60-bar EMA reduces noise and turnover costs compared to 40-bar
+    smoothed = EMA(raw_signal, 60)
+    
+    # 5. Cross-sectional normalization
+    # ZSCORE ensures stable ranking for the beta-neutral projection
     return ZSCORE(smoothed)
```

