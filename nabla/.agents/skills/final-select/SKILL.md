---
name: final-select
description: Собрать итоговый портфель после завершения эволюции альф и показать состав, веса и дату позиций.
---

Работай из `nabla/` в локальной копии движка с архивом. В Windows укажи Python из `..\.venv\Scripts\python.exe`. Возьми номер завершённого прогона из запроса. Для расчёта нужны панель из паспорта, каталог `src/alpha_factors_run/exp<N>` с исходным контрактом и экспорт `all_elites`. Для обычной сборки используй сохранённое правило отбора среди допущенных альф. Их итоговый сигнал исполняется в бета-нейтральной long/short книге B2.

```bash
../.venv/bin/python .agents/skills/final-select/scripts/select_portfolio.py --run "../experiments/exp_${RUN_ID}"
```

Флаг `--mode all`, `monthly` или `tails` добавляй только при запросе другого правила. Дождись завершения. Из нового каталога результата верни `last_positions.csv` с весами и датой позиций и `manifest.json` с режимом и NAV. Для отчёта передай этот же каталог в `evo-report --input`. Сверь `finale/status.json → execution_book` и `manifest.json → primary_journal`. Если допущено ноль альф или нет архива, сообщи это кванту.
