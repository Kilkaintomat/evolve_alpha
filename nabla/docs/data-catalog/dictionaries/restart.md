# РЕСТАРТ: словарь сохранённых прогнозов и мультипликаторов

Evidence: **reported**, datakb `artifacts/Aeroflot_data_dictionary.md`,
`sources/restart.md`, `datasets/analyst-forecasts-restart.md`;
прочитано 2026-11-13. [Provenance](../provenance.json).
Это описание одного примера/переработки, не проверенная схема всех 72 компаний.

| Исходный лист | Сохранённый Metric | Описание из словаря |
|---|---|---|
| EBIT | EBIT | Прибыль до процентов и налогов |
| NET_INC_ADJ | NetIncAdj | Скорректированная чистая прибыль |
| FREE_CF | FreeCF | Свободный денежный поток |
| OPER_CF | OperCF | Денежный поток от операций |
| EXP_CAPEX | ExpCapex | Капзатраты на расширение |
| MAINT_CAPEX | MaintCapex | Поддерживающие капзатраты |
| NET_DEBT_YE_NEW | NetDebtYeNew | Чистый долг на конец года, вариант new |
| NET_DEBT_DELTA | NetDebtDelta | Изменение чистого долга |

Long schema отдельной компании: `Date` datetime64[ns], `Year` int32,
`Value` float64 в млн RUB, `Metric` category. Дополнительный идентификатор компании
в общей склейке не описан. NaN — значение не прогнозировалось, не ноль.

Не сохранены в этом feather (по словарю): `NET_INC`, `EBITDA`, `INV_CF`, `CAPEX`,
`FCFE_INC_ND`, `ND_ADDIT_FREE_CF`, `FCFE_STABLE_ND`, `FREE_CF_K_CALC`,
`DIVIDENDS`, `EPS`, `REVENUE`, `NUM_SHARES`.

`MODELS_AND_MULTIPLES` преобразован в wide: `TRADEDATE` datetime64[ns] и четыре
float64 поля:

| Поле | Описание источника |
|---|---|
| ERP1 | Equity Risk Premium, прогноз на год |
| TRI | Total Return Index |
| FREE_CF_YIELD_1GY | FCF Yield, годовой прогноз |
| PE_NTM | P/E, следующие 12 месяцев |

По описанию AFLT около 3500 дневных строк с 2014-01-01, много NaN. Это пример,
не единый период/покрытие всего датасета. Единицы ERP/yield (доля или %) не указаны.

За пределами feather остались P/E семейства `PE_1GY`, `PE_2GY`, `PE_3GY`,
`PE_NTM_ADJ`, `PE_*GY_ADJ`, `PE_*GY_BLMB`; FCF Yield `*_2GY`, `*_3GY`;
FCFE `exc_ND`, `inc_ND`, `inc_ND_borrow` для `3Y`/`allY`; `ERP2`–`ERP6`.
Это имена полей, а не спецификация формул расчёта — формул в архиве нет.

Расхождения Date/публикация, placeholder 2099, число листов и горизонт годов
описаны в [карточке датасета](../datasets/analyst-forecasts.md). Словарь не является
разрешением forward-fill/исключения строк или доказательством отсутствия leakage.
