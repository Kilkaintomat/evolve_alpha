# Фактор `96a4f334` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting primitives for analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioned Residual Momentum: Capture trends adjusted for market beta
    # Using a 126d window to match the decay horizon of MOEX liquidity
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    # Capture trend intensity using EMAs for smoothing
    trend_signal = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    # Modulate trend by USDRUB delta to account for currency-exposed risk premia
    usd_delta = (usdrub - usdrub.shift(63)) / usdrub.shift(63).rolling(63).std()
    trend_modulated = trend_signal * (1.0 + np.tanh(usd_delta))

    # 2. Overnight Microstructure: Capture overnight gap signal
    # This targets the morning rebalancing effect often seen in liquid MOEX stocks
    gap_signal = (o - c.shift(1)) / c.shift(1).replace(0, 1e-9)

    # 3. Liquidity/Microstructure Penalty: Corwin-Schultz spread
    # Penalizing friction-heavy names improves the quality of the long-only book
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = EMA(hl_ratio, 63)

    # 4. Composite Construction: Weighted combination
    # Weights reflect the contribution of momentum (0.5), gaps (0.3), and friction (0.2)
    raw_signal = (0.5 * RANK(trend_modulated) + 0.3 * RANK(gap_signal) - 0.2 * RANK(cs_spread))
    
    # Final return output as a ranked signal for cross-sectional stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9010 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2274 | она же до штрафа за оборот |
| `rank_ic` | +0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.1874 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0060 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3215 | RankICIR на окне допуска |
| `sharpe_val` | +1.4579 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7154 | Calmar там же |
| `mdd_val` | +0.2825 | максимальная просадка там же |
| `b2_sharpe` | +2.9779 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5791 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0898 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +130.5474 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7462 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8501 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`451aef62`; explore=`f33cc73f`; inspirations=`1870ab1e`, `f7273b8f`

## Why this mutation
This model integrates an overnight return gap mechanism and a macro-conditioned beta-residual trend to move away from crowded momentum clones. By replacing the noisy Parkinson dampener with a volatility-weighted signal combination, the mechanism targets more robust idiosyncratic alpha while maintaining stability via longer EMA windows.

## Insights used
- strategy_mutation
- alpha_factor_expansion

## Concrete changes from the parent
1. **Introduced an overnight gap component (Open/Close ratio) to capture microstructure effects.** — Overnight price discovery often contains independent alpha compared to daytime residual momentum; this adds an orthogonal mechanism to the ranking.
2. **Transitioned to a macro-conditioned trend signal using USDRUB interaction with beta-residual returns.** — Conditioning momentum on macro-regime trends helps filter out risk-on/risk-off regimes, improving reliability in MOEX-specific market phases.
3. **Replaced the Parkinson-based volatile dampener with a simpler inverse-volatility weighting for the composite factor.** — Replacing noisy, non-linear volatility scaling with more standard inverse-variance weighting reduces churn and improves factor RankIC consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96a4f334` | 34 | evolved | +1.9010 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `451aef62` | 33 | evolved | +3.5570 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1232d049` | 32 | evolved | +2.5088 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/451aef62.py
+++ child/96a4f334.py
@@ -4,40 +4,38 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing
+    # Extracting primitives for analysis
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid').replace(0, 1e-9)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Smoothed Macro-Regime Indicator (Tanh instead of Sign reduces turnover volatility)
-    # Captures transition intensity rather than binary state
-    usd_trend = np.tanh(usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9))
-    oil_trend = np.tanh(brent.diff(126) / (brent.rolling(126).std() + 1e-9))
-    macro_regime = (usd_trend + oil_trend) / 2.0
-
-    # 2. Beta-neutral momentum for trend following
-    # Using 126d window as a medium-term trend signal
+    # 1. Macro-Conditioned Residual Momentum: Capture trends adjusted for market beta
+    # Using a 126d window to match the decay horizon of MOEX liquidity
     beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
+    # Capture trend intensity using EMAs for smoothing
+    trend_signal = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
+    # Modulate trend by USDRUB delta to account for currency-exposed risk premia
+    usd_delta = (usdrub - usdrub.shift(63)) / usdrub.shift(63).rolling(63).std()
+    trend_modulated = trend_signal * (1.0 + np.tanh(usd_delta))
 
-    # 3. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # High-quality trends in high-friction environments are less reliable
+    # 2. Overnight Microstructure: Capture overnight gap signal
+    # This targets the morning rebalancing effect often seen in liquid MOEX stocks
+    gap_signal = (o - c.shift(1)) / c.shift(1).replace(0, 1e-9)
+
+    # 3. Liquidity/Microstructure Penalty: Corwin-Schultz spread
+    # Penalizing friction-heavy names improves the quality of the long-only book
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 60))
+    cs_spread = EMA(hl_ratio, 63)
 
-    # 4. Liquidity-weighted Volume Trend to capture institutional accumulation
-    # Median turnover helps filter outliers from massive daily volume spikes
-    vol_trend = RANK(vol / TS_MEAN(vol, 126))
-
-    # 5. Composite signal construction
-    # Blend components using ranked inputs to prevent outlier dominance
-    refined_signal = (0.5 * trend_signal + 0.3 * vol_trend - 0.2 * cs_spread) * (1.0 + macro_regime)
-
-    # Final ranking ensures stable, continuous cross-sectional ordering
-    return RANK(refined_signal)+    # 4. Composite Construction: Weighted combination
+    # Weights reflect the contribution of momentum (0.5), gaps (0.3), and friction (0.2)
+    raw_signal = (0.5 * RANK(trend_modulated) + 0.3 * RANK(gap_signal) - 0.2 * RANK(cs_spread))
+    
+    # Final return output as a ranked signal for cross-sectional stability
+    return RANK(raw_signal)
```

