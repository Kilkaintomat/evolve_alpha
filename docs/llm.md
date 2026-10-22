# Заменяемый доступ к LLM

Точка подключения находится в **`src/alpha_runtime/llm.py`**. Эволюция вызывает
`create_llm`, а не содержит адрес или авторизацию провайдера в торговом коде.
Отдельная команда **`scripts/check_llm.py`** позволяет проверить доступ до длительного расчёта.

## Совместимый HTTP API

В `configs/run.yaml`: `llm.base_url`, `llm.api_key_env` и `evolution.model`.
Ключ положите в `.env` под указанным именем либо передайте окружением. Стандартный endpoint —
OpenRouter; для него нужен его ключ. Другой сервер, совместимый с chat-completions интерфейсом
клиента, задаётся через `base_url`. Код оценки/движка менять не требуется.

```bash
cp .env.example .env
# заполнить ключ, при необходимости HTTPS_PROXY
.venv/bin/python scripts/check_llm.py
ALPHA_LLM_BASE_URL=https://your-api.example/v1 \
  .venv/bin/python scripts/check_llm.py --request --model your-model
```

Без `--request` проверяются настройки и импорт фабрики, без API-вызова. С `--request`
отправляется короткий запрос. `--structured` проверяет настоящий формат ответа мутации,
включая разбор JSON, Pydantic и синтаксис Python. `--config FILE` читает настройки YAML;
`--model ID` переопределяет модель. Скрипт не печатает ключ и тело ошибки удалённого API.

`.env` загружается поверх унаследованных переменных для предотвращения старого ключа в tmux.
Храните в нём секреты/прокси, а не `ALPHA_LLM_BASE_URL`/`ALPHA_LLM_FACTORY`, иначе значения
из `.env` также перекроют YAML. Секреты не должны попадать в конфиг и паспорт запуска.

## Особая серверная схема доступа

Укажите `llm.factory: my_runtime.server_llm:create_llm`. Модуль должен импортироваться
в окружении запуска (например, `src/my_runtime/server_llm.py`). Фабрика получает только
настройки модели, а авторизацию/маршрутизацию реализует самостоятельно:

```python
# src/my_runtime/server_llm.py
import os
from langchain_openai import ChatOpenAI


def create_llm(*, model, temperature, max_tokens, request_timeout, writer=None):
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=request_timeout,
        base_url=os.environ['SERVER_LLM_URL'],
        api_key=os.environ['SERVER_LLM_TOKEN'],
        # Здесь можно подключить необходимые серверу заголовки/HTTP-клиент.
    )
```

Это пример фабрики для совместимого endpoint. Если сервер использует другой транспорт,
верните свой LangChain chat model/Runnable с `invoke`, `ainvoke` и
`with_structured_output(schema)`. Поддержка структурированного ответа нужна мутациям;
простой callable «строка → строка» недостаточен. Возвращаемые сообщения должны иметь
`content`, а ошибки/таймауты должны доходить до движка, не маскироваться пустым ответом.
`writer` необязателен для адаптера; это объект учёта вызовов, не учётные данные.

При выбранной фабрике требование стандартного `OPENAI_API_KEY` снимается. Команда проверки
импортирует фабрику, а `--request` вызывает её. Для полноценной проверки запустите одну
эпоху с `configs/demo.yaml`, подключив модель и фабрику в его копии.

Не меняйте `src/gigaevo_core/config/llm/openrouter.yaml` ради каждого сервера: несмотря на
историческое имя, он теперь вызывает общую фабрику `alpha_runtime.llm.create_llm`.

Если фабрике нужны переменные, заданные только в оболочке, перечислите их имена
в `ALPHA_LLM_ENV_NAMES="SERVER_LLM_URL SERVER_LLM_TOKEN"` перед запуском. Лончер передаст
их в новую tmux-сессию вместе с ключом стандартного адаптера и HTTP(S)-прокси.
Содержимое `.env` адаптер читает непосредственно, перечисление для него не требуется.

## Простой контракт для собственного серверного API

Для новой интеграции предпочтителен `llm.transport`: разработчик реализует обычный
Python-объект с двумя методами, без зависимости от LangChain и устройства движка.
`llm.factory` остаётся совместимым расширенным вариантом; одновременно выбирать оба нельзя.

| Модуль | Что менять |
|---|---|
| `src/alpha_runtime/server_transport.py` | Шаблон частного HTTP API: URL, авторизация, преобразование запроса и ответа. Скопируйте в свой модуль. |
| `src/alpha_runtime/llm_transport.py` | Общий мост: сообщения движка → словарь, проверенный JSON → объект схемы; менять при подключении провайдера не требуется. |
| `src/alpha_runtime/openai_transport.py` | Конструирование стандартного клиента; прежние параметры и поведение сохранены. |
| `src/alpha_runtime/llm.py` | Выбор транспорта/фабрики, обёртка учёта модели и токенов. |

```yaml
evolution:
  model: your-server-model
llm:
  transport: alpha_runtime.server_transport:create_transport
  factory: ""
  temperature: 0.85
  max_tokens: 12000
  request_timeout: 120
```

Пример из репозитория принимает полный endpoint `SERVER_LLM_URL`, например
`https://your-api.example/v1/chat/completions`, и необязательный `SERVER_LLM_TOKEN`.
Они читаются только внутри транспорта. Положите их в `.env`; для передачи из оболочки
в tmux укажите `ALPHA_LLM_ENV_NAMES="SERVER_LLM_URL SERVER_LLM_TOKEN"`.
`llm.base_url` и стандартный `OPENAI_API_KEY` этой интеграции не нужны.

Фабрика `create_transport(**settings)` получает `model`, `temperature`, `max_tokens`,
`request_timeout`. Верните объект с `complete(request: dict) -> dict` и
`async acomplete(request: dict) -> dict`. Вход в оба метода одинаков:

```json
{
  "model": "your-server-model",
  "temperature": 0.85,
  "max_tokens": 12000,
  "timeout": 120.0,
  "messages": [
    {"role": "system", "content": "Текст задачи и требования к альфе"},
    {"role": "user", "content": "Родители, их код, метрики и инструкции"}
  ],
  "response_schema": {"type": "object", "properties": {"...": "..."}}
}
```

Поддерживаются текстовые роли `system`, `user`, `assistant`; `response_schema` —
настоящая JSON Schema текущего вызова или `null` для обычного текста. Не зашивайте
схему мутации в сервер: анализ происхождения и другие агенты запрашивают другие
схемы. Шаблон добавляет схему в системную инструкцию. Если сервер умеет constrained
decoding или свой формат JSON-schema, передайте туда `response_schema` в `payload()`.
Сохраните исходные сообщения и их порядок.

Ответ транспорта:

```json
{
  "content": "{\"archetype\":\"probe\",\"justification\":\"Проверка связи\",\"insights_used\":[],\"changes\":[],\"code\":\"def entrypoint(context):\\n    return context[\\\"close\\\"]\"}",
  "model": "your-server-model",
  "finish_reason": "stop",
  "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}
}
```

Обязателен непустой `content: str`. Остальные поля необязательны. Для структурированного
запроса content содержит один JSON-объект без Markdown и текста вокруг. После декодирования
`code` содержит настоящие переводы строк. В мутации обязательны `archetype`, `justification`,
`code`; `insights_used` — список строк, `changes` — список объектов с `description` и
`explanation`. Код — полная программа альфы с `entrypoint(context)` согласно
[интерфейсу сидов](seeds.md). Проверка JSON не доказывает причинность или качество:
их проверяет дальнейший конвейер.

`finish_reason=length|max_tokens|content_filter`, пустой ответ, неверный JSON и несовпадение
схемы являются ошибками. Не возвращайте пустой код при HTTP 401/429/500 или таймауте.
Передавайте исключение вызывающей стороне. При смене формата провайдера меняйте
`payload()`, `headers()`, `decode()`; для не-HTTP SDK — тела `complete/acomplete`.

`acomplete` обязан использовать асинхронный клиент; синхронный `requests.post` внутри
`async def` блокирует все мутации. Повторно используйте соединения, не создавайте
клиент на каждый запрос и не защищайте весь запрос глобальным lock. В шаблоне это
долгоживущие `httpx.Client/AsyncClient`. `timeout` задаётся каждому запросу; у httpx
это ограничения операций ввода/вывода, не общий бюджет всей эпохи. Отмену asyncio
не перехватывайте. Для длительного embedding SDK можно использовать `asyncio.to_thread`,
но отмена ожидания тогда не останавливает уже работающий поток.

Шаблон не повторяет HTTP-запросы автоматически. Если частный API требует повторов,
реализуйте ограниченный retry для временных сетевых ошибок/429/5xx, учитывайте
Retry-After и не повторяйте ошибки авторизации. Движок отдельно повторяет ошибки
разбора структурированного ответа (по умолчанию до трёх попыток); не добавляйте ещё
один бесконечный цикл. Стандартный клиент имеет собственные сетевые повторы.
Не записывайте токены доступа, заголовки авторизации и полные ответы ошибок в логи.

## Приёмка и скорость

```bash
# Без сетевого запроса: конфигурация и импорт транспорта
.venv/bin/python scripts/check_llm.py --config configs/run.yaml
# Реальная схема мутации, платный API-вызов
.venv/bin/python scripts/check_llm.py --config configs/run.yaml --structured
# Четыре запроса, до двух одновременно; выводит общее и среднее время
.venv/bin/python scripts/check_llm.py --config configs/run.yaml --structured --requests 4 --concurrency 2
# Воспроизводимый локальный замер накладных расходов, без API и токенов
PYTHONPATH=src:src/gigaevo_core .venv/bin/python scripts/benchmark_runtime.py
```

Сравнивайте одинаковые модель, входы, лимиты и concurrency. Время маленького probe
не прогнозирует генерацию длинной альфы. После этих проверок запустите две эпохи
с небольшим пулом: это проверит мутации, анализ происхождения и оценку вместе.
Движок в `src/gigaevo_core` при замене транспорта не редактируется.
