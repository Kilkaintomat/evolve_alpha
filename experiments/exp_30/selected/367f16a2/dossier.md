# Фактор `367f16a2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')

    # Calculate residual returns to isolate stock-specific alpha
    # Using 250 bars for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Implement Amihud liquidity ratio: |ret| / value
    # Lower Amihud values represent more liquid assets, filtering noise
    # Adding small epsilon to avoid division by zero
    amihud = abs(ret) / (value + 1e-9)
    
    # Momentum component: 60-bar residual return trend
    # We apply NEGATE as the RankIC was negative, suggesting a reversal-heavy regime
    raw_signal = - (res_ret.rolling(60).mean() / (amihud.rolling(60).mean() + 1e-9))

    # Apply 250-bar DECAYLINEAR to ensure long-term structural persistence
    # This drastically reduces signal turnover by prioritizing slower, stable trends
    smoothed_signal = DECAYLINEAR(raw_signal, 250)

    # Rank and ZSCORE for cross-sectional stability
    return ZSCORE(RANK(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5153 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3856 | она же до штрафа за оборот |
| `rank_ic` | -0.0039 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.0652 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0567 | RankICIR на окне допуска |
| `sharpe_val` | -0.3662 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2001 | Calmar там же |
| `mdd_val` | +0.5214 | максимальная просадка там же |
| `b2_sharpe` | -1.3882 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3637 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0083 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.8890 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9993 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.5717 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`afe9f202`; explore=`23c4b61f`; inspirations=`68688d90`, `c6a66823`

## Why this mutation
The current factor suffers from high turnover and poor signal direction. By replacing price-based reversals with a liquidity-aware, beta-residual momentum mechanism and integrating Amihud-ratio filtering, we reduce style crowding and improve signal quality.

## Insights used
- [mechanism_mutation] (harmful) (high): The current factor uses a price-based reversal mechanism (c-pc) which shows high autocorrelation (0.996) and weak RankIC. Replace this with a flow-based mechanism using intraday volume-to-price relationships to reduce style crowding.
- [new_mechanism] (beneficial) (high): The current formula depends on (h-l), which is volatile. Introduce a liquidity-based mechanism using the Amihud ratio (abs(ret)/value) to filter or weight the alpha components.
- [strategy_mutation] (harmful) (high): The RankIC (-0.0048) is near zero, suggesting the signal sign is inverted or non-directional. Test applying a NEGATE operator or interacting the signal with market trend (imoex) to create regime-dependent alphas.

## Concrete changes from the parent
1. **Replaced price-range reversal with a liquidity-weighted residual momentum alpha.** — Flow-based mechanisms using residual returns are more robust and show less style crowding than pure range-based indicators. Applying Amihud ratio filtering ensures we prioritize liquid assets, improving signal reliability.
2. **Increased decay window to 250 bars and added NEGATE operator.** — Longer decay windows stabilize rankings, reducing turnover costs. NEGATE is used to align the signal with the beta-residual return direction, as inferred from the negative RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `367f16a2` | 8 | evolved | -0.5153 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `afe9f202` | 1 | seed | -0.5587 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/afe9f202.py
+++ child/367f16a2.py
@@ -1,15 +1,32 @@
-"""GTJA #164: Guotai-Junan Alpha191 factor. Data: c pc h l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MIN
-from seed_pools.ops import SMA_CN
-
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    pc = c.shift(1)
-    return SMA_CN(((1 / (c - pc)).where(c > pc, 1.0) - TS_MIN((1 / (c - pc)).where(c > pc, 1.0), 12)) / (h - l) * 100, 13, 2)+    # Unstack data into wide format for cross-sectional operations
+    adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+
+    # Calculate residual returns to isolate stock-specific alpha
+    # Using 250 bars for stable beta estimation
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # Implement Amihud liquidity ratio: |ret| / value
+    # Lower Amihud values represent more liquid assets, filtering noise
+    # Adding small epsilon to avoid division by zero
+    amihud = abs(ret) / (value + 1e-9)
+    
+    # Momentum component: 60-bar residual return trend
+    # We apply NEGATE as the RankIC was negative, suggesting a reversal-heavy regime
+    raw_signal = - (res_ret.rolling(60).mean() / (amihud.rolling(60).mean() + 1e-9))
+
+    # Apply 250-bar DECAYLINEAR to ensure long-term structural persistence
+    # This drastically reduces signal turnover by prioritizing slower, stable trends
+    smoothed_signal = DECAYLINEAR(raw_signal, 250)
+
+    # Rank and ZSCORE for cross-sectional stability
+    return ZSCORE(RANK(smoothed_signal))
```

