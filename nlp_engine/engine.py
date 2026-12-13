"""Hybrid, explainable concept analysis: keyword evidence + similarity + misconception rules.

Similarity shows relatedness, not factual correctness. Calibrate THRESHOLDS against
teacher-reviewed sample answers before relying on them.
Set KNOWWISE_USE_TRANSFORMERS=1 to use Sentence Transformers (all-MiniLM-L6-v2).
"""
import math
import os
from dataclasses import dataclass, field
from functools import lru_cache

from .text import NEGATIONS, REJECTING, has_phrase, split_sentences, stems, tokenize

ANALYSIS_VERSION = "v1-hybrid"

DEMONSTRATED = "demonstrated"
PARTIAL = "partial"
NOT_DEMONSTRATED = "not_demonstrated"
MISCONCEPTION = "misconception"

STATUS_CHOICES = [
    (DEMONSTRATED, "Demonstrated"),
    (PARTIAL, "Partially demonstrated"),
    (NOT_DEMONSTRATED, "Not demonstrated"),
    (MISCONCEPTION, "Possible misconception"),
]
STATUS_SCORE = {DEMONSTRATED: 1.0, PARTIAL: 0.5, NOT_DEMONSTRATED: 0.0, MISCONCEPTION: 0.0}

# (strong, partial) cut-offs per backend. Not universal: calibrate them.
THRESHOLDS = {"lexical": (0.40, 0.15), "embedding": (0.55, 0.35)}


@dataclass
class ConceptSpec:
    id: int
    name: str
    explanation: str
    keywords: list = field(default_factory=list)
    rules: list = field(default_factory=list)  # [(pattern, correction)]
    weight: float = 1.0


@dataclass
class ConceptEvidence:
    concept_id: int
    status: str
    similarity: float
    score: float
    hits: list
    feedback: str


@lru_cache(maxsize=1)
def _embedder():
    if os.environ.get("KNOWWISE_USE_TRANSFORMERS") != "1":
        return None
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None


def _lexical(a, b):
    a, b = set(a), set(b)
    if not a or not b:
        return 0.0
    return len(a & b) / math.sqrt(len(a) * len(b))


def _similarity(sentences, reference):
    """Best similarity between any answer sentence and the concept reference."""
    model = _embedder()
    if model is not None and sentences:
        vecs = model.encode(sentences + [reference], normalize_embeddings=True)
        ref = vecs[-1]
        return max(0.0, float(max(v @ ref for v in vecs[:-1]))), "embedding"
    ref = stems(reference)
    return max((_lexical(stems(s), ref) for s in sentences), default=0.0), "lexical"


def _misconception(sentences, rules):
    """Return the correction of the first rule matched. A sentence that rejects the
    statement ("it is wrong that ...") is not flagged."""
    for pattern, correction in rules:
        pattern_stems = stems(pattern)
        pattern_tokens = set(tokenize(pattern))
        for sentence in sentences:
            if not has_phrase(stems(sentence), pattern_stems):
                continue
            rejecting = any(
                (t in NEGATIONS or t in REJECTING) and t not in pattern_tokens
                for t in tokenize(sentence)
            )
            if not rejecting:
                return correction or "Review this concept with your teacher's explanation."
    return None


def _feedback(status, hits, correction):
    if status == DEMONSTRATED:
        matched = f' Matched: "{hits[0]}".' if hits else ""
        return "Your answer shows evidence of this concept." + matched
    if status == PARTIAL:
        return "You touch on this concept, but the explanation is incomplete. Say what it means and why it matters."
    if status == MISCONCEPTION:
        return f"Part of your answer may reflect a common misconception. {correction}"
    return ("We found no evidence of this concept in your answer. That does not mean you "
            "don't know it. Try adding it.")


def analyze(response, specs):
    sentences = split_sentences(response)
    sentence_stems = [stems(s) for s in sentences]
    results = []
    for spec in specs:
        hits = []
        for keyword in spec.keywords:
            k = stems(keyword)
            if any(has_phrase(st, k) for st in sentence_stems):
                hits.append(keyword)
        reference = " ".join([spec.explanation] + list(spec.keywords))
        similarity, backend = _similarity(sentences, reference) if sentences else (0.0, "lexical")
        strong, partial = THRESHOLDS[backend]

        correction = _misconception(sentences, spec.rules)
        if correction is not None:
            status = MISCONCEPTION
        elif similarity >= strong or (hits and similarity >= partial):
            status = DEMONSTRATED
        elif hits or similarity >= partial:
            status = PARTIAL
        else:
            status = NOT_DEMONSTRATED
        results.append(
            ConceptEvidence(
                concept_id=spec.id,
                status=status,
                similarity=round(similarity, 3),
                score=STATUS_SCORE[status],
                hits=hits,
                feedback=_feedback(status, hits, correction),
            )
        )
    return results
