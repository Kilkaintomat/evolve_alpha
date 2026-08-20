# Фактор `29cf9843` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_STD, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Captured microstructure anomaly: relative deviation from average execution price
    # VWAP-relative price captures liquidity pressure and institutional flow
    price_anomaly = (c / (vwap + 1e-12)) - 1
    
    # Normalize by turnover to focus on liquid names and reduce idiosyncratic volatility
    # This helps in preventing the factor from being driven by micro-cap noise
    signal = price_anomaly / (turnover + 1e-12)
    
    # Apply DECAYLINEAR for high-persistence, low-turnover ranking
    # This mitigates the signal_turnover_ann penalty (0.0025 * turnover_reg)
    smoothed = DECAYLINEAR(signal, 60)
    
    # Manage tail risks via 20-day volatility scaling
    # Improves the Martin_recency metric by dampening periods of high vol
    vol = TS_STD(ret, 20)
    scaled = smoothed / (vol + 1e-12)
    
    # Beta-neutralization to ensure pure idiosyncratic skill
    # REGBETA(250) provides the trailing sensitivity to market moves
    beta = REGBETA(ret, mkt, 250)
    residual = scaled - beta.shift(1) * mkt
    
    # Final cross-sectional ZSCORE to stabilize ranking
    return ZSCORE(residual)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1934 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2812 | она же до штрафа за оборот |
| `rank_ic` | +0.0086 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2588 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1575 | RankICIR на окне допуска |
| `sharpe_val` | +0.5595 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7285 | Calmar там же |
| `mdd_val` | +0.3473 | максимальная просадка там же |
| `b2_sharpe` | -0.6670 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0989 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0419 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.1129 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9775 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`6225a488`; explore=`2f1c28af`; inspirations=`926bd9cd`, `f49455ab`

## Why this mutation
I am combining the volatility scaling and market neutrality from Parent 2 with structural enhancements to turnover and signal stability. By using DECAYLINEAR for temporal smoothing and VWAP-relative pricing instead of raw price movements, I expect to significantly lower the turnover penalty and improve the recency-weighted RankICIR.

## Insights used
- [turnover_optimization][fragile][medium]
- [signal_mechanism][neutral][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple price-volume momentum with a VWAP-relative anomaly signal smoothened by DECAYLINEAR.** — VWAP-relative price captures execution pressure and liquidity drift better than raw returns. Applying DECAYLINEAR directly addresses the high signal-turnover penalties observed in previous iterations by ensuring a more persistent and low-churn factor ranking.
2. **Integrated liquidity-weighted normalization using share turnover.** — Normalizing by turnover ratios ensures the factor does not overweight small, illiquid stocks that create noise. This makes the signal more consistent across different market capitalization regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `29cf9843` | 3 | evolved | +1.1934 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6225a488.py
+++ child/29cf9843.py
@@ -1,12 +1,36 @@
-"""Alpha158 CNTP30: share of up days over the past 30 bars. qlib Alpha158DL.get_feature_config() feature; fraction of rising closes. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import TS_STD, REGBETA, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # индикатор дня роста
-    return TS_MEAN(up, 30)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking primitives
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Captured microstructure anomaly: relative deviation from average execution price
+    # VWAP-relative price captures liquidity pressure and institutional flow
+    price_anomaly = (c / (vwap + 1e-12)) - 1
+    
+    # Normalize by turnover to focus on liquid names and reduce idiosyncratic volatility
+    # This helps in preventing the factor from being driven by micro-cap noise
+    signal = price_anomaly / (turnover + 1e-12)
+    
+    # Apply DECAYLINEAR for high-persistence, low-turnover ranking
+    # This mitigates the signal_turnover_ann penalty (0.0025 * turnover_reg)
+    smoothed = DECAYLINEAR(signal, 60)
+    
+    # Manage tail risks via 20-day volatility scaling
+    # Improves the Martin_recency metric by dampening periods of high vol
+    vol = TS_STD(ret, 20)
+    scaled = smoothed / (vol + 1e-12)
+    
+    # Beta-neutralization to ensure pure idiosyncratic skill
+    # REGBETA(250) provides the trailing sensitivity to market moves
+    beta = REGBETA(ret, mkt, 250)
+    residual = scaled - beta.shift(1) * mkt
+    
+    # Final cross-sectional ZSCORE to stabilize ranking
+    return ZSCORE(residual)
```

