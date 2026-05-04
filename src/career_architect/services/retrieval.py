from __future__ import annotations

import math
from collections import Counter

from career_architect.models import ExperienceEntry, JobDescription, MatchResult
from career_architect.text import dedupe_keep_order, tokenize


class ExperienceRetriever:
    """ExperienceRetriever class."""
    def __init__(self, entries: list[ExperienceEntry]) -> None:
        """Execute __init__."""
        self.entries = entries
        self.documents = [self._document_terms(entry) for entry in entries]
        self.average_doc_length = sum(len(document) for document in self.documents) / max(len(self.documents), 1)
        self.document_frequencies = self._build_document_frequencies()

    def match(self, job: JobDescription, limit: int = 8) -> list[MatchResult]:
        """Execute match."""
        query_terms = dedupe_keep_order([*job.skills, *job.keywords, *tokenize(job.title)])
        scored: list[MatchResult] = []
        for entry, terms in zip(self.entries, self.documents, strict=True):
            score = self._bm25_score(query_terms, terms)
            overlap_keywords = [term for term in query_terms if term in terms][:6]
            rationale = self._build_rationale(entry, overlap_keywords)
            scored.append(
                MatchResult(
                    entry=entry,
                    score=round(score, 4),
                    overlap_keywords=overlap_keywords,
                    rationale=rationale,
                )
            )
        return sorted(scored, key=lambda item: item.score, reverse=True)[:limit]

    def _document_terms(self, entry: ExperienceEntry) -> list[str]:
        """Execute _document_terms."""
        combined = " ".join([entry.title, entry.section, entry.text, " ".join(entry.skills), " ".join(entry.tags)])
        return tokenize(combined)

    def _build_document_frequencies(self) -> Counter[str]:
        """Execute _build_document_frequencies."""
        frequencies: Counter[str] = Counter()
        for document in self.documents:
            for token in set(document):
                frequencies[token] += 1
        return frequencies

    def _bm25_score(self, query_terms: list[str], document_terms: list[str]) -> float:
        """Execute _bm25_score."""
        if not document_terms:
            return 0.0
        term_counts = Counter(document_terms)
        score = 0.0
        total_docs = max(len(self.documents), 1)
        k1 = 1.5
        b = 0.75
        doc_length = len(document_terms)
        for term in query_terms:
            if term not in term_counts:
                continue
            df = self.document_frequencies.get(term, 0)
            idf = math.log(1 + (total_docs - df + 0.5) / (df + 0.5))
            frequency = term_counts[term]
            denominator = frequency + k1 * (1 - b + b * (doc_length / max(self.average_doc_length, 1)))
            score += idf * ((frequency * (k1 + 1)) / denominator)
        return score

    def _build_rationale(self, entry: ExperienceEntry, overlap_keywords: list[str]) -> str:
        """Execute _build_rationale."""
        if overlap_keywords:
            return f"Evidence overlaps with {', '.join(overlap_keywords[:4])}."
        return f"Useful supporting evidence from {entry.source_kind} context."
