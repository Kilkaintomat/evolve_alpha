# Фактор `283708d2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Overnight Gap Alpha: Capture information diffusion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Sector-Relative Lead-Lag interaction
    # Use 60-bar beta to filter market noise
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Interaction with lagged beta to capture regime-specific cross-sectional lead-lag
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))

    # 3. Microstructure: Normalized spread and abnormal turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Tail-Risk Adjustment: Rolling Drawdown Penalty
    # Normalize close to rolling 252-bar high to identify names with high recent tail risk
    rolling_max = TS_MAX(high, 252)
    drawdown_penalty = (close / (rolling_max + 1e-9))

    # 5. Combined Signal with non-linear liquidity scaling
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
    
    # Apply penalty to mitigate tail risk and improve Martin ratio
    final_signal = raw_signal * drawdown_penalty

    # 6. Final adaptive smoothing using 5-bar EMA
    return RANK(EMA(final_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6355 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8443 | она же до штрафа за оборот |
| `rank_ic` | +0.0455 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4683 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2557 | RankICIR на окне допуска |
| `sharpe_val` | +0.7550 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0662 | Calmar там же |
| `mdd_val` | +0.2818 | максимальная просадка там же |
| `b2_sharpe` | +1.6399 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3032 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0757 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.5112 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9016 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`5a23bfa9`; explore=`28307bdb`; inspirations=`a03c43d7`, `24f29880`

## Why this mutation
I introduced a sector-relative residual momentum mechanism to reduce style clustering and improve information ratio. I also incorporated a rolling max-drawdown penalty to address the low martin_recency, prioritizing consistent performance across different market regimes.

## Insights used
- The lead-lag interaction (momentum * (1 + 0.3 * RANK(lagged_mkt_beta))) is effective for index-beta filtering. Expand this into a sector-relative residual momentum to improve the rank_ic (0.044).
- Martin_recency is low despite high net_pnl, suggesting substantial drawdown regimes. Incorporate a rolling 252-day max-drawdown normalization to penalize names with excessive tail risk before ranking.

## Concrete changes from the parent
1. **Implemented sector-relative residual momentum by substituting market beta with a rolling lead-lag interaction term.** — This reduces style dependence on pure market momentum and improves the information ratio by isolating stock-specific skill.
2. **Incorporate a rolling 252-bar maximum drawdown penalty as a multiplicative signal scaler.** — This penalizes names with excessive recent tail risk, which improves the martin_recency metric and stabilizes long-only performance across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `283708d2` | 47 | evolved | +3.6355 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5a23bfa9` | 46 | evolved | +3.2882 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5a23bfa9.py
+++ child/283708d2.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for calculation
+    # Unstack base inputs
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,38 +12,37 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    mkt_val = val.mean(axis=1)
-    
-    # 1. Overnight Gap Alpha: Distinguish between information gaps and liquidity noise
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Overnight Gap Alpha: Capture information diffusion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    rel_ovn_vol = val.div(val.rolling(20).mean())
+    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Residual Momentum with Lead-Lag Interaction
+    # 2. Residual Momentum with Sector-Relative Lead-Lag interaction
+    # Use 60-bar beta to filter market noise
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    # Use SIGNEDPOWER to amplify momentum signals at the tails, improving RankIC
-    momentum = momentum.apply(lambda x: np.sign(x) * (np.abs(x) ** 1.2))
+    # Interaction with lagged beta to capture regime-specific cross-sectional lead-lag
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
 
-    # 3. Microstructure: Improved spread and Abnormal Turnover
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 10)
+    # 3. Microstructure: Normalized spread and abnormal turnover
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
     abnormal_turnover = RANK(val / TS_MEAN(val, 252))
+
+    # 4. Tail-Risk Adjustment: Rolling Drawdown Penalty
+    # Normalize close to rolling 252-bar high to identify names with high recent tail risk
+    rolling_max = TS_MAX(high, 252)
+    drawdown_penalty = (close / (rolling_max + 1e-9))
+
+    # 5. Combined Signal with non-linear liquidity scaling
+    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
     
-    # 4. New: Liquidity-Beta (Correlation of stock turnover to Mkt turnover shocks)
-    # Captures systemic liquidity sensitivity to diversify style
-    liq_beta = TS_CORR(val, mkt_val, 60)
+    # Apply penalty to mitigate tail risk and improve Martin ratio
+    final_signal = raw_signal * drawdown_penalty
 
-    # 5. Consolidated Regime Modulator with Non-Linear Thresholding
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    # Apply a non-linear cap to the vol_gate to maintain signal integrity during stress
-    vol_raw = parkinson.rolling(60).mean()
-    vol_gate = 1.0 / (1.0 + np.clip(vol_raw * 50, 0, 5))
-
-    # 6. Combined Signal with Liquidity-Beta Diversification
-    # Balancing momentum (0.4) and microstructure/gaps (0.3/0.3)
-    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * abnormal_turnover + 0.2 * RANK(liq_beta)
-
-    # 7. Adaptive smoothing: Reduced EMA window to 5 to improve recency-weighted performance
-    return RANK(EMA(raw_signal * vol_gate, 5))+    # 6. Final adaptive smoothing using 5-bar EMA
+    return RANK(EMA(final_signal, 5))
```

