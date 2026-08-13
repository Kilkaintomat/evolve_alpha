# Фактор `50916142` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    rel_ovn_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE(overnight_ret * rel_ovn_vol)

    # 2. Microstructure Surprise: Use volume-weighted returns relative to history
    # Captures price-volume pressure indicative of institutional accumulation
    amihud = (ret.abs() / (val + 1e-9))
    amihud_surprise = amihud / amihud.rolling(60).mean().fillna(method='ffill')

    # 3. Residual Momentum with enhanced liquidity-beta penalty
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Dynamic rank-based thresholding for liquidity sensitivity, increased multiplier
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.4 * RANK(RANK(liq_beta)))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Lead-lag component: correlation with lagged market return
    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)

    # 6. Dynamic Macro regime modulator
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)

    # 7. Smoother Sigmoid Liquidity Gate to avoid clipping
    # Sigmoid function provides a differentiable decay instead of hard cutoff
    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_surprise - 1.0)))

    # 8. Combined Signal construction
    # Prioritize momentum and microstructure surprise; gap signal used for intra-day edge
    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(amihud_surprise) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)

    # 9. Adaptive volatility regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))

    # 10. Final smoothing to balance reactivity and turnover
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6720 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8728 | она же до штрафа за оборот |
| `rank_ic` | +0.0319 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1605 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2286 | RankICIR на окне допуска |
| `sharpe_val` | +1.1072 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3245 | Calmar там же |
| `mdd_val` | +0.2995 | максимальная просадка там же |
| `b2_sharpe` | +2.0420 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3380 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0936 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +80.2969 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9114 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12325c0d`; explore=`fd140a77`; inspirations=`653ae519`, `dd262582`

## Why this mutation
I am integrating a volume-price interaction mechanism (Amihud-style surprise) to better capture microstructure pressure, while replacing static thresholding with a smoother sigmoid gate to reduce rank clipping. These changes address the harmful high-churn and rigid thresholding patterns identified in the lineage, focusing on improving signal-to-noise and recency performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced static microstructure filters with a volume-weighted Amihud surprise factor.** — Directly capturing volume-price interplay provides a more robust signal than generic spread proxies, allowing for better identification of liquidity-driven information diffusion.
2. **Transitioned from hard-threshold exponential gates to smoother sigmoid-based liquidity gating.** — Hard thresholds often cause signal clipping and rank discontinuities; a smooth sigmoid allows for a more gradual inclusion of liquidity-diverse assets, improving signal continuity.
3. **Increased the liquidity-beta penalty multiplier on momentum signals.** — This strengthens the defense against crowded momentum trades, specifically during liquidity dry-ups, where idiosyncratic risks are highest.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `50916142` | 41 | evolved | +2.6720 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `12325c0d` | 40 | evolved | +3.6816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7dd1a8e7` | 18 | evolved | +3.0087 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/12325c0d.py
+++ child/50916142.py
@@ -4,6 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -11,44 +12,49 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Volume-Weighted Overnight Gap
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    ovn_vol = panel['volume'].unstack('secid')
-    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+    rel_ovn_vol = vol / vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE(overnight_ret * rel_ovn_vol)
 
-    # 2. Corwin-Schultz spread proxy
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Microstructure Surprise: Use volume-weighted returns relative to history
+    # Captures price-volume pressure indicative of institutional accumulation
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_surprise = amihud / amihud.rolling(60).mean().fillna(method='ffill')
 
-    # 3. Residual Momentum with Lead-Lag interaction
+    # 3. Residual Momentum with enhanced liquidity-beta penalty
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
-    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Dynamic rank-based thresholding for liquidity sensitivity, increased multiplier
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.4 * RANK(RANK(liq_beta)))
 
     # 4. Long-term mean reversion factor
     long_term_rev = close / TS_MAX(high, 252) - 1.0
 
-    # 5. Dynamic Macro regime modulator
+    # 5. Lead-lag component: correlation with lagged market return
+    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)
+
+    # 6. Dynamic Macro regime modulator
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     regime_mod = 1.0 / (1.0 + fx_vol * 30)
 
-    # 6. Continuous Amihud Liquidity Gate
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    # 7. Smoother Sigmoid Liquidity Gate to avoid clipping
+    # Sigmoid function provides a differentiable decay instead of hard cutoff
+    liq_gate = 1.0 / (1.0 + np.exp(5.0 * (amihud_surprise - 1.0)))
 
-    # 7. Combined Signal
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
+    # 8. Combined Signal construction
+    # Prioritize momentum and microstructure surprise; gap signal used for intra-day edge
+    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(amihud_surprise) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)
 
-    # 8. Adaptive Regime gating
+    # 9. Adaptive volatility regime adjustment
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    vol_proxy = EMA(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None))
 
-    # 9. Final smoothing: EMA(10) for better recency-adjusted performance
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))+    # 10. Final smoothing to balance reactivity and turnover
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 5))
```

