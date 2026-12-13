"""Generate ONIT coursework report DOCX for OA Source Finder."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUT = ROOT / "Гиззаткулова_ИДБ-23-03_курсовой_проект_ОНИТ.docx"

# Will be filled after GitHub step; placeholder OK if unknown at build time
GITHUB_URL = "https://github.com/SuperSalad007/oa-source-finder"


def _set_run_font(run, size=12, bold=False, italic=False, name="Times New Roman"):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = name
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:eastAsia"), name)


def add_para(doc, text, *, size=12, bold=False, italic=False, align="justify", space_after=8, first_line=True):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    elif align == "left":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if first_line and align == "justify":
        pf.first_line_indent = Cm(1.25)
    run = p.add_run(text)
    _set_run_font(run, size=size, bold=bold, italic=italic)
    return p


def add_heading_custom(doc, text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(18 if level == 1 else 12)
    pf.space_after = Pt(12)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    run = p.add_run(text.upper() if level == 1 else text)
    _set_run_font(run, size=14 if level == 1 else 13, bold=True)
    return p


def add_sub(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(6)
    run = p.add_run(text)
    _set_run_font(run, size=12, bold=True)
    return p


def add_bullet(doc, text, bold_prefix: str | None = None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r1 = p.add_run(bold_prefix)
        _set_run_font(r1, bold=True)
        r2 = p.add_run(text)
        _set_run_font(r2)
    else:
        r = p.add_run(text)
        _set_run_font(r)
    return p


def add_figure(doc, path: Path, caption: str, width_cm=15.5):
    if not path.is_file():
        add_para(doc, f"[Рисунок отсутствует: {path.name}]", italic=True, align="center", first_line=False)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(12)
    r = cap.add_run(caption)
    _set_run_font(r, size=11, italic=True)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(h)
        _set_run_font(run, size=11, bold=True)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = table.rows[ri + 1].cells[ci]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            _set_run_font(run, size=11)
    doc.add_paragraph()


def setup_page(doc: Document):
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)


def title_page(doc: Document):
    lines = [
        ("МИНОБРНАУКИ РОССИИ", True, 12),
        (
            "федеральное государственное автономное образовательное учреждение высшего образования",
            False,
            11,
        ),
        ("«Московский государственный технологический университет «СТАНКИН»", False, 11),
        ("(ФГАОУ ВО «МГТУ «СТАНКИН»)", False, 11),
    ]
    for text, bold, size in lines:
        add_para(doc, text, size=size, bold=bold, align="center", first_line=False, space_after=2)

    add_para(doc, "", first_line=False, space_after=6)
    add_para(doc, "Институт информационных технологий", align="center", first_line=False, space_after=2)
    add_para(
        doc,
        "Кафедра информационных технологий и вычислительных систем",
        align="center",
        first_line=False,
        space_after=18,
    )

    add_para(doc, "КУРСОВОЙ ПРОЕКТ", size=14, bold=True, align="center", first_line=False, space_after=6)
    add_para(
        doc,
        "ПО ДИСЦИПЛИНЕ «ОСНОВЫ НОВЫХ ИНФОРМАЦИОННЫХ ТЕХНОЛОГИЙ»",
        size=12,
        bold=True,
        align="center",
        first_line=False,
        space_after=12,
    )
    add_para(
        doc,
        "СТУДЕНТКИ 3 КУРСА бакалавриата ГРУППЫ ИДБ-23-03",
        align="center",
        first_line=False,
        space_after=4,
    )
    add_para(doc, "ГИЗЗАТКУЛОВОЙ ДИАНЫ НАИЛЕВНЫ", bold=True, align="center", first_line=False, space_after=12)
    add_para(doc, "НА ТЕМУ", align="center", first_line=False, space_after=6)
    add_para(
        doc,
        "Разработка прототипа информационной системы подбора релевантных научных источников открытого доступа (OA Source Finder)",
        bold=True,
        align="center",
        first_line=False,
        space_after=12,
    )
    add_para(
        doc,
        "Направление: 09.03.01 Информатика и вычислительная техника",
        align="center",
        first_line=False,
        space_after=4,
    )
    add_para(
        doc,
        "Профиль подготовки: Разработка программных комплексов в рамках цифровой трансформации деятельности предприятий",
        align="center",
        first_line=False,
        space_after=18,
    )

    add_para(doc, "Отчет сдан «______» ________________20___г.", align="left", first_line=False, space_after=4)
    add_para(doc, "Оценка ____________________________", align="left", first_line=False, space_after=8)
    add_para(
        doc,
        "Преподаватель Коленкин В.А.",
        align="left",
        first_line=False,
        space_after=4,
    )
    add_para(doc, "(подпись)", align="left", first_line=False, space_after=24)
    add_para(doc, "МОСКВА 2026", bold=True, align="center", first_line=False, space_after=12)
    doc.add_page_break()


def toc_page(doc: Document):
    add_heading_custom(doc, "Оглавление", level=1)
    items = [
        "ГЛАВА 1. ФОРМИРОВАНИЕ ТРЕБОВАНИЙ К ПРОГРАММНОМУ ПРОДУКТУ (ПП)",
        "  1.1. Введение",
        "  1.2. Общие сведения",
        "  1.3. Системные требования",
        "  1.4. Функциональные требования",
        "  1.5. Нефункциональные требования",
        "  1.6. Технические требования",
        "  1.7. Взаимодействие",
        "  1.8. Ограничения и допущения",
        "ГЛАВА 2. ПРОЕКТИРОВАНИЕ",
        "ГЛАВА 3. РЕАЛИЗАЦИЯ (MVP)",
        "ГЛАВА 4. ТЕСТИРОВАНИЕ",
        "ГЛАВА 5. ВВОД В ДЕЙСТВИЕ",
        "ГЛАВА 6. ЭКСПЛУАТАЦИЯ И СОПРОВОЖДЕНИЕ",
        "СПИСОК ИСТОЧНИКОВ",
        "ПРИЛОЖЕНИЕ А. Ссылка на репозиторий",
    ]
    for it in items:
        add_para(doc, it, align="left", first_line=False, space_after=4)
    doc.add_page_break()


def chapter1(doc: Document):
    add_heading_custom(doc, "Глава 1. Формирование требований к программному продукту (ПП)")

    add_sub(doc, "1.1. Введение")
    add_sub(doc, "1.1.1. Назначение")
    add_para(
        doc,
        "Разрабатываемая система OA Source Finder предназначена для автоматизированного подбора научных публикаций открытого доступа (Open Access) по теме исследования. "
        "По текстовому запросу на русском или английском языке система возвращает близкие направления рубрикатора ACM CCS, не более десяти открытых статей со ссылкой на полный текст и пометкой сигнала релевантности (аннотация / полный текст), а также статистику числа близких работ за горизонты 3, 5, 10 и 15 лет.",
    )
    add_para(
        doc,
        "Система не пишет литературный обзор и не оценивает научную новизну статьи. Она сокращает путь до короткого списка источников, который исследователь уже читает самостоятельно.",
    )

    add_sub(doc, "1.1.2. Сфера применения")
    add_para(
        doc,
        "Прототип ориентирован на студентов и исследователей, готовящих обзор литературы к курсовой, ВКР или научной статье и нуждающихся в быстром отборе открытых PDF/HTML без ручного обхода нескольких поисковых сервисов. "
        "Система применима в учебной и исследовательской практике вузов, где важны легальный доступ к полному тексту и объяснимость выдачи.",
    )

    add_sub(doc, "1.1.3. Определения и сокращения")
    terms = [
        ("OA (Open Access)", "открытый доступ к полному тексту публикации без подписки."),
        ("ACM CCS", "Computing Classification System — иерархический рубрикатор направлений информатики."),
        ("Эмбеддинг", "векторное представление текста для семантического сравнения."),
        ("Chroma", "локальное векторное хранилище фрагментов текста."),
        ("BM25", "лексическая модель ранжирования по совпадению терминов."),
        ("Hybrid ranking", "комбинация плотного (dense) и лексического (BM25) сигналов при отборе кандидатов."),
        ("FR / NFR", "функциональные / нефункциональные требования."),
        ("MVP", "минимально жизнеспособный продукт — реализуемый прототип с ключевым сценарием."),
        ("REST API", "программный интерфейс по HTTP с ресурсами и JSON-ответами."),
        ("SQLite", "встраиваемая реляционная СУБД для метаданных публикаций."),
    ]
    for name, desc in terms:
        add_bullet(doc, f" — {desc}", bold_prefix=name)

    add_sub(doc, "1.1.4. Ссылки")
    add_bullet(doc, "ГОСТ 34.602–89. Техническое задание на создание автоматизированной системы.")
    add_bullet(doc, "ISO/IEC 25010:2011. Модели качества систем и программных продуктов.")
    add_bullet(doc, "ISO/IEC 29148. Systems and software engineering — Life cycle processes — Requirements engineering.")
    add_bullet(doc, "Документация FastAPI, ChromaDB, sentence-transformers; API arXiv, OpenAlex, Semantic Scholar, КиберЛенинка.")

    add_sub(doc, "1.1.5. Краткий обзор")
    add_para(
        doc,
        "Результат проекта — локальный веб-прототип: браузерный интерфейс и сервер FastAPI на одном хосте. "
        "Корпус наполняется из внешних OA-источников с фильтром is_oa и непустым url_oa; тексты режутся на фрагменты, кодируются моделью paraphrase-multilingual-MiniLM-L12-v2 и индексируются в Chroma. "
        "Исходный код публикуется в репозитории GitHub с инструкцией запуска.",
    )

    add_sub(doc, "1.2. Общие сведения")
    add_sub(doc, "1.2.1. Цель разработки")
    add_para(
        doc,
        "Цель — сократить время подбора релевантных открытых научных источников за счёт прототипа информационной системы с семантическим и гибридным поиском по локальному корпусу.",
    )
    add_para(doc, "Задачи:", first_line=False)
    for t in (
        "сформулировать и зафиксировать требования к системе;",
        "спроектировать архитектуру, модель данных и ключевые UML-схемы;",
        "реализовать MVP (поиск, CCS, статистика, ingest);",
        "провести модульное, интеграционное и дымовое тестирование;",
        "описать ввод в действие и опубликовать код на GitHub.",
    ):
        add_bullet(doc, t)

    add_sub(doc, "1.3. Системные требования")
    add_sub(doc, "1.3.1. Аппаратные требования")
    add_para(doc, "Минимальная конфигурация рабочей станции разработчика/пользователя прототипа:", first_line=False)
    add_bullet(doc, "CPU: двухъядерный, от 2 ГГц;")
    add_bullet(doc, "RAM: не менее 8 ГБ (рекомендуется 16 ГБ при работе с sentence-transformers);")
    add_bullet(doc, "свободное место на диске: от 2 ГБ (модель эмбеддингов, SQLite, Chroma, PDF-кэш);")
    add_bullet(doc, "доступ в Интернет для первичной загрузки модели и обращения к OA API.")

    add_sub(doc, "1.3.2. Зависимости")
    add_para(
        doc,
        "Сервер: Python 3.10+, FastAPI, Uvicorn, Pydantic v2, httpx, sentence-transformers, ChromaDB, PyMuPDF, BeautifulSoup4. "
        "Клиент: статические HTML/CSS/JS без отдельной сборки npm.",
    )

    add_sub(doc, "1.4. Функциональные требования")
    frs = [
        (
            "FR-1. Приём темы без выбора языка",
            "Система должна принимать текстовый запрос на русском или английском языке и не требовать явного указания языка поиска. "
            "Критерий приёмки: запросы на RU и EN обрабатываются одним и тем же эндпоинтом GET /search.",
        ),
        (
            "FR-2. Направления ACM CCS",
            "По запросу система должна возвращать близкие узлы рубрикатора CCS и смежные темы (соседи по дереву) с примером статьи из корпуса при наличии. "
            "Критерий: в ответе /search есть блок направлений, отличный от списка топ-10 статей.",
        ),
        (
            "FR-3. Топ-10 OA-публикаций",
            "Система должна возвращать не более десяти публикаций; у каждой есть адрес открытого текста (url_oa), год, источник и статус релевантности. "
            "Критерий: длина списка ≤ 10; записи без url_oa в выдачу не попадают.",
        ),
        (
            "FR-4. Сигнал аннотация / полный текст",
            "Для строк топ-10 система должна помечать, опирается ли совпадение в основном на аннотацию или подтверждается фрагментами тела. "
            "Критерий: в карточке результата отображается уровень сигнала (высокий / средний / низкий).",
        ),
        (
            "FR-5. Статистика по горизонтам",
            "Система должна считать число близких работ корпуса для окон 3, 5, 10 и 15 лет и отдавать погодовую раскладку. "
            "Критерий: GET /stats?q= возвращает четыре агрегата и ряд по годам.",
        ),
        (
            "FR-6. Пополнение корпуса из OA-источников",
            "Система должна уметь загружать метаданные и полный текст из arXiv, OpenAlex, Semantic Scholar и КиберЛенинки, отбрасывая записи без открытого адреса. "
            "Критерий: POST /ingest/from-sources с выбранными источниками увеличивает счётчик papers в /health либо возвращает отчёт по отфильтрованным записям.",
        ),
        (
            "FR-7. OA-фильтр при ручном ingest",
            "Приём карточки через POST /ingest допускается только при is_oa=true и непустом url_oa. "
            "Критерий: иначе HTTP 400.",
        ),
        (
            "FR-8. Гибридный отбор кандидатов",
            "Ранжирование топ-10 должно учитывать комбинацию dense-сходства по аннотации и лексического BM25 с отсечением документов, не покрывающих смысловые термины запроса. "
            "Критерий: модульные тесты content_terms / paper_covers_terms проходят; регрессия ложных тем (например, «госпитализация» на запрос о семантическом поиске) отсекается.",
        ),
        (
            "FR-9. Служебное состояние корпуса",
            "Система должна предоставлять GET /health с числом papers, chunks, with_fulltext и указанием search_backend (chroma или запасной режим).",
        ),
    ]
    for title, body in frs:
        add_para(doc, title, bold=True, first_line=False, space_after=4)
        add_para(doc, body)

    add_sub(doc, "1.5. Нефункциональные требования")
    nfrs = [
        (
            "NFR-1. Локальный запуск",
            "Прототип должен запускаться на одном компьютере без обязательной облачной инфраструктуры. Базовый сценарий не требует платного API-ключа.",
        ),
        (
            "NFR-2. Масштаб корпуса",
            "Целевой объём для учебного прототипа — сотни и первые тысячи статей, а не полный индекс arXiv.",
        ),
        (
            "NFR-3. Объяснимость",
            "Рубрика CCS, ранг статьи и сигнал аннотация/тело не должны смешиваться в одно непрозрачное число на UI.",
        ),
        (
            "NFR-4. Время отклика поиска",
            "На локальном корпусе порядка сотен статей поиск по уже загруженному индексу должен укладываться в единицы–десятки секунд на типичной рабочей станции (без учёта холодного старта модели).",
        ),
        (
            "NFR-5. Совместимость клиента",
            "Веб-интерфейс должен корректно открываться в современных десктопных браузерах (Chrome, Edge, Firefox, Яндекс.Браузер).",
        ),
        (
            "NFR-6. Воспроизводимость",
            "Сборка и запуск должны описываться README репозитория: создание venv, установка requirements.txt, команда uvicorn.",
        ),
    ]
    for title, body in nfrs:
        add_para(doc, title, bold=True, first_line=False, space_after=4)
        add_para(doc, body)

    add_sub(doc, "1.6. Технические требования")
    add_para(
        doc,
        "Архитектура: клиент-сервер. Клиент — статический Web UI; сервер — FastAPI-приложение, совмещающее REST API и раздачу фронтенда. "
        "Хранение: SQLite (метаданные Paper в JSON payload), Chroma (векторы фрагментов), файловый кэш PDF. "
        "Модель эмбеддингов: paraphrase-multilingual-MiniLM-L12-v2. Порт по умолчанию: 8080.",
    )

    add_sub(doc, "1.7. Взаимодействие")
    add_sub(doc, "1.7.1. С пользователем")
    add_para(
        doc,
        "Пользователь вводит тему, при необходимости отмечает источники и инициирует загрузку, затем запускает поиск. "
        "На экране отображаются направления CCS, таблица топ-10 и гистограмма динамики по годам.",
    )
    add_sub(doc, "1.7.2. Внутри системы и с внешними сервисами")
    add_para(
        doc,
        "Браузер обращается к API по HTTP. Сервер ходит во внешние OA API по HTTPS, пишет/читает SQLite и Chroma, отдаёт JSON и статику UI.",
    )

    add_sub(doc, "1.8. Ограничения и допущения")
    add_bullet(doc, "В корпус попадают только записи с открытым доступом и непустым url_oa.")
    add_bullet(doc, "Мобильный UI и адаптивная вёрстка под смартфоны не являются обязательными.")
    add_bullet(doc, "Система не генерирует текст обзора и не заменяет экспертизу читателя.")
    add_bullet(doc, "Синхронная загрузка больших пачек PDF может быть долгой; отдельная очередь задач в MVP не заложена.")
    add_bullet(doc, "Допущение: у пользователя есть Интернет и современный браузер; Python 3 установлен локально.")
    doc.add_page_break()


def chapter2(doc: Document):
    add_heading_custom(doc, "Глава 2. Проектирование")
    add_para(
        doc,
        "Глава фиксирует проектные решения прототипа: варианты использования, компонентную архитектуру, логическую и физическую модель данных, сценарий поиска и схему развёртывания на одном хосте.",
    )

    add_sub(doc, "2.1. Диаграмма вариантов использования")
    add_para(
        doc,
        "Основной актёр — исследователь. Система взаимодействует с внешними OA API и локальным хранилищем. Ключевые прецеденты: поиск по теме, просмотр топ-10, просмотр CCS, статистика, пополнение корпуса, проверка /health.",
    )
    add_figure(doc, ASSETS / "usecase.png", "Рисунок 2.1 — Диаграмма вариантов использования")

    add_sub(doc, "2.2. Диаграмма компонентов")
    add_para(
        doc,
        "Клиент (WebClient) использует HTTP API шлюза. Сервер разделяет ingest, search, stats, чанкинг, эмбеддинги, CCS-матчер, коннекторы OA, метаданные и векторный индекс. "
        "Два векторных контура разделены: узлы CCS отвечают на вопрос «какие рубрики близки к теме», фрагменты статей — «какие публикации близки по тексту».",
    )
    add_figure(doc, ASSETS / "components.png", "Рисунок 2.2 — Диаграмма компонентов")

    add_sub(doc, "2.3. Модель данных и схема БД")
    add_para(
        doc,
        "Логические сущности: Paper (публикация), Chunk (фрагмент аннотации или тела), CCSNode (узел рубрикатора). "
        "В SQLite карточки Paper хранятся как JSON в таблице papers; состояние фонового обхода — в crawl_meta и crawl_progress. Векторы фрагментов — в Chroma.",
    )
    add_figure(doc, ASSETS / "er_model.png", "Рисунок 2.3 — Логическая модель и таблицы SQLite")

    add_sub(doc, "2.4. Последовательность поиска")
    add_para(
        doc,
        "Запрос проходит путь: эмбеддинг → отбор кандидатов (dense pool + BM25) → term gate по смысловым словам → сортировка гибридным скором → топ-10 → дорасчёт сигнала по фрагментам тела → ответ с направлениями CCS.",
    )
    add_figure(doc, ASSETS / "sequence_search.png", "Рисунок 2.4 — Последовательность поиска")

    add_sub(doc, "2.5. Диаграмма развёртывания")
    add_para(
        doc,
        "Прототип разворачивается на одном компьютере: браузер ↔ ApplicationServer :8080 ↔ SQLite/Chroma/файлы; исходящие HTTPS-вызовы к внешним OA API.",
    )
    add_figure(doc, ASSETS / "deployment.png", "Рисунок 2.5 — Диаграмма развёртывания")

    add_sub(doc, "2.6. Выводы по главе")
    add_para(
        doc,
        "Спроектированы границы системы, разделение клиент/сервер, модель данных и локальное развёртывание. Решения согласованы с требованиями главы 1 и достаточны для реализации MVP.",
    )
    doc.add_page_break()


def chapter3(doc: Document):
    add_heading_custom(doc, "Глава 3. Реализация (MVP)")
    add_para(
        doc,
        "MVP реализован в каталоге prototype/: сервер FastAPI (Python) и статический фронтенд. Ниже описаны ключевые модули и пользовательский сценарий.",
    )

    add_sub(doc, "3.1. Структура проекта")
    add_para(doc, "Основные каталоги:", first_line=False)
    add_bullet(doc, "prototype/backend/app/ — API, store, embeddings, connectors, ingest, persistence;")
    add_bullet(doc, "prototype/frontend/ — index.html, app.js, styles.css;")
    add_bullet(doc, "prototype/backend/tests/ — модульные тесты ранжирования и обхода;")
    add_bullet(doc, "prototype/experiment/ — материалы оценки выдачи;")
    add_bullet(doc, "docs/diagrams/ — исходники PlantUML архитектуры.")

    add_sub(doc, "3.2. Серверное API")
    add_para(doc, "Основные конечные точки:", first_line=False)
    add_table(
        doc,
        ["Метод", "Путь", "Назначение"],
        [
            ["GET", "/", "UI (index.html)"],
            ["GET", "/health", "Состояние корпуса и backend поиска"],
            ["GET", "/search?q=", "CCS + топ-10"],
            ["GET", "/stats?q=", "Окна 3/5/10/15 и по годам"],
            ["POST", "/ingest/from-sources", "Догрузка из выбранных OA-источников"],
            ["POST", "/ingest", "Ручной приём Paper (только OA)"],
            ["GET", "/ccs", "Служебный просмотр узлов CCS"],
        ],
    )

    add_sub(doc, "3.3. Ранжирование")
    add_para(
        doc,
        "В реализованной версии отбор топ-10 использует гибридный скор по аннотации: линейная комбинация dense-сходства и BM25 (веса порядка 0.65 / 0.35), расширение пула кандидатов и отсечение статей, в заголовке/аннотации которых нет смысловых терминов запроса. "
        "После формирования десятки для каждой строки досчитывается сигнал по лучшему фрагменту тела.",
    )

    add_sub(doc, "3.4. Пользовательский интерфейс")
    add_para(
        doc,
        "Экран содержит: поле темы; чекбоксы источников (arXiv, OpenAlex, Semantic Scholar, КиберЛенинка); статус загрузки; блок близких направлений CCS и смежных тем; панель динамики публикаций с переключателем горизонта; таблицу топ-10 с годом, источником, сигналом и ссылкой на OA.",
    )
    ui = ASSETS / "ui_main.png"
    if ui.is_file():
        add_figure(doc, ui, "Рисунок 3.1 — Главный экран MVP")
    else:
        add_para(
            doc,
            "Скриншот главного экрана прикладывается при демонстрации (UI: http://127.0.0.1:8080/). В репозитории интерфейс доступен в prototype/frontend/.",
            italic=True,
        )

    add_sub(doc, "3.5. Коннекторы и ingest")
    add_para(
        doc,
        "Для каждого источника реализован коннектор, возвращающий список Paper. Пайплайн ingest: OA-фильтр → загрузка PDF/HTML → извлечение текста → чанкинг → эмбеддинги → запись в store/Chroma → метки CCS по сходству аннотации с описаниями узлов. Повторные публикации не создают вторую карточку.",
    )

    add_sub(doc, "3.6. Выводы по главе")
    add_para(
        doc,
        "MVP закрывает ключевые FR: поиск RU/EN, CCS, топ-10 со сигналом, статистика, пополнение корпуса и служебный /health. Реализация соответствует проектным схемам главы 2.",
    )
    doc.add_page_break()


def chapter4(doc: Document):
    add_heading_custom(doc, "Глава 4. Тестирование")
    add_para(
        doc,
        "Тестирование выполнено в соответствии с видами, рассмотренными на семинаре: модульное, интеграционное, дымовое (smoke) и формализация тест-кейсов. "
        "Нагрузочное и A/B-тестирование для учебного прототипа не проводились и отмечены как возможное развитие.",
    )

    add_sub(doc, "4.1. Модульное тестирование (unit)")
    add_para(
        doc,
        "Файл prototype/backend/tests/test_search_rank.py проверяет извлечение смысловых терминов (content_terms), покрытие терминов заголовком/аннотацией (paper_covers_terms) и регрессии ложных срабатываний (семантический сдвиг в медиа; статья о «госпитализации» на запрос о семантическом поиске).",
    )
    add_para(doc, "Запуск:", first_line=False)
    add_para(doc, "python -m unittest tests.test_search_rank", align="left", first_line=False, italic=True)

    add_sub(doc, "4.2. Интеграционное тестирование")
    add_para(
        doc,
        "Проверяется взаимодействие API и хранилища: после старта приложения GET /health возвращает status=ok и согласованные счётчики; GET /search?q=… на непустом корпусе отдаёт JSON с полями направлений и списка статей; отказ POST /ingest без url_oa даёт HTTP 400.",
    )

    add_sub(doc, "4.3. Смоук-тестирование")
    add_para(doc, "Минимальный сценарий готовности сборки:", first_line=False)
    add_bullet(doc, "поднимается uvicorn на 127.0.0.1:8080;")
    add_bullet(doc, "открывается UI по адресу / ;")
    add_bullet(doc, "/health отвечает без ошибки;")
    add_bullet(doc, "выполняется один поисковый запрос из интерфейса или через /search.")

    add_sub(doc, "4.4. Тест-кейсы")
    add_table(
        doc,
        ["ID", "Шаги", "Ожидаемый результат"],
        [
            [
                "TC-01",
                "Запустить сервер, открыть /health",
                "JSON status=ok, поля papers/chunks/search_backend",
            ],
            [
                "TC-02",
                "GET /search?q=semantic retrieval",
                "До 10 статей; при наличии корпуса — непустой список или корректная пустая выдача",
            ],
            [
                "TC-03",
                "GET /stats?q=semantic retrieval",
                "Есть агрегаты по окнам 3/5/10/15",
            ],
            [
                "TC-04",
                "POST /ingest с is_oa=false",
                "HTTP 400, статья не принята",
            ],
            [
                "TC-05",
                "unittest ContentTermTests",
                "Все ассерты зелёные",
            ],
            [
                "TC-06",
                "Поиск «семантический поиск…» при наличии шумной статьи о госпитализации",
                "Шумная статья не проходит term gate / не доминирует топ-10",
            ],
        ],
    )

    add_sub(doc, "4.5. Виды тестирования вне текущего объёма")
    add_para(
        doc,
        "Стресс- и нагрузочное тестирование, а также A/B-сравнение интерфейсов не выполнялись: прототип рассчитан на локальный учебный стенд. При развитии системы целесообразно добавить профилирование времени /search и автоматический smoke в CI.",
    )
    doc.add_page_break()


def chapter5(doc: Document, github_url: str):
    add_heading_custom(doc, "Глава 5. Ввод в действие")
    add_para(
        doc,
        "Согласно семинару по доставке и развёртыванию, для прототипа выбран вариант «репозиторий исходников + локальный запуск». Контейнеризация (Docker) в текущей версии не обязательна и может быть добавлена позднее.",
    )

    add_sub(doc, "5.1. Подготовка к запуску")
    add_bullet(doc, "ОС: Windows 10/11, Linux или macOS;")
    add_bullet(doc, "установленный Python 3.10+;")
    add_bullet(doc, "Git;")
    add_bullet(doc, "доступ в Интернет (модель эмбеддингов и OA API).")

    add_sub(doc, "5.2. Сценарий установки и запуска")
    add_para(doc, "1. Клонировать репозиторий:", first_line=False)
    add_para(doc, f"git clone {github_url}", align="left", first_line=False, italic=True)
    add_para(doc, "2. Перейти в backend и создать виртуальное окружение:", first_line=False)
    add_para(doc, "cd oa-source-finder/prototype/backend", align="left", first_line=False, italic=True)
    add_para(doc, "python -m venv .venv", align="left", first_line=False, italic=True)
    add_para(doc, "3. Активировать окружение и установить зависимости:", first_line=False)
    add_para(doc, ".\\.venv\\Scripts\\Activate.ps1   # Windows PowerShell", align="left", first_line=False, italic=True)
    add_para(doc, "python -m pip install -r requirements.txt", align="left", first_line=False, italic=True)
    add_para(doc, "4. Запустить сервер:", first_line=False)
    add_para(
        doc,
        "python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8080",
        align="left",
        first_line=False,
        italic=True,
    )
    add_para(doc, "5. Открыть в браузере: http://127.0.0.1:8080/", first_line=False)

    add_sub(doc, "5.3. Архитектура запуска")
    add_para(
        doc,
        "Один процесс Uvicorn обслуживает REST API и статику UI. Рядом на диске: store.sqlite3, каталог Chroma, кэш PDF и кэш модели. Браузер работает только с localhost:8080; внешние вызовы выполняет сервер.",
    )
    add_figure(doc, ASSETS / "deployment.png", "Рисунок 5.1 — Схема запуска (см. также рис. 2.5)", width_cm=14)

    add_sub(doc, "5.4. Обновление приложения")
    add_para(
        doc,
        "Обновление исходников: git pull в клоне репозитория, при необходимости повторный pip install -r requirements.txt, перезапуск uvicorn. Данные корпуса (SQLite/Chroma) сохраняются локально и не затираются обновлением кода, если пути данных не менялись.",
    )

    add_sub(doc, "5.5. Публикация исходного кода")
    add_para(
        doc,
        f"Актуальный код прототипа опубликован в публичном репозитории: {github_url}. "
        "В README приведены команды быстрого старта. Тяжёлые артефакты (PDF-кэш, локальная БД, каталог Chroma) в git не включаются.",
    )
    doc.add_page_break()


def chapter6(doc: Document):
    add_heading_custom(doc, "Глава 6. Эксплуатация и сопровождение")

    add_sub(doc, "6.1. Пользователи и сценарии")
    add_para(
        doc,
        "Основной пользователь — студент/исследователь. Типовой сценарий: сформулировать тему → при необходимости догрузить OA-источники → получить топ-10 и CCS → открыть полные тексты по ссылкам → при необходимости сузить или переформулировать запрос.",
    )

    add_sub(doc, "6.2. Сопровождение данных")
    add_bullet(doc, "Резервное копирование: файл SQLite и каталог Chroma;")
    add_bullet(doc, "очистка PDF-кэша при нехватке места;")
    add_bullet(doc, "контроль /health после обновлений модели или кода ранжирования.")

    add_sub(doc, "6.3. Известные ограничения прототипа")
    add_bullet(doc, "Синхронный ingest больших пачек может занимать длительное время;")
    add_bullet(doc, "качество выдачи зависит от состава локального корпуса;")
    add_bullet(doc, "нет многопользовательской авторизации и ролей;")
    add_bullet(doc, "нет промышленного CI/CD и контейнерной поставки в текущей версии.")

    add_sub(doc, "6.4. Направления развития")
    add_bullet(doc, "фоновая очередь загрузки и прогресс в UI;")
    add_bullet(doc, "Docker Compose для воспроизводимого стенда;")
    add_bullet(doc, "расширение набора метрик качества (Precision@10, nDCG@10) в автоматическом прогоне;")
    add_bullet(doc, "улучшение гибридных весов и языковых фильтров.")

    add_sub(doc, "6.5. Заключение")
    add_para(
        doc,
        "В рамках курсового проекта по дисциплине ОНИТ сформулированы требования к системе подбора OA-источников, выполнено проектирование (UML и модель данных), реализован MVP, проведены unit/integration/smoke проверки, описан ввод в действие через публичный GitHub-репозиторий и локальный запуск. "
        "Полученный прототип может использоваться как основа для дальнейшей работы в рамках ВКР.",
    )
    doc.add_page_break()


def references(doc: Document, github_url: str):
    add_heading_custom(doc, "Список источников")
    refs = [
        "ГОСТ 34.602–89. Техническое задание на создание автоматизированной системы.",
        "ISO/IEC 25010:2011. Systems and software Quality Requirements and Evaluation (SQuaRE).",
        "ISO/IEC 29148:2018. Systems and software engineering — Life cycle processes — Requirements engineering.",
        "FastAPI Documentation. https://fastapi.tiangolo.com/",
        "Chroma Documentation. https://docs.trychroma.com/",
        "Reimers N., Gurevych I. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.",
        "arXiv API. https://info.arxiv.org/help/api/",
        "OpenAlex API. https://docs.openalex.org/",
        "Semantic Scholar API. https://www.semanticscholar.org/product/api",
        f"Исходный код прототипа OA Source Finder. {github_url}",
    ]
    for i, r in enumerate(refs, 1):
        add_para(doc, f"{i}. {r}", align="left", first_line=False, space_after=4)

    doc.add_page_break()
    add_heading_custom(doc, "Приложение А. Ссылка на репозиторий")
    add_para(
        doc,
        f"Публичный репозиторий проекта: {github_url}",
        first_line=False,
    )
    add_para(
        doc,
        "Каталог запускаемого прототипа: /prototype. Инструкция по установке приведена в prototype/README.md и в главе 5 настоящего отчёта.",
        first_line=False,
    )


def build(github_url: str = GITHUB_URL) -> Path:
    doc = Document()
    setup_page(doc)
    title_page(doc)
    toc_page(doc)
    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc, github_url)
    chapter6(doc)
    references(doc, github_url)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    url = GITHUB_URL
    meta = ROOT / "github_url.txt"
    if meta.is_file():
        url = meta.read_text(encoding="utf-8").strip() or url
    path = build(url)
    print(path)
