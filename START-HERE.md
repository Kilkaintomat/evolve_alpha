# NABLA на рабочем ноутбуке и evolve_alpha на сервере

В ветке `feature/evo-report-plot` корень репозитория содержит движок evolve_alpha, а каталог `nabla/` — полный клиент Alpha Factory, включая скрытый каталог `.agents/skills/`. Для запуска на ноутбуке скачайте ZIP этой ветки и распакуйте его в каталог, доступный для записи. Можно выбрать путь с пробелами. [Скачать ZIP с GitHub](https://github.com/iani-kuli/evolve_alpha/archive/refs/heads/feature/evo-report-plot.zip)

## Первый запуск на Linux x86_64

Откройте терминал в распакованной папке с этим файлом и выполните

```bash
bash start-nabla.sh
```

В ZIP уже есть CPython 3.12.13, библиотеки аналитики и PDF, а также клиентский SDK данных. Нужны glibc 2.28 или новее, Bash, tar с gzip, sha256sum и flock. Первый запуск сверяет контрольные суммы, устанавливает клиент в `.nabla-local/` и проверяет зафиксированные исходники. Повторный использует установленное окружение. Для установки клиента из этой поставки интернет и права администратора не требуются. Файлы ключей и сетевые профили рабочего места настраиваются отдельно. В разделе ниже можно проверить отчётность на встроенных данных.

Откройте папку `nabla/` в своём агенте. Точки входа — `AGENTS.md`, `.agents/skills/evo-report/SKILL.md` и `.agents/skills/evo-plot/SKILL.md` внутри неё. Запрос агенту может звучать так:

> Возьми серверный пакет из папки input. Вызови ../start-nabla.sh evo-report, собери краткий и полный PDF, полный JSON и CSV в новом каталоге. Отдельно вызови evo-plot для графиков по эпохам.

Из корня распакованной поставки можно вызывать те же команды напрямую. Пути в аргументах отсчитываются от текущего каталога терминала.

```bash
bash start-nabla.sh list
bash start-nabla.sh evo-report --help
bash start-nabla.sh evo-plot --help
```

## Проверить на готовом примере

Команда генерирует десять синтетических минутных свечей SBER, рассчитывает сигналы и исполнения, затем вызывает тот же `evo-report`, что и агент. Каждый запуск создаёт новый каталог и печатает пути к PDF.

```bash
bash start-nabla.sh --demo
```

Внутри `nabla-demo.*/report/` доступны также `report.json` и CSV. [Отдельные команды генерации, оценки и сборки](nabla/docs/evo-report-operator.md#1-рабочие-копии).

## Подключить сервер эволюции

1. На Linux-сервере с подготовленной панелью распакуйте ту же поставку. Выполните `make install`, `make env` в корне для окружения **движка**. Для этой установки нужен источник пакетов серверного контура. `bash start-nabla.sh` отдельно устанавливает клиент для экспорта отчётов. GPU для этого экспорта не нужен.
2. В серверном YAML задайте `evolution.model`, `llm.base_url` и `llm.api_key_env`. Последнее поле содержит имя переменной с ключом. Выполните `.venv/bin/python scripts/check_llm.py --config "$CFG" --structured`. После успешной пробы используйте `bash scripts/run_alpha.sh --name "$RUN_ID" --config "$CFG" --dry-run`, затем ту же команду с `--tmux` вместо `--dry-run`. Подготовка данных, выбор периодов и команды для парного движка описаны в [инструкции оператора](nabla/docs/evo-report-operator.md).
3. На сервере из корня поставки вызовите `bash start-nabla.sh evo-report --input "experiments/exp_$RUN_ID" --format machine --out "$PACKAGE"`. Для промежуточной контрольной точки добавьте `--epoch latest`. Перенесите на ноутбук весь пакет или только `report.json` и `assets/` через SSH и rsync.
4. На ноутбуке из корня поставки выполните `bash start-nabla.sh evo-report --input "$INPUT" --out "$OUTPUT" --format both --human-detail both`. Получатся `SUMMARY.pdf`, `REPORT.pdf`, машинный `report.json` и CSV. Для отдельного графика выполните `bash start-nabla.sh evo-plot --input "$INPUT" --out "$FIGURES" --kind horizon --kind drawdown`.

`CFG`, `RUN_ID`, `PACKAGE`, `INPUT`, `OUTPUT` и `FIGURES` обозначают ваши пути и номер прогона. Для выдачи используйте новые каталоги. Адрес LLM и ключ требуются на сервере эволюции. Отрисовка PDF на ноутбуке работает автономно. Парные архивы читает тот же клиент. Запуск новой парной эволюции выполняется из собственного репозитория `evolve_strategies` на сервере.

## Состав поставки

Код движка основан на `iani-kuli/evolve_alpha@46ee3c08`. Каталог `nabla/` соответствует дереву [feD0s/alpha-factory@115e414](https://github.com/feD0s/alpha-factory/tree/115e414f50cab4a70839e6658016e241e03a893c). Внешние подключения, торговые данные рабочего места и модель предоставляет оператор. [Происхождение пакетов](distribution/nabla-linux-x86_64/README.md)
