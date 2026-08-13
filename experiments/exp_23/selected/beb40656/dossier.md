# Фактор `beb40656` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Flow Alpha: Abnormal volume and VWAP-divergence
    # Captured via price-vwap imbalance times relative volume
    rel_vol = val / val.rolling(20).mean()
    price_imb = (close / (vwap + 1e-9) - 1.0) * rel_vol
    flow_alpha = DECAYLINEAR(price_imb, 20)

    # 3. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 4. Liquidity Gate: Softened sigmoid (k=4) reduces turnover compared to k=8
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Regime Adjustment: Smooth damping
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined Alpha Construction: Weighted momentum, microstructure and flow
    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha) - 0.3 * RANK(flow_alpha)

    # 7. Final adaptive smoothing: Increased to 20 bars to improve persistence/autocorrelation
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3688 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5138 | она же до штрафа за оборот |
| `rank_ic` | +0.0263 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4456 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1094 | RankICIR на окне допуска |
| `sharpe_val` | +0.7112 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9368 | Calmar там же |
| `mdd_val` | +0.3167 | максимальная просадка там же |
| `b2_sharpe` | +0.6175 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0795 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0260 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +58.0010 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9596 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9819 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`eab36a15`; explore=`c2a12adb`; inspirations=`5a782c31`, `b88f83eb`

## Why this mutation
The current model suffers from high turnover and volatility. By replacing the EMA smoothing with a decay-linear approach and refining the volume-price divergence, I expect to improve signal persistence and reduce execution costs.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced a VWAP-divergence and abnormal volume interacton to capture flow-based alpha.** — Adding a volume-price imbalance component helps differentiate the factor from simple residual momentum and provides a more robust signal for institutional flow.
2. **Replaced the fixed EMA smoothing with a DECAYLINEAR normalization to improve signal persistence.** — DECAYLINEAR allows for a more controlled memory window that better matches the information decay observed in the market.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `beb40656` | 43 | evolved | +2.3688 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `eab36a15` | 39 | evolved | +3.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e33e220b` | 38 | evolved | +3.6153 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `80a912da` | 37 | evolved | +3.2697 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eab36a15.py
+++ child/beb40656.py
@@ -12,49 +12,36 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition with Volume interaction
+    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    vol_norm = val / val.rolling(20).mean()
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Flow Alpha: Abnormal volume and VWAP-divergence
+    # Captured via price-vwap imbalance times relative volume
+    rel_vol = val / val.rolling(20).mean()
+    price_imb = (close / (vwap + 1e-9) - 1.0) * rel_vol
+    flow_alpha = DECAYLINEAR(price_imb, 20)
 
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 3. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 4. Dividend Seasonality Component (Structural Alpha)
-    # Shifted dividend yield captures annual payout cycles without look-ahead bias
-    div_signal = RANK(EMA(div_yield.shift(252), 60))
-
-    # 5. Macro regime modulator: 60-bar trend windows
-    # Increased lookback from 20 to 60 for better regime identification
-    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
-    brent_trend = (brent / brent.shift(60)) - 1.0
-    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
-
-    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 4. Liquidity Gate: Softened sigmoid (k=4) reduces turnover compared to k=8
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined Signal
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal
+    # 5. Regime Adjustment: Smooth damping
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 40)
+    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
 
-    # 8. Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    # 6. Combined Alpha Construction: Weighted momentum, microstructure and flow
+    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha) - 0.3 * RANK(flow_alpha)
 
-    # 9. Final smoothing: Increased EMA window to 20 to optimize turnover costs
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))+    # 7. Final adaptive smoothing: Increased to 20 bars to improve persistence/autocorrelation
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))
```

