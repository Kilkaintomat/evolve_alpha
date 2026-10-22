# Установка и ресурсы

Проверяемая платформа: Python 3.12, macOS/Linux, CPU. Проверенная поставка сейчас
находится в отдельной ветке; для доступа к приватному репозиторию нужна авторизация GitHub:

```bash
git clone --depth 1 --branch codex/standalone-readiness-20261022 https://github.com/iani-kuli/evolve_alpha.git
cd evolve_alpha
```

Установка из корня проекта:

```bash
make install
make env
```

Для `make install` нужен `uv`; создаётся новая `.venv` и устанавливается точный CPU lock-файл.
Первичная установка скачивает пакеты; дальнейшее офлайн-демо сети не требует.

Вариант без `uv`: `python3.12 -m venv .venv`, затем
`.venv/bin/python -m pip install --no-deps -r requirements.runtime.lock.txt`.
`make install` устанавливает CPU-окружение без GPU и локальных embedding-моделей.
Внутренний `--no-deps` нужен только для установки точного lock-файла: метаданные
поставляемого движка включают необязательные для этого проекта зависимости.
`requirements.lock.txt` — историческое полное окружение; для обычного запуска его не ставьте.

Локальный семантический поиск/RAG требует отдельной установки: `make install-embeddings`.
Её список — `requirements.embeddings.txt`; PyTorch по умолчанию использует CPU,
основные версии runtime сохраняются ограничениями. Для GPU выберите совместимую с сервером
сборку по [инструкции PyTorch](https://pytorch.org/get-started/locally/), например
`make install-embeddings TORCH_BACKEND=cu128` для подходящего CUDA-окружения.
Этот шаг устанавливает библиотеки; сам RAG включается отдельно в настройках движка.
Обычная эволюция через внешний LLM в них не нуждается.


Для эволюции нужен Redis Server и доступ к LLM. `tmux` нужен только для флага `--tmux`.
Лончер и `make env-evolution` ищут Redis в `ALPHA_REDIS_SERVER`, затем в PATH и
`.venv/bin/redis-server` (бинарник поставляется с `redislite` из runtime lock на
поддерживаемых платформах). Если бинарника нет, установите Redis отдельно.
На Linux ограничение CPU: `--cpus N`; BLAS работает в один поток. Демо не использует
Redis/LLM. На практике начните с 2–4 CPU, 8 ГБ RAM и 3 ГБ свободного диска; большой
пул/параллелизм требуют больше. [Проверка ресурсов и ошибки](troubleshooting.md).
