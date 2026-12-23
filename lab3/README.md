# ЛР3. Портал базы знаний

Портал ищет документы через MCP и формирует ответы со ссылками на источники. Основной маршрут использует GPU-сервис Петрозаводского университета, резервный — локальную CPU-модель Qwen2.5-1.5B-Instruct. Модели выбирают выдержки из найденных документов; ответ содержит ссылки на источники.

## Локальная проверка

Поместите предоставленный корпус в `corpus.json` или задайте путь через `CORPUS_PATH`.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt pytest
python validate_corpus.py
python index.py
python evaluate.py
python server.py
```

В другом терминале из того же каталога запустите портал:

```sh
. .venv/bin/activate
uvicorn portal:app --host 127.0.0.1 --port 18084
```

Откройте `http://127.0.0.1:18084`. Подключения настраиваются через `MCP_URL`, `CLOUD_BASE_URL`, `CLOUD_MODEL`, `CLOUD_API_KEY`, `LOCAL_BASE_URL` и `LOCAL_MODEL`. Для выбора выдержек установите `CLOUD_ANSWER_MODE=extractive` и `LOCAL_ANSWER_MODE=extractive`.

В кластере модель хранится в PVC под именем `pinchuk-qwen25:1.5b-q4`. Используется [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF), файл `qwen2.5-1.5b-instruct-q4_k_m.gguf`, SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`.

## Портал в Kubernetes

Публичный портал: [portal.itmo-student-06.mlops.goctf.online](http://portal.itmo-student-06.mlops.goctf.online/). Через него доступны документы с меткой `cloud_ok`; документы `local_only` доступны при локальном подключении к сервису.

```sh
kubectl -n itmo-student-06 port-forward svc/pinchuk-portal 18084:8000
```

Откройте `http://127.0.0.1:18084`. MCP принимает запросы с сервисным токеном из Kubernetes Secret `pinchuk-mcp-auth`. GPU-сервис доступен напрямую из кластера, его ключ находится в Secret `pinchuk-gpu-api`, поле `token`. Используется модель `assistant-fast`. При недоступности облака или ограничении запросов портал переключается на локальную модель. Публичный маршрут создаётся манифестом `lab3/deploy/route.yaml`; Gateway ограничивает доступ к документам `local_only`.

Для общего ключа GPU задан интервал 25 секунд между обращениями. Токен временный; после его истечения работает локальный маршрут. Контрольные вопросы можно проверить вручную в [GitHub Actions](https://github.com/Konstant1nov1ch/mlops-homework-333714/actions/workflows/knowledge-gpu.yml): выбрать `Run workflow`, затем `portal`. Полные ответы и источники сохраняются в артефакт `gpu-control-questions`.

Перед применением манифеста создайте ConfigMap с кодом портала:

```sh
kubectl -n itmo-student-06 create configmap pinchuk-portal-code --from-file=portal.py=lab3/portal.py --dry-run=client -o yaml | kubectl -n itmo-student-06 apply -f -
kubectl -n itmo-student-06 apply -f lab3/deploy/services.yaml
```

После изменения кода обновите ConfigMap и перезапустите `pinchuk-portal`: файлы, смонтированные через `subPath`, не обновляются в работающем контейнере.

## Проверка переключения

Команды выполняются из корня репозитория.

```sh
kubectl -n itmo-student-06 apply -f lab3/deploy/demo.yaml
kubectl -n itmo-student-06 port-forward svc/pinchuk-demo-portal 18085:8000
```

В другом терминале запустите `kubectl -n itmo-student-06 port-forward svc/pinchuk-demo-cloud 18086:8000`. Откройте `http://127.0.0.1:18085` и задайте вопрос. Затем включите ошибку `429`:

```sh
curl -sS -X POST http://127.0.0.1:18086/control -H 'Content-Type: application/json' -d '{"mode":"rate_limit"}'
```

Следующий вопрос обрабатывает локальная модель. Для восстановления установите `{"mode":"ok"}` тем же запросом и повторите вопрос после паузы. Демонстрация использует имитатор и фиктивный ключ, а локальная модель и MCP настоящие. После проверки удалите тестовые компоненты командой `kubectl -n itmo-student-06 delete -f lab3/deploy/demo.yaml`.

Проверку всех трёх этапов также выполняет `python lab3/check_routing.py` при запущенных пробросах портов.

Манифесты Kubernetes находятся в [deploy/](deploy/), результаты проверок — в [отчёте](../reports/ЛР3.md).
