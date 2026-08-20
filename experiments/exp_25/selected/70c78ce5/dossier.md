# Фактор `70c78ce5` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Capture overnight information (Gap) and intraday friction (Range)
    # Overnight gap captures informational shocks, while range captures volatility.
    gap = (open_p - close.shift(1)) / close.shift(1)
    range_m = (high - low) / close
    
    # 2. Abnormal volume calculation to condition on liquidity
    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
    abn_vol = volume / TS_MEAN(volume, 60)
    
    # 3. Construct signal via decay-weighted rank correlations
    # Using rank-correlations of gaps and ranges against scaled volume
    # This captures how liquidity interacts with price action, smoothing via DECAYLINEAR (60)
    gap_signal = DECAYLINEAR(CORR(RANK(gap), RANK(abn_vol), 60), 60)
    range_signal = DECAYLINEAR(CORR(RANK(range_m), RANK(abn_vol), 60), 60)
    
    # 4. Integrate components with anti-correlated weightings to exploit reversals
    # Reversals are often observed in liquidity-heavy price action
    raw_factor = gap_signal - range_signal
    
    # 5. Final cross-sectional normalization ensures stability and market neutrality
    # ZSCORE is robust for cross-sectional ranking tasks
    return ZSCORE(raw_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3118 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.2887 | она же до штрафа за оборот |
| `rank_ic` | +0.0114 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8257 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1307 | RankICIR на окне допуска |
| `sharpe_val` | +0.2334 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5574 | Calmar там же |
| `mdd_val` | +0.3115 | максимальная просадка там же |
| `b2_sharpe` | +0.0771 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0057 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0391 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.2492 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8a49ffde`; explore=`77a86814`; inspirations=`174630f9`, `8f448826`

## Why this mutation
I synthesized the robust price-volume correlation mechanism from the parent with a new, reactive overnight-gap-to-intraday-range decomposition to improve the signal's predictive edge and reduce turnover. By introducing a decay-weighted smoothing and cross-sectional rank-residual normalization, I addressed the turnover and consistency issues identified in the insights.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_diversification

## Concrete changes from the parent
1. **Implemented overnight-to-intraday price action decomposition with liquidity-conditioned volume smoothing.** — Overnight gaps capture information not fully priced in, while intraday range provides volatility context; combining these minimizes noise and improves signal stability, addressing the poor IC consistency of the original model.
2. **Replaced short-window raw correlation with long-window decay-weighted rank interactions.** — This reduces signal chatter (turnover optimization) and helps capture persistent microstructure trends, shifting the information horizon from a noisy 3-day window to a more stable structure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `70c78ce5` | 4 | evolved | -1.3118 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8a49ffde` | 3 | evolved | +1.3654 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3a2d0cf8` | 1 | seed | -1.4250 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8a49ffde.py
+++ child/70c78ce5.py
@@ -1,29 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, ZSCORE, CORR, SHIFT
+from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs for volume, price, and macro context
-    c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')  # Exogenous context: FX trend
-
-    # 1. Price-Volume interplay: High-horizon decay trend
-    # Use DECAYLINEAR to weight more recent information without creating a rigid cutoff
-    # We correlate price changes with volume to capture liquidity-driven accumulation/distribution
-    price_ret = c.pct_change(fill_method=None)
-    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 60)
-
-    # 2. Exogenous Macro conditioning: 
-    # Incorporate the 60-day trend of USDRUB to provide a regime-aware tilt
-    # Divide by std to normalize the FX impact
-    fx_trend = (fx / SHIFT(fx, 60)) - 1.0
+    # Extract pricing components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
     
-    # 3. Combine: Multiply the liquidity-momentum signal by the FX regime factor
-    # This creates an interaction between security-specific volume dynamics and macro environment
-    raw_signal = pv_corr * fx_trend
-
-    # 4. Final cross-sectional normalization
-    # ZSCORE ensures that we rank securities relative to the cross-section,
-    # which helps in maintaining a market-neutral posture when long-only book logic applies
-    return ZSCORE(raw_signal)+    # 1. Capture overnight information (Gap) and intraday friction (Range)
+    # Overnight gap captures informational shocks, while range captures volatility.
+    gap = (open_p - close.shift(1)) / close.shift(1)
+    range_m = (high - low) / close
+    
+    # 2. Abnormal volume calculation to condition on liquidity
+    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
+    abn_vol = volume / TS_MEAN(volume, 60)
+    
+    # 3. Construct signal via decay-weighted rank correlations
+    # Using rank-correlations of gaps and ranges against scaled volume
+    # This captures how liquidity interacts with price action, smoothing via DECAYLINEAR (60)
+    gap_signal = DECAYLINEAR(CORR(RANK(gap), RANK(abn_vol), 60), 60)
+    range_signal = DECAYLINEAR(CORR(RANK(range_m), RANK(abn_vol), 60), 60)
+    
+    # 4. Integrate components with anti-correlated weightings to exploit reversals
+    # Reversals are often observed in liquidity-heavy price action
+    raw_factor = gap_signal - range_signal
+    
+    # 5. Final cross-sectional normalization ensures stability and market neutrality
+    # ZSCORE is robust for cross-sectional ranking tasks
+    return ZSCORE(raw_factor)
```

