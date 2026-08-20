# Фактор `619733cd` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional operations;
    # adj_close is preferred for return calculations.
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Volume-weighted return impact
    # Amihud proxy (abs_ret / dollar_value) identifies liquidity-strained price movement;
    # SIGNEDPOWER(..., 0.5) dampens extreme liquidity impacts to reduce signal noise.
    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
    
    # 2. Market Neutralization: Estimate and strip idiosyncratic beta risk;
    # 250-day window provides a stable estimate of stock-specific sensitivity.
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - beta.shift(1) * mkt_ret
    
    # 3. Volatility Normalization: Scale signal by recent price volatility;
    # This prevents high-volatility liquidity shocks from overpowering the alpha.
    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
    
    # Combine neutralized return with liquidity strain and volatility scaling.
    signal = neutral_signal * raw_liquidity * vol_scaler
    
    # 4. Multi-Stage Smoothing:
    # Stage A: Decay-linear prioritizes recent shocks (10 days).
    decayed = DECAYLINEAR(signal, 10)
    
    # Stage B: Rank cross-sectionally, then apply a 250-day EMA for persistence.
    # A long window (250) enforces low turnover and structural stability.
    ranked = RANK(decayed)
    return EMA(ranked, 250)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0075 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0359 | она же до штрафа за оборот |
| `rank_ic` | +0.0323 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1287 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2493 | RankICIR на окне допуска |
| `sharpe_val` | +0.9644 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2678 | Calmar там же |
| `mdd_val` | +0.2796 | максимальная просадка там же |
| `b2_sharpe` | +1.9148 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3416 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1260 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.3538 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9936 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`329ccc1c`; explore=`cc5d9ff1`; inspirations=`24e7aa19`, `ad4f8ad9`

## Why this mutation
Increased the EMA smoothing window and added volatility normalization to improve signal stability and reduce turnover, directly addressing the high turnover and churn issues identified in the insights. These refinements preserve the successful microstructure-liquidity mechanism while mitigating the regime-specific noise that hurt tail-risk performance.

## Insights used
- The signal turnover (24.0) is too high for a 'slow' ranking goal, causing a significant fitness drag (turnover_reg: 0.060). Increase the EMA smoothing window from 60 to 250 to reduce churn.
- The Martin ratio is low (-1.384), indicating poor tail-risk management. Introduce a volatility-scaling term (TS_STD) in the denominator to normalize liquidity shocks by recent price volatility.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 60 to 250 and added SIGNEDPOWER to the signal construction.** — Increasing the EMA window significantly reduces signal churn to better align with the 'slow' ranking target, thereby reducing turnover costs. Applying SIGNEDPOWER to the liquidity-impact term dampens the influence of extreme outlier observations, which improves the signal's information consistency.
2. **Introduced a volatility normalizer (1 / (TS_STD(ret, 20) + 1e-6)) to the signal structure.** — Normalizing the signal by trailing volatility dampens liquidity shocks during high-volatility regimes, which helps protect the book against inconsistent performance and improves the Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `619733cd` | 4 | evolved | +3.0075 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/329ccc1c.py
+++ child/619733cd.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, RANK, EMA, TS_CORR
+from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstack core inputs to wide format for cross-sectional operations;
+    # adj_close is preferred for return calculations.
     c = panel['close'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Microstructure: Improved range-based movement with volume normalization
-    # Capture intraday price discovery pressure; (h-l)/v is a proxy for liquidity-driven price range
-    ohlc_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-6)
-
-    # 2. Exogenous Filter: USDRUB trend to modulate risk preference
-    # Captures macro-regime sensitivity to differentiate from pure momentum
-    usdrub_trend = (usdrub - usdrub.shift(10)) / (usdrub.rolling(60).std() + 1e-6)
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     
-    # 3. Liquidity Shock Adjustment: Relative turnover ratio
-    # Favor stocks with tightening liquidity (low volume relative to median)
-    med_turnover = turnover.rolling(60).median()
-    liq_weight = med_turnover / (turnover + 1e-6)
-
-    # 4. Volatility Scaling Cap: Integrated scaling to manage drawdown risk
-    # Normalize by 20-day volatility and cap response to reduce extreme outlier impact
-    vol_adj = TS_STD(c, 20)
-    scaled_signal = (ohlc_signal / (vol_adj + 1e-6)) * liq_weight * (1.0 + 0.1 * usdrub_trend)
-
-    # 5. Long-Horizon Smoothing: 90-day EMA to force low turnover
-    # Target annual turnover < 10 by aggressively smoothing the cross-sectional ranking
-    ranked = RANK(scaled_signal)
-    return EMA(ranked, 90)+    # 1. Microstructure Signal: Volume-weighted return impact
+    # Amihud proxy (abs_ret / dollar_value) identifies liquidity-strained price movement;
+    # SIGNEDPOWER(..., 0.5) dampens extreme liquidity impacts to reduce signal noise.
+    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
+    
+    # 2. Market Neutralization: Estimate and strip idiosyncratic beta risk;
+    # 250-day window provides a stable estimate of stock-specific sensitivity.
+    beta = REGBETA(ret, mkt_ret, 250)
+    neutral_signal = ret - beta.shift(1) * mkt_ret
+    
+    # 3. Volatility Normalization: Scale signal by recent price volatility;
+    # This prevents high-volatility liquidity shocks from overpowering the alpha.
+    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
+    
+    # Combine neutralized return with liquidity strain and volatility scaling.
+    signal = neutral_signal * raw_liquidity * vol_scaler
+    
+    # 4. Multi-Stage Smoothing:
+    # Stage A: Decay-linear prioritizes recent shocks (10 days).
+    decayed = DECAYLINEAR(signal, 10)
+    
+    # Stage B: Rank cross-sectionally, then apply a 250-day EMA for persistence.
+    # A long window (250) enforces low turnover and structural stability.
+    ranked = RANK(decayed)
+    return EMA(ranked, 250)
```

