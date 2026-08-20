# Фактор `4d8c3c1b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum: Use 60-day window for reactivity
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 3. Dynamic Liquidity Gate: Amihud relative to 252-day rolling percentile
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Use rank as dynamic threshold to adapt to market liquidity regimes
    liq_threshold = amihud_rel.rolling(252).apply(lambda x: np.percentile(x, 50), raw=True)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))

    # 4. Liquidity-Beta Interaction: Capture regime-dependent alpha
    liq_beta = REGBETA(amihud, mkt, 60)
    
    # 5. Combined Signal: Balance momentum, gap drift, and liquidity-beta interaction
    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(liq_beta)

    # 6. Parkinson Regime adjustment: Volatility-aware scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 7. Final smoothing and cross-sectional normalization: Increased reactivity (EMA 3)
    return RANK(EMA(raw_signal * regime_gate, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4525 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7864 | она же до штрафа за оборот |
| `rank_ic` | +0.0299 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9799 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2218 | RankICIR на окне допуска |
| `sharpe_val` | +1.1041 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4356 | Calmar там же |
| `mdd_val` | +0.2693 | максимальная просадка там же |
| `b2_sharpe` | +2.3023 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3589 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0822 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +133.5629 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7507 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7ca59a4`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
I am introducing an Amihud liquidity-beta interaction to diversify the mechanism away from pure momentum and implementing dynamic percentile-based thresholding for the liquidity gate to improve regime adaptation. These changes directly address the identified high style correlation and the need for more robust alpha during changing liquidity regimes.

## Insights used
- strategy_mutation
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced static liquidity sigmoid gate with a dynamic threshold based on the 252-day trailing percentile of the relative Amihud measure.** — Static thresholds fail when market-wide liquidity conditions shift. By using a relative percentile, the gate automatically adapts to the prevailing market environment, ensuring consistent signal quality regardless of overall volatility.
2. **Integrated an Amihud liquidity-beta interaction term into the raw alpha construction.** — This interaction captures the risk premium associated with liquidity shocks, effectively differentiating the strategy from simple momentum clones and improving the information content of the signal in thin markets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4d8c3c1b` | 34 | evolved | +2.4525 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e7ca59a4` | 22 | evolved | +2.7338 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e7ca59a4.py
+++ child/4d8c3c1b.py
@@ -4,36 +4,43 @@
 from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for calculations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    
+    # 1. Overnight and Intraday Gap decomposition: capture microstructure drift
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 1. Residual Momentum (120-day): Persistent trend following to reduce churn
+    # 2. Residual Momentum: Use 60-day window for reactivity
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 60)
 
-    # 2. Liquidity-Adjusted Price Pressure (LAPP): Capture institutional flow decay
-    # Divergence from VWAP is normalized by 60-day turnover to dampen noisy price action
-    price_pressure = (close / (vwap + 1e-6)) - 1.0
-    lapp = price_pressure * RANK(val.rolling(60).mean())
+    # 3. Dynamic Liquidity Gate: Amihud relative to 252-day rolling percentile
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    # Use rank as dynamic threshold to adapt to market liquidity regimes
+    liq_threshold = amihud_rel.rolling(252).apply(lambda x: np.percentile(x, 50), raw=True)
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - liq_threshold)))
 
-    # 3. Macro-Regime Filter: Dual-source shocks (FX + Brent) for stability
-    # Capture sensitivity to both domestic currency and commodity cycles
-    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
-    brent_ret = (brent / brent.shift(1)) - 1.0
-    combined_vol = (fx_ret**2 + brent_ret**2).rolling(60).mean().pow(0.5)
-    regime_adj = 1.0 / (combined_vol + 1e-6)
+    # 4. Liquidity-Beta Interaction: Capture regime-dependent alpha
+    liq_beta = REGBETA(amihud, mkt, 60)
+    
+    # 5. Combined Signal: Balance momentum, gap drift, and liquidity-beta interaction
+    raw_signal = (RANK(momentum) * liq_gate) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(liq_beta)
 
-    # 4. Composite Signal: Momentum balance vs Microstructure
-    # Use momentum for trend and lapp for mean-reversion, scaled by macro-regime stability
-    raw_signal = (momentum - 0.4 * lapp) * regime_adj
+    # 6. Parkinson Regime adjustment: Volatility-aware scaling
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 5. Final Cross-Sectional Ranking
-    # Z-score ensures stability across the cross-section
-    return ZSCORE(raw_signal)+    # 7. Final smoothing and cross-sectional normalization: Increased reactivity (EMA 3)
+    return RANK(EMA(raw_signal * regime_gate, 3))
```

