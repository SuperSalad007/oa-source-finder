"""Гибридный отбор: смысловые слова и проверка топ-10 по теме."""

from __future__ import annotations

import unittest

from app.models import Paper
from app.store import content_terms, paper_covers_terms, store

HOSPITAL = (
    "cyberleninka:izuchenie-nauchnyh-istochnikov-na-predmet-nalichiya-"
    "i-raskrytiya-v-nih-opredeleniya-ponyatiya-gospitalizatsiya"
)

TOPIC_QUERIES = [
    "семантический поиск научных публикаций",
    "semantic search of scientific publications",
    "векторный поиск научной литературы",
    "dense retrieval for academic papers",
]


def _paper(title: str, abstract: str) -> Paper:
    return Paper(
        id="x",
        title=title,
        abstract=abstract,
        year=2020,
        url_oa="https://example.org/x",
        source="arxiv",
        external_id="x",
    )


class ContentTermTests(unittest.TestCase):
    def test_generic_words_do_not_count(self) -> None:
        terms = content_terms("семантический поиск научных публикаций")
        self.assertIn("семантический", terms)
        self.assertIn("поиск", terms)
        self.assertIn("semantic", terms)
        self.assertNotIn("научных", terms)
        self.assertNotIn("публикаций", terms)
        self.assertNotIn("scientific", terms)
        self.assertNotIn("publications", terms)

    def test_english_function_words_do_not_count(self) -> None:
        terms = content_terms("dense retrieval for academic papers")
        self.assertIn("dense", terms)
        self.assertIn("retrieval", terms)
        self.assertNotIn("for", terms)
        self.assertNotIn("academic", terms)
        self.assertNotIn("papers", terms)

    def test_semantic_shift_title_needs_search_word(self) -> None:
        paper = _paper(
            "SEMANTIC SHIFT IN CONFLICT TERMINOLOGY IN CONTEMPORARY MEDIA",
            "A study of meaning change in conflict terms.",
        )
        self.assertFalse(paper_covers_terms(paper, content_terms("semantic search of scientific publications")))

    def test_hospital_title_does_not_cover_semantic_query(self) -> None:
        paper = _paper(
            "Изучение научных источников на предмет наличия и раскрытия в них определения понятия госпитализация",
            "Поиск осуществлялся с учетом морфологических форм семантической единицы госпитализация в названиях публикаций.",
        )
        self.assertFalse(paper_covers_terms(paper, content_terms("семантический поиск научных публикаций")))
        self.assertFalse(paper_covers_terms(paper, content_terms("semantic search of scientific publications")))

    def test_title_stem_covers_query(self) -> None:
        paper = _paper(
            "Методы семантического поиска в векторных базах",
            "Аннотация без повтора терминов.",
        )
        self.assertTrue(paper_covers_terms(paper, content_terms("семантический поиск научных публикаций")))
        self.assertTrue(paper_covers_terms(paper, content_terms("векторный поиск научной литературы")))

    def test_semantic_title_covers_query(self) -> None:
        paper = _paper(
            "Генетический алгоритм для улучшения качества семантического поиска",
            "Предложен алгоритм семантического поиска по текстам.",
        )
        self.assertTrue(paper_covers_terms(paper, content_terms("семантический поиск научных публикаций")))

    def test_empty_content_terms_do_not_filter(self) -> None:
        paper = _paper("Научные публикации и статьи", "Обзор литературы.")
        self.assertTrue(paper_covers_terms(paper, content_terms("научные публикации")))


class HybridSearchRegression(unittest.TestCase):
    def test_topic_queries_exclude_hospitalization(self) -> None:
        if HOSPITAL not in store.papers or len(store.papers) < 50:
            self.skipTest("корпус не загружен")
        for query in TOPIC_QUERIES:
            _, results, _ = store.search(query, top_n=10)
            ids = [item.paper_id for item in results]
            self.assertNotIn(HOSPITAL, ids, query)
            self.assertGreater(len(results), 0, query)

    def test_hospital_query_returns_that_paper(self) -> None:
        if HOSPITAL not in store.papers:
            self.skipTest("статья не в корпусе")
        _, results, _ = store.search("определение понятия госпитализация", top_n=10)
        ids = [item.paper_id for item in results]
        self.assertIn(HOSPITAL, ids)
