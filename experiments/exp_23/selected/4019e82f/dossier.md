# Фактор `4019e82f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Gap Alpha: relative overnight volume scaling
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    int_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)

    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Capture leads: how sensitive is the residual to yesterday's mkt return
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
    trend_q = RSQUARE_T(resid_ret, 60)
    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))

    # 3. Intraday Momentum to decouple from slow residual momentum
    intra_ret = close / (open_p + 1e-9) - 1.0
    intra_mom = DECAYLINEAR(intra_ret, 5)

    # 4. Microstructure cost: spread proxy normalized by liquidity
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)

    # 5. Macro regime modulator: Dampen during FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 100)

    # 6. Softened Amihud Liquidity Gate (intensity 3.0 instead of 5.0)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))

    # 7. Combined signal construction
    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha

    # 8. Parkinson Regime adjustment
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 9. Final smoothing: 21-day window to reduce turnover
    return RANK(EMA(raw_signal * regime_gate, 21))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5546 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6415 | она же до штрафа за оборот |
| `rank_ic` | +0.0290 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5477 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2619 | RankICIR на окне допуска |
| `sharpe_val` | +0.6277 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8801 | Calmar там же |
| `mdd_val` | +0.2994 | максимальная просадка там же |
| `b2_sharpe` | +0.1228 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0134 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0695 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.7854 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9808 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`eab36a15`; explore=`7a162769`; inspirations=`3ac57855`, `16974c35`

## Why this mutation
This mutation introduces a cross-sectional lead-lag mechanism to lower style correlation and reduce reliance on slow residual momentum clones. It also implements a more responsive, volatility-adjusted gap alpha to improve signal specificity while maintaining the turnover gains achieved by previous smoothing refinements.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (0.853) is high, indicating the combined signal is a momentum clone. Replace the standard momentum component with a cross-sectional lead-lag feature to lower style correlation.
- [strategy_mutation][beneficial][high]: Introduce an intraday momentum signal (price slope from 10:00 to 16:00) to decouple from the 60-day residual momentum and lower the style_max_corr.
- [strategy_mutation][fragile][medium]: The Amihud gate uses a sigmoid intensity of 5.0, which may be too restrictive. Tuning this intensity parameter could improve coverage and capture more alpha in varied liquidity regimes.

## Concrete changes from the parent
1. **Added a cross-sectional lead-lag component using REGBETA of residual returns against lagged market returns to capture delayed info diffusion.** — Standard momentum signals are prone to crowding; lead-lag captures short-term microstructure inefficiencies that are less correlated with slow-moving price trends.
2. **Implemented an intraday slope indicator (close/open) to augment residual momentum.** — Decoupling intra-day behavior from the 60-day residual trend provides a faster-acting alpha component, reducing style overlap with classic momentum.
3. **Softened the Amihud liquidity gate intensity from 5.0 to 3.0.** — Lowering the intensity allows for broader universe coverage, ensuring that liquid stocks are not excessively penalized during modest market volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4019e82f` | 40 | evolved | +2.5546 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/4019e82f.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack core market data
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -13,48 +13,46 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition with Volume interaction
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    vol_norm = val / val.rolling(20).mean()
-    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))
+    # 1. Improved Gap Alpha: relative overnight volume scaling
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    int_ret = (close / (open_p + 1e-9)) - 1.0
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    # Capture leads: how sensitive is the residual to yesterday's mkt return
+    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
+    trend_q = RSQUARE_T(resid_ret, 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))
 
-    # 4. Dividend Seasonality Component (Structural Alpha)
-    # Shifted dividend yield captures annual payout cycles without look-ahead bias
-    div_signal = RANK(EMA(div_yield.shift(252), 60))
+    # 3. Intraday Momentum to decouple from slow residual momentum
+    intra_ret = close / (open_p + 1e-9) - 1.0
+    intra_mom = DECAYLINEAR(intra_ret, 5)
 
-    # 5. Macro regime modulator: 60-bar trend windows
-    # Increased lookback from 20 to 60 for better regime identification
-    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
-    brent_trend = (brent / brent.shift(60)) - 1.0
-    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
+    # 4. Microstructure cost: spread proxy normalized by liquidity
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)
 
-    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 5. Macro regime modulator: Dampen during FX volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 100)
+
+    # 6. Softened Amihud Liquidity Gate (intensity 3.0 instead of 5.0)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined Signal
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal
+    # 7. Combined signal construction
+    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha
 
     # 8. Parkinson Regime adjustment
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 9. Final smoothing: Increased EMA window to 20 to optimize turnover costs
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))+    # 9. Final smoothing: 21-day window to reduce turnover
+    return RANK(EMA(raw_signal * regime_gate, 21))
```

