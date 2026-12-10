# Три скилла GigaCode на Windows без интернета

Инструкция для уже установленной сборки `evolve_alpha + nabla` со скиллами. Для первоначальной настройки перенесите эту инструкцию, для обновления B2 — также архив дельты. Положите файл в папку `nabla` рядом с `AGENTS.md`. Откройте её в GigaCode и отправьте сообщение «Примени windows-three-skills.md к этой копии. Покажи изменённые пути. Проверь промпт, затем найди завершённый прогон, собери финальный портфель и построй отчёт по этой сборке».

Все команды ниже выполняются в PowerShell **из корня evolve_alpha**, где лежат `start-nabla.ps1`, `scripts` и `nabla`. Если терминал открыт в `nabla`, поднимитесь на один уровень. Для промпта и портфеля используйте уже настроенный Python движка. В примерах это `.\.venv\Scripts\python.exe`. Для PDF нужен Windows-лаунчер полной сборки и его локальный комплект `distribution\nabla-windows-x86_64`. Короткий архив `nabla-local-evolution.zip` предназначен для запуска эволюции и содержит другой набор файлов.

## Обновление B2 для установленной сборки

Скачайте рядом с корнем проекта `b2-final-select.zip`, распакуйте и выполните из корня:

```powershell
git apply --check --ignore-space-change .\b2-final-select.patch
git apply --ignore-space-change .\b2-final-select.patch
if (Test-Path .\scripts\local_mutation.py) {
    git apply --check --ignore-space-change .\b2-local-search.patch
    if ($LASTEXITCODE -eq 0) { git apply --ignore-space-change .\b2-local-search.patch }
}
```

В архиве только изменения после обновления выходных. При установке на более раннюю сборку сначала примените `weekend-execution.patch` и изменения путей для Windows из таблицы ниже. Для установки в папку без Git-истории достаточно утилиты Git. Если проверка обнаружила ранее изменённые строки, покажите GigaCode сообщение проверки и соответствующий фрагмент патча.

В эволюции фондовых альф F2 использует TRAIN RankIC со штрафом за оборот сигнала. `final-select` строит B2 по допущенным альфам, применяя правило из архива. Отчёт берёт основной журнал той же сборки. Для проверки в GigaCode:

> Подготовь промпт для улучшения существующей альфы. Покажи цель поиска, куда попадёт сигнал после отбора и какой исходник модель получит при мутации.
>
> Подготовь промпт на улучшение пары CHMF/NLMK из strategies/pairs-minute, подставь полный код baseline/candidate.py через --parent и покажи критерий её оценщика.
>
> На завершённом прогоне с допуском стадии 2 собери итоговый B2 и построй по нему отчёт. Покажи дату позиций, основной журнал и сверку NAV с суммой денег и позиций. Укажи, какие окна фактически использованы.

## Что и куда добавить

В каждой из трёх карточек ниже добавьте Windows-инструкцию сразу **после второго** разделителя `---`, которым заканчивается YAML-заголовок. Сохраните исходное описание и остальные инструкции. Если Windows-инструкция уже есть, обновите её по таблице ниже. При отсутствии карточки в `.gigacode` возьмите соответствующий `SKILL.md` из установленного `nabla\.agents\skills`.

| Карточка в установленном проекте | Текст для GigaCode |
| --- | --- |
| `nabla/.gigacode/skills/evolution-prompt-builder/SKILL.md` | На Windows перейди в корень evolve_alpha. Выполни `.\.venv\Scripts\python.exe -X utf8 .\scripts\evolution_prompt_builder.py prepare --out "<новая папка>"`. Для описания конкретной задачи добавь `--task "<путь к UTF-8 YAML>"`. Для одного переносимого промпта достаточно этого вызова. Покажи путь к `prompt.md`. Добавляй `--config` только для пакета под конкретный прогон с доступными панелью и конфигом стратегии. |
| `nabla/.gigacode/skills/final-select/SKILL.md` | На Windows выполни из корня evolve_alpha блок «Финальный портфель и отчёт» из этой инструкции (при установке помести блок целиком в карточку). Используй сохранённое правило отбора. При успехе передай точный каталог этой сборки в evo-report, выбери основной портфель из манифеста и верни позиции, дату и отчёт. При ошибке отбора укажи причину и остановись. |
| `nabla/.gigacode/skills/evo-report/SKILL.md` | Для отчёта по final-select возьми переданный каталог сборки и идентификатор портфеля, как в блоке ниже. Для отдельного отчёта по архиву на Windows перейди в корень evolve_alpha и запусти `.\start-nabla.ps1 evo-report --input "<полный путь к прогону или снимку>" --out "<новая папка, полный путь>" --format both --human-detail both`. Верни пути к `SUMMARY.pdf`, `REPORT.pdf` и `report.json`. Лаунчер использует комплектный ReportLab. |

В **`scripts/refresh_plots.py`**, в функции **`run_env`**, замените следующие выражения. Параметры оценки и правила отбора остаются в паспорте и конфиге прогона. Для путей импорта `os.pathsep` выберет `;` в Windows и `:` в Linux.

| Найти | Подставить |
| --- | --- |
| `PYTHONPATH=f"{ROOT / 'src'}:{ROOT / 'src/gigaevo_core'}"` | `PYTHONPATH=os.pathsep.join(map(str, (ROOT / "src", ROOT / "src/gigaevo_core")))` |
| `f"{contract}:{env['PYTHONPATH']}"` | `os.pathsep.join((str(contract), env["PYTHONPATH"]))` |
| `ALPHA_PANEL_DIR=meta["panel_dir"]` | `ALPHA_PANEL_DIR=os.environ.get("NABLA_REPLAY_PANEL_DIR") or meta["panel_dir"]` |

Последняя строка позволяет указать новое расположение **той же** панели, если в паспорте записан Linux-путь. Установка переменной нужна только для такого архива. Сверьте идентичность панели с исходным прогоном по доступному манифесту или контрольным суммам. Задавайте путь только на время расчёта этого прогона.

## Как проверить

**Промпт.** Для быстрой проверки выполните команды ниже. Выходной файл должен содержать текст задания для эволюции. Модель, ключ и панель для этого вызова не нужны.

```powershell
$out = Join-Path $PWD ("prompt-" + [guid]::NewGuid().ToString("N"))
.\.venv\Scripts\python.exe -X utf8 .\scripts\evolution_prompt_builder.py prepare --out "$out"
if ($LASTEXITCODE) { throw "Prompt builder failed" }
Get-Content -Encoding UTF8 -LiteralPath (Join-Path $out 'prompt.md')
```

В GigaCode можно написать «Подготовь один промпт для эволюции парной стратегии. Менять можно только правило входа по спреду. Сохрани это ограничение в YAML для `--task` и покажи его в итоговом `prompt.md`». Для задания достаточно поля `subject`, ограничение можно передать в `mutable`.

**Отдельная проверка PDF по старому архиву.** Подставьте папку старого прогона, для которого уже сработал `--format machine`, либо папку его машинного отчёта с `report.json`. Укажите новую папку вывода.

```powershell
$run = (Resolve-Path -LiteralPath (Read-Host 'Папка прогона или снимка')).Path
$out = Join-Path $PWD ("report-" + [guid]::NewGuid().ToString("N"))
.\start-nabla.ps1 evo-report --input "$run" --out "$out" --format both --human-detail both
if ($LASTEXITCODE) { throw "Report failed" }
Get-Item -LiteralPath "$out\SUMMARY.pdf", "$out\REPORT.pdf", "$out\report.json"
```

В GigaCode можно написать «Собери по этому прогону краткий и полный PDF и машинный отчёт. Покажи пути и размеры файлов».

**Финальный портфель и отчёт.** Для выбранного `experiments\exp_<N>` нужны `run_meta.json`, `run_status.json` с успешными эволюцией и экспортом, `selection_no_cluster.json`, согласованный с ним `stage2_report.json`, `finale_config.yaml`, код допущенных альф в `all_elites\<id>\strategy.py` и исходная панель TRAIN/VAL. Для альф с контрактными хелперами нужен соответствующий `src\alpha_factors_run\exp<N>`. Штатный селектор вызывает локальный `git.exe` для записи версии. Если в архиве есть только финальные сиды, запросите у владельца выгрузку стадии 2 и недостающие файлы того же прогона. Пустой список допущенных альф означает пустой портфель.

```powershell
$run = (Resolve-Path -LiteralPath (Read-Host 'Папка experiments\exp_<N>')).Path
# Сохраняем точный путь для обоих скиллов, даже если параллельно идёт другой отбор.
$selected = Join-Path $run ("final_select/run-" + [guid]::NewGuid().ToString("N"))
$previousPanel = $env:NABLA_REPLAY_PANEL_DIR
try {
    # По умолчанию используем путь из паспорта этого прогона.
    Remove-Item Env:\NABLA_REPLAY_PANEL_DIR -ErrorAction SilentlyContinue
    # Если та же панель переехала, раскомментируйте строку с её локальным путём.
    # $env:NABLA_REPLAY_PANEL_DIR = (Resolve-Path -LiteralPath 'D:\data\panel_ready_v2').Path
    .\.venv\Scripts\python.exe -X utf8 .\nabla\.agents\skills\final-select\scripts\select_portfolio.py --run "$run" --out "$selected"
    if ($LASTEXITCODE) { throw "Final selection failed" }
} finally {
    $env:NABLA_REPLAY_PANEL_DIR = $previousPanel
}
$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath "$selected/manifest.json" | ConvertFrom-Json
if ($manifest.status -ne 'ok' -or !$manifest.primary_journal) { throw "Selection incomplete" }
$journals = Get-Content -Raw -Encoding UTF8 -LiteralPath "$selected/finale/journals.json" | ConvertFrom-Json
$entry = @($journals.PSObject.Properties | Where-Object { $_.Value -eq $manifest.primary_journal })
if ($entry.Count -ne 1) { throw "Primary portfolio missing or ambiguous" }
$entity = ($entry[0].Name -split ' · ', 2)[0]
$out = Join-Path $selected 'report'
.\start-nabla.ps1 evo-report --input "$selected" --entity "$entity" --out "$out" --format both --human-detail both
if ($LASTEXITCODE) { throw "Report failed" }
$doc = Get-Content -Raw -Encoding UTF8 -LiteralPath "$out/report.json" | ConvertFrom-Json
$costMode = ($manifest.primary_journal -split '_')[-1]
if ($doc.entity.id -ne $entity -or $doc.protocol.portfolio_cost_mode -ne $costMode) { throw "Portfolio mismatch" }
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath "$selected/finale/metrics.csv").Hash
$record = @($doc.source.sha256.PSObject.Properties | Where-Object { $_.Name.Replace('\','/') -eq 'finale/metrics.csv' })
if ($record.Count -ne 1 -or $record[0].Value -ne $hash) { throw "Metrics source mismatch" }
Get-Item -LiteralPath "$selected/last_positions.csv", "$out/SUMMARY.pdf", "$out/REPORT.pdf", "$out/report.json"
```

В GigaCode можно написать «Собери итоговый портфель по сохранённому правилу и подготовь по нему краткий и полный PDF. Покажи дату и веса позиций, каталог этой сборки и откуда отчёт взял метрики». Позиции лежат в `last_positions.csv`, отчёт — в `report/` той же сборки. Если построение PDF прервалось после успешного отбора, для повторной попытки используйте тот же `$selected` и новую папку вывода.
