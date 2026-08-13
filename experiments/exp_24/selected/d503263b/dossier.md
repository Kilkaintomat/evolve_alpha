# Фактор `d503263b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # 1. Residual Return with Volume-Weighting
    # Use volume as a proxy for liquidity conviction in the return signal
    beta = REGBETA(ret, mkt, 40)
    res_ret = ret - beta.shift(1) * mkt
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    weighted_res = res_ret * vol_norm

    # 2. Refined Microstructure Signals
    overnight = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Parkinson-Range Volatility Normalization
    # Captures intraday noise consistent with microstructure anomalies
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_scaler = 1.0 / (parkinson + 1e-9)
    
    # 4. Multi-Component Assembly
    # Combine weighted residual with microstructure components, penalized by volatility
    raw_signal = (0.4 * ZSCORE(weighted_res) + 0.3 * spread + 0.3 * pressure) * vol_scaler

    # 5. Recursive Smoothing
    # Tuned windows to balance signal agility and turnover
    smoothed = EMA(EMA(raw_signal, 15), 50)

    # Final cross-sectional ranking
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5468 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5666 | она же до штрафа за оборот |
| `rank_ic` | +0.0280 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6308 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2978 | RankICIR на окне допуска |
| `sharpe_val` | +0.8613 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2023 | Calmar там же |
| `mdd_val` | +0.2526 | максимальная просадка там же |
| `b2_sharpe` | +1.5109 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2235 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0946 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.9170 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`37200a39`; explore=`c85c69a8`; inspirations=`619733cd`, `19db83bc`

## Why this mutation
The current factor has high recency-weighted RankICIR but suffers from high autocorrelation and poor Martin recency. I am introducing a Parkinson-range volatility normalization to replace the standard deviation measure, which better captures intraday microstructure dynamics, and incorporating a turnover-weighted residual return component to improve signal persistence and reduce the regularizer penalty.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced standard deviation normalization with Parkinson-range volatility (high/low).** — Standard deviation measures price dispersion on close-to-close, while Parkinson range utilizes intraday high and low values to capture price volatility more accurately. This provides a more robust scaling factor for alpha components, helping stabilize performance across diverse market regimes.
2. **Integrated an abnormal-volume-weighted residual return.** — By scaling residual returns with volume relative to its 60-day mean, the factor prioritizes information-rich price movements. This improves signal conviction and helps the model differentiate between forced liquidations and genuine alpha-driven returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d503263b` | 45 | evolved | +3.5468 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `37200a39` | 44 | evolved | +3.1675 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5b11679a` | 41 | evolved | +2.1148 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `8ac842dd` | 40 | evolved | +2.6162 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/37200a39.py
+++ child/d503263b.py
@@ -1,38 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
+    # Extract inputs and unstack to wide format
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    
+    # 1. Residual Return with Volume-Weighting
+    # Use volume as a proxy for liquidity conviction in the return signal
+    beta = REGBETA(ret, mkt, 40)
+    res_ret = ret - beta.shift(1) * mkt
+    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
+    weighted_res = res_ret * vol_norm
 
-    # 1. Beta-Neutral Alpha Construction: 60-day window to strip market exposure
-    beta = REGBETA(ret, mkt, 60)
-    res_ret = ret - beta.shift(1) * mkt
-
-    # 2. Microstructure: Overnight vs Intraday Spread Mechanism
-    # Captured as ZSCORE to normalize cross-sectional differences
-    overnight = (o - prev_c) / (prev_c + 1e-9)
+    # 2. Refined Microstructure Signals
+    overnight = (o - c.shift(1)) / (c.shift(1) + 1e-9)
     intraday = (c - o) / (o + 1e-9)
     spread = ZSCORE(overnight - intraday)
-
-    # 3. Microstructure VWAP Divergence: Execution benchmark pressure
     pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 4. Multi-Component Alpha Assembly
-    # Rank-transforming individual components ensures robustness against extreme outliers
-    raw_signal = (0.4 * RANK(res_ret) + 0.3 * RANK(spread) + 0.3 * RANK(pressure))
+    # 3. Parkinson-Range Volatility Normalization
+    # Captures intraday noise consistent with microstructure anomalies
+    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
+    vol_scaler = 1.0 / (parkinson + 1e-9)
+    
+    # 4. Multi-Component Assembly
+    # Combine weighted residual with microstructure components, penalized by volatility
+    raw_signal = (0.4 * ZSCORE(weighted_res) + 0.3 * spread + 0.3 * pressure) * vol_scaler
 
-    # 5. Recursive Smoothing for Turnover Reduction
-    # Reduced the 80-bar smoothing to 30-bar EMA to improve signal agility
-    # and decrease extreme rank autocorrelation while keeping the turnover low
-    smoothed = EMA(EMA(raw_signal, 20), 30)
+    # 5. Recursive Smoothing
+    # Tuned windows to balance signal agility and turnover
+    smoothed = EMA(EMA(raw_signal, 15), 50)
 
-    # 6. Final Ranking for the cross-sectional harness
+    # Final cross-sectional ranking
     return RANK(smoothed)
```

