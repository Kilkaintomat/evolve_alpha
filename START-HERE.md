# NABLA на рабочем ноутбуке и evolve_alpha на сервере

[Восемь запросов для демо в банке — от idea-loop до B2, PDF и графиков](docs/bank-demo.md)

Для цепочки «промпт → финальный B2 → отчёт» откройте в GigaCode каталог `nabla`. [Команды Windows и проверка результатов](bank-transfer/windows-three-skills.md)

Для эволюции целиком на рабочем компьютере с Windows x64 скачайте [локальную сборку с GigaCode](bank-transfer/nabla-local-evolution.zip). [Установка и проверочный запуск](docs/local-evolution.md)

В ветке `feature/evo-report-plot` корень репозитория содержит движок evolve_alpha, а каталог `nabla/` — полный клиент Alpha Factory, включая скрытый каталог `.agents/skills/`. Для запуска на ноутбуке скачайте ZIP этой ветки и распакуйте его в каталог, доступный для записи. Можно выбрать путь с пробелами. [Скачать ZIP с GitHub](https://github.com/Kilkaintomat/evolve_alpha/archive/refs/heads/feature/evo-report-plot.zip)

| Где выполняется работа | Среда | Команда из корня поставки |
| --- | --- | --- |
| Ноутбук кванта, Windows 10/11 x64 | PowerShell | `.\start-nabla.ps1` |
| Ноутбук кванта, Linux x86_64 | Bash | `bash start-nabla.sh` |
| Сервер эволюции, Linux x86_64 | Bash через SSH | `make install` и команды запуска движка из [инструкции](docs/server-deployment-ssh.md#linux-engine) |

## Первый запуск на Windows x64

Распакуйте ZIP в короткий доступный для записи путь, например в `C:\evo`. В Проводнике откройте папку с `start-nabla.ps1` и выберите «Открыть в терминале». В PowerShell выполните

```powershell
.\start-nabla.ps1
.\start-nabla.ps1 --demo
```

Нужны Windows PowerShell 5.1 или PowerShell 7 и системный `tar.exe`. Лаунчер проверит контрольные суммы и установит встроенные Windows-версии Python и библиотек в `.nabla-local`. Установка работает автономно с правами обычного пользователя. WSL и системный Python для клиента не требуются. Демо печатает пути к `SUMMARY.pdf` и `REPORT.pdf`, их можно открыть из Проводника. Если PowerShell ограничивает запуск скриптов, используйте разрешённый в вашей организации режим. При политике RemoteSigned для проверенного архива можно снять отметку загрузки в свойствах ZIP **до распаковки**. [Документация Microsoft о политике выполнения](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_execution_policies)

Откройте `nabla/` в рабочем агенте. Из этой папки он может вызвать `..\start-nabla.ps1 evo-report` и `..\start-nabla.ps1 evo-plot`. В корне поставки справка доступна через `.\start-nabla.ps1 evo-report --help`. Для передачи на сервер нужен Windows OpenSSH Client. [Windows → Linux по SSH и возврат отчёта](docs/server-deployment-ssh.md#windows-upload)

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

С ноутбука отправьте ZIP ветки по SSH. На Linux-сервере установите окружение движка, задайте свой OpenAI-совместимый endpoint, подготовьте панель и запустите эволюцию в `tmux`. Скачайте каталог экспорта обратно. Оба PDF и отдельные графики ноутбук соберёт локально. [Команды для ноутбука с Windows](docs/server-deployment-ssh.md#windows-upload) · [Команды для ноутбука с Linux](docs/server-deployment-ssh.md#linux-upload)

Эта поставка запускает эволюцию альф. Для запуска парной стратегии на сервере нужен её движок `evolve_strategies`. Обе стратегии используют один клиент для графиков и отчётов. [Инструкция оператора для двух движков](nabla/docs/evo-report-operator.md)

## Состав поставки

Код движка основан на `iani-kuli/evolve_alpha@46ee3c08`. Клиент взят из [feD0s/alpha-factory@115e414](https://github.com/feD0s/alpha-factory/tree/115e414f50cab4a70839e6658016e241e03a893c). В `nabla/AGENTS.md` добавлены точки входа этой поставки для Windows и Linux. Внешние подключения, торговые данные рабочего места и модель предоставляет оператор. [Пакеты Windows](distribution/nabla-windows-x86_64/README.md) · [Пакеты Linux](distribution/nabla-linux-x86_64/README.md)
