# Фактор `33a7c44c` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_083`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#83 (Kakushadze 2016): ((rank(delay(((high - low) / (sum(close, 5) / 5)), 2)) * rank(rank(volume))) / (((high - low) / (sum(close, 5) / 5)) / (vwap - close))).

Data: close, high, low, volume, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    hl = (h - lo) / (TS_SUM(c, 5) / 5)  # относительный диапазон
    num = RANK(SHIFT(hl, 2)) * RANK(RANK(v))
    den = hl / (vw - c).replace(0.0, np.nan)  # защита от 0
    return num / den  # относительный диапазон и объём против внутридневного спреда
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.7603 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2627 | она же до штрафа за оборот |
| `rank_ic` | +0.0226 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +16.8021 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2386 | RankICIR на окне допуска |
| `sharpe_val` | +0.5997 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3001 | Calmar там же |
| `mdd_val` | +0.3599 | максимальная просадка там же |
| `b2_sharpe` | -3.9784 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6355 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0312 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2809.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1541 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9277 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_083`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

