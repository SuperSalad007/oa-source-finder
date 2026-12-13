"""Generate simple UML-style diagrams for the ONIT coursework report (PIL)."""

from __future__ import annotations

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
    # center text
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = x0 + (x1 - x0 - tw) / 2
    ty = y0 + (y1 - y0 - th) / 2
    draw.text((tx, ty), text, fill="#111111", font=font)


def _ellipse(draw: ImageDraw.ImageDraw, xy, text, font, fill="#E8F1FF", outline="#1a1a1a"):
    draw.ellipse(xy, fill=fill, outline=outline, width=2)
    x0, y0, x1, y1 = xy
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x0 + (x1 - x0 - tw) / 2, y0 + (y1 - y0 - th) / 2), text, fill="#111111", font=font)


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


def main() -> None:
    paths = [make_usecase(), make_er(), make_sequence_search()]
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
