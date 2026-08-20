# Фактор `fd140a77` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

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

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with dynamic liquidity-beta penalty
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Dynamic rank-based thresholding for liquidity sensitivity
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(RANK(liq_beta)))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Lead-lag component: correlation with lagged market return
    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)

    # 6. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)

    # 7. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 8. Combined Signal: integration of momentum, gap alpha, and microstructure
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)

    # 9. Adaptive volatility regime adjustment (EMA-based instead of static thresholding)
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = EMA(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 10. Final smoothing: EMA(10) to balance signal reactivity and turnover
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5654 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6967 | она же до штрафа за оборот |
| `rank_ic` | +0.0408 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2880 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3335 | RankICIR на окне допуска |
| `sharpe_val` | +0.9838 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3727 | Calmar там же |
| `mdd_val` | +0.2526 | максимальная просадка там же |
| `b2_sharpe` | +1.2086 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2055 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1254 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.5154 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9624 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f39c5d53`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `7dd1a8e7`

## Why this mutation
I am replacing the static Parkinson-based regime gate with a more responsive EMA-based volatility signal and integrating a cross-sectional lead-lag component to better capture idiosyncratic momentum. By using a dynamic thresholding approach for liquidity-beta, I expect to improve RankICIR while reducing the turnover penalty that has historically hampered this lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][harmful][high]
- [policy_bias][rigid][low]

## Concrete changes from the parent
1. **Replaced the static regime gate with an EMA-based volatility signal and added a cross-sectional lead-lag momentum component.** — The original Parkinson regime gate caused periodic signal suppression. Using an EMA of the Parkinson range allows for smoother, regime-adaptive scaling. The lead-lag component adds fresh alpha by exploiting lagged cross-sectional market correlations.
2. **Transitioned from a rigid liquidity-beta penalty to a rank-based dynamic threshold.** — Static penalties are prone to drift as market regimes change. Ranking the liquidity-beta ensures the penalty scales relative to the current cross-section, maintaining consistent signal coverage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fd140a77` | 40 | evolved | +3.5654 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f39c5d53` | 34 | evolved | +2.9958 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f39c5d53.py
+++ child/fd140a77.py
@@ -1,51 +1,60 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
     # 2. Corwin-Schultz spread proxy for microstructure cost estimation
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum with liquidity-beta interaction for unique style
+    # 3. Residual Momentum with dynamic liquidity-beta penalty
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # Liquidity-beta: correlation between stock return and market-wide liquidity (val)
+    # Dynamic rank-based thresholding for liquidity sensitivity
     liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    momentum = momentum * (1.0 - 0.2 * RANK(RANK(liq_beta)))
 
-    # 4. Continuous Amihud Liquidity Gate with sigmoid transform
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Lead-lag component: correlation with lagged market return
+    lagged_mkt_beta = REGBETA(ret, mkt.shift(1), 60)
+
+    # 6. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 30)
+
+    # 7. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 8. Combined Signal: integration of momentum, gap alpha, and microstructure
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev) + 0.1 * RANK(lagged_mkt_beta)
 
-    # 6. Turnover-weighted Parkinson Regime adjustment
+    # 9. Adaptive volatility regime adjustment (EMA-based instead of static thresholding)
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    # Incorporate turnover weight (val) to ensure regime scaling is liquidity-sensitive
+    vol_proxy = EMA(parkinson, 60)
     turnover_weight = RANK(val.rolling(20).mean())
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 7. Final smoothing and cross-sectional normalization
-    # Reduced EMA window 3 for higher reactivity to address slow autocorr
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 10. Final smoothing: EMA(10) to balance signal reactivity and turnover
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

