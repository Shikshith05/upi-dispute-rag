"""BM25 keyword search in plain Python: score rules by the words they share with a question."""

import math
import re
from collections import Counter

K1 = 1.5  # how much repeating a word helps; higher means repeats count for more
B = 0.75  # how much long texts are marked down; 0 means not at all

# Very common words say nothing about the topic, so they are ignored.
COMMON_WORDS = set(
    "a an and any are as at be but by can did do does for from had has have he her his i if in is "
    "it its me my of on or our she so that the their them they this to was we were what when "
    "will with you your".split()
)


def split_words(text):
    """Return the useful words in lower case: "My OTP was shared" -> ["otp", "shared"]."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in COMMON_WORDS]


def word_rarity(word, documents):
    """Return a high number for a rare word and a low number for a common one (IDF)."""
    total = len(documents)
    containing = sum(1 for document in documents if word in document)
    return math.log(1 + (total - containing + 0.5) / (containing + 0.5))


def bm25_scores(question, texts):
    """Return one BM25 score for each text. Zero means no shared words."""
    documents = [Counter(split_words(text)) for text in texts]
    lengths = [sum(document.values()) for document in documents]
    average_length = sum(lengths) / len(lengths)

    scores = [0.0] * len(texts)
    for word in set(split_words(question)):
        rarity = word_rarity(word, documents)
        for index, document in enumerate(documents):
            count = document[word]
            length_penalty = 1 - B + B * lengths[index] / average_length
            scores[index] += rarity * count * (K1 + 1) / (count + K1 * length_penalty)
    return scores
