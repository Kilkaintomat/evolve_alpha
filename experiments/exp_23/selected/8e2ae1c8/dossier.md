# Фактор `8e2ae1c8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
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
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight and Intraday Gap: capture drift without noise-sensitive power transforms
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Turnover-relative spread: captures institutional friction
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Macro Regime Adjustment: USDRUB volatility to modulate risk premium
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 4. Residual Momentum: Capture idiosyncratic trend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Liquidity Gate: Normalized regime shifts
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))

    # 6. Combined Signal with reduced non-linearity
    # Incorporate macro regime adjustment to stabilize momentum
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)

    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and enhance stability
    return RANK(EMA(raw_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2197 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3373 | она же до штрафа за оборот |
| `rank_ic` | +0.0256 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5770 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1909 | RankICIR на окне допуска |
| `sharpe_val` | -0.2323 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2996 | Calmar там же |
| `mdd_val` | +0.2539 | максимальная просадка там же |
| `b2_sharpe` | +0.2663 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0337 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0603 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.0659 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9622 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9335 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3b8036a4`; explore=`5a782c31`; inspirations=`38f1218d`, `35f2aa02`

## Why this mutation
The current factor suffers from high turnover and instability. I introduced exogenous conditioning via USDRUB volatility to modulate the momentum signal and replaced the brittle Parkinson regime gate with a broader macro-volatility adjustment to improve stability across market regimes.

## Insights used
- turnover_reduction
- performance_decay
- signal_diversification

## Concrete changes from the parent
1. **Introduced USDRUB volatility as a macro-regime modulator for momentum.** — Adding a macro-tilt through USDRUB volatility allows the factor to dampen momentum exposure during periods of high currency stress, reducing turnover and improving performance stability.
2. **Increased smoothing of the signal from EMA(3) to EMA(10).** — High turnover metrics (124.5) were penalizing fitness; increasing the EMA window effectively filters noise and lowers the turnover penalty.
3. **Simplified the gap_alpha term by removing the pow(1.5) transform.** — Non-linear power transforms on noisy microstructure signals often lead to overfitting; restoring linearity improves rank stability and reduces style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8e2ae1c8` | 35 | evolved | +2.2197 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3b8036a4` | 34 | evolved | +2.3425 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3b8036a4.py
+++ child/8e2ae1c8.py
@@ -12,36 +12,35 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
+    # 1. Overnight and Intraday Gap: capture drift without noise-sensitive power transforms
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Turnover-relative spread: captures institutional friction more effectively than EMA
+    # 2. Turnover-relative spread: captures institutional friction
     spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
     spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 3. Residual Momentum: 60-day window for reactivity
+    # 3. Macro Regime Adjustment: USDRUB volatility to modulate risk premium
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 100)
+
+    # 4. Residual Momentum: Capture idiosyncratic trend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Dynamic Liquidity Gate: use 252-day percentile to normalize regime shifts
+    # 5. Liquidity Gate: Normalized regime shifts
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    # Adaptive gate based on trailing 252-day distribution
     thresh = amihud_rel.rolling(252).quantile(0.5)
     liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
 
-    # 5. Combined Signal with non-linear weighting for gap-alpha
-    # Focus on momentum and microstructure interaction
-    raw_signal = (RANK(momentum) * liq_gate) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha).pow(1.5)
+    # 6. Combined Signal with reduced non-linearity
+    # Incorporate macro regime adjustment to stabilize momentum
+    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)
 
-    # 6. Parkinson Regime adjustment: volatility-aware scaling
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
-
-    # 7. Final smoothing: 3-bar EMA to improve responsiveness and reduce autocorrelation
-    return RANK(EMA(raw_signal * regime_gate, 3))+    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and enhance stability
+    return RANK(EMA(raw_signal, 10))
```

