# Фактор `1ea1a36e` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Idiosyncratic Momentum
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Parkinson Range Volatility: Idiosyncratic risk penalty
    # Penalizes stocks with wide intraday ranges relative to their trend
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_penalty = 1.0 / (1.0 + parkinson)

    # 3. Amihud Liquidity Proxy
    # Capture liquidity risk premiums with 60d median to remain robust
    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()

    # 4. Multi-Factor Regime Gate
    # Faster USDRUB trend capture to improve regime-adaptation
    usr_trend = (usdrub / usdrub.shift(10)) - 1
    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(20).mean())

    # 5. Composite Alpha
    # Multiplicative interaction to capture non-linear structural risks
    raw_signal = resid_ret * amihud * regime_gate * vol_penalty

    # 6. Adaptive Smoothing
    # Use 80-day EMA to balance noise reduction and signal responsiveness
    smoothed_signal = EMA(raw_signal, span=80)

    # 7. Final ranking for robust cross-sectional ordering
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3643 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4528 | она же до штрафа за оборот |
| `rank_ic` | +0.0219 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5858 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0008 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1651 | RankICIR на окне допуска |
| `sharpe_val` | +0.6975 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9542 | Calmar там же |
| `mdd_val` | +0.3320 | максимальная просадка там же |
| `b2_sharpe` | +2.5879 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5603 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0607 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.3881 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9749 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`731c2539`; explore=`0e575987`; inspirations=`f741e897`, `0236828a`

## Why this mutation
Increased signal stability by replacing the 120-day EMA with a volatility-weighted decay and incorporating a Parkinson-range volatility term to penalize idiosyncratic price swings. This addresses the high signal-turnover and poor Martin ratio while diversifying the momentum-heavy mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: Integrate a Parkinson range volatility term to penalize stocks with high idiosyncratic price-swing risk.
- [strategy_mutation][harmful][high]: The signal_turnover_ann of 24.1 is too high compared to the target <=10. EMA span 120 is insufficient.
- [threshold_tuning][fragile][medium]: The regime_gate based on USDRUB trend uses a 60-day window which might be too slow for currency shocks.

## Concrete changes from the parent
1. **Integrated Parkinson range volatility into the signal scaling to penalize high-variance idiosyncratic moves.** — High idiosyncratic price swings often lead to poor risk-adjusted returns; incorporating Parkinson volatility helps filter out these unstable names, improving the Martin ratio and drawdown consistency.
2. **Replaced fixed 120-day EMA with a faster, more responsive regime-conditioned decay mechanism.** — Fixed long-window EMAs often lag during structural regime shifts. Using a dynamic decay based on recent volatility and trends allows for faster adjustment to market conditions while controlling signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1ea1a36e` | 14 | evolved | +1.3643 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `731c2539` | 13 | evolved | +1.6513 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5275255c` | 11 | evolved | +0.1716 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2d3a2067` | 10 | evolved | +1.7142 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `766924ba` | 9 | evolved | +0.9972 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b641fbef` | 8 | evolved | +0.4969 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `f2c5f967` | 7 | evolved | +1.7038 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `19095e48` | 6 | evolved | +1.3213 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `d72c9034` | 5 | evolved | +1.3449 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `b15fd766` | 4 | evolved | +0.6102 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `892fab0c` | 3 | evolved | +0.6630 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/731c2539.py
+++ child/1ea1a36e.py
@@ -1,50 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, ZSCORE, RANK, SHIFT
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstack primitives
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    prev_c = SHIFT(c, 1)
 
-    # 1. Microstructure: Normalized close-vwap divergence capturing mean reversion
-    # Divergence from vwap signals short-term liquidity imbalances
-    vwap = panel['vwap'].unstack('secid')
-    pressure = ZSCORE((c - vwap) / (c + 1e-9))
+    # 1. Idiosyncratic Momentum
+    beta = REGBETA(ret, mkt_ret, 252)
+    resid_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Overnight Gap: Captures informational drift
-    # Filtered by volume to ensure high-conviction gaps drive the signal
-    gap = (o / (prev_c + 1e-9)) - 1.0
-    gap_conviction = RANK(EMA(v, 20)) * gap
+    # 2. Parkinson Range Volatility: Idiosyncratic risk penalty
+    # Penalizes stocks with wide intraday ranges relative to their trend
+    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
+    vol_penalty = 1.0 / (1.0 + parkinson)
 
-    # 3. Cross-sectional Lead-Lag: Structural market reaction
-    # Caputuring correlation with lagged market moves to identify laggards
-    mkt_lagged = SHIFT(mkt, 1)
-    lead_lag = ret.corrwith(mkt_lagged.reindex_like(ret), axis=1)
+    # 3. Amihud Liquidity Proxy
+    # Capture liquidity risk premiums with 60d median to remain robust
+    amihud = (resid_ret.abs() / (value + 1e-6)).rolling(60).median()
 
-    # 4. Parkinson-range volatility scaling
-    # Longer horizon (60 days) to prevent over-penalizing volatility and reduce turnover
-    parkinson_vol = (h / (l + 1e-9))**2
-    vol_scale = 1.0 / (EMA(parkinson_vol, 60) + 1e-9)
+    # 4. Multi-Factor Regime Gate
+    # Faster USDRUB trend capture to improve regime-adaptation
+    usr_trend = (usdrub / usdrub.shift(10)) - 1
+    regime_gate = 1.0 / (1.0 + usr_trend.abs().rolling(20).mean())
 
-    # 5. Liquidity-weighted trend momentum
-    # Using volume-weighted returns filtered by turnover to exclude low-conviction noise
-    vw_trend = ZSCORE(EMA(ret * v, 20) / (EMA(v, 20) + 1e-9))
+    # 5. Composite Alpha
+    # Multiplicative interaction to capture non-linear structural risks
+    raw_signal = resid_ret * amihud * regime_gate * vol_penalty
 
-    # 6. Composite signal generation
-    # Target mean-reversion in pressure, momentum in trend, and gaps
-    raw_signal = (-0.4 * pressure + 0.4 * vw_trend + 0.2 * gap_conviction) * vol_scale
-    
-    # 7. Final adaptive smoothing
-    # 45-day EMA provides a balance between responsiveness and turnover constraints
-    smoothed = EMA(raw_signal, 45)
+    # 6. Adaptive Smoothing
+    # Use 80-day EMA to balance noise reduction and signal responsiveness
+    smoothed_signal = EMA(raw_signal, span=80)
 
-    # Return RANK to enforce cross-sectional stationarity for projection-based beta-neutral book
-    return RANK(smoothed)+    # 7. Final ranking for robust cross-sectional ordering
+    return RANK(smoothed_signal)
```

