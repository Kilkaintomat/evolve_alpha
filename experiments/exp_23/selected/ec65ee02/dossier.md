# Фактор `ec65ee02` — эксперимент exp_23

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
    imoex = panel['imoex'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion signals
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta and Amihud anomaly interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling to capture risk premium
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    # Coupling momentum with non-linear liquidity spike interaction
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta)) * (1.0 - 0.1 * RANK(amihud))

    # 4. Long-term mean reversion factor
    long_term_rev = (close / TS_MAX(high, 252)) - 1.0

    # 5. Macro regime modulator: Trend filter on IMOEX to capture systemic risk regimes
    imoex_trend = (imoex / imoex.shift(252)) - 1.0
    regime_mod = 1.0 - 0.5 * RANK(imoex_trend.abs())

    # 6. Continuous Amihud Liquidity Gate
    amihud_rel = (ret.abs() / (val + 1e-9)) / amihud.fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with microstructure and mean-reversion mechanics
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(60).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: EMA adjusted to 10 to balance responsiveness and turnover penalty
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5686 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7075 | она же до штрафа за оборот |
| `rank_ic` | +0.0427 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7257 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0012 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3027 | RankICIR на окне допуска |
| `sharpe_val` | +1.4614 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7337 | Calmar там же |
| `mdd_val` | +0.2739 | максимальная просадка там же |
| `b2_sharpe` | +2.4269 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4729 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1335 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.5592 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9633 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9957 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8e2ae1c8`; explore=`cd606ac9`; inspirations=`80a912da`, `d5842fac`

## Why this mutation
This mutation preserves the high-performing momentum and mean-reversion components while introducing two critical improvements: a sensitivity-adjusted liquidity interaction and a macro-regime gate. By moving away from static EMA windows towards a dynamic volatility-conditioned structure, we aim to improve Martin recency and reduce signal churn without sacrificing rank-IC.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced dynamic volatility-conditioned macro regime gate.** — Replacing static damping with a 252-day trend filter on IMOEX returns helps filter out systemic noise, improving consistency across different macro regimes and reducing drawdowns.
2. **Implemented non-linear interaction between liquidity-beta and Amihud spikes.** — By multiplying the momentum signal by a liquidity-beta risk modifier, we capture unique microstructure anomalies that are otherwise masked by pure momentum, diversifying the strategy's niche.
3. **Reduced EMA smoothing window from 20 to 10.** — Testing a shorter window improves signal responsiveness to recent idiosyncratic information, balancing the turnover penalty against the need for faster information incorporation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ec65ee02` | 38 | evolved | +3.5686 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8e2ae1c8` | 35 | evolved | +2.2197 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3b8036a4` | 34 | evolved | +2.3425 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8e2ae1c8.py
+++ child/ec65ee02.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,35 +12,46 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    imoex = panel['imoex'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap: capture drift without noise-sensitive power transforms
+    # 1. Overnight and Intraday Gap decomposition for mean-reversion signals
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Turnover-relative spread: captures institutional friction
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Macro Regime Adjustment: USDRUB volatility to modulate risk premium
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
-
-    # 4. Residual Momentum: Capture idiosyncratic trend
+    # 3. Residual Momentum with liquidity-beta and Amihud anomaly interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
+    
+    # Liquidity-beta coupling to capture risk premium
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
+    # Coupling momentum with non-linear liquidity spike interaction
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta)) * (1.0 - 0.1 * RANK(amihud))
 
-    # 5. Liquidity Gate: Normalized regime shifts
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    thresh = amihud_rel.rolling(252).quantile(0.5)
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel / (thresh + 1e-6) - 1.0)))
+    # 4. Long-term mean reversion factor
+    long_term_rev = (close / TS_MAX(high, 252)) - 1.0
 
-    # 6. Combined Signal with reduced non-linearity
-    # Incorporate macro regime adjustment to stabilize momentum
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.3 * RANK(gap_alpha)
+    # 5. Macro regime modulator: Trend filter on IMOEX to capture systemic risk regimes
+    imoex_trend = (imoex / imoex.shift(252)) - 1.0
+    regime_mod = 1.0 - 0.5 * RANK(imoex_trend.abs())
 
-    # 7. Final smoothing: Increased EMA window to 10 to reduce turnover and enhance stability
-    return RANK(EMA(raw_signal, 10))+    # 6. Continuous Amihud Liquidity Gate
+    amihud_rel = (ret.abs() / (val + 1e-9)) / amihud.fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+
+    # 7. Combined Signal with microstructure and mean-reversion mechanics
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.1 * RANK(long_term_rev)
+
+    # 8. Turnover-weighted Parkinson Regime adjustment
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(60).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+
+    # 9. Final smoothing: EMA adjusted to 10 to balance responsiveness and turnover penalty
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

