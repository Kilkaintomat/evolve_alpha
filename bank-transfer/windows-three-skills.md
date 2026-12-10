# Скиллы эволюции в GigaCode на Windows

В итоговой сборке откройте папку `nabla` в GigaCode. Перед запуском расчётов понадобится Python движка с зависимостями. Команды ниже выполняются из корня объединённого проекта в PowerShell. В отдельной копии Наблы путь к движку задаёт `NABLA_EVOLVE_ROOT`.

## Подготовить эволюцию из своих сидов

В GigaCode можно написать «Возьми сиды из папки или ZIP, подготовь локальную эволюцию на моей панели на три мутации. Покажи какие сиды попадут в прогон, промпт и результат проверки запуска». Укажите пути к источникам и панели. Скилл сохраняет исходники в отдельный пул и проверяет план. По окончании он печатает команду запуска.

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/evolution_prompt_builder.py prepare --runner local --seeds 'D:\research\seeds.zip' --panel 'D:\market\panel' --mutations 3 --out prepared
```

## Подготовить промпт

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/evolution_prompt_builder.py prepare --out prompt-alpha
.\.venv\Scripts\python.exe -X utf8 scripts/evolution_prompt_builder.py prepare --task nabla/strategies/pairs-minute/prompt-task.yaml --parent nabla/strategies/pairs-minute/baseline/candidate.py --out prompt-pair
```

Для нативного запуска на конкретной панели используйте `prepare --config configs/run.yaml --out <новая папка>`. Код выбранного родителя движок подставляет во время мутации. В парном примере выше задан родитель для одной ручной мутации.

## Собрать B2 и отчёты

```powershell
$run = (Resolve-Path -LiteralPath (Read-Host 'Папка завершённого прогона')).Path
$selected = Join-Path $run ("final_select/run-" + [guid]::NewGuid().ToString("N"))
# Если та же панель переехала, задайте её каталог через NABLA_REPLAY_PANEL_DIR.
.\.venv\Scripts\python.exe -X utf8 scripts/final_select.py --run "$run" --out "$selected"
if ($LASTEXITCODE) { throw "Final selection failed" }
$out = Join-Path $selected 'report'
.\start-nabla.ps1 evo-report --input "$selected" --out "$out" --format both --human-detail both
if ($LASTEXITCODE) { throw "Report failed" }
Get-Item "$selected/last_positions.csv", "$selected/manifest.json", "$out/SUMMARY.pdf", "$out/REPORT.pdf", "$out/report.json"
```

В `report.json` проверьте `protocol.execution_book = b2` и совпадение `selection.primary_journal` со значением в `manifest.json`. Параметры исполнения берутся из паспорта прогона.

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
