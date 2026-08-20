# Фактор `23c4b61f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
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
    prev_close = SHIFT(close, 1)

    # Beta-neutralize residual returns using a 60-bar rolling regression
    beta = REGBETA(ret, mkt, 60)
    resi_ret = ret - beta.shift(1) * mkt

    # Microstructure pressure: close vs vwap divergence captures liquidity-sensitive price moves
    # Normalized by price to keep it cross-sectionally stable
    vwap_divergence = (close - vwap) / (close + 1e-9)

    # Overnight gap reversal: exploit structural liquidity shifts occurring during the close-to-open window
    overnight_gap = (op / prev_close) - 1

    # Combined Alpha: Residual momentum, microstructure pressure, and overnight reversal
    # We subtract divergence and gap to capture reversal properties observed in MOEX microstructure
    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(overnight_gap)

    # Apply 120-bar DECAYLINEAR to enforce persistence and reduce turnover costs
    # This stabilizes the cross-sectional ranking significantly
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)

    # ZSCORE ensures the signal is normalized and centered for the long-only book
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0418 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1546 | она же до штрафа за оборот |
| `rank_ic` | +0.0115 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.0902 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1010 | RankICIR на окне допуска |
| `sharpe_val` | +1.4769 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1587 | Calmar там же |
| `mdd_val` | +0.3079 | максимальная просадка там же |
| `b2_sharpe` | -0.8421 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2083 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0643 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +445.1248 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9741 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6801 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9160d41e`; explore=`2ac23c54`; inspirations=`62137944`, `958ea781`

## Why this mutation
The current alpha lacks a temporal edge and suffers from excessive signal turnover due to a 60-bar EMA reversion. I am introducing an overnight gap reversal feature to exploit microstructure patterns and replacing the short-lookback EMA with a longer DECAYLINEAR(120) to significantly stabilize the ranking and reduce turnover penalties.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Incorporate an overnight gap feature (open/close ratio) to exploit the daily structural liquidity pattern distinct from the 250-bar residual momentum.
- Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.

## Concrete changes from the parent
1. **Replaced short-window EMA smoothing with a longer DECAYLINEAR(120) window.** — Increasing the lookback period and using a linear decay reduces the weight of stale data while providing a smoother, more persistent signal that reduces annual turnover and transaction costs.
2. **Integrated an overnight gap reversal signal defined as the negative ratio of open to the previous day's close.** — Overnight gaps often represent a distinct structural liquidity event; incorporating them as a reversal signal captures mean-reversion behavior not present in intraday residual momentum.
3. **Added a volume-weighted microstructure pressure component (close/vwap).** — Directly capturing the divergence between the last trade and the volume-weighted average price provides a robust microstructure proxy for liquidity pressure that is less noisy than simple returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `23c4b61f` | 7 | evolved | +0.0418 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9160d41e` | 4 | evolved | -1.3023 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9cbed0db` | 1 | seed | +0.0413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9160d41e.py
+++ child/23c4b61f.py
@@ -1,6 +1,6 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, EMA, ZSCORE, SHIFT, RANK
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
@@ -8,23 +8,27 @@
     mkt = panel['mkt_ret'].unstack('secid')
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    
-    # Use a shorter window for beta estimation (60 bars) to adapt to shifting regimes
+    op = panel['open'].unstack('secid')
+    prev_close = SHIFT(close, 1)
+
+    # Beta-neutralize residual returns using a 60-bar rolling regression
     beta = REGBETA(ret, mkt, 60)
     resi_ret = ret - beta.shift(1) * mkt
-    
-    # Microstructure pressure: volume-price divergence, capturing liquidity-sensitive price moves
-    # Using volume-weighted average price difference normalized by price
+
+    # Microstructure pressure: close vs vwap divergence captures liquidity-sensitive price moves
+    # Normalized by price to keep it cross-sectionally stable
     vwap_divergence = (close - vwap) / (close + 1e-9)
-    
-    # Compute a cross-sectionally stable signal by combining idiosyncratic return and microstructure pressure
-    # Use RANK to keep the signal distribution consistent and reduce sensitivity to extreme returns
-    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence)
-    
-    # Apply EMA smoothing to balance information decay and turnover costs
-    # The window is set to 40 to strike a balance between decay horizon and churn
-    smoothed_signal = EMA(alpha_raw, 40)
-    
-    # Final cross-sectional ranking to ensure neutrality and stable book exposure
+
+    # Overnight gap reversal: exploit structural liquidity shifts occurring during the close-to-open window
+    overnight_gap = (op / prev_close) - 1
+
+    # Combined Alpha: Residual momentum, microstructure pressure, and overnight reversal
+    # We subtract divergence and gap to capture reversal properties observed in MOEX microstructure
+    alpha_raw = RANK(resi_ret) - RANK(vwap_divergence) - RANK(overnight_gap)
+
+    # Apply 120-bar DECAYLINEAR to enforce persistence and reduce turnover costs
+    # This stabilizes the cross-sectional ranking significantly
+    smoothed_signal = DECAYLINEAR(alpha_raw, 120)
+
+    # ZSCORE ensures the signal is normalized and centered for the long-only book
     return ZSCORE(smoothed_signal)
```

