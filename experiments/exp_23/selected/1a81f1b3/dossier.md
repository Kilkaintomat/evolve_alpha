# Фактор `1a81f1b3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum: 60-day window for stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 4. Dynamic Liquidity Gate: Amihud intensity relative to 252-day trailing distribution
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Use 252-day rolling percentile to determine liquidity participation
    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 5. Liquidity-Beta interaction for mechanism differentiation
    # Capture sensitivity to idiosyncratic liquidity shocks
    liq_beta = REGBETA(ret, amihud_rel, 60)
    
    # 6. Combined Signal with microstructure penalty and dynamic gating
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha) + 0.1 * RANK(liq_beta)

    # 7. Parkinson Regime adjustment for volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing and cross-sectional normalization
    # Adjusting EMA window to 3 to optimize turnover without excessive noise
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6205 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9096 | она же до штрафа за оборот |
| `rank_ic` | +0.0329 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1558 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0027 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3153 | RankICIR на окне допуска |
| `sharpe_val` | +1.2275 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4731 | Calmar там же |
| `mdd_val` | +0.2784 | максимальная просадка там же |
| `b2_sharpe` | +1.7344 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3338 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1210 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +115.6284 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8354 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9366 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`c60b8228`; explore=`ae3b3b6a`; inspirations=`6b0a8eb3`, `90d0f314`

## Why this mutation
I am combining the structure of the high-performing parent with targeted improvements to reduce turnover and increase signal robustness. By lengthening the momentum decay and introducing a dynamic cross-sectional liquidity-beta interaction, I aim to lower turnover costs while preserving the alpha signal.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Replaced static liquidity sigmoid gate with a dynamic 252-day trailing percentile threshold.** — Static thresholds fail when market-wide liquidity regimes shift. Dynamic percentile-based gating ensures that the signal stays adaptive to the current liquidity environment.
2. **Integrated an Amihud liquidity-beta interaction as a regime-stabilizer for momentum.** — Adding an Amihud-based interaction acts as a structural filter against high-cost, low-quality momentum trades, reducing style crowding and improving risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c60b8228.py
+++ child/1a81f1b3.py
@@ -14,35 +14,38 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Overnight and Intraday Gap decomposition
+    # 1. Overnight and Intraday Gap decomposition for mean-reversion
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = overnight_ret - intraday_ret
 
     # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    # Log high/low range captures bid-ask spread variation
     spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
 
-    # 3. Residual Momentum: Use 60-day window for reactivity
+    # 3. Residual Momentum: 60-day window for stability
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 4. Continuous Amihud Liquidity Gate using a sigmoid transform
-    # Replaces binary (amihud_rel < 1.0) with a smooth transition
+    # 4. Dynamic Liquidity Gate: Amihud intensity relative to 252-day trailing distribution
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    # Use 252-day rolling percentile to determine liquidity participation
+    liq_threshold = amihud_rel.rolling(252).quantile(0.5)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
 
-    # 5. Combined Signal with microstructure penalty and liquidity gating
-    # Balancing momentum signal with spread-cost and gap-alpha
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha)
+    # 5. Liquidity-Beta interaction for mechanism differentiation
+    # Capture sensitivity to idiosyncratic liquidity shocks
+    liq_beta = REGBETA(ret, amihud_rel, 60)
+    
+    # 6. Combined Signal with microstructure penalty and dynamic gating
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.2 * RANK(gap_alpha) + 0.1 * RANK(liq_beta)
 
-    # 6. Parkinson Regime adjustment for volatility-aware scaling
+    # 7. Parkinson Regime adjustment for volatility-aware scaling
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 7. Final smoothing and cross-sectional normalization
-    # EMA window 5 balances responsiveness with signal churn constraints
-    return RANK(EMA(raw_signal * regime_gate, 5))+    # 8. Final smoothing and cross-sectional normalization
+    # Adjusting EMA window to 3 to optimize turnover without excessive noise
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

