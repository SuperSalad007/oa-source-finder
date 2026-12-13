"""Simple UI mock screenshot for the coursework report."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "assets" / "ui_main.png"


def font(size: int):
    for name in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if Path(name).is_file():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def main() -> None:
    w, h = 1280, 820
    img = Image.new("RGB", (w, h), "#F4F6F8")
    d = ImageDraw.Draw(img)
    f_brand = font(28)
    f_h = font(18)
    f = font(14)
    small = font(12)

    # header
    d.rectangle((0, 0, w, 90), fill="#1F3A5F")
    d.text((40, 22), "OA Source Finder", fill="#FFFFFF", font=f_brand)
    d.text(
        (40, 58),
        "Прототип подбора открытых научных источников по теме исследования",
        fill="#D7E3F4",
        font=small,
    )

    # search panel
    d.rounded_rectangle((40, 120, 1240, 250), radius=12, fill="#FFFFFF", outline="#D0D7DE")
    d.text((60, 140), "Тема диплома или исследовательский запрос", fill="#333", font=f)
    d.rounded_rectangle((60, 170, 980, 210), radius=8, fill="#F8FAFC", outline="#CBD5E1")
    d.text((75, 180), "семантический поиск научных публикаций", fill="#555", font=f)
    d.rounded_rectangle((1000, 170, 1210, 210), radius=8, fill="#2563EB", outline="#2563EB")
    d.text((1085, 180), "Найти", fill="#FFFFFF", font=f)
    d.text((60, 220), "☑ arXiv   ☑ OpenAlex   ☐ Semantic Scholar   ☐ КиберЛенинка", fill="#444", font=small)

    # CCS card
    d.rounded_rectangle((40, 270, 620, 520), radius=12, fill="#FFFFFF", outline="#D0D7DE")
    d.text((60, 290), "Близкие направления (ACM CCS)", fill="#111", font=f_h)
    for i, t in enumerate(
        [
            "Information retrieval",
            "Retrieval models and ranking",
            "Document representation",
            "Machine learning → embeddings",
        ]
    ):
        d.text((70, 330 + i * 28), f"• {t}", fill="#222", font=f)
    d.text((60, 460), "Смежные темы: Semantic search; Neural IR", fill="#555", font=small)

    # stats card
    d.rounded_rectangle((660, 270, 1240, 520), radius=12, fill="#FFFFFF", outline="#D0D7DE")
    d.text((680, 290), "Динамика публикаций по годам", fill="#111", font=f_h)
    d.text((680, 320), "[ 3 года ] [ 5 лет ] [ 10 лет ] [15 лет]", fill="#2563EB", font=small)
    # fake bars
    base_y = 480
    bars = [40, 55, 70, 90, 110, 95, 120, 130, 100, 140]
    for i, bh in enumerate(bars):
        x0 = 700 + i * 48
        d.rectangle((x0, base_y - bh, x0 + 28, base_y), fill="#60A5FA")
    d.text((680, 490), "Горизонт 15 лет · близких OA-работ в корпусе", fill="#666", font=small)

    # results table
    d.rounded_rectangle((40, 540, 1240, 780), radius=12, fill="#FFFFFF", outline="#D0D7DE")
    d.text((60, 555), "Топ-10 релевантных источников", fill="#111", font=f_h)
    headers = ["#", "Год", "Источник", "Сигнал", "Название"]
    xs = [60, 100, 170, 320, 430]
    for x, htxt in zip(xs, headers):
        d.text((x, 590), htxt, fill="#666", font=small)
    d.line((60, 612, 1220, 612), fill="#E5E7EB", width=1)
    rows = [
        ("1", "2023", "arXiv", "высокий", "Dense Passage Retrieval for Open-Domain QA"),
        ("2", "2022", "OpenAlex", "средний", "Semantic Search with Multilingual Embeddings"),
        ("3", "2021", "arXiv", "средний", "Hybrid Sparse-Dense Retrieval for Scientific Docs"),
        ("4", "2020", "arXiv", "низкий", "Survey of Neural Information Retrieval"),
    ]
    for i, row in enumerate(rows):
        y = 625 + i * 32
        for x, val in zip(xs, row):
            d.text((x, y), val, fill="#222", font=f)

    d.text((60, 755), "MVP UI · localhost:8080", fill="#888", font=small)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
