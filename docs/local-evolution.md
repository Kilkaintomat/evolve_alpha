# Локальная эволюция альф в GigaCode для Windows

Сборка рассчитана на Windows x64, PowerShell и Python 3.12 x64. Оценщик работает на локальной машине, Набла обращается к модели по HTTP. Код кандидатов и результаты сохраняются в папке прогона.

В распакованной сборке готовые запросы для показа от идеи до итогового портфеля находятся в `docs/bank-demo.md`.

## Первый запуск в PowerShell

Распакуйте ZIP и откройте PowerShell в папке `nabla-local`, где лежит `requirements.local.txt`. Например, выполните `Set-Location -LiteralPath 'C:\Альфа фабрика\nabla-local'`. Следующие команды создают окружение, готовят синтетическую панель и оценивают два сида без вызова модели.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.local.txt
.\.venv\Scripts\python.exe -X utf8 .\scripts\make_demo_data.py
.\.venv\Scripts\python.exe -X utf8 .\nabla\scripts\af.py evo-local --panel .\data\demo --out .\runs\check --seed-limit 2 --mutations 0
```

Если Python 3.12 установлен без команды `py`, первую команду можно выполнить его `python.exe -m venv .venv`. Для офлайн-установки укажите каталог колёс для CPython 3.12 и Windows x64 через `--no-index --find-links 'C:\Пакеты Python'`. Вызов `.\.venv\Scripts\python.exe` работает без активации окружения.

В `runs\check\summary.json` ожидаются `pool_size = 448`, `seeds_scored = 2` и `mutations_attempted = 0`. Код лучшей альфы лежит в `runs\check\best.py`. Для повторения укажите новый каталог или добавьте `--resume`.

В `configs/run_local.yaml` флаги `calendar.trade_saturday` и `calendar.trade_sunday` управляют исполнением по московскому времени. Оба по умолчанию равны `false`. Модель получает фактические значения как 0 или 1. Все наблюдаемые бары остаются в истории.

## Прогон через GigaCode и модель

В `configs\run_local.yaml` выбраны OpenRouter, модель и имя переменной с ключом. Если ключ ещё не задан, введите его в том же PowerShell, из которого запускаете GigaCode CLI.

```powershell
$env:OPENROUTER_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'OpenRouter API key' -AsSecureString)).Password
gigacode
```

В GigaCode откройте всю папку `nabla-local`, введите `/skills evo-local` и отправьте сообщение.

> Запусти на Windows локальную эволюцию на панели data/demo. Возьми первые два сида alpha_448, сделай две мутации через OpenRouter и сохрани результат в runs/demo. Покажи число оценённых мутаций и путь к best.py.

Тот же запуск из PowerShell выглядит так.

```powershell
.\.venv\Scripts\python.exe -X utf8 .\nabla\scripts\af.py evo-local --config .\configs\run_local.yaml --panel .\data\demo --out .\runs\demo --seed-limit 2 --mutations 2
```

Для банковской панели передайте `--panel 'D:\Данные рынка\Панель'`. Для другого OpenAI-совместимого сервиса задайте `llm.base_url` до `/chat/completions`, `evolution.model` и `llm.api_key_env`. Для собственного транспорта доступна настройка `llm.transport` с методом `complete(request)`, возвращающим словарь с текстовым полем `content`.

`--dry-run` показывает план. Без `--seed-limit` используются все 448 сидов. Для своего промпта передайте `--prompt '.\промпты\prompt.md'`. После прерывания повторите команду с исходными параметрами и `--resume`. Отправленный запрос учитывается в лимите, даже если процесс остановился до сохранения ответа.

## Что делает локальный цикл

1. Считает штатную TRAIN fitness сидов на `train.parquet` с проверкой совпадения сигнала на укороченной истории. Граница TRAIN ограничивает также даты внутри файла. По умолчанию F2 равна 100 × средний RankIC минус штраф за годовой оборот сигнала. B1 даёт вспомогательные метрики. Итоговый отбор в полной сборке использует книгу B2.
2. Сохраняет лучшую альфу каждой занятой ячейки фиксированной сетки. Для каждой попытки выбирает родителя из этих альф и передаёт модели его код, измеренную TRAIN fitness и общий промпт.
3. Модель возвращает выражение над сигналом родителя и доступными ценами и объёмами. Поддерживаются арифметика, ранги, лаги, скользящие статистики и корреляции. Набла собирает обычный Python-фактор, прогоняет тот же оценщик и обновляет ячейку при улучшении.

Это последовательный исследовательский режим для альф. Число мутаций задаёт верхнюю границу обращений к API. После прогона `summary.json` содержит счётчики, лучшие ячейки и оценку чемпиона. В `best.py` лежит его код. Файл `state.json` сохраняет родителей, ошибки и ход прогона. Оценка относится к TRAIN. Этапы VAL/TEST и итоговый портфель выполняются отдельно.


Для просмотра промпта на существующем коде пары из корня проекта:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/evolution_prompt_builder.py prepare --task nabla/strategies/pairs-minute/prompt-task.yaml --parent nabla/strategies/pairs-minute/baseline/candidate.py --out pair-prompt
```

## От исследования до трёх сидов

В GigaCode откройте папку `nabla` или корень `nabla-local`. Введите «Примени /idea-loop к моим источникам. Из итоговых карточек с решением test реализуй три Python-сида и проверь каждый на моей TRAIN-панели». Если цикл уже завершён, передайте `result.json` напрямую в `/seed-implement`. Скилл `/seed-run` оценивает каждый ID локальным движком с нулём мутаций. Для запуска поиска передайте полученный `pool.json` в `/evolution-prompt-builder`.

Для проверки установленной поставки на синтетической панели выполните из корня распакованной сборки:

```powershell
.\.venv\Scripts\python.exe -X utf8 nabla/.agents/skills/seed-run/scripts/check.py --pool nabla/experiments/demo/alpha158-seeds/pool.json --panel data/demo --out runs/check-alpha158
```
