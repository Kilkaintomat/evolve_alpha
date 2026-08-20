# Фактор `5b4933d9` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_134`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #134: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (c - SHIFT(c, 12)) / SHIFT(c, 12) * v
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.9537 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.7318 | она же до штрафа за оборот |
| `rank_ic` | +0.0079 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3464 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1875 | RankICIR на окне допуска |
| `sharpe_val` | +0.5501 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7990 | Calmar там же |
| `mdd_val` | +0.3207 | максимальная просадка там же |
| `b2_sharpe` | +2.7914 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4600 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0343 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +88.7573 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8220 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a191_134`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

