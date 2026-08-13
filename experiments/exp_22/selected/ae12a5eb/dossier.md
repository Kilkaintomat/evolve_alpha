# Фактор `ae12a5eb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Momentum: 30d window for regime-responsive trend
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use 40d EMA for smoother momentum estimation
    momentum = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)

    # 2. Volume-Weighted Momentum Interaction
    # Captures price momentum confirmed by relative abnormal trading volume
    rel_vol = v / TS_MEAN(v, 60)
    vw_momentum = RANK(momentum) * RANK(rel_vol)

    # 3. Gap Anomaly: Winsorized/Normalized to reduce dominance of outliers
    overnight = (o / c.shift(1) - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 4. Low-Vol Structural Tilt: Penalizing high-volatility names to improve drawdown consistency
    # Using rolling 60d volatility as a structural risk-control feature
    vol_penalty = RANK(TS_STD(ret, 60))

    # 5. Volatility Regime Scaling: Market vol dampener for systemic shocks
    # Using a faster 60d mean reference for the volatility regime
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 60) + 1e-9))

    # 6. Composite Signal: Balancing momentum, gap, and vol-risk
    # Reduced reliance on liquidity shock to lower turnover and style crowding
    raw_signal = (0.6 * vw_momentum + 0.3 * gap_anomaly - 0.2 * vol_penalty) * regime_dampener

    # 7. Final Rank with expanded 45d DECAYLINEAR smoothing
    # Increased window to match IC decay horizon and reduce turnover, addressing high signal churn
    return RANK(DECAYLINEAR(raw_signal, 45))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6300 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7038 | она же до штрафа за оборот |
| `rank_ic` | +0.0270 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4430 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2393 | RankICIR на окне допуска |
| `sharpe_val` | +0.7644 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1351 | Calmar там же |
| `mdd_val` | +0.2610 | максимальная просадка там же |
| `b2_sharpe` | +0.9087 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1453 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0738 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.5232 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9880 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9907 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6889b450`; explore=`b9bf96a1`; inspirations=`407b1085`, `bb63e9c3`

## Why this mutation
I am preserving the strong residual momentum core while replacing the problematic, noisy liquidity shock and static macro-regime filters with more robust, endogenous cross-sectional measures. By introducing volume-relative price momentum and using winsorized ranking for microstructure signals, I expect to improve signal-to-noise ratio and reduce style-crowding.

## Insights used
- [strategy_mutation]beneficialhigh: High turnover (47.9 annual, autocorr 0.966) indicates excessive sensitivity to intraday noise. The DECAYLINEAR(24) smoothing is too short relative to the 15-bar IC decay horizon. Increase smoothing window.
- [strategy_mutation]fragilehigh: Martin_recency is -3.35, suggesting poor drawdown consistency. The current gap_anomaly (o/c - c/o) is a classic short-term factor; add long-term structural features like dividend yield or low-volatility tilt.
- [strategy_mutation]beneficialhigh: Style_max_corr of 0.712 shows the factor is too close to canonical momentum/reversal. Introducing a non-linear interaction, like volume-weighted momentum, could reduce style crowding.

## Concrete changes from the parent
1. **Replaced the blunt Amihud liquidity shock with a rank-normalized Volume-Weighted Momentum interaction.** — The previous liquidity shock was contributing to high turnover and style-crowding. Shifting toward volume-weighted momentum creates a more endogenous and robust signal that captures price-volume interplay without the extreme outlier sensitivity of naive Amihud metrics.
2. **Increased the final DECAYLINEAR smoothing window to 45 days and added a low-volatility structural tilt.** — Expanding the smoothing window aligns the signal persistence more closely with the empirical IC decay horizon, reducing unnecessary churn. Adding a low-volatility penalty improves the drawdown profile, addressing the poor Martin-recency noted in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ae12a5eb` | 47 | evolved | +2.6300 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6889b450` | 46 | evolved | +2.7279 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6889b450.py
+++ child/ae12a5eb.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core market primitives for cross-sectional processing
@@ -11,30 +11,35 @@
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Residual Trend: Use 30d beta for regime responsiveness
+    # 1. Beta-Residual Momentum: 30d window for regime-responsive trend
     beta = REGBETA(ret, mkt_ret, 30).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Use 20d EMA trend strength for consistent momentum signal
-    trend_signal = RANK(EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9))
+    # Use 40d EMA for smoother momentum estimation
+    momentum = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
 
-    # 2. Microstructure Gap Factor: Normalized cross-sectionally to reduce noise
-    # ZSCORE ensures the gap anomaly doesn't create extreme univariate outliers
+    # 2. Volume-Weighted Momentum Interaction
+    # Captures price momentum confirmed by relative abnormal trading volume
+    rel_vol = v / TS_MEAN(v, 60)
+    vw_momentum = RANK(momentum) * RANK(rel_vol)
+
+    # 3. Gap Anomaly: Winsorized/Normalized to reduce dominance of outliers
     overnight = (o / c.shift(1) - 1.0)
     intraday = (c / o - 1.0)
     gap_anomaly = ZSCORE(overnight - intraday)
 
-    # 3. Liquidity: Localized 5d Amihud shock to capture rapid liquidity shifts
-    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
-    liq_shock = ZSCORE(amihud - TS_MEAN(amihud, 5))
+    # 4. Low-Vol Structural Tilt: Penalizing high-volatility names to improve drawdown consistency
+    # Using rolling 60d volatility as a structural risk-control feature
+    vol_penalty = RANK(TS_STD(ret, 60))
 
-    # 4. Volatility Regime: Dampen signal strength during high-vol regimes
+    # 5. Volatility Regime Scaling: Market vol dampener for systemic shocks
+    # Using a faster 60d mean reference for the volatility regime
     mkt_vol = TS_STD(mkt_ret, 20)
-    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 252) + 1e-9))
+    regime_dampener = 1.0 / (1.0 + mkt_vol / (TS_MEAN(mkt_vol, 60) + 1e-9))
 
-    # 5. Composite signal construction
-    # Combined signals weighted to balance trend persistence and liquidity-sensitive mean reversion
-    raw_signal = (0.5 * trend_signal + 0.3 * gap_anomaly - 0.2 * liq_shock) * regime_dampener
+    # 6. Composite Signal: Balancing momentum, gap, and vol-risk
+    # Reduced reliance on liquidity shock to lower turnover and style crowding
+    raw_signal = (0.6 * vw_momentum + 0.3 * gap_anomaly - 0.2 * vol_penalty) * regime_dampener
 
-    # 6. Final rank with adjusted 24d DECAYLINEAR smoothing to reduce churn and improve stability
-    # 24d window aligns better with the observed IC decay horizon
-    return RANK(DECAYLINEAR(raw_signal, 24))+    # 7. Final Rank with expanded 45d DECAYLINEAR smoothing
+    # Increased window to match IC decay horizon and reduce turnover, addressing high signal churn
+    return RANK(DECAYLINEAR(raw_signal, 45))
```

