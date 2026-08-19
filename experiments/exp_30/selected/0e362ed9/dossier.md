# Фактор `0e362ed9` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_vstd60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 VSTD60: volume standard deviation over 60 bars, over the latest volume. qlib Alpha158DL.get_feature_config() feature; volume volatility normalised. Data: volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return TS_STD(v, 60) / (v + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.4349 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.1063 | она же до штрафа за оборот |
| `rank_ic` | -0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -8.9795 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1205 | RankICIR на окне допуска |
| `sharpe_val` | -0.9350 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.3607 | Calmar там же |
| `mdd_val` | +0.5907 | максимальная просадка там же |
| `b2_sharpe` | -7.9541 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9142 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0313 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2131.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5848 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_vstd60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

