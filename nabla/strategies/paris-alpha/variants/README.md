# Кандидаты дневного baseline

Два демонстрационных entry-фильтра поверх `wf_calmar_ruonia`:

- [volatility.py](volatility.py): прошлая волатильность log-ratio против прошлого
  expanding quantile. Без percentile по всему будущему периоду.
- [relative_volume.py](relative_volume.py): объём предыдущего наблюдения обеих ног
  против медианы более ранних наблюдений. Пропуски запрещают вход.

Интерфейс: `entry_allowed(frame, parameters, features) -> pd.Series[bool]`
с тем же DatetimeIndex и без null. `frame` — результат исходного daily signal
на доступном backtest-интервале, `features` — необязательный Parquet sidecar.
Кандидат обязан использовать только доступную к моменту решения историю.
`enabled: false` должен вернуть True для всех строк.

Адаптер принимает/отклоняет новый baseline-эпизод на переходе raw signal.
Отклонённый эпизод остаётся flat до следующего перехода, вход посередине эпизода
не допускается; принятый сохраняет исходные выходы. Гейт применяется до исходного
лага исполнения. Отдельные фильтры не оптимизируют параметры baseline под себя.

[Конфиг серии](../../../experiments/demo/local-research.json) сохраняет параметры;
[базовый config](../../../experiments/demo/local-research-base.json) — данные, даты
и бюджет. В артефактах каждого run — копия candidate.py и hash, request, inputs,
исходные trials, portfolio и performance. Все variants сравниваются с baseline
на одинаковом комплекте входов и одинаковых датах результата.

Одна пара, доверенный Python; интерфейс не изолирует код от процесса evaluator.
Новые exits/TP/SL и полная замена сигнала потребуют другого контракта и проверок.
Полный сценарий: [local research demo](../../../docs/local-research.md).
