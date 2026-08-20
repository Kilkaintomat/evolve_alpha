# Фактор `e7d705f7` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR, REGBETA, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Signal: Amihud-inspired liquidity strain (abs_ret / value)
    # Normalizing liquidity impact with SIGNEDPOWER to dampen extreme outlier impacts
    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
    
    # 2. Market Neutralization: Extract idiosyncratic residual return
    # Use 250-day rolling beta to ensure robust market-neutrality
    beta = REGBETA(ret, mkt_ret, 250)
    neutral_signal = ret - (beta.shift(1) * mkt_ret)
    
    # 3. Volatility Scaling: Normalize by 60-day return volatility to dampen regime noise
    # Protects the signal from noise-dominated periods and improves Martin ratio
    vol_norm = TS_STD(ret, 60) + 1e-6
    signal = (neutral_signal * raw_liquidity) / vol_norm
    
    # 4. Two-Stage Smoothing for low-churn persistence
    # Stage A: Decay-linear (30 days) to prioritize recent structural shocks
    decayed = DECAYLINEAR(signal, 30)
    
    # Stage B: Cross-sectional rank followed by long-term EMA (200 days)
    # 200-day EMA significantly reduces annual turnover to favor stability
    ranked = RANK(decayed)
    return EMA(ranked, 200)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6422 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6637 | она же до штрафа за оборот |
| `rank_ic` | +0.0338 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6766 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2199 | RankICIR на окне допуска |
| `sharpe_val` | +0.8626 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0363 | Calmar там же |
| `mdd_val` | +0.3309 | максимальная просадка там же |
| `b2_sharpe` | +1.6811 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3365 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.5862 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9972 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`329ccc1c`; explore=`cc5d9ff1`; inspirations=`24e7aa19`, `e647b158`

## Why this mutation
The system retains the core market-neutral microstructure mechanism while introducing a volatility-scaling term to the liquidity shock to reduce regime-specific noise and improving rank stability. This targets the identified Martin ratio fragility and high turnover metrics observed in the recent lineage.

## Insights used
- The signal turnover (36.9) is too high for a 'slow' ranking goal, causing a significant fitness drag (turnover_reg: 0.092). Increase the EMA smoothing window from 90 to 180-250 to reduce churn.
- Martin_recency is low (-0.779), indicating inconsistent performance across epochs. Introduce a time-series volatility normalization (e.g., divide by TS_STD(scaled_signal, 60)) to dampen regime-specific noise.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 60 to 200 bars to enforce a more persistent, low-churn ranking.** — Reducing signal turnover is essential for managing execution costs and improving overall fitness, as observed in the lineage where high turnover consistently penalizes net PnL.
2. **Normalized the microstructure signal by 60-day trailing volatility and used SIGNEDPOWER to dampen outlier sensitivity.** — This addresses the low Martin ratio by making the signal more robust to regime-shift volatility, reducing the impact of liquidity-shock spikes during high-volatility market events.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7d705f7` | 4 | evolved | +2.6422 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/329ccc1c.py
+++ child/e7d705f7.py
@@ -1,35 +1,33 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, RANK, EMA, TS_CORR
+from helper import RANK, EMA, DECAYLINEAR, REGBETA, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Extract panel components for cross-sectional processing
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
-    return EMA(ranked, 90)+    # 1. Microstructure Signal: Amihud-inspired liquidity strain (abs_ret / value)
+    # Normalizing liquidity impact with SIGNEDPOWER to dampen extreme outlier impacts
+    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
+    
+    # 2. Market Neutralization: Extract idiosyncratic residual return
+    # Use 250-day rolling beta to ensure robust market-neutrality
+    beta = REGBETA(ret, mkt_ret, 250)
+    neutral_signal = ret - (beta.shift(1) * mkt_ret)
+    
+    # 3. Volatility Scaling: Normalize by 60-day return volatility to dampen regime noise
+    # Protects the signal from noise-dominated periods and improves Martin ratio
+    vol_norm = TS_STD(ret, 60) + 1e-6
+    signal = (neutral_signal * raw_liquidity) / vol_norm
+    
+    # 4. Two-Stage Smoothing for low-churn persistence
+    # Stage A: Decay-linear (30 days) to prioritize recent structural shocks
+    decayed = DECAYLINEAR(signal, 30)
+    
+    # Stage B: Cross-sectional rank followed by long-term EMA (200 days)
+    # 200-day EMA significantly reduces annual turnover to favor stability
+    ranked = RANK(decayed)
+    return EMA(ranked, 200)
```

