# Фактор `eab36a15` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition with Volume interaction
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    vol_norm = val / val.rolling(20).mean()
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * RANK(vol_norm))

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Dividend Seasonality Component (Structural Alpha)
    # Shifted dividend yield captures annual payout cycles without look-ahead bias
    div_signal = RANK(EMA(div_yield.shift(252), 60))

    # 5. Macro regime modulator: 60-bar trend windows
    # Increased lookback from 20 to 60 for better regime identification
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal

    # 8. Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: Increased EMA window to 20 to optimize turnover costs
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5819 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6558 | она же до штрафа за оборот |
| `rank_ic` | +0.0408 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6499 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3282 | RankICIR на окне допуска |
| `sharpe_val` | +1.1262 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5656 | Calmar там же |
| `mdd_val` | +0.2381 | максимальная просадка там же |
| `b2_sharpe` | +1.5338 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2963 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1374 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.5509 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9876 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9324 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e33e220b`; explore=`ead5b795`; inspirations=`ba275127`, `2ae9d9e2`

## Why this mutation
The model reduces turnover by increasing the EMA smoothing window and introduces a dividend-yield signal (dividend_seasonality) to enhance structural alpha. We also replace the rigid 20-day macro modulator with a responsive 60-day trend window to improve regime durability.

## Insights used
- High factor_autocorr_raw (0.955) and signal_turnover_ann (56.2) suggest excessive rebalancing costs. The EMA(10) smoothing is too aggressive; increasing the EMA window will reduce turnover and improve net fitness.
- The macro regime modulator (regime_mod) uses 20-bar trends. Given the long-term horizon of the signal, a 60-bar trend might capture persistent regimes better than the current noisy short-term window.
- Integrate a 'dividend-seasonality' component using the div_yield field shifted by 252 bars. This exploits structural payout patterns without adding high-frequency noise or turnover.

## Concrete changes from the parent
1. **Increased the final EMA smoothing window from 10 to 20 to reduce turnover and align with the signal's information horizon.** — High turnover metrics indicated the factor was over-reacting to noise. Increasing the smoothing window preserves the signal's core directional bias while lowering transaction costs.
2. **Extended the USDRUB and Brent regime modulation windows from 20 to 60 bars.** — 20-day windows were too sensitive to transitory volatility. 60-day windows allow for a more stable assessment of macro regimes, preventing premature factor dampening.
3. **Added a dividend-yield factor component using a 252-day lag: RANK(EMA(div_yield.shift(252), 60)).** — Dividend yield is a persistent structural signal. By incorporating a lagged version, we avoid look-ahead bias and introduce an orthogonal source of alpha to complement the momentum-based structure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eab36a15` | 39 | evolved | +3.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e33e220b` | 38 | evolved | +3.6153 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `80a912da` | 37 | evolved | +3.2697 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e33e220b.py
+++ child/eab36a15.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -14,9 +14,9 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Overnight and Intraday Gap decomposition with Volume interaction
-    # Volume-weighting the gaps identifies news-driven events vs noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     vol_norm = val / val.rolling(20).mean()
@@ -32,12 +32,14 @@
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
     momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 4. Dividend Seasonality Component (Structural Alpha)
+    # Shifted dividend yield captures annual payout cycles without look-ahead bias
+    div_signal = RANK(EMA(div_yield.shift(252), 60))
 
-    # 5. Macro regime modulator: Dampen factor when USDRUB/Brent are volatile
-    usdrub_trend = (usdrub / usdrub.shift(20)) - 1.0
-    brent_trend = (brent / brent.shift(20)) - 1.0
+    # 5. Macro regime modulator: 60-bar trend windows
+    # Increased lookback from 20 to 60 for better regime identification
+    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
+    brent_trend = (brent / brent.shift(60)) - 1.0
     regime_mod = 1.0 - 0.3 * RANK(usdrub_trend.abs()) - 0.2 * RANK(brent_trend.abs())
 
     # 6. Continuous Amihud Liquidity Gate with sigmoid transform
@@ -45,14 +47,14 @@
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined Signal with microstructure and mean-reversion mechanics
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
+    # 7. Combined Signal
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.3 * div_signal
 
-    # 8. Turnover-weighted Parkinson Regime adjustment
+    # 8. Parkinson Regime adjustment
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 9. Adjusted smoothing: Reduced EMA window to 10 to balance responsiveness
-    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))+    # 9. Final smoothing: Increased EMA window to 20 to optimize turnover costs
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 20))
```

