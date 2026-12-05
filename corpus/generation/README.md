# Генерация и слепая разметка корпуса

Из папки `corpus/generation` в PowerShell:

```powershell
$python = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe"
& $python .\pipeline.py validate --start 1 --end 4
& $python .\pipeline.py generate --start 5 --end 5
& $python .\pipeline.py review --start 1 --end 1
```

Диапазон включительный, номера от 1 до 120. Если Python 3.14 есть в PATH, можно использовать `python`. Скрипт ищет установленный Codex CLI в PATH и типовых каталогах Windows. При необходимости задайте `$env:CODEX_CLI` полным путём к `codex.exe`.

`generate` использует `generator.md` и локальный `scenarios.md`, если он есть. Явный путь передаётся как `--scenarios .\my-scenarios.md` и разрешается относительно текущего каталога. Без файла сценариев используются аудитории и ситуации из `generator.md`. Пути по умолчанию отсчитываются от `pipeline.py`.

У `generate` и `review` есть `--model`. По умолчанию это `gpt-6.2-sol` и `gpt-6.2-astra` соответственно. `validate` работает локально. Для новых партий и новой разметки нужны доступ к выбранной модели и авторизация Codex CLI.

Партии лежат в `corpus/synthetic_raw`. Слепая разметка и CSV с BOM для Excel сохраняются в `corpus/review`. Файл `batch_NNN_input.json` связывает сохранённый ответ с моделью и контрольной суммой входных ID и текстов, чтобы безопасно переиспользовать разметку. CSV пересобирается при каждом успешном запуске `review`.

## Обучение и ручная проверка E5

Из корня репозитория в PowerShell:

```powershell
$python = (Resolve-Path backend/.venv/Scripts/python.exe).Path
$env:PYTHONPATH = (Resolve-Path backend/data/router/encoder-deps).Path
& $python backend/scripts/try_e5.py
```

Скрипт загружает локальную модель из `backend/data/router/models/e5-aug-v1`. Для воспроизведения обучения в отдельной папке:

```powershell
& $python backend/scripts/train_e5.py --epochs 2 --batch-size 8 --supplement corpus/supplement_v1.jsonl --out backend/data/router/models/e5-retrained
```

Для обучения нужны PyTorch, Transformers и scikit-learn, а также базовая модель intfloat/multilingual-e5-small. Локальные веса исключены из Git через backend/.gitignore. Диагностические запросы и сравнения моделей лежат в corpus/diagnostics.
