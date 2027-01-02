"""Find the RBI rules that match a UPI problem: filter first, then rank by meaning."""

import json
import os
from datetime import date

MODEL_NAME = "all-MiniLM-L6-v2"
TOP_K = 3        # ask.py shows this many rules as the best matches
MIN_SCORE = 0.3  # ask.py warns about a weak match below this score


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


def rank_chunks(question, chunks):
    """Score each rule against the question. Return (rule, score) pairs, best first."""
    # Imported here, not at the top, so the filter tests never load the model.
    os.environ["USE_TF"] = "0"
    from sentence_transformers import SentenceTransformer, util

    model = SentenceTransformer(MODEL_NAME)
    question_vector = model.encode(question)
    chunk_vectors = model.encode([chunk["summary"] for chunk in chunks])
    scores = util.cos_sim(question_vector, chunk_vectors)[0].tolist()

    pairs = list(zip(chunks, scores))
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs


def find_rules(chunks, question, problem, bank_type, paid_on, complained_on=None):
    """Filter first, then rank. Return all matching (rule, score) pairs, best first."""
    matches = filter_chunks(chunks, problem, bank_type, paid_on, complained_on)
    if not matches:
        return []

    return rank_chunks(question, matches)
