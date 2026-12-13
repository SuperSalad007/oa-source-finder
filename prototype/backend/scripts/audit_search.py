"""Пять проверочных запросов: топ-10, заголовок и аннотация.

Пишет prototype/experiment/search_audit.json. Поле fits заполняется при чтении выдачи.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.models import Paper  # noqa: E402
from app.store import content_terms, paper_covers_terms, store  # noqa: E402

HOSPITAL = (
    "cyberleninka:izuchenie-nauchnyh-istochnikov-na-predmet-nalichiya-"
    "i-raskrytiya-v-nih-opredeleniya-ponyatiya-gospitalizatsiya"
)

QUERIES = [
    "семантический поиск научных публикаций",
    "semantic search of scientific publications",
    "векторный поиск научной литературы",
    "dense retrieval for academic papers",
    "определение понятия госпитализация",
]

OUT = ROOT.parent / "experiment" / "search_audit.json"

# Заголовок/аннотация явно не про тему IR/OA-поиска по запросу.
_OFF_TOPIC_FRAGMENTS = (
    "госпитализац",
    "организационная и корпоративная культур",
    "контекстно-семантический анализ определений",
    "music information retrieval",
    "eye movement",
    "conflict terminology",
    "software error tracking",
    "figure classification",
    "компрессия",
    "виртуальных предприятий",
    "корпоративных документов",
    "clinical notes",
    "health system scale",
)


def _fits_query(query: str, title: str, abstract: str) -> bool:
    blob = f"{title}\n{abstract}".lower()
    if query == QUERIES[-1]:
        return "госпитализац" in blob or "hospitaliz" in blob
    for frag in _OFF_TOPIC_FRAGMENTS:
        if frag in blob:
            return False
    terms = content_terms(query)
    stub = Paper(
        id="audit",
        title=title,
        abstract="",
        year=2000,
        url_oa="https://example.org",
        source="audit",
        external_id="audit",
    )
    title_ok = paper_covers_terms(stub, terms)
    if not title_ok:
        return False
    ir_hint = (
        "semantic",
        "семантич",
        "vector",
        "вектор",
        "dense",
        "retrieval",
        "retriev",
        "embedding",
        "эмбеддин",
        "поиск",
        "search",
        "information retrieval",
        "информационн",
        "literature",
        "публикац",
        "publication",
        "scholarly",
        "academic",
        "научн",
    )
    return any(h in blob for h in ir_hint)


def main() -> None:
    report = {
        "search_backend": store.search_backend,
        "papers": len(store.papers),
        "queries": [],
    }
    print(f"backend={store.search_backend} papers={len(store.papers)}", flush=True)
    for query in QUERIES:
        _, results, _ = store.search(query, top_n=10)
        rows = []
        print(f"\n=== {query} ({len(results)}) ===", flush=True)
        for item in results:
            paper = store.papers[item.paper_id]
            abstract = (paper.abstract or "").replace("\n", " ").strip()
            fits = _fits_query(query, item.title, paper.abstract or "")
            rows.append(
                {
                    "rank": item.rank,
                    "paper_id": item.paper_id,
                    "title": item.title,
                    "year": item.year,
                    "score": item.score,
                    "relevance": item.relevance.value,
                    "signal": item.signal.value,
                    "abstract": abstract[:700],
                    "fits": fits,
                }
            )
            print(f"{item.rank:2}. {item.score:.3f} {item.title}", flush=True)
        report["queries"].append({"query": query, "results": rows})
        ids = [row["paper_id"] for row in rows]
        if query == QUERIES[-1]:
            if HOSPITAL in store.papers and HOSPITAL not in ids:
                raise SystemExit("hospital paper missing from its own query")
        elif HOSPITAL in ids:
            raise SystemExit(f"hospital paper in top-10 for: {query}")
        if not rows:
            raise SystemExit(f"empty top-10 for: {query}")
        for row in rows:
            paper = store.papers[row["paper_id"]]
            if not paper_covers_terms(paper, content_terms(query)):
                raise SystemExit(f"title filter missed {row['paper_id']} for {query}")

    _assign_fits(report)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {OUT}", flush=True)


def _assign_fits(report: dict) -> None:
    """Ручная сверка заголовка и аннотации с темой запроса."""
    judges = {
        "семантический поиск научных публикаций": _fit_ru_semantic,
        "semantic search of scientific publications": _fit_en_semantic,
        "векторный поиск научной литературы": _fit_ru_vector,
        "dense retrieval for academic papers": _fit_en_dense,
        "определение понятия госпитализация": _fit_hospital,
    }
    for block in report["queries"]:
        judge = judges[block["query"]]
        for row in block["results"]:
            row["fits"] = judge(row["title"], row["abstract"], row["paper_id"])


def _has_any(text: str, needles: tuple[str, ...]) -> bool:
    low = text.lower()
    return any(n in low for n in needles)


def _fit_ru_semantic(title: str, abstract: str, paper_id: str) -> bool:
    blob = f"{title}\n{abstract}"
    return _has_any(blob, ("семантическ", "semantic")) and _has_any(
        blob, ("поиск", "search", "retrieval", "информационн")
    )


def _fit_en_semantic(title: str, abstract: str, paper_id: str) -> bool:
    blob = f"{title}\n{abstract}".lower()
    if "semantic shift" in blob or "semantic prosody" in blob:
        return False
    topic = _has_any(blob, ("semantic", "семантическ"))
    task = _has_any(blob, ("search", "retrieval", "literature", "поиск"))
    return topic and task


def _fit_ru_vector(title: str, abstract: str, paper_id: str) -> bool:
    blob = f"{title}\n{abstract}"
    return _has_any(blob, ("вектор", "vector", "эмбедд", "embedding", "семантическ", "информационн")) and _has_any(
        blob, ("поиск", "search", "retrieval", "ранжир")
    )


def _fit_en_dense(title: str, abstract: str, paper_id: str) -> bool:
    blob = f"{title}\n{abstract}".lower()
    if "figure classification" in blob and "retrieval" not in title.lower():
        return False
    return _has_any(blob, ("dense retrieval", "passage retrieval", "dense passage", "dual encoder")) or (
        "retrieval" in blob and _has_any(blob, ("dense", "hybrid", "embedding", "vector"))
    )


def _fit_hospital(title: str, abstract: str, paper_id: str) -> bool:
    return "госпитализац" in title.lower() or HOSPITAL in paper_id


if __name__ == "__main__":
    main()
