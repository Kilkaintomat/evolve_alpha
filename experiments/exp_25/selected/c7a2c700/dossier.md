# Фактор `c7a2c700` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, EMA, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: residual return requires market returns for beta estimation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Return: capturing idiosyncratic drift (60-day adaptive window)
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Mean Reversion: 5-day lag to capture microstructure frictions/reversal
    # Smoothing the reversal signal to reduce daily churn
    rev_signal = -1.0 * EMA(res_ret.rolling(5).mean(), 20)

    # 3. Overnight Information: Tanh squashing for robust outlier handling of gaps
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_signal = np.tanh(ZSCORE(gap) * 2.0)

    # 4. Liquidity Signal: High/Low ratio (Corwin-Schultz proxy for volatility/spread)
    # Higher range relative to close often indicates wider spreads and higher friction
    spread_signal = ZSCORE(LOG(h / l + 1e-6))

    # 5. Integrated Alpha: Combining idiosyncratic reversion, microstructure gaps, and spread
    # Interaction term balances momentum/reversal with micro-information flow
    raw_alpha = rev_signal + gap_signal - 0.5 * spread_signal

    # 6. Final normalization and smoothing for turnover regularization
    # Rank ensures cross-sectional ordering; EMA reduces noise in rank changes
    return RANK(EMA(raw_alpha, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.0102 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.7685 | она же до штрафа за оборот |
| `rank_ic` | +0.0172 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5070 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0256 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2499 | RankICIR на окне допуска |
| `sharpe_val` | +1.1352 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4715 | Calmar там же |
| `mdd_val` | +0.2668 | максимальная просадка там же |
| `b2_sharpe` | +1.8332 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3344 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1122 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +96.7058 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8770 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77a86814`; explore=`b5a081c4`; inspirations=`8a49ffde`, `8f448826`

## Why this mutation
I am replacing the noisy short-term price-volume correlation with a beta-residualized mean-reversion signal conditioned by overnight information and liquidity spread. This addresses the high turnover and low RankIC observed in the parent by using a more persistent microstructure signal (mean reversion) and non-linear squashing of gap signals.

## Insights used
- [strategy_mutation]beneficial][high]
- [turnover_optimization]harmful][high]
- [mechanism_expansion]beneficial][high]

## Concrete changes from the parent
1. **Replaced simple price-volume correlation with a beta-residualized mean-reversal mechanism conditioned on overnight gaps.** — Residual return mean-reversion is less sensitive to volume noise than Kakushadze #15, and overnight gaps provide an independent microstructure signal that improves RankIC.
2. **Introduced a non-linear Tanh squashing function to overnight gap signals.** — Squashing prevents large, outlier-driven gaps from dominating the cross-section, reducing signal noise and improving rank stability.
3. **Implemented Corwin-Schultz spread proxy to capture liquidity-based frictions.** — Incorporating high/low price ratios provides a structural liquidity signal that is more robust than raw volume, helping to reduce turnover costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c7a2c700` | 4 | evolved | -6.0102 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/77a86814.py
+++ child/c7a2c700.py
@@ -1,19 +1,37 @@
-"""Alpha#15 (Kakushadze 2016): (-1 * sum(rank(correlation(rank(high), rank(volume), 3)), 3)).
-
-Data: high, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_SUM
-
+import numpy as np
+from helper import REGBETA, RANK, ZSCORE, EMA, SHIFT, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rh = RANK(h)  # ранг максимума
-    rv = RANK(v)  # ранг объёма
-    corr3 = rh.rolling(3, min_periods=3).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
-    return -1.0 * TS_SUM(RANK(corr3), 3)  # минус 3-дн. сумма рангов корреляции high и объёма+    # Extract inputs: residual return requires market returns for beta estimation
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Beta-Residual Return: capturing idiosyncratic drift (60-day adaptive window)
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 2. Mean Reversion: 5-day lag to capture microstructure frictions/reversal
+    # Smoothing the reversal signal to reduce daily churn
+    rev_signal = -1.0 * EMA(res_ret.rolling(5).mean(), 20)
+
+    # 3. Overnight Information: Tanh squashing for robust outlier handling of gaps
+    gap = (o / SHIFT(c, 1)) - 1.0
+    gap_signal = np.tanh(ZSCORE(gap) * 2.0)
+
+    # 4. Liquidity Signal: High/Low ratio (Corwin-Schultz proxy for volatility/spread)
+    # Higher range relative to close often indicates wider spreads and higher friction
+    spread_signal = ZSCORE(LOG(h / l + 1e-6))
+
+    # 5. Integrated Alpha: Combining idiosyncratic reversion, microstructure gaps, and spread
+    # Interaction term balances momentum/reversal with micro-information flow
+    raw_alpha = rev_signal + gap_signal - 0.5 * spread_signal
+
+    # 6. Final normalization and smoothing for turnover regularization
+    # Rank ensures cross-sectional ordering; EMA reduces noise in rank changes
+    return RANK(EMA(raw_alpha, 10))
```

