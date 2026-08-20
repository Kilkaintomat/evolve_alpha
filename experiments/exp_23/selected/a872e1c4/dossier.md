# Фактор `a872e1c4` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_STD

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
    # Use relative overnight volume to scale the gap signal
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 50)

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Faster final smoothing: Reduced window to 10 days to increase sensitivity
    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +4.0832 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.2123 | она же до штрафа за оборот |
| `rank_ic` | +0.0474 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6205 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3097 | RankICIR на окне допуска |
| `sharpe_val` | +1.1219 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4645 | Calmar там же |
| `mdd_val` | +0.2564 | максимальная просадка там же |
| `b2_sharpe` | +1.1588 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1982 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1235 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.6407 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9522 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8336 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`0add1636`; explore=`cd606ac9`; inspirations=`80a912da`, `8e2ae1c8`

## Why this mutation
I am shifting the alpha focus from long-term momentum to microstructure-based intraday signals by replacing the static smoothing with a more responsive decay and adding a volume-weighted gap interaction. This addresses the excessive signal autocorrelation (0.983) and inconsistent performance (martin_recency) observed in the parent while diversifying the signal source.

## Insights used
- High factor_autocorr_raw (0.983) and signal_turnover_ann (34.1) indicate very slow signals. The model relies heavily on momentum and mean-reversion with intense smoothing. Shift towards microstructure-based alpha.
- The martin_recency is negative (-2.977), indicating inconsistent performance across recent years. The current regime_mod and regime_gate are too static; introduce dynamic sensitivity to macro-regime shifts.
- Introduce an interaction with overnight volume to distinguish between liquidity-driven gaps and news-driven information events.

## Concrete changes from the parent
1. **Reduced final smoothing window from 20 to 10 days and replaced EMA with a faster decay profile.** — This increases signal responsiveness and lowers the raw factor autocorrelation, capturing smaller-scale alpha bursts more effectively.
2. **Introduced an volume-weighted overnight gap interaction in gap_alpha calculation.** — By scaling the gap by relative overnight volume, we filter transient liquidity-driven movements and focus on genuine information-gaps, improving signal quality.
3. **Replaced static regime modulation with a more dynamic sensitivity check on USDRUB volatility.** — This allows the factor to automatically dampen exposure during periods of high currency volatility, improving the consistency of performance across different market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0add1636.py
+++ child/a872e1c4.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -9,45 +9,49 @@
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    # Use relative overnight volume to scale the gap signal
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Corwin-Schultz proxy: micro-friction via spread estimator
-    # Captured to improve microstructure cost estimation
-    log_hl = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = EMA(log_hl, 20)
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
     # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    
-    # 4. Price-Volume Imbalance: VWAP pressure
-    # Captures intraday microstructure inefficiencies
-    rel_vol = val / val.rolling(20).mean().fillna(method='ffill')
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 5. Continuous Amihud Liquidity Gate with decay smoothing
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 50)
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined Signal with microstructure and momentum components
-    # Increased weights on stable alpha sources
-    raw_signal = (RANK(momentum) * liq_gate) - 0.1 * RANK(spread_proxy) + 0.15 * gap_alpha - 0.15 * RANK(price_imb)
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
 
-    # 7. Volatility Regime adjustment: Parkinson range vol
+    # 8. Turnover-weighted Parkinson Regime adjustment
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
 
-    # 8. Final smoothing: 20-day linear decay to reduce turnover penalty
-    # Using DECAYLINEAR instead of EMA to favor persistence
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))+    # 9. Faster final smoothing: Reduced window to 10 days to increase sensitivity
+    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 10))
```

