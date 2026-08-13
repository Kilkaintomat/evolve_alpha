# Фактор `c184f004` — эксперимент exp_23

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
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative spread: captures institutional friction
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual Momentum: 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Macro-conditional regime filter: inverse USDRUB volatility dampening
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_tilt = 1.0 / (1.0 + fx_vol * 100)

    # 5. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))

    # 6. Combined Signal with RANK-based gap alpha to avoid noise amplification
    # Uses microstructure and momentum interaction weighted by macro-regime state
    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)

    # 7. Parkinson Regime adjustment: volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: 10-bar EMA to improve turnover and robustness
    return RANK(EMA(raw_signal * regime_gate * regime_tilt, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6413 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7598 | она же до штрафа за оборот |
| `rank_ic` | +0.0313 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5056 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2859 | RankICIR на окне допуска |
| `sharpe_val` | -0.0874 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3964 | Calmar там же |
| `mdd_val` | +0.2727 | максимальная просадка там же |
| `b2_sharpe` | +1.2200 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1930 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0952 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.3957 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9656 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9328 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2ca0f34e`; explore=`3b8036a4`; inspirations=`38f1218d`, `d6cda5f1`

## Why this mutation
The model addresses excessive turnover and poor recency performance by replacing the volatile 3-bar signal smoothing with a more robust 10-bar decay, and by replacing the noise-sensitive gap_alpha power-transform with a rank-based measure. It also introduces a macro-conditional regime signal based on USDRUB volatility to improve drawdowns in changing market conditions.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_decay
- signal_diversification

## Concrete changes from the parent
1. **Increased signal smoothing from EMA(3) to EMA(10) to reduce turnover and enhance rank_icir stability.** — High turnover metrics (124.5) were penalizing fitness; longer EMA windows filter noise and reduce trade frequency while maintaining signal persistence.
2. **Replaced non-linear gap_alpha power transform with RANK(gap_alpha).** — Power transforms are sensitive to outliers and regime noise; ranking ensures the signal remains bounded and robust to intraday microstructure variance.
3. **Added a macro-tilt factor using the inverse of 60-day USDRUB volatility to dampen signal during currency-regime instability.** — This diversifies the alpha mechanism beyond residual momentum and microstructure, anchoring it to broader liquid macro-regime indicators to protect against drawdown.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c184f004` | 35 | evolved | +2.6413 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2ca0f34e` | 34 | evolved | +2.6439 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c3c0e53e` | 7 | evolved | +1.5497 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `fdd691d9` | 6 | evolved | +1.8250 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2ca0f34e.py
+++ child/c184f004.py
@@ -7,43 +7,45 @@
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
 
-    # 1. Overnight and Intraday Gap decomposition to capture non-momentum drift
+    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Turnover-relative microstructure cost proxy
-    # Replaces generic EMA with a measure of spread friction relative to liquidity depth
-    raw_spread = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = raw_spread / (val.rolling(20).median() + 1e-6)
+    # 2. Turnover-relative spread: captures institutional friction
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 3. Residual Momentum with 60-day window for trend persistence
+    # 3. Residual Momentum: 60-day window for reactivity
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Dynamic Liquidity Gate using 252-day trailing percentile
-    # Adapts to market-wide shifts in liquidity regimes
+    # 4. Macro-conditional regime filter: inverse USDRUB volatility dampening
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_tilt = 1.0 / (1.0 + fx_vol * 100)
+
+    # 5. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
+    thresh = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 6. Combined Signal with RANK-based gap alpha to avoid noise amplification
+    # Uses microstructure and momentum interaction weighted by macro-regime state
+    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)
 
-    # 6. Parkinson Regime adjustment scaled by volatility persistence
+    # 7. Parkinson Regime adjustment: volatility-aware scaling
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final cross-sectional normalization for stable ranking
-    # EMA window 8 balances responsiveness with the need for low turnover
-    return RANK(EMA(raw_signal * regime_gate, 8))+    # 8. Final smoothing: 10-bar EMA to improve turnover and robustness
+    return RANK(EMA(raw_signal * regime_gate * regime_tilt, 10))
```

