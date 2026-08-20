# Фактор `36d21f73` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate beta-residual return to focus on idiosyncratic signals
    # Using 252-day window to capture stable market relations
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Create a 60-day momentum signal to replace high-churn short-term triggers
    # Longer lookback aligns with persistent alpha rather than noise
    signal = resid_ret.rolling(60, min_periods=30).mean()

    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
    # This directly targets the signal_turnover_ann penalty
    smoothed_signal = DECAYLINEAR(signal, 60)

    # Standardize cross-sectionally to ensure comparability across the universe
    # ZSCORE is preferred over raw values to handle varying volatility scales
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9827 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0052 | она же до штрафа за оборот |
| `rank_ic` | +0.0257 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0124 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1459 | RankICIR на окне допуска |
| `sharpe_val` | +0.6537 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8705 | Calmar там же |
| `mdd_val` | +0.3362 | максимальная просадка там же |
| `b2_sharpe` | +1.6425 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3146 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0815 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.0062 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9985 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e9672d33`; explore=`ff1bde0a`; inspirations=`775da7c4`, `57ad5356`

## Why this mutation
This model addresses high turnover by replacing the sensitive local quantile with a longer-horizon (60-day) price-volume interaction, and improves idiosyncratic insight by explicitly removing market beta. By combining a structural microstructure signal with beta-neutralization, the factor aims for higher persistence (lower turnover) and better alignment with residual returns.

## Insights used
- [strategy_mutation] (harmful) (high): Current turnover (178.7) is excessive, severely penalizing fitness. Shift to slower decay mechanisms or use longer-horizon operators like SMA or EMA to smoothen the ranking and reduce churn.
- [strategy_mutation] (fragile) (high): The negative b2_net_pnl indicates the factor interacts poorly with market-neutrality. Incorporate beta-residualization explicitly using REGBETA(ret, mkt_ret, 252) to ensure the ranking reflects idiosyncratic alpha.
- [parameter_tuning] (rigid) (medium): The 5-bar lookback is too short, causing high autocorrelation (0.587) and rapid IC decay (2.3). Increase the lookback window (e.g., 20-60 days) to filter noise and improve signal persistence.

## Concrete changes from the parent
1. **Implemented a longer-horizon (60-day) persistence mechanism using DECAYLINEAR smoothing to reduce turnover.** — High churn directly burns fitness via the turnover regularizer. By smoothing the raw cross-sectional signal over a 60-day window, we force the ranking to evolve slowly, significantly reducing signal volatility.
2. **Applied explicit beta-residualization using a 252-day rolling window to isolate idiosyncratic alpha.** — The previous factor had poor beta-neutral performance. Subtracting the beta-adjusted market return from the raw return ensures the signal reflects stock-specific skill rather than market beta exposure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `36d21f73` | 2 | evolved | +1.9827 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e9672d33` | 1 | seed | +0.4660 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e9672d33.py
+++ child/36d21f73.py
@@ -1,11 +1,27 @@
-"""Alpha158 QTLD5: 20th percentile of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower quantile band of the price. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import QUANTILE
-
+from helper import DECAYLINEAR, REGBETA, ZSCORE, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return QUANTILE(c, 5, 0.2) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Unstack data frames for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    adj_c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # Calculate beta-residual return to focus on idiosyncratic signals
+    # Using 252-day window to capture stable market relations
+    beta = REGBETA(ret, mkt_ret, 252)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+
+    # Create a 60-day momentum signal to replace high-churn short-term triggers
+    # Longer lookback aligns with persistent alpha rather than noise
+    signal = resid_ret.rolling(60, min_periods=30).mean()
+
+    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
+    # This directly targets the signal_turnover_ann penalty
+    smoothed_signal = DECAYLINEAR(signal, 60)
+
+    # Standardize cross-sectionally to ensure comparability across the universe
+    # ZSCORE is preferred over raw values to handle varying volatility scales
+    return ZSCORE(smoothed_signal)
```

