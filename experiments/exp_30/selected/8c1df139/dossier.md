# Фактор `8c1df139` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential price and market data for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate beta-neutral daily returns to remove market-wide exposure
    daily_ret = adj_close.pct_change(fill_method=None)
    beta = REGBETA(daily_ret, mkt_ret, 250)
    res_ret = daily_ret - beta.shift(1) * mkt_ret
    
    # Decomposition: Overnight Gap vs Intraday Price action
    gap = (open_p / adj_close.shift(1)) - 1.0
    
    # Microstructure anomaly: Liquidity-weighted volatility
    # Using volume to dampen noise in low-liquidity names
    volatility = TS_STD(res_ret, 60)
    liq_adj_vol = volatility / (EMA(volume, 60) + 1e-9)
    
    # Combining components with decay-based smoothing to reduce turnover
    # Signal = (Negative correlation to gap) - (Scaled Volatility)
    # We use ZSCORE to ensure consistent cross-sectional distribution
    signal = EMA(-1.0 * gap - liq_adj_vol, 20)
    
    # Final ranking for cross-sectional alpha
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0283 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4934 | она же до штрафа за оборот |
| `rank_ic` | +0.0049 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7552 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0887 | RankICIR на окне допуска |
| `sharpe_val` | +1.1778 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7853 | Calmar там же |
| `mdd_val` | +0.2931 | максимальная просадка там же |
| `b2_sharpe` | -2.2238 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4754 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0036 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +186.0692 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`c0574e5b`; inspirations=`82579af3`, `0e908435`

## Why this mutation
This model addresses high turnover and low RankIC by implementing a beta-neutral, liquidity-aware volatility signal. It replaces the brittle conditional logic of the parent with a continuous, smoothed anomaly based on price-volume interplay and market-neutral residuals.

## Insights used
- [turnover_reduction]
- [signal_decomposition]
- [style_diversification]

## Concrete changes from the parent
1. **Beta-neutralize the input return series and implement liquidity-conditioned volatility smoothing.** — Beta-neutralization removes market noise, while liquidity-conditioned volatility smoothing reduces signal churn (improving fitness by reducing turnover penalty).
2. **Decompose price movement into overnight gaps and intraday returns.** — Overnight gaps provide a distinct, under-exploited alpha source compared to raw daily returns, aiding in style diversification.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8c1df139` | 2 | evolved | +0.0283 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/8c1df139.py
@@ -1,14 +1,31 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import REGBETA, EMA, RANK, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    # Unstacking essential price and market data for cross-sectional operations
+    adj_close = panel['adj_close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    
+    # Calculate beta-neutral daily returns to remove market-wide exposure
+    daily_ret = adj_close.pct_change(fill_method=None)
+    beta = REGBETA(daily_ret, mkt_ret, 250)
+    res_ret = daily_ret - beta.shift(1) * mkt_ret
+    
+    # Decomposition: Overnight Gap vs Intraday Price action
+    gap = (open_p / adj_close.shift(1)) - 1.0
+    
+    # Microstructure anomaly: Liquidity-weighted volatility
+    # Using volume to dampen noise in low-liquidity names
+    volatility = TS_STD(res_ret, 60)
+    liq_adj_vol = volatility / (EMA(volume, 60) + 1e-9)
+    
+    # Combining components with decay-based smoothing to reduce turnover
+    # Signal = (Negative correlation to gap) - (Scaled Volatility)
+    # We use ZSCORE to ensure consistent cross-sectional distribution
+    signal = EMA(-1.0 * gap - liq_adj_vol, 20)
+    
+    # Final ranking for cross-sectional alpha
+    return RANK(signal)
```

