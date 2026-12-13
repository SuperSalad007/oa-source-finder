# OA Source Finder

Прототип информационной системы для автоматизированного подбора **открытых (OA)** научных публикаций по теме исследования: ingest (arXiv / OpenAlex / Semantic Scholar / КиберЛенинка), полный текст, ACM CCS и гибридный семантический поиск.

## Быстрый старт (прототип)

```powershell
git clone https://github.com/SuperSalad007/oa-source-finder.git
cd oa-source-finder\prototype\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

UI: http://127.0.0.1:8080/

Подробнее: [`prototype/README.md`](prototype/README.md).

## Структура репозитория

| Каталог | Назначение |
|---------|------------|
| [`prototype/`](prototype/) | Клиент и сервер MVP |
| [`docs/`](docs/) | Архитектура и PlantUML |
| [`thesis/`](thesis/) | Текст ВКР (LaTeX) |
| [`coursework_onit/`](coursework_onit/) | Курсовой отчёт по ОНИТ |

## Ссылки

- GitHub: https://github.com/SuperSalad007/oa-source-finder
- Архитектура: [`docs/architecture.md`](docs/architecture.md)
