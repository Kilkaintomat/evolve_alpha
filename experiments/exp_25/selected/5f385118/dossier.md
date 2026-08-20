# Фактор `5f385118` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional alpha synthesis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized range-volatility to identify stability
    # Using 60-bar lookback for robust cross-sectional ordering
    range_vol = (h - l) / (c + 1e-9)
    vol_signal = RANK(range_vol.rolling(60).std())

    # 2. Liquidity: Amihud-inspired illiquidity proxy
    # Filters out noise in low-liquidity names to improve signal consistency
    illiquidity = abs(ret) / (val + 1e-9)
    amihud_signal = RANK(illiquidity.rolling(60).median())

    # 3. Momentum: Beta-residualized trend component
    # Using simple 20-bar return to capture short-to-medium term dynamics
    ret_20 = ret.rolling(20).mean()
    beta = ret_20.rolling(250).corr(mkt_ret) * (ret_20.rolling(250).std() / (mkt_ret.rolling(250).std() + 1e-9))
    resid_momentum = ret_20 - beta.shift(1) * mkt_ret

    # 4. Integrate components additively
    # Additive ranking avoids multiplicative sign instability while incorporating independent anomalies
    # We subtract the illiquidity factor to favor more liquid names
    raw_alpha = RANK(resid_momentum) - amihud_signal - vol_signal

    # 5. Persistance enforcement: 45-bar DECAYLINEAR
    # Balance between signal decay (15 bars) and turnover (90 bars) to optimize fitness
    smoothed_alpha = DECAYLINEAR(raw_alpha, 45)

    # 6. Return the cross-sectional rank for long-only book harness
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1837 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2049 | она же до штрафа за оборот |
| `rank_ic` | +0.0195 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8899 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0546 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3139 | RankICIR на окне допуска |
| `sharpe_val` | +1.0016 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4643 | Calmar там же |
| `mdd_val` | +0.2304 | максимальная просадка там же |
| `b2_sharpe` | +0.9496 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1664 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1016 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.4766 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9987 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9119 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b1dcc58a`; explore=`180d647e`; inspirations=`c1e6987e`, `539448df`

## Why this mutation
I am combining liquidity-based microstructure filtering (Amihud proxy) with volatility-normalized momentum to address the high-turnover and sign-instability issues identified in the parent programs. By introducing a decay-linear smoothing mechanism and replacing multiplicative macro-tilts with additive rank-conditioned components, I aim to stabilize the signal and reduce turnover costs.

## Insights used
- strategy_mutation
- threshold_tuning
- new_mechanism

## Concrete changes from the parent
1. **Integrated an Amihud liquidity proxy (abs(ret)/value) as a cross-sectional filter; specifically, I use the rolling 60-bar median of this ratio to normalize alpha candidates.** — This mechanism filters out illiquid spikes that contaminate price-based alphas, ensuring that only robust, liquid market movements drive the signal.
2. **Replaced multiplicative macro-conditioning with additive, rank-based components and applied a 45-bar DECAYLINEAR to smooth signals; specifically, I use a moderate 45-bar decay instead of the rejected 90-bar window.** — Additive rank-based integration avoids the sign-instability caused by multiplicative macro-correlation tilts, while the 45-bar decay strikes a balance between signal freshness and turnover regularizer maintenance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5f385118` | 12 | evolved | +0.1837 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b1dcc58a` | 1 | seed | +0.3364 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b1dcc58a.py
+++ child/5f385118.py
@@ -1,14 +1,41 @@
-"""GTJA #176: Guotai-Junan Alpha191 factor. Data: c l h v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR
-
+from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return TS_CORR(RANK((c - TS_MIN(l, 12)) / (TS_MAX(h, 12) - TS_MIN(l, 12))), RANK(v), 6)+    # Extract pricing components for cross-sectional alpha synthesis
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure: Normalized range-volatility to identify stability
+    # Using 60-bar lookback for robust cross-sectional ordering
+    range_vol = (h - l) / (c + 1e-9)
+    vol_signal = RANK(range_vol.rolling(60).std())
+
+    # 2. Liquidity: Amihud-inspired illiquidity proxy
+    # Filters out noise in low-liquidity names to improve signal consistency
+    illiquidity = abs(ret) / (val + 1e-9)
+    amihud_signal = RANK(illiquidity.rolling(60).median())
+
+    # 3. Momentum: Beta-residualized trend component
+    # Using simple 20-bar return to capture short-to-medium term dynamics
+    ret_20 = ret.rolling(20).mean()
+    beta = ret_20.rolling(250).corr(mkt_ret) * (ret_20.rolling(250).std() / (mkt_ret.rolling(250).std() + 1e-9))
+    resid_momentum = ret_20 - beta.shift(1) * mkt_ret
+
+    # 4. Integrate components additively
+    # Additive ranking avoids multiplicative sign instability while incorporating independent anomalies
+    # We subtract the illiquidity factor to favor more liquid names
+    raw_alpha = RANK(resid_momentum) - amihud_signal - vol_signal
+
+    # 5. Persistance enforcement: 45-bar DECAYLINEAR
+    # Balance between signal decay (15 bars) and turnover (90 bars) to optimize fitness
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 45)
+
+    # 6. Return the cross-sectional rank for long-only book harness
+    return RANK(smoothed_alpha)
```

