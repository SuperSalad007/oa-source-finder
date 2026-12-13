"""Generate simple UML-style diagrams for the ONIT coursework report (PIL)."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)


def _font(size: int = 16) -> ImageFont.ImageFont:
    for name in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
    ):
        p = Path(name)
        if p.is_file():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _box(draw: ImageDraw.ImageDraw, xy, text, font, fill="#FFFFFF", outline="#1a1a1a", radius=8):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=2)
    lines = text.split("\n")
    line_heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])
    total_h = sum(line_heights) + max(0, len(lines) - 1) * 4
    ty = y0 + (y1 - y0 - total_h) / 2
    for line, tw, th in zip(lines, widths, line_heights):
        tx = x0 + (x1 - x0 - tw) / 2
        draw.text((tx, ty), line, fill="#111111", font=font)
        ty += th + 4


def _arrow(draw: ImageDraw.ImageDraw, a, b, label: str = "", font=None):
    _line(draw, a, b)
    x0, y0 = a
    x1, y1 = b
    ang = math.atan2(y1 - y0, x1 - x0)
    size = 9
    p1 = (x1 - size * math.cos(ang - 0.4), y1 - size * math.sin(ang - 0.4))
    p2 = (x1 - size * math.cos(ang + 0.4), y1 - size * math.sin(ang + 0.4))
    draw.polygon([b, p1, p2], fill="#333333")
    if label and font is not None:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        draw.text((mx - 20, my - 18), label, fill="#555555", font=font)


def _ellipse(draw: ImageDraw.ImageDraw, xy, text, font, fill="#E8F1FF", outline="#1a1a1a"):
    draw.ellipse(xy, fill=fill, outline=outline, width=2)
    x0, y0, x1, y1 = xy
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + max(0, len(lines) - 1) * 3
    ty = y0 + (y1 - y0 - total_h) / 2
    for line, tw, th in zip(lines, widths, heights):
        draw.text((x0 + (x1 - x0 - tw) / 2, ty), line, fill="#111111", font=font)
        ty += th + 3


def _line(draw: ImageDraw.ImageDraw, a, b):
    draw.line([a, b], fill="#333333", width=2)


def make_usecase() -> Path:
    w, h = 1100, 700
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(22)
    f = _font(15)
    small = _font(13)

    draw.text((30, 20), "Диаграмма вариантов использования — OA Source Finder", fill="#111", font=title_f)

    # system boundary
    draw.rounded_rectangle((280, 70, 820, 640), radius=12, outline="#555555", width=2)
    draw.text((400, 85), "OA Source Finder", fill="#333", font=f)

    # actor left
    _ellipse(draw, (40, 280, 200, 420), "Исследователь", f)
    # actor right
    _ellipse(draw, (900, 160, 1060, 280), "OA API\n(arXiv и др.)", small)
    _ellipse(draw, (900, 420, 1060, 540), "Хранилище\nSQLite/Chroma", small)

    cases = [
        (360, 140, 740, 190, "UC1. Поиск по теме (RU/EN)"),
        (360, 210, 740, 260, "UC2. Просмотр топ-10 OA-статей"),
        (360, 280, 740, 330, "UC3. Просмотр направлений CCS"),
        (360, 350, 740, 400, "UC4. Статистика по годам"),
        (360, 420, 740, 470, "UC5. Пополнение корпуса"),
        (360, 490, 740, 540, "UC6. Проверка состояния (/health)"),
    ]
    for box in cases:
        _box(draw, box[:4], box[4], f, fill="#F7FBFF")

    # associations from researcher
    for y in (165, 235, 305, 375, 445, 515):
        _line(draw, (200, 350), (360, y))

    # system to external
    _line(draw, (740, 445), (900, 220))
    _line(draw, (740, 515), (900, 480))
    draw.text((760, 200), "HTTPS", fill="#555", font=small)
    draw.text((760, 500), "R/W", fill="#555", font=small)

    path = OUT / "usecase.png"
    img.save(path)
    return path


def make_er() -> Path:
    w, h = 1100, 720
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(22)
    f = _font(14)
    small = _font(12)

    draw.text((30, 20), "Логическая модель данных и физические таблицы SQLite", fill="#111", font=title_f)

    entities = [
        (
            40,
            80,
            360,
            320,
            "Paper (публикация)",
            [
                "id, title, abstract",
                "authors, year, doi",
                "url_oa, source, external_id",
                "language, is_oa",
                "ccs_labels, fulltext/path",
            ],
        ),
        (
            400,
            80,
            720,
            280,
            "Chunk (фрагмент)",
            [
                "id, paper_id",
                "kind: abstract | body",
                "ordinal, text",
                "embedding → Chroma",
            ],
        ),
        (
            760,
            80,
            1060,
            280,
            "CCSNode (рубрика)",
            [
                "code, name",
                "description",
                "parent_code",
                "embedding (отдельно)",
            ],
        ),
        (
            40,
            380,
            360,
            560,
            "SQLite: papers",
            ["id TEXT PK", "payload TEXT (JSON Paper)"],
        ),
        (
            400,
            380,
            720,
            560,
            "SQLite: crawl_progress",
            [
                "year, source (PK)",
                "cursor, status",
                "new_count, skipped_count",
                "updated_at, …",
            ],
        ),
        (
            760,
            380,
            1060,
            520,
            "SQLite: crawl_meta",
            ["key TEXT PK", "value TEXT"],
        ),
    ]

    for x0, y0, x1, y1, title, lines in entities:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=10, fill="#FFFFFF", outline="#222", width=2)
        draw.rectangle((x0, y0, x1, y0 + 36), fill="#E8F1FF", outline="#222")
        draw.text((x0 + 12, y0 + 8), title, fill="#111", font=f)
        yy = y0 + 48
        for line in lines:
            draw.text((x0 + 12, yy), "• " + line, fill="#222", font=small)
            yy += 22

    # relations
    _line(draw, (360, 180), (400, 180))
    draw.text((365, 155), "1:N", fill="#333", font=small)
    _line(draw, (720, 160), (760, 160))
    draw.text((725, 135), "N:M\nметок", fill="#333", font=small)

    draw.text(
        (40, 600),
        "Векторы фрагментов хранятся в Chroma (коллекция paper_chunks), карточки Paper — в SQLite как JSON payload.",
        fill="#333",
        font=small,
    )
    draw.text(
        (40, 630),
        "Дедупликация: id / DOI / (source+external_id) / нормализованные title+year.",
        fill="#333",
        font=small,
    )

    path = OUT / "er_model.png"
    img.save(path)
    return path


def make_sequence_search() -> Path:
    w, h = 1000, 620
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(20)
    f = _font(13)
    small = _font(12)

    draw.text((30, 20), "Диаграмма последовательности: поиск по теме", fill="#111", font=title_f)

    actors = [("Браузер", 120), ("API", 360), ("Search", 560), ("Chroma/\nStore", 800)]
    for name, x in actors:
        draw.rounded_rectangle((x - 60, 70, x + 60, 120), radius=6, outline="#222", fill="#F7FBFF")
        draw.multiline_text((x - 40, 80), name, fill="#111", font=f, align="center")
        draw.line([(x, 120), (x, 580)], fill="#AAAAAA", width=1)

    steps = [
        (150, "1. GET /search?q=", 120, 360),
        (210, "2. эмбеддинг запроса + CCS", 360, 560),
        (270, "3. pool dense+BM25, term gate", 560, 800),
        (330, "4. кандидаты / скоры", 800, 560),
        (390, "5. топ-10 + сигнал body", 560, 360),
        (450, "6. JSON: directions, papers, …", 360, 120),
        (510, "7. отрисовка таблицы и CCS", 120, 120),
    ]
    for y, label, x0, x1 in steps:
        draw.line([(x0, y), (x1, y)], fill="#333", width=2)
        # arrow head
        if x1 > x0:
            draw.polygon([(x1, y), (x1 - 8, y - 5), (x1 - 8, y + 5)], fill="#333")
        else:
            draw.polygon([(x1, y), (x1 + 8, y - 5), (x1 + 8, y + 5)], fill="#333")
        mid = (x0 + x1) / 2
        draw.text((mid - 80, y - 22), label, fill="#111", font=small)

    path = OUT / "sequence_search.png"
    img.save(path)
    return path


def make_components() -> Path:
    """Component diagram in the same flat style as the other coursework figures."""
    w, h = 1200, 780
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(22)
    f = _font(14)
    small = _font(12)

    draw.text((30, 18), "Диаграмма компонентов — OA Source Finder", fill="#111", font=title_f)

    # Client package
    draw.rounded_rectangle((40, 70, 280, 280), radius=12, outline="#555555", width=2)
    draw.text((100, 82), "Клиент", fill="#333", font=f)
    _box(draw, (70, 120, 250, 190), "WebClient", f, fill="#F7FBFF")
    draw.text((80, 210), "UI: поиск, CCS,", fill="#555", font=small)
    draw.text((80, 230), "топ-10, статистика", fill="#555", font=small)

    # Server package
    draw.rounded_rectangle((320, 70, 1160, 720), radius=12, outline="#555555", width=2)
    draw.text((520, 82), "Сервер приложения (FastAPI)", fill="#333", font=f)

    # API gateway
    _box(draw, (480, 120, 720, 175), "ApiGateway", f, fill="#E8F1FF")

    # Core services row
    services = [
        (360, 220, 520, 275, "IngestService"),
        (550, 220, 710, 275, "SearchService"),
        (740, 220, 900, 275, "StatsService"),
    ]
    for box in services:
        _box(draw, box[:4], box[4], f, fill="#F7FBFF")

    # Support components
    support = [
        (360, 340, 540, 400, "OAConnectors"),
        (560, 340, 740, 400, "ChunkingService"),
        (760, 340, 960, 400, "EmbeddingService"),
        (980, 340, 1140, 400, "CcsMatcher"),
        (420, 460, 640, 520, "MetadataStore\n(SQLite)"),
        (700, 460, 960, 520, "VectorIndex\n(Chroma)"),
    ]
    for box in support:
        _box(draw, box[:4], box[4], small, fill="#FFFFFF")

    # Notes under connectors / stores
    draw.text((360, 545), "arXiv · OpenAlex · S2 · КиберЛенинка", fill="#555", font=small)
    draw.text((420, 560), "Paper / Chunk / CCSNode", fill="#555", font=small)
    draw.text((700, 560), "индекс CCS + индекс чанков", fill="#555", font=small)

    # Connections (simplified, readable)
    _arrow(draw, (250, 155), (480, 148), "HTTP API", small)
    _arrow(draw, (600, 175), (440, 220), "", small)
    _arrow(draw, (600, 175), (630, 220), "", small)
    _arrow(draw, (600, 175), (820, 220), "", small)

    _arrow(draw, (440, 275), (450, 340), "", small)
    _arrow(draw, (440, 275), (650, 340), "", small)
    _arrow(draw, (440, 275), (860, 340), "", small)
    _arrow(draw, (630, 275), (860, 340), "", small)
    _arrow(draw, (630, 275), (1060, 340), "", small)
    _arrow(draw, (630, 275), (530, 460), "", small)
    _arrow(draw, (630, 275), (830, 460), "", small)
    _arrow(draw, (820, 275), (530, 460), "", small)
    _arrow(draw, (450, 400), (530, 460), "", small)
    _arrow(draw, (650, 400), (830, 460), "", small)
    _arrow(draw, (860, 400), (830, 460), "", small)

    draw.text(
        (360, 620),
        "Два контура: CCS (рубрики темы) и чанки статей (ранг публикаций) не смешиваются в одной формуле.",
        fill="#333",
        font=small,
    )
    draw.text(
        (360, 650),
        "ApiGateway принимает /search, /stats, /ingest/* и делегирует сервисам.",
        fill="#333",
        font=small,
    )

    path = OUT / "components.png"
    img.save(path)
    return path


def make_deployment() -> Path:
    """Deployment diagram matching the coursework figure style."""
    w, h = 1200, 700
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(22)
    f = _font(14)
    small = _font(12)

    draw.text((30, 18), "Диаграмма развёртывания прототипа (локальный стенд)", fill="#111", font=title_f)

    # ClientPC
    draw.rounded_rectangle((40, 80, 320, 360), radius=12, outline="#555555", width=2, fill="#FFFFFF")
    draw.text((120, 95), "ClientPC", fill="#333", font=f)
    _box(draw, (70, 140, 290, 220), "WebBrowser", f, fill="#E8F1FF")
    _box(draw, (90, 250, 270, 320), "frontend\n(статика)", small, fill="#F7FBFF")

    # ApplicationServer
    draw.rounded_rectangle((380, 80, 820, 620), radius=12, outline="#555555", width=2, fill="#FFFFFF")
    draw.text((500, 95), "ApplicationServer", fill="#333", font=f)
    _box(draw, (420, 140, 780, 200), "Uvicorn (Python runtime)", f, fill="#E8F1FF")
    _box(draw, (440, 230, 620, 300), "app\n(FastAPI)", small, fill="#F7FBFF")
    _box(draw, (640, 230, 780, 300), "раздача\nfrontend /", small, fill="#F7FBFF")

    _box(draw, (440, 340, 620, 410), "corpus.sqlite\n(метаданные)", small, fill="#FFFFFF")
    _box(draw, (640, 340, 780, 410), "chroma/\n(векторы)", small, fill="#FFFFFF")
    _box(draw, (500, 450, 740, 520), "minilm-cache\n(Sentence-Transformers)", small, fill="#FFFFFF")

    draw.text((420, 545), "манифест app: ApiGateway, Ingest, Search,", fill="#555", font=small)
    draw.text((420, 565), "Stats, Chunking, Embedding, CCS, Connectors…", fill="#555", font=small)

    # External OA
    draw.rounded_rectangle((880, 80, 1160, 420), radius=12, outline="#555555", width=2, fill="#FFFFFF")
    draw.text((930, 95), "External OA APIs", fill="#333", font=f)
    apis = [
        (910, 140, 1130, 190, "arXiv API"),
        (910, 210, 1130, 260, "OpenAlex API"),
        (910, 280, 1130, 330, "Semantic Scholar"),
        (910, 350, 1130, 400, "КиберЛенинка"),
    ]
    for box in apis:
        _box(draw, box[:4], box[4], small, fill="#F7FBFF")

    _arrow(draw, (320, 180), (380, 170), "HTTP :8080", small)
    _arrow(draw, (820, 260), (880, 250), "HTTPS", small)

    draw.text(
        (40, 640),
        "Один хост: браузер ↔ Uvicorn :8080 ↔ SQLite/Chroma; исходящие HTTPS к OA-провайдерам.",
        fill="#333",
        font=small,
    )

    path = OUT / "deployment.png"
    img.save(path)
    return path


def make_launch_arch() -> Path:
    """Local launch architecture for chapter 5 (same visual style)."""
    w, h = 1100, 560
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    title_f = _font(22)
    f = _font(14)
    small = _font(12)

    draw.text((30, 18), "Архитектура запуска прототипа (локально)", fill="#111", font=title_f)

    # User / browser
    _ellipse(draw, (40, 160, 200, 300), "Пользователь\n/ браузер", small)
    _box(draw, (240, 180, 420, 280), "http://127.0.0.1:8080/", f, fill="#E8F1FF")

    # Uvicorn process
    draw.rounded_rectangle((460, 80, 860, 480), radius=12, outline="#555555", width=2)
    draw.text((560, 95), "Один процесс Uvicorn", fill="#333", font=f)
    _box(draw, (500, 140, 820, 210), "FastAPI app\nREST + раздача UI", f, fill="#F7FBFF")
    _box(draw, (500, 240, 660, 320), "SQLite\nstore.sqlite3", small, fill="#FFFFFF")
    _box(draw, (680, 240, 820, 320), "Chroma\nвекторы", small, fill="#FFFFFF")
    _box(draw, (540, 350, 780, 430), "кэш MiniLM +\nPDF-файлы", small, fill="#FFFFFF")

    # External
    draw.rounded_rectangle((900, 140, 1060, 400), radius=12, outline="#555555", width=2)
    draw.text((920, 155), "Internet", fill="#333", font=small)
    _box(draw, (920, 190, 1040, 240), "OA API", small, fill="#F7FBFF")
    _box(draw, (920, 260, 1040, 310), "модель\n(1-й раз)", small, fill="#F7FBFF")

    _arrow(draw, (200, 230), (240, 230), "открыть", small)
    _arrow(draw, (420, 230), (500, 175), "HTTP", small)
    _arrow(draw, (820, 175), (900, 220), "HTTPS", small)

    draw.text(
        (40, 500),
        "Запуск: python -m uvicorn app.main:app --host 127.0.0.1 --port 8080  (из prototype/backend)",
        fill="#333",
        font=small,
    )

    path = OUT / "launch_arch.png"
    img.save(path)
    return path


def main() -> None:
    paths = [
        make_usecase(),
        make_er(),
        make_sequence_search(),
        make_components(),
        make_deployment(),
        make_launch_arch(),
    ]
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
