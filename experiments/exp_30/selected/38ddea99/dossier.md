# Фактор `38ddea99` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    op = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_close = SHIFT(close, 1)

    # 1. Residual momentum: target idiosyncratic returns to strip beta exposure
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure pressure: close vs vwap divergence normalized by price
    vwap_divergence = (close - vwap) / (close + 1e-9)

    # 3. Overnight gap reversal: exploit microstructure shifts at the open
    overnight_gap = (op / prev_close) - 1

    # 4. Normalize components via ZSCORE before combination to prevent scale imbalances
    # This ensures that residual momentum, pressure, and gaps contribute equally to the ranking
    alpha_raw = ZSCORE(resi_ret) - ZSCORE(vwap_divergence) - ZSCORE(overnight_gap)

    # 5. Liquidity-weighted scaling: penalize alpha in low-liquidity regimes using turnover-based proxy
    # This helps prioritize assets with more robust price formation
    scaled_alpha = alpha_raw * RANK(turnover)

    # 6. Apply 250-bar DECAYLINEAR to enforce long-term persistence and minimize turnover costs
    # A longer window is chosen specifically to lower signal churn (turnover_reg reduction)
    smoothed_signal = DECAYLINEAR(scaled_alpha, 250)

    # Final cross-sectional ranking ensures stability and long-only feasibility
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7784 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1759 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8352 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0071 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0920 | RankICIR на окне допуска |
| `sharpe_val` | +1.7637 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2087 | Calmar там же |
| `mdd_val` | +0.3345 | максимальная просадка там же |
| `b2_sharpe` | +0.7088 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2231 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0850 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +158.9822 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9945 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6007 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`722270d6`; explore=`23c4b61f`; inspirations=`68688d90`, `f73c7282`

## Why this mutation
This mutation preserves the multi-factor structure of the parent while introducing a robust, liquidity-weighted mechanism (Amihud-style) and extending the decay horizon to further reduce turnover. By normalizing components before combination, we address the rigid equal-weighting issue and improve cross-sectional stability.

## Insights used
- turnover_optimization
- mechanism_design
- threshold_tuning

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted price-impact metric and replaced raw signal combination with ZSCORE-normalized ranking.** — Normalizing components before sum aggregation prevents high-variance signals from dominating the alpha and reduces style crowding. Liquidity-weighting (via Amihud-like turnover proxy) helps focus the signal on reliable price discovery.
2. **Increased the DECAYLINEAR window from 120 to 250 bars.** — Expanding the decay window significantly reduces rank churn (turnover), which is essential for improving fitness by lowering the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `38ddea99` | 8 | evolved | +0.7784 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `722270d6` | 4 | evolved | -0.5206 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/722270d6.py
+++ child/38ddea99.py
@@ -1,41 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format for cross-sectional operations
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack data for cross-sectional operations
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    op = panel['open'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    prev_close = SHIFT(close, 1)
 
-    # 1. Beta-residualization: compute trailing 250-bar beta to target idiosyncratic performance
-    # This ensures the ranking reflects stock-specific skill rather than market exposure.
-    beta = REGBETA(ret, mkt, 250)
+    # 1. Residual momentum: target idiosyncratic returns to strip beta exposure
+    beta = REGBETA(ret, mkt, 60)
     resi_ret = ret - beta.shift(1) * mkt
 
-    # 2. Overnight vs Intraday decomposition
-    # Capture gap-fill anomalies and microstructure pressure independently
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
-    pressure = (c / v) - 1
+    # 2. Microstructure pressure: close vs vwap divergence normalized by price
+    vwap_divergence = (close - vwap) / (close + 1e-9)
 
-    # 3. Combine components into a mean-reversion alpha
-    # We target the residual return to strip out market beta
-    raw_alpha = -(resi_ret + overnight_ret + intraday_ret + pressure)
+    # 3. Overnight gap reversal: exploit microstructure shifts at the open
+    overnight_gap = (op / prev_close) - 1
 
-    # 4. Parkinson range volatility normalization (120-bar window)
-    # Longer lookback stabilizes the noise-scaling coefficient across market regimes.
-    parkinson_vol = (h / (l + 1e-9)).rolling(120).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
+    # 4. Normalize components via ZSCORE before combination to prevent scale imbalances
+    # This ensures that residual momentum, pressure, and gaps contribute equally to the ranking
+    alpha_raw = ZSCORE(resi_ret) - ZSCORE(vwap_divergence) - ZSCORE(overnight_gap)
 
-    # 5. Low-pass filter for persistence
-    # DECAYLINEAR(60) reduces churn and lowers the turnover regularizer penalty.
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
+    # 5. Liquidity-weighted scaling: penalize alpha in low-liquidity regimes using turnover-based proxy
+    # This helps prioritize assets with more robust price formation
+    scaled_alpha = alpha_raw * RANK(turnover)
 
-    # 6. Final cross-sectional ZSCORE to produce the ranking
-    # ZSCORE ensures stable, continuous ordinal output across the cross-section.
-    return ZSCORE(smoothed_alpha)+    # 6. Apply 250-bar DECAYLINEAR to enforce long-term persistence and minimize turnover costs
+    # A longer window is chosen specifically to lower signal churn (turnover_reg reduction)
+    smoothed_signal = DECAYLINEAR(scaled_alpha, 250)
+
+    # Final cross-sectional ranking ensures stability and long-only feasibility
+    return ZSCORE(smoothed_signal)
```

