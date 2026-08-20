# Фактор `f4793d4b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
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

    # 1. Gap Alpha: Normalized to prevent outlier dominance
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Improved Microstructure: Corwin-Schultz spread estimator
    # Using rolling high/low ratios to capture intraday liquidity friction
    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))

    # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    rev_5 = -DECAYLINEAR(ret, 5)

    # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))

    # 5. Regime adjustment using Parkinson volatility
    # Additive scaling ensures signal persistence during high vol
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    z_reg = ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None)
    regime_adj = 1.0 - (0.2 * z_reg.clip(0, 1)) # Additive reduction

    # 6. Combined Signal with component-wise damping
    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_adj
    raw_signal = mom_signal - 0.25 * spread_est + 0.15 * gap_alpha

    # 7. Final smoothing: Increased to 20 to reduce turnover costs
    return RANK(EMA(raw_signal, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0590 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1322 | она же до штрафа за оборот |
| `rank_ic` | +0.0350 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7544 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1632 | RankICIR на окне допуска |
| `sharpe_val` | +0.7257 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9428 | Calmar там же |
| `mdd_val` | +0.3205 | максимальная просадка там же |
| `b2_sharpe` | +0.8459 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1348 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0676 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.2542 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9887 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`55b0ac6f`; explore=`b100a6a9`; inspirations=`e5cf3ba2`, `779b0629`

## Why this mutation
I am combining the robust momentum-reversal structure of parent 1 with a more stable, volatility-weighted regime filter to address the identified turnover and stability issues. This approach balances responsiveness with necessary dampening to optimize for the RankICIR-turnover trade-off.

## Insights used
- High factor_autocorr_raw (0.979) and signal_turnover_ann (38.3) indicate excessive signal churn.
- Regime gating using Parkinson vol (z_reg) is currently multiplying the signal, effectively zeroing out performance in high-vol regimes. Attempt an additive regime adjustment to keep the momentum signal alive but scaled down.
- The spread_proxy (EMA 20) is anti-correlated (-0.25 weight). This microstructure component is likely capturing noise. Replace with a Corwin-Schultz spread estimator (high/low ratios) to better capture intraday liquidity friction.

## Concrete changes from the parent
1. **Replaced the multiplicative regime gate with an additive scaling approach using Parkinson volatility to preserve signal presence during high-volatility regimes.** — Multiplicative gating often zeroes out alpha during volatile periods where signal strength is actually highest. Additive adjustment allows for smoother performance transitions.
2. **Integrated a Corwin-Schultz spread estimator to replace the noisy EMA-based spread proxy.** — Corwin-Schultz provides a more theoretically sound measure of intraday microstructure friction, which helps in identifying liquid vs. illiquid names without introducing noise.
3. **Increased EMA window for final signal smoothing from 10 to 20.** — Lengthening the smoothing window directly targets the high turnover and signal churn identified in the metrics, reducing transaction costs and improving RankICIR stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f4793d4b` | 43 | evolved | +3.0590 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `55b0ac6f` | 40 | evolved | +3.3923 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `573b613d` | 37 | evolved | +3.3623 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/55b0ac6f.py
+++ child/f4793d4b.py
@@ -18,8 +18,10 @@
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Corwin-Schultz style microstructure friction proxy
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # 2. Improved Microstructure: Corwin-Schultz spread estimator
+    # Using rolling high/low ratios to capture intraday liquidity friction
+    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
+    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
 
     # 3. Multi-horizon momentum: Residual 60-day + 5-day reversal
     beta = REGBETA(ret, mkt, 60)
@@ -30,19 +32,18 @@
     # 4. Amihud Liquidity Gate: Softer threshold to improve coverage
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = EMA(amihud / amihud.rolling(60).mean().fillna(method='ffill'), 10)
-    liq_gate = 1.0 / (1.0 + np.exp(8.0 * (amihud_rel - 1.0))) 
+    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
 
     # 5. Regime adjustment using Parkinson volatility
+    # Additive scaling ensures signal persistence during high vol
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
     vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    z_reg = ZSCORE(vol_proxy * turnover_weight).clip(0, None)
-    regime_gate = 1.0 / (1.0 + (z_reg ** 1.5))
+    z_reg = ZSCORE(vol_proxy * RANK(val.rolling(20).mean())).clip(0, None)
+    regime_adj = 1.0 - (0.2 * z_reg.clip(0, 1)) # Additive reduction
 
     # 6. Combined Signal with component-wise damping
-    # Apply regime gating individually to ensure signal stability
-    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_gate
-    raw_signal = mom_signal - 0.25 * RANK(spread_proxy) + 0.15 * gap_alpha
+    mom_signal = (RANK(mom_60) + 0.5 * RANK(rev_5)) * liq_gate * regime_adj
+    raw_signal = mom_signal - 0.25 * spread_est + 0.15 * gap_alpha
 
-    # 7. Final smoothing: Window 10 balances signal decay and turnover costs
-    return RANK(EMA(raw_signal, 10))+    # 7. Final smoothing: Increased to 20 to reduce turnover costs
+    return RANK(EMA(raw_signal, 20))
```

