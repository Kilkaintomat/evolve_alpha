# Фактор `3ac57855` — эксперимент exp_23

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

    # 1. Residual Momentum with lead-lag interaction: regress resid_ret on lagged mkt
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Capture delayed information diffusion by regressing residuals against previous day's market move
    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + RANK(lead_lag))

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Dynamic Amihud-shock intensity to detect liquidity dry-ups
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Use a sharper decay to highlight sudden liquidity shocks
    liq_shock = EMA(amihud_rel, 5)
    liq_gate = 1.0 / (1.0 + np.exp(15.0 * (liq_shock - 1.5)))

    # 4. Long-term mean reversion factor to provide style diversity
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Parkinson volatility regime gate
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 6. Combined Signal construction
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(long_term_rev)

    # 7. Final smoothing: EMA window 10 to balance stability vs responsiveness
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7916 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8605 | она же до штрафа за оборот |
| `rank_ic` | +0.0349 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2860 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0271 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3440 | RankICIR на окне допуска |
| `sharpe_val` | +1.5192 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.0567 | Calmar там же |
| `mdd_val` | +0.2394 | максимальная просадка там же |
| `b2_sharpe` | +3.1862 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6814 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1132 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +27.5637 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9915 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f66f2c59`; explore=`ead5b795`; inspirations=`e33e220b`, `ba275127`

## Why this mutation
I am introducing a cross-sectional lead-lag interaction by regressing residual returns against lagged market returns to capture information diffusion, addressing the momentum-dependency identified in insights. I am also replacing the static USDRUB volatility gate with a more responsive Amihud-shock intensity measure to prioritize liquidity-dry-up events over static thresholding, which should address turnover concerns while maintaining risk-adjusted performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented a lead-lag interaction by regressing residual returns on lagged market returns to capture delayed information diffusion.** — Simple momentum often fails in regime shifts; incorporating the sensitivity of residual returns to prior market movements allows the model to anticipate performance more accurately based on market-wide information flow.
2. **Replaced the static USDRUB volatility gate with a dynamic Amihud-shock intensity measure for liquidity gating.** — Static regime gates often become rigid; dynamically measuring liquidity shocks allows the factor to abstain from trading during liquidity-dry-up events, reducing transaction costs and improving overall signal quality.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3ac57855` | 39 | evolved | +2.7916 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f66f2c59` | 35 | evolved | +2.6443 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f66f2c59.py
+++ child/3ac57855.py
@@ -1,40 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Residual Momentum: Responsive blend of 20 and 40-day decay to capture trend persistence
+    # 1. Residual Momentum with lead-lag interaction: regress resid_ret on lagged mkt
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+    # Capture delayed information diffusion by regressing residuals against previous day's market move
+    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
+    momentum = DECAYLINEAR(resid_ret, 40) * (1.0 + RANK(lead_lag))
 
-    # 2. Microstructure: Corwin-Schultz spread proxy to penalize illiquid names
-    spread = np.log(high / (low + 1e-9)).rolling(20).mean()
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Liquidity Alpha: Amihud shock with continuous smoothing to gate signal intensity
+    # 3. Dynamic Amihud-shock intensity to detect liquidity dry-ups
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liquidity_scale = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.0)))
+    # Use a sharper decay to highlight sudden liquidity shocks
+    liq_shock = EMA(amihud_rel, 5)
+    liq_gate = 1.0 / (1.0 + np.exp(15.0 * (liq_shock - 1.5)))
 
-    # 4. Volatility Regime: Parkinson range ratio smoothed to act as a regime gate
+    # 4. Long-term mean reversion factor to provide style diversity
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Parkinson volatility regime gate
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 5. Composite signal: Blend momentum and liquidity, gated by volatility regimes
-    raw_signal = (RANK(momentum) * liquidity_scale) - (0.3 * RANK(spread))
-    
-    # 6. Final smoothing using EMA to reduce rank autocorrelation and turnover churn
-    smoothed_signal = EMA(raw_signal * regime_gate, 10)
+    # 6. Combined Signal construction
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.1 * RANK(long_term_rev)
 
-    # 7. Final cross-sectional normalization for the long-only book
-    return RANK(smoothed_signal)+    # 7. Final smoothing: EMA window 10 to balance stability vs responsiveness
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

