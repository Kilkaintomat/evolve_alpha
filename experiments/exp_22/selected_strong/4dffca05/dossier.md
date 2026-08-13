# Фактор `4dffca05` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data to cross-sectional frames
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Price efficiency score: 60-day recency of high (Aroon-like dynamic)
    # Captures trend persistence in a stable 60-bar window
    price_eff = IMAX(h, 60) / 60.0

    # Abnormal volume: Log-transformed ratio to 60-day moving average
    # Mitigates extreme volume outliers that distort factor rankings
    vol_ma = SMA_CN(v, 60, 1)
    abnormal_vol = np.log((v / vol_ma.replace(0.0, np.nan)).clip(0.1, 10.0))

    # Volatility normalization: 60-day rolling STD of returns
    # Extended window (vs 20-day) prevents sensitivity to short-term spikes
    vol = TS_STD(ret, 60)
    
    # Factor assembly: liquidity-aware price momentum
    # Interaction of trend-efficiency and volume intensity normalized by risk
    raw_signal = RANK(price_eff) * RANK(abnormal_vol) / (vol + 1e-9)

    # Temporal smoothing: 10-day linear decay to reduce churn
    # Addresses high signal turnover (110.3) by enforcing persistence
    return DECAYLINEAR(RANK(raw_signal), 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3371 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4284 | она же до штрафа за оборот |
| `rank_ic` | +0.0243 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7040 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2383 | RankICIR на окне допуска |
| `sharpe_val` | +1.1881 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6941 | Calmar там же |
| `mdd_val` | +0.3166 | максимальная просадка там же |
| `b2_sharpe` | +0.7964 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1127 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0657 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.5082 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9828 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`80fee45f`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `edcfa87a`

## Why this mutation
Used an exploration-heavy mechanism to capture microstructure liquidity shocks through an interaction of price efficiency, abnormal volume, and volatility normalization. Introduced a stronger decay component to mitigate the high turnover identified as a primary performance drag in historical lineages.

## Insights used
- turnover_optimization
- mechanism_expansion
- robustness_check

## Concrete changes from the parent
1. **Extended volatility normalization window from 20 to 60 days to stabilize the inverse-volatility denominator.** — Short-term volatility estimates are prone to noise-driven spikes; a longer 60-day window ensures that the signal weighting remains regime-consistent across changing market conditions.
2. **Integrated a 10-day linear decay window (DECAYLINEAR) on the combined rank-normalized factor.** — High turnover was identified as a major fitness drag; applying temporal smoothing forces the factor to respect momentum persistence, effectively reducing churn while preserving the core mechanism.
3. **Utilized a log-transformed abnormal volume ratio (LOG(v / SMA_CN(v, 60, 1))) to dampen extreme volume outliers.** — Raw volume ratios are sensitive to erratic trades; logarithmic transformation compresses the distribution, preventing individual names from dominating the cross-sectional ranking based solely on technical volume spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4dffca05` | 5 | evolved | +2.3371 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

