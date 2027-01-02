"""Find the RBI rules that match a UPI problem: filter first, then rank by words and meaning."""

import json
import os
from datetime import date
from functools import lru_cache

from keyword_search import bm25_scores

MODEL_NAME = "all-MiniLM-L6-v2"
TOP_K = 3        # ask.py shows this many rules first; the LLM gets all of them
MIN_SCORE = 0.3  # a match is called weak if every meaning score is below this
RRF_K = 60       # the usual value: a higher number makes the top ranks less dominant


def load_chunks(path):
    """Read the rules file. Each line is one rule."""
    chunks = []
    with open(path, encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def is_valid_on(chunk, day):
    """Return True if the rule was active on this day. Start and end days both count."""
    start = date.fromisoformat(chunk["start"])
    if day < start:
        return False
    if chunk["end"] is None:
        return True
    return day <= date.fromisoformat(chunk["end"])


def filter_chunks(chunks, problem, bank_type, paid_on, complained_on=None):
    """Keep only the rules that match the problem, the bank type and the date."""
    matches = []
    for chunk in chunks:
        if chunk["date_basis"] == "payment":
            day = paid_on
        elif chunk["date_basis"] == "complaint":
            day = complained_on
        else:
            raise ValueError(f"Unknown date_basis in rule {chunk['id']}")

        if chunk["problem"] != problem:
            continue
        if bank_type not in chunk["bank_types"]:
            continue
        if day is None:  # the rule needs a complaint date, but none was given
            continue
        if is_valid_on(chunk, day):
            matches.append(chunk)
    return matches


@lru_cache(maxsize=1)
def load_model():
    """Load the embedding model the first time, then return the same one every time."""
    # Imported here, not at the top, so the filter tests never load the model.
    os.environ["USE_TF"] = "0"
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=None)
def embed_summary(summary):
    """Turn one rule summary into a vector. Each summary is embedded only once."""
    return load_model().encode(summary, normalize_embeddings=True)


def sort_by_score(chunks, scores):
    """Return (rule, score) pairs, best first."""
    return sorted(zip(chunks, scores), key=lambda pair: pair[1], reverse=True)


def rank_by_meaning(question, chunks):
    """Score each rule by how close its meaning is to the question (cosine similarity)."""
    question_vector = load_model().encode(question, normalize_embeddings=True)
    # Both vectors have length 1, so their dot product is the cosine similarity.
    scores = [float(question_vector @ embed_summary(chunk["summary"])) for chunk in chunks]
    return sort_by_score(chunks, scores)


def rank_by_keywords(question, chunks, all_chunks):
    """Score each rule by shared words. Rules with no shared word are left out.

    all_chunks is used to learn which words are rare. A few filtered rules are too few.
    """
    scores = bm25_scores(question, [chunk["summary"] for chunk in all_chunks])
    score_by_id = {chunk["id"]: score for chunk, score in zip(all_chunks, scores)}
    pairs = sort_by_score(chunks, [score_by_id[chunk["id"]] for chunk in chunks])
    return [(chunk, score) for chunk, score in pairs if score > 0]


def merge_rankings(rankings, k=RRF_K):
    """Reciprocal Rank Fusion: add 1 / (k + rank) for each list a rule is in."""
    merged = {}
    for ranking in rankings:
        for rank, rule_id in enumerate(ranking, start=1):
            merged[rule_id] = merged.get(rule_id, 0) + 1 / (k + rank)
    return merged


def rank_hybrid(question, chunks, all_chunks):
    """Merge both rankings. Return (rule, meaning score) pairs, best first."""
    by_meaning = rank_by_meaning(question, chunks)
    by_keywords = rank_by_keywords(question, chunks, all_chunks)
    merged = merge_rankings([
        [chunk["id"] for chunk, _ in by_meaning],
        [chunk["id"] for chunk, _ in by_keywords],
    ])
    # by_meaning is already sorted, and sorting keeps that order for equal merged scores.
    return sorted(by_meaning, key=lambda pair: merged[pair[0]["id"]], reverse=True)


def find_rules(chunks, question, problem, bank_type, paid_on, complained_on=None):
    """Filter first, then rank. Return all matching (rule, meaning score) pairs, best first."""
    matches = filter_chunks(chunks, problem, bank_type, paid_on, complained_on)
    if not matches:
        return []

    return rank_hybrid(question, matches, chunks)


def is_weak_match(results):
    """Return True if no rule is close in meaning to the question."""
    return max(score for _, score in results) < MIN_SCORE
