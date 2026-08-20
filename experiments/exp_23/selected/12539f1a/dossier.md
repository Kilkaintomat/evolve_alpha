# Фактор `12539f1a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
    # Captures delayed response to market-wide information
    mkt_lag = mkt.shift(1)
    lead_lag = ret.rolling(20).corr(mkt_lag)
    
    # 2. Microstructure: Normalized VWAP pressure
    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: 60-day trend persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Adaptive Liquidity Gate: 60-day window for faster regime sensitivity
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Sigmoid scaling for smoother participation
    liquidity_scale = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))

    # 5. Non-linear Parkinson Regime Gate
    # Parkinson range reflects intraday volatility; sigmoid dampens noise
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))

    # 6. Combined signal construction
    # Weighting lead-lag higher to push style diversity
    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale

    # 7. Final cross-sectional normalization with responsive EMA
    return RANK(EMA(raw_signal * regime_gate, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4320 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6440 | она же до штрафа за оборот |
| `rank_ic` | +0.0280 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2423 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2876 | RankICIR на окне допуска |
| `sharpe_val` | +1.2207 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4726 | Calmar там же |
| `mdd_val` | +0.2831 | максимальная просадка там же |
| `b2_sharpe` | +2.0308 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3624 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0916 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +84.8298 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9153 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`2ca0f34e`; explore=`5a782c31`; inspirations=`38f1218d`, `9c8935ff`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism that captures intraday market-wide info diffusion to improve style diversity and reduce momentum crowding. The liquidity gating is optimized by replacing the 252-day quantile with a 60-day window for faster adaptation, and a non-linear sigmoid normalization is applied to the Parkinson volatility gate for better noise dampening in high-volatility regimes.

## Insights used
- The factor relies heavily on residual momentum and liquidity scaling. The high style_max_corr (0.773) confirms it operates in the momentum/liquidity niche, potentially crowding out unique alpha.
- The amihud_rel gate is currently static. Replace the 252-day quantile with a shorter, more responsive window (e.g., 60-day) to better filter out names undergoing rapid liquidity decay.
- Introduce a cross-sectional lead-lag mechanism using LAGGED market returns correlated with individual stock returns to exploit delayed market-wide information diffusion, increasing style diversity.

## Concrete changes from the parent
1. **Implemented a lead-lag signal component using correlation between individual stock returns and lagged market returns.** — This exploits delayed market information diffusion across stocks, providing a source of predictive alpha that is distinct from raw price momentum.
2. **Refined the liquidity gating mechanism to a 60-day rolling window.** — Shortening the lookback allows the model to react more quickly to liquidity shocks, preventing the signal from holding names that have recently become illiquid.
3. **Replaced the linear Parkinson ZSCORE with a non-linear sigmoid or power-function scaling.** — Non-linear regimes better isolate volatility-driven noise, ensuring that high-volatility, low-signal periods do not disproportionately punish the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `12539f1a` | 35 | evolved | +2.4320 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2ca0f34e.py
+++ child/12539f1a.py
@@ -4,46 +4,44 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel data
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # 1. Lead-Lag Alpha: Correlation between stock return and lagged market return
+    # Captures delayed response to market-wide information
+    mkt_lag = mkt.shift(1)
+    lead_lag = ret.rolling(20).corr(mkt_lag)
+    
+    # 2. Microstructure: Normalized VWAP pressure
+    vwap_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 2. Turnover-relative microstructure cost proxy
-    # Replaces generic EMA with a measure of spread friction relative to liquidity depth
-    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
-
-    # 3. Residual Momentum with 60-day window for trend persistence
+    # 3. Residual Momentum: 60-day trend persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Dynamic Liquidity Gate using 252-day trailing percentile
-    # Adapts to market-wide shifts in liquidity regimes
+    # 4. Adaptive Liquidity Gate: 60-day window for faster regime sensitivity
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+    amihud_rel = amihud / amihud.rolling(60).mean()
+    # Sigmoid scaling for smoother participation
+    liquidity_scale = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 5. Non-linear Parkinson Regime Gate
+    # Parkinson range reflects intraday volatility; sigmoid dampens noise
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
 
-    # 6. Parkinson Regime adjustment scaled by volatility persistence
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 6. Combined signal construction
+    # Weighting lead-lag higher to push style diversity
+    raw_signal = (0.4 * RANK(lead_lag) + 0.4 * RANK(momentum) - 0.2 * RANK(vwap_imb)) * liquidity_scale
 
-    # 7. Final cross-sectional normalization for stable ranking
-    # EMA window 8 balances responsiveness with the need for low turnover
-    return RANK(EMA(raw_signal * regime_gate, 8))+    # 7. Final cross-sectional normalization with responsive EMA
+    return RANK(EMA(raw_signal * regime_gate, 5))
```

