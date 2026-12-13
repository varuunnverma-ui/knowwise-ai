"""Text preprocessing. Pure Python so it works with no model downloads.

Set KNOWWISE_USE_SPACY=1 (and install spaCy + en_core_web_sm) to lemmatize with spaCy.
Negation words are always kept: removing them can reverse a sentence's meaning.
"""
import os
import re
from functools import lru_cache

NEGATIONS = {
    "not", "no", "never", "cannot", "can't", "cant", "don't", "dont", "doesn't",
    "doesnt", "isn't", "isnt", "aren't", "arent", "without", "neither", "nor",
}
# Words that signal the student is rejecting a statement rather than asserting it.
REJECTING = {"incorrect", "false", "myth", "wrong", "untrue", "misconception"}
STOP = {
    "a", "an", "the", "is", "are", "was", "were", "of", "to", "and", "or", "in",
    "on", "for", "it", "its", "that", "this", "with", "as", "by", "be", "at",
    "from", "so", "which", "than", "then", "there", "we", "you", "i",
}
_SUFFIXES = ("ations", "ation", "ings", "ing", "edly", "ed", "ies", "es", "ly", "s")


def normalize(text):
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def tokenize(text):
    return re.findall(r"[a-z0-9']+", normalize(text))


def stem(word):
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    if word.endswith("e") and len(word) > 3:
        word = word[:-1]
    return word


@lru_cache(maxsize=1)
def _spacy():
    if os.environ.get("KNOWWISE_USE_SPACY") != "1":
        return None
    try:
        import spacy

        return spacy.load("en_core_web_sm", disable=["parser", "ner"])
    except Exception:
        return None


def stems(text):
    """Content words reduced to a stem or lemma. Used for answers AND reference text."""
    nlp = _spacy()
    if nlp is not None:
        words = [t.lemma_.lower() for t in nlp(normalize(text)) if t.is_alpha or t.like_num]
        return [w for w in words if w not in STOP]
    return [stem(t) for t in tokenize(text) if t not in STOP]


def has_phrase(sequence, phrase):
    n = len(phrase)
    return n > 0 and any(sequence[i : i + n] == phrase for i in range(len(sequence) - n + 1))
