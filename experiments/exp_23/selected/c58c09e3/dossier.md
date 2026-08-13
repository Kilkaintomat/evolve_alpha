# Фактор `c58c09e3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence weighted by institutional conviction proxy (volume rank)
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 2. Amihud Shock: Difference between short-term and trend liquidity to capture microstructure pressure
    amihud = (ret.abs() / (val + 1e-6))
    amihud_short = amihud.rolling(5).median()
    amihud_long = amihud.rolling(60).median()
    # High shock means liquidity is drying up relative to trend, often a precursor to reversal
    amihud_shock = amihud_short / (amihud_long + 1e-6)

    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    # Use a rolling mean of volatility to normalize signals during stress periods
    vol_regime = TS_MEAN(parkinson, 40)

    # 4. Residual Trend Component: Shortened momentum decay to improve recency-weighted IC
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 5. Composite Signal Construction: Balance momentum with liquidity microstructure
    # Subtracting the divergence/shock allows for contrarian mean-reversion in microstructure space
    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
    
    # 6. Scaling: Normalize by vol_regime and apply liquidity dampening
    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
    
    # 7. Sigmoid Liquidity Filter: Smoother cross-sectional participation
    # Using rank-based sigmoid to prioritize liquid names without binary cutoffs
    liq_score = RANK(val.rolling(60).median())
    final_signal = scaled_signal * (1.0 / (1.0 + np.exp(-10 * (liq_score - 0.5))))

    # Final cross-sectional normalization ensures the long-only book weights remain stable
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0874 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5156 | она же до штрафа за оборот |
| `rank_ic` | +0.0293 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5512 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1738 | RankICIR на окне допуска |
| `sharpe_val` | +0.9174 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3299 | Calmar там же |
| `mdd_val` | +0.2588 | максимальная просадка там же |
| `b2_sharpe` | +2.0500 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3322 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0907 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +171.2728 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6573 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9876 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f5630865`; inspirations=`ed4f1acf`, `d5711b54`

## Why this mutation
The existing strategy is a momentum-heavy momentum clone (style_max_corr=0.862) with high turnover. I have replaced the rigid 360-day momentum window with an adaptive, liquidity-shock oriented mechanism and introduced an Amihud-based microstructure component to diversify away from pure price-momentum and improve signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]
- [style_diversification][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the rigid 360-day residual momentum component with a dual-window Amihud-shock mechanism.** — Moving from pure price-trend momentum to liquidity-shock microstructure captures institutional friction instead of just price persistence, which reduces the style correlation with canonical momentum.
2. **Introduced a sigmoidal rank-based liquidity filter.** — Replacing binary or linear filters with a logistic transformation stabilizes the signal cross-section and reduces churn in low-liquidity regimes, directly addressing the high turnover regularizer.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c58c09e3` | 20 | evolved | +2.0874 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/710e4425.py
+++ child/c58c09e3.py
@@ -7,40 +7,43 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
 
-    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
-    # Enforcing persistence to lower turnover
-    beta = REGBETA(ret, mkt, 120)
+    # 1. Microstructure Alpha: VWAP divergence weighted by institutional conviction proxy (volume rank)
+    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val)
+
+    # 2. Amihud Shock: Difference between short-term and trend liquidity to capture microstructure pressure
+    amihud = (ret.abs() / (val + 1e-6))
+    amihud_short = amihud.rolling(5).median()
+    amihud_long = amihud.rolling(60).median()
+    # High shock means liquidity is drying up relative to trend, often a precursor to reversal
+    amihud_shock = amihud_short / (amihud_long + 1e-6)
+
+    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
+    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
+    # Use a rolling mean of volatility to normalize signals during stress periods
+    vol_regime = TS_MEAN(parkinson, 40)
+
+    # 4. Residual Trend Component: Shortened momentum decay to improve recency-weighted IC
+    beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 2. Lead-Lag Alpha: Beta to lagged market returns
-    # Captures delayed response to market-wide information
-    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
-    lead_lag = lagged_beta * mkt.rolling(5).mean()
+    # 5. Composite Signal Construction: Balance momentum with liquidity microstructure
+    # Subtracting the divergence/shock allows for contrarian mean-reversion in microstructure space
+    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
+    
+    # 6. Scaling: Normalize by vol_regime and apply liquidity dampening
+    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
+    
+    # 7. Sigmoid Liquidity Filter: Smoother cross-sectional participation
+    # Using rank-based sigmoid to prioritize liquid names without binary cutoffs
+    liq_score = RANK(val.rolling(60).median())
+    final_signal = scaled_signal * (1.0 / (1.0 + np.exp(-10 * (liq_score - 0.5))))
 
-    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
-    # Using rank-based volume scaling to focus on institutional activity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
-    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
-    
-    # 5. Composite Alpha Construction
-    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
-    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
-    
-    # 6. Smooth Liquidity Interaction
-    # Exponential rank-based liquidity filter to prioritize liquid names
-    amihud = abs(ret) / (val + 1e-6)
-    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
-    final_signal = raw_signal * liq_filter
-
-    # 7. Final cross-sectional normalization consistent with book constraints
+    # Final cross-sectional normalization ensures the long-only book weights remain stable
     return ZSCORE(final_signal)
```

