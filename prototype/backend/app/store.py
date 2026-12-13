"""In-memory + SQLite корпус; векторный поиск через Chroma."""

from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
from collections import Counter, defaultdict
from pathlib import Path

from .chunking import build_chunks_for_paper
from .embeddings import embedding_index
from .models import (
    CCSNode,
    DirectionHit,
    Paper,
    PeriodStat,
    RelatedTopic,
    RelevanceStatus,
    SearchResultItem,
    SignalLevel,
    StatsResponse,
    YearStat,
)
from . import persistence

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
LOAD_SEED_PAPERS = os.environ.get("LOAD_SEED_PAPERS", "").lower() in {"1", "true", "yes"}


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9]{3,}", text.lower())}


_EXPAND = {
    "семантический": {"semantic", "dense", "embedding", "embeddings"},
    "поиск": {"search", "retrieval", "retriever"},
    "научных": {"scientific", "scholarly", "research"},
    "публикаций": {"publications", "papers", "documents", "literature"},
    "векторных": {"vector", "embedding", "embeddings", "dense"},
    "представлений": {"embeddings", "representation", "representations"},
    "статей": {"papers", "articles", "documents"},
    "литературы": {"literature", "papers"},
    "классификац": {"classification", "categorization", "ccs"},
}


def _expand_tokens(tokens: set[str]) -> set[str]:
    out = set(tokens)
    for tok in tokens:
        for key, extras in _EXPAND.items():
            if key in tok or tok in key:
                out |= extras
    return out


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def _overlap_score(query_tokens: set[str], doc_tokens: set[str]) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    inter = len(query_tokens & doc_tokens)
    coverage = inter / len(query_tokens)
    return 0.5 * _jaccard(query_tokens, doc_tokens) + 0.5 * coverage


def _norm_title(title: str) -> str:
    return re.sub(r"\s+", " ", title.lower()).strip()


_TOKEN_LIST_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]{3,}")

# Общие слова темы и служебные: не считаются смыслом запроса.
_GENERIC_TERMS = {
    "academic",
    "and",
    "articles",
    "article",
    "based",
    "documents",
    "document",
    "for",
    "from",
    "into",
    "literature",
    "over",
    "papers",
    "paper",
    "publications",
    "publication",
    "research",
    "scholarly",
    "scientific",
    "the",
    "with",
    "документ",
    "документов",
    "документы",
    "для",
    "литература",
    "литературы",
    "наука",
    "науки",
    "научной",
    "научные",
    "научных",
    "публикация",
    "публикации",
    "публикаций",
    "статья",
    "статьи",
    "статей",
}

DENSE_WEIGHT = 0.65
LEXICAL_WEIGHT = 0.35
POOL_K = 40
ABSTRACT_HITS = 200
HYBRID_MIN_SCORE = 0.22
JACCARD_MIN_SCORE = 0.08


def _token_list(text: str) -> list[str]:
    return _TOKEN_LIST_RE.findall((text or "").lower())


def content_terms(query: str) -> set[str]:
    """Смысловые слова запроса: расширения минус общие слова корпуса."""
    expanded = _expand_tokens(_tokenize(query))
    return {t for t in expanded if t not in _GENERIC_TERMS}


def _stem_hit(term: str, tokens: set[str]) -> bool:
    """Общая основа слова: «семантический» совпадает с «семантического»."""
    if len(term) < 5:
        return False
    stem = term[:5]
    return any(len(tok) >= 5 and tok.startswith(stem) for tok in tokens)


_TOPIC_TERMS = {
    "dense",
    "embedding",
    "embeddings",
    "semantic",
    "vector",
    "векторн",
    "векторных",
    "векторный",
    "семантическ",
    "семантический",
    "эмбеддинг",
    "эмбеддинги",
}
_TASK_TERMS = {
    "поиск",
    "retrieval",
    "retriever",
    "search",
}


def paper_covers_terms(paper: Paper, terms: set[str]) -> bool:
    """Смысловое слово запроса должно быть в заголовке.

    Совпадение только в аннотации не проходит: там слова «поиск» и «семантический»
    часто описывают методику обзора, а не тему статьи.
    Если в запросе есть и тема (semantic/vector/dense), и задача (search/retrieval),
    в заголовке нужны оба типа — иначе проходит «semantic shift» без поиска.
    """
    if not terms:
        return True
    title_tokens = _tokenize(paper.title)
    expanded_title = _expand_tokens(title_tokens)
    hits = terms & expanded_title
    for term in terms:
        if _stem_hit(term, title_tokens):
            hits.add(term)
    if not hits:
        return False
    want_topic = bool(terms & _TOPIC_TERMS) or any(
        any(tok.startswith(stem) for tok in terms) for stem in ("семант", "вектор", "эмбедд")
    )
    want_task = bool(terms & _TASK_TERMS)
    if want_topic and want_task:
        title_topic = bool(hits & _TOPIC_TERMS) or any(
            _stem_hit(stem, title_tokens) for stem in ("семантический", "векторный", "эмбеддинги")
        )
        title_task = bool(hits & _TASK_TERMS) or any(
            _stem_hit(stem, title_tokens) for stem in ("поиск", "search", "retrieval")
        )
        return title_topic and title_task
    return True


class Store:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.papers: dict[str, Paper] = {}
        self.chunks: list[dict] = []
        self.ccs_nodes: dict[str, CCSNode] = {}
        self.search_backend = "jaccard"
        self._reuse_vectors = False
        self._doi_index: dict[str, str] = {}
        self._ext_index: dict[str, str] = {}
        self._title_year_index: dict[tuple[str, int], str] = {}
        self._load_seed()

    @property
    def with_fulltext(self) -> int:
        return sum(1 for p in self.papers.values() if p.fulltext and len(p.fulltext) > 80)

    def _existing_index_ok(self) -> bool:
        """Индекс на диске открывается и отвечает на запрос. Иначе его соберут заново."""
        if not embedding_index.ensure() or embedding_index._collection is None:
            return False
        try:
            stored = embedding_index.count()
            papers_n = len(self.papers) or persistence.count_papers()
            if papers_n and stored < papers_n:
                return False
            if stored < 100:
                return False
            hits = embedding_index.query("поиск", n_results=30)
            if len(hits) < 20:
                raise RuntimeError(f"query returned {len(hits)} of {stored}")
            abs_hits = embedding_index.query(
                "semantic search",
                n_results=5,
                where={"chunk_type": "abstract"},
            )
            if len(abs_hits) < 3:
                raise RuntimeError(f"abstract metadata query returned {len(abs_hits)}")
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Chroma index unusable (%s), rebuilding", exc)
            embedding_index.reset_storage()
            embedding_index.ensure()
            return False

    def _papers_missing_from_chroma(self, papers: list[Paper]) -> set[str]:
        if not embedding_index.ensure() or embedding_index._collection is None:
            return {p.id for p in papers if p.is_oa and p.url_oa}
        try:
            got = embedding_index._collection.get(include=["metadatas"])
        except Exception:  # noqa: BLE001
            return {p.id for p in papers if p.is_oa and p.url_oa}
        present: set[str] = set()
        for meta in got.get("metadatas") or []:
            if meta and meta.get("paper_id"):
                present.add(str(meta["paper_id"]))
        return {p.id for p in papers if p.is_oa and p.url_oa and p.id not in present}

    def _load_seed(self) -> None:
        ccs_path = DATA_DIR / "ccs_seed.json"
        if ccs_path.exists():
            for row in json.loads(ccs_path.read_text(encoding="utf-8")):
                node = CCSNode(**row)
                self.ccs_nodes[node.id] = node
        self._refresh_ccs_index()
        self._reuse_vectors = self._existing_index_ok()

        # восстановление из SQLite
        loaded = persistence.load_all_papers()
        missing = self._papers_missing_from_chroma(loaded) if self._reuse_vectors else set()
        if self._reuse_vectors and missing:
            logger.info("Chroma reuse: %s papers without vectors will be indexed", len(missing))
        for n, paper in enumerate(loaded, start=1):
            if paper.is_oa and paper.url_oa:
                force = paper.id in missing
                prev = self._reuse_vectors
                if force:
                    self._reuse_vectors = False
                self._upsert_memory(paper, persist=False)
                self._reuse_vectors = prev
            if n % 50 == 0:
                logger.info("Loaded %s/%s papers", n, len(loaded))

        if LOAD_SEED_PAPERS:
            papers_path = DATA_DIR / "papers_seed.json"
            if papers_path.exists() and not self.papers:
                for row in json.loads(papers_path.read_text(encoding="utf-8")):
                    paper = Paper(**row)
                    if not paper.is_oa:
                        continue
                    self.upsert_paper(paper)

        if embedding_index.ready:
            self.search_backend = "hybrid"

    def _refresh_ccs_index(self) -> None:
        items = [
            (n.id, f"{n.name}. {n.description}")
            for n in self.ccs_nodes.values()
        ]
        embedding_index.set_ccs_index(items)

    def _index_keys(self, paper: Paper) -> None:
        if paper.doi:
            self._doi_index[paper.doi.lower()] = paper.id
        if paper.external_id:
            self._ext_index[f"{paper.source}:{paper.external_id}".lower()] = paper.id
        self._title_year_index[(_norm_title(paper.title), paper.year)] = paper.id

    def find_duplicate_id(self, paper: Paper) -> str | None:
        with self._lock:
            return self._find_duplicate_id(paper)

    def _find_duplicate_id(self, paper: Paper) -> str | None:
        if paper.id in self.papers:
            return paper.id
        if paper.doi and paper.doi.lower() in self._doi_index:
            return self._doi_index[paper.doi.lower()]
        key = f"{paper.source}:{paper.external_id}".lower()
        if paper.external_id and key in self._ext_index:
            return self._ext_index[key]
        ty = (_norm_title(paper.title), paper.year)
        if ty in self._title_year_index:
            return self._title_year_index[ty]
        return None

    def assign_ccs_labels(self, paper: Paper, top_k: int = 3) -> list[str]:
        text = f"{paper.title}\n{paper.abstract}"
        hits = embedding_index.score_ccs(text, top_k=top_k)
        if hits:
            labels = [cid for cid, score in hits if score >= 0.25][:top_k]
            if labels:
                return labels
        # fallback Jaccard
        q = _expand_tokens(_tokenize(text))
        scored: list[tuple[str, float]] = []
        for node in self.ccs_nodes.values():
            score = _overlap_score(q, _tokenize(f"{node.name} {node.description}"))
            scored.append((node.id, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [cid for cid, s in scored if s > 0.05][:top_k]

    def _upsert_memory(self, paper: Paper, *, persist: bool) -> int:
        with self._lock:
            return self._upsert_memory_locked(paper, persist=persist)

    def _upsert_memory_locked(self, paper: Paper, *, persist: bool) -> int:
        dup = self._find_duplicate_id(paper)
        if dup and dup != paper.id:
            # merge into existing id, keep richer fulltext
            existing = self.papers[dup]
            if paper.fulltext and len(paper.fulltext) > len(existing.fulltext or ""):
                existing.fulltext = paper.fulltext
            if not existing.ccs_labels and paper.ccs_labels:
                existing.ccs_labels = paper.ccs_labels
            paper = existing
        else:
            self.papers[paper.id] = paper

        if not paper.ccs_labels:
            paper.ccs_labels = self.assign_ccs_labels(paper)

        self.chunks = [c for c in self.chunks if c["paper_id"] != paper.id]
        new_chunks = build_chunks_for_paper(
            paper.id, paper.title, paper.abstract, paper.fulltext
        )
        self.chunks.extend(new_chunks)
        if not self._reuse_vectors:
            embedding_index.delete_paper(paper.id)
            embedding_index.upsert_chunks(new_chunks)
        if embedding_index.ready:
            self.search_backend = "hybrid"
        self._index_keys(paper)
        if persist:
            persistence.save_paper(paper)
        return len(new_chunks)

    def upsert_paper(self, paper: Paper) -> int:
        if not paper.is_oa or not paper.url_oa:
            raise ValueError("В корпус принимаются только OA-публикации с url_oa")
        return self._upsert_memory(paper, persist=True)

    def find_directions(self, query: str, top_k: int = 3) -> list[DirectionHit]:
        hits = embedding_index.score_ccs(query, top_k=top_k)
        if hits:
            out = []
            for cid, score in hits:
                node = self.ccs_nodes.get(cid)
                if not node:
                    continue
                out.append(DirectionHit(ccs_id=cid, name=node.name, score=round(float(score), 4)))
            if out:
                return out

        q = _expand_tokens(_tokenize(query))
        scored: list[DirectionHit] = []
        for node in self.ccs_nodes.values():
            text = f"{node.name} {node.description}"
            score = _overlap_score(q, _tokenize(text))
            scored.append(DirectionHit(ccs_id=node.id, name=node.name, score=round(score, 4)))
        scored.sort(key=lambda x: x.score, reverse=True)
        return [d for d in scored if d.score > 0][:top_k] or scored[:top_k]

    def bm25_scores(self, query: str) -> dict[str, float]:
        """BM25 по title+abstract. Тот же расчёт, что baseline главы 5."""
        q_tokens = _token_list(query)
        if not q_tokens or not self.papers:
            return {}
        docs = {pid: _token_list(f"{p.title} {p.abstract}") for pid, p in self.papers.items()}
        n_docs = len(docs)
        df: Counter[str] = Counter()
        for toks in docs.values():
            for term in set(toks):
                df[term] += 1
        avgdl = sum(len(toks) for toks in docs.values()) / max(1, n_docs)
        k1, b = 1.2, 0.75
        scores: dict[str, float] = {}
        q_tf = Counter(q_tokens)
        for pid, toks in docs.items():
            tf = Counter(toks)
            dl = len(toks) or 1
            score = 0.0
            for term, qf in q_tf.items():
                n_q = df.get(term, 0)
                if n_q == 0:
                    continue
                idf = math.log(1 + (n_docs - n_q + 0.5) / (n_q + 0.5))
                freq = tf.get(term, 0)
                denom = freq + k1 * (1 - b + b * dl / avgdl)
                score += idf * (freq * (k1 + 1) / denom) * qf
            if score > 0:
                scores[pid] = score
        return scores

    def _abstract_dense_scores(self, query: str) -> tuple[dict[str, float], str]:
        """Косинус title+abstract. Без Chroma — Jaccard только по аннотации."""
        if embedding_index.ensure():
            if not embedding_index.ccs_ready and self.ccs_nodes:
                self._refresh_ccs_index()
            if embedding_index.count() == 0 and self.chunks:
                logger.info("Reindexing %s chunks into Chroma", len(self.chunks))
                for pid in list(self.papers.keys()):
                    embedding_index.delete_paper(pid)
                embedding_index.upsert_chunks(self.chunks)
            hits = embedding_index.query(
                query,
                n_results=min(ABSTRACT_HITS, max(1, len(self.papers) or 1)),
                where={"chunk_type": "abstract"},
            )
            scores: dict[str, float] = {}
            for hit in hits:
                pid = hit.get("paper_id")
                if not pid or pid not in self.papers:
                    continue
                scores[pid] = max(scores.get(pid, 0.0), float(hit["score"]))
            if scores:
                return scores, "hybrid"
        q = _expand_tokens(_tokenize(query))
        scores = {}
        for chunk in self.chunks:
            if chunk.get("chunk_type") != "abstract":
                continue
            pid = chunk["paper_id"]
            if pid not in self.papers:
                continue
            base = _overlap_score(q, _tokenize(chunk["text"]))
            if base <= 0.02:
                continue
            scores[pid] = max(scores.get(pid, 0.0), base)
        return scores, "jaccard"

    def _body_scores(self, query: str, paper_ids: set[str], backend: str) -> dict[str, float]:
        """Близость полного текста только у уже отобранных статей (сигнал, не отбор)."""
        if not paper_ids:
            return {}
        q = _expand_tokens(_tokenize(query))
        scores = {}
        for chunk in self.chunks:
            if chunk.get("chunk_type") == "abstract":
                continue
            pid = chunk["paper_id"]
            if pid not in paper_ids:
                continue
            base = _overlap_score(q, _tokenize(chunk["text"]))
            if base <= 0.02:
                continue
            scores[pid] = max(scores.get(pid, 0.0), base)
        return scores

    def related_topics(self, directions: list[DirectionHit], limit: int = 3) -> list[RelatedTopic]:
        """Смежные рубрики (соседи/дети в CCS) + пример статьи из корпуса."""
        primary = {d.ccs_id for d in directions[:3]}
        candidates: list[CCSNode] = []
        for node in self.ccs_nodes.values():
            if node.id in primary:
                continue
            if node.parent_id in primary or any(
                self.ccs_nodes.get(pid) and self.ccs_nodes[pid].parent_id == node.id for pid in primary
            ):
                candidates.append(node)
            elif node.parent_id and any(
                self.ccs_nodes.get(p) and self.ccs_nodes[p].parent_id == node.parent_id for p in primary
            ):
                candidates.append(node)
        # если соседей мало — добираем следующие CCS по сходству с запросом направлений
        if len(candidates) < limit:
            for d in directions:
                parent = self.ccs_nodes.get(d.ccs_id)
                if not parent:
                    continue
                for node in self.ccs_nodes.values():
                    if node.id in primary or node in candidates:
                        continue
                    if node.parent_id == parent.parent_id or node.parent_id == parent.id:
                        candidates.append(node)
        out: list[RelatedTopic] = []
        seen: set[str] = set()
        for node in candidates:
            if node.id in seen:
                continue
            seen.add(node.id)
            example_title = ""
            example_url = ""
            for paper in self.papers.values():
                if node.id in (paper.ccs_labels or []):
                    example_title = paper.title
                    example_url = paper.url_oa
                    break
            out.append(
                RelatedTopic(
                    ccs_id=node.id,
                    name=node.name,
                    reason=f"смежно с {', '.join(sorted(primary)[:2])}",
                    example_title=example_title,
                    example_url=example_url,
                )
            )
            if len(out) >= limit:
                break
        return out

    def search(
        self, query: str, top_n: int = 10
    ) -> tuple[list[DirectionHit], list[SearchResultItem], list[RelatedTopic]]:
        with self._lock:
            return self._search_locked(query, top_n)

    def _search_locked(
        self, query: str, top_n: int = 10
    ) -> tuple[list[DirectionHit], list[SearchResultItem], list[RelatedTopic]]:
        directions = self.find_directions(query)
        dense_scores, backend = self._abstract_dense_scores(query)
        self.search_backend = backend
        lexical_all = self.bm25_scores(query)
        dense_top = sorted(dense_scores, key=lambda pid: dense_scores[pid], reverse=True)[:POOL_K]
        lexical_top = sorted(lexical_all, key=lambda pid: lexical_all[pid], reverse=True)[:POOL_K]
        pool: list[str] = []
        seen: set[str] = set()
        for pid in dense_top + lexical_top:
            if pid in seen or pid not in self.papers:
                continue
            seen.add(pid)
            pool.append(pid)
        lexical_max = max((lexical_all.get(pid, 0.0) for pid in pool), default=0.0)
        terms = content_terms(query)
        min_score = HYBRID_MIN_SCORE if backend == "hybrid" else JACCARD_MIN_SCORE
        ranked: list[tuple[str, float, float]] = []
        for pid in pool:
            paper = self.papers[pid]
            if not paper_covers_terms(paper, terms):
                continue
            dense = max(0.0, min(1.0, dense_scores.get(pid, 0.0)))
            lexical = (lexical_all.get(pid, 0.0) / lexical_max) if lexical_max > 0 else 0.0
            score = DENSE_WEIGHT * dense + LEXICAL_WEIGHT * lexical
            if score < min_score:
                continue
            ranked.append((pid, score, dense))
        ranked.sort(key=lambda item: item[1], reverse=True)
        ranked = ranked[:top_n]
        body_scores = self._body_scores(query, {pid for pid, _, _ in ranked}, backend)
        body_floor = 0.08
        high_a, high_b, med = (0.45, 0.35, 0.28) if backend == "hybrid" else (0.18, 0.12, 0.1)

        results: list[SearchResultItem] = []
        for i, (pid, score, dense) in enumerate(ranked, start=1):
            paper = self.papers[pid]
            body = body_scores.get(pid, 0.0)
            signal = SignalLevel.abstract_body if body >= body_floor else SignalLevel.abstract
            if dense >= high_a and body >= high_b:
                rel = RelevanceStatus.high
            elif max(dense, body) >= med:
                rel = RelevanceStatus.medium
            else:
                rel = RelevanceStatus.low
            results.append(
                SearchResultItem(
                    rank=i,
                    paper_id=pid,
                    title=paper.title,
                    year=paper.year,
                    url_oa=paper.url_oa,
                    source=paper.source,
                    ccs_labels=paper.ccs_labels,
                    score=round(score, 4),
                    relevance=rel,
                    signal=signal,
                )
            )
        related = self.related_topics(directions)
        return directions, results, related

    def stats(self, query: str, periods: list[int] | None = None) -> StatsResponse:
        with self._lock:
            return self._stats_locked(query, periods)

    def _stats_locked(self, query: str, periods: list[int] | None = None) -> StatsResponse:
        periods = periods or [3, 5, 10, 15]
        _, results, _ = self._search_locked(query, top_n=max(50, len(self.papers)))
        matched_ids = {r.paper_id for r in results if r.score > 0}
        from datetime import datetime

        year_now = datetime.now().year
        out_periods: list[PeriodStat] = []
        for p in periods:
            start_year = year_now - p + 1
            count = sum(
                1
                for pid in matched_ids
                if self.papers[pid].year >= start_year and self.papers[pid].year <= year_now
            )
            out_periods.append(PeriodStat(period_years=p, count=count))

        year_counts: dict[int, int] = defaultdict(int)
        for pid in matched_ids:
            y = self.papers[pid].year
            if year_now - 14 <= y <= year_now:
                year_counts[y] += 1

        by_year = [
            YearStat(year=y, count=year_counts.get(y, 0))
            for y in range(year_now - 14, year_now + 1)
        ]
        return StatsResponse(
            query=query,
            periods=out_periods,
            by_year=by_year,
            year_now=year_now,
        )


store = Store()
