# Фактор `8556f829` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_wvma60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 WVMA60: volume-weighted price-move volatility over 60 bars. qlib Alpha158DL.get_feature_config() feature; dispersion over mean of |price move| times volume. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    wv = (c / SHIFT(c, 1) - 1.0).abs() * v  # ход цены, взвешенный объёмом
    return TS_STD(wv, 60) / (TS_MEAN(wv, 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0499 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0062 | она же до штрафа за оборот |
| `rank_ic` | -0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.3643 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1717 | RankICIR на окне допуска |
| `sharpe_val` | +0.1552 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3503 | Calmar там же |
| `mdd_val` | +0.4399 | максимальная просадка там же |
| `b2_sharpe` | -0.8654 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1163 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0346 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.4357 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9750 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_wvma60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

