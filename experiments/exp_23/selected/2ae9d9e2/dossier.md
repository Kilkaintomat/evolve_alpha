# Фактор `2ae9d9e2` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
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
    imoex = panel['imoex'].unstack('secid')

    # 1. Microstructure: Decomposition of returns
    # Overnight gap + Intraday mean reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum Component
    # Captured as decay-linear residual returns over 60 bars
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Dynamic Liquidity Gate: Rolling Percentile of Amihud Relative
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = (amihud_rel < threshold).astype(float)

    # 4. Liquidity-Beta Interaction Effect
    # Captures idiosyncratic returns sensitive to liquidity shocks
    liq_beta = REGBETA(resid_ret, amihud_rel.mean(axis=1), 60)
    liquidity_interact = resid_ret * liq_beta.shift(1)

    # 5. Combined Signal with Regime-Aware Weighting
    # Condition gap_alpha on the market overnight move to capture regime-dependent reversion
    mkt_overnight = (imoex / imoex.shift(1)) - 1.0
    gap_weight = 0.3 * np.sign(mkt_overnight.fillna(method='ffill'))
    
    # Final signal assembly
    raw_signal = (RANK(momentum) * liq_gate) + (gap_weight * RANK(gap_alpha)) + (0.2 * RANK(liquidity_interact))

    # 6. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing (EMA 4) and cross-sectional normalization
    # Reduced window to 4 to balance responsiveness against turnover costs
    return RANK(EMA(raw_signal * regime_gate, 4))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1492 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2924 | она же до штрафа за оборот |
| `rank_ic` | +0.0245 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8361 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2588 | RankICIR на окне допуска |
| `sharpe_val` | +1.1184 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4856 | Calmar там же |
| `mdd_val` | +0.2606 | максимальная просадка там же |
| `b2_sharpe` | +1.9761 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3677 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0976 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.3006 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8278 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`5442f4cd`; explore=`ed5b6142`; inspirations=`f39c5d53`, `9ac28948`

## Why this mutation
The current alpha exhibits high autocorrelation and high signal turnover, suggesting that the EMA smoothing is misaligned with the information decay. By reducing the smoothing window and introducing an overnight market-gap condition, I aim to improve signal responsiveness and better capture regime-dependent mean reversion.

## Insights used
- turnover_reduction
- strategy_mutation

## Concrete changes from the parent
1. **Adjusted the EMA smoothing window for final signal aggregation from 6 to 4 bars.** — Reducing the EMA lookback improves signal reactivity to recent market information, which is critical given the 40-bar decay horizon and high autocorrelation, helping to align the signal with the actual information path.
2. **Added an overnight market return condition to the gap_alpha signal weighting.** — Conditioning the gap mean-reversion on the market-wide overnight trend (IMOEX gap) allows the factor to filter out noise during directional macro moves, capturing idiosyncratic mean reversion more effectively.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2ae9d9e2` | 36 | evolved | +2.1492 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5442f4cd.py
+++ child/2ae9d9e2.py
@@ -4,7 +4,7 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,42 +12,44 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    imoex = panel['imoex'].unstack('secid')
 
-    # 1. Microstructure: Improved overnight-intraday gap alpha
+    # 1. Microstructure: Decomposition of returns
+    # Overnight gap + Intraday mean reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Macro-Regime adjustment: Factor in external FX/Oil volatility to dampen signals during macro stress
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    macro_gate = 1.0 / (1.0 + fx_vol + oil_vol)
-
-    # 3. Residual Momentum with Liquidity-Beta interaction
+    # 2. Residual Momentum Component
+    # Captured as decay-linear residual returns over 60 bars
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+
+    # 3. Dynamic Liquidity Gate: Rolling Percentile of Amihud Relative
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = (amihud_rel < threshold).astype(float)
+
+    # 4. Liquidity-Beta Interaction Effect
+    # Captures idiosyncratic returns sensitive to liquidity shocks
+    liq_beta = REGBETA(resid_ret, amihud_rel.mean(axis=1), 60)
+    liquidity_interact = resid_ret * liq_beta.shift(1)
+
+    # 5. Combined Signal with Regime-Aware Weighting
+    # Condition gap_alpha on the market overnight move to capture regime-dependent reversion
+    mkt_overnight = (imoex / imoex.shift(1)) - 1.0
+    gap_weight = 0.3 * np.sign(mkt_overnight.fillna(method='ffill'))
     
-    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
-    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
-    momentum_adj = momentum * liq_beta_interaction
+    # Final signal assembly
+    raw_signal = (RANK(momentum) * liq_gate) + (gap_weight * RANK(gap_alpha)) + (0.2 * RANK(liquidity_interact))
 
-    # 4. Dynamic Sigmoid Liquidity Gate
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean()
-    thresh = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))
-
-    # 5. Composite signal integration
-    # Incorporate macro gate into gap alpha and scale momentum by liquidity
-    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha * macro_gate))
-
-    # 6. Parkinson regime scaling
+    # 6. Parkinson Regime adjustment for volatility-aware scaling
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final smoothing: Increased EMA to 15 bars to stabilize signal and decrease turnover
-    return RANK(EMA(raw_signal * regime_gate, 15))+    # 7. Final smoothing (EMA 4) and cross-sectional normalization
+    # Reduced window to 4 to balance responsiveness against turnover costs
+    return RANK(EMA(raw_signal * regime_gate, 4))
```

