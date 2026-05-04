from __future__ import annotations

import re
from collections import Counter

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "with",
    "will",
    "you",
    "your",
    "we",
    "our",
    "they",
    "their",
    "into",
    "about",
    "have",
    "has",
    "had",
    "who",
    "what",
    "when",
    "where",
    "why",
}


def normalize_whitespace(text: str) -> str:
    """Execute normalize_whitespace."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slugify(text: str) -> str:
    """Execute slugify."""
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return normalized or "untitled"


def tokenize(text: str) -> list[str]:
    """Execute tokenize."""
    tokens = re.findall(r"[a-zA-Z0-9][a-zA-Z0-9\+\#\.\-/]*", text.lower())
    return [token.strip(".,:;()[]{}") for token in tokens if token and token not in STOPWORDS]


def split_sentences(text: str) -> list[str]:
    """Execute split_sentences."""
    compact = normalize_whitespace(text)
    sentences = re.split(r"(?<=[.!?])\s+|\n+", compact)
    return [sentence.strip(" -") for sentence in sentences if len(sentence.strip()) > 20]


def dedupe_keep_order(values: list[str]) -> list[str]:
    """Execute dedupe_keep_order."""
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        normalized = value.strip()
        if not normalized:
            continue
        lowered = normalized.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        result.append(normalized)
    return result


def top_terms(text: str, limit: int = 15) -> list[str]:
    """Execute top_terms."""
    counts = Counter(tokenize(text))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _count in ranked[:limit]]


def markdown_to_text(markdown: str) -> str:
    """Execute markdown_to_text."""
    text = re.sub(r"`([^`]+)`", r"\1", markdown)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^[>#\-*]+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return normalize_whitespace(text)
