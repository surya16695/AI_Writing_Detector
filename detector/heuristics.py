import re
from collections import Counter


TOKEN_RE = re.compile(r"\b[\w']+\b")


def tokenize(text):
    return TOKEN_RE.findall(text.lower())


def sentence_length_variance(text):
    sentences = re.split(r'[.!?]', text)
    lengths = [len(s.split()) for s in sentences if s.strip()]
    if not lengths:
        return 0
    mean = sum(lengths) / len(lengths)
    variance = sum((l - mean) ** 2 for l in lengths) / len(lengths)
    return variance


def normalized_variance(text):
    return min(1.0, sentence_length_variance(text) / 25)


def repetition_score(text):
    words = tokenize(text)
    counter = Counter(words)
    repeated = sum(c - 1 for _, c in counter.items() if c > 1)
    return repeated / len(words) if words else 0


def bigram_repetition_score(text):
    words = tokenize(text)
    bigrams = list(zip(words, words[1:]))
    counter = Counter(bigrams)
    repeated = sum(c - 1 for _, c in counter.items() if c > 1)
    return repeated / len(bigrams) if bigrams else 0


def sentence_opener_repetition(text):
    sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]
    openers = []
    for sentence in sentences:
        tokens = tokenize(sentence)
        if tokens:
            openers.append(" ".join(tokens[:2]))

    counter = Counter(openers)
    repeated = sum(c - 1 for _, c in counter.items() if c > 1)
    return repeated / len(openers) if openers else 0


def predictability_score(text):
    words = tokenize(text)
    unique_ratio = len(set(words)) / len(words) if words else 0
    return unique_ratio


def average_token_length(text):
    words = tokenize(text)
    return sum(len(word) for word in words) / len(words) if words else 0


def heuristic_score(text):
    var = sentence_length_variance(text)
    normalized_var = normalized_variance(text)
    rep = repetition_score(text)
    bigram_rep = bigram_repetition_score(text)
    opener_rep = sentence_opener_repetition(text)
    pred = predictability_score(text)
    avg_token_len = average_token_length(text)

    # Higher score means more human-like variation.
    score = (
        (normalized_var * 0.45)
        + (pred * 0.3)
        + (min(avg_token_len / 6, 1.0) * 0.1)
        - (rep * 0.45)
        - (bigram_rep * 0.8)
        - (opener_rep * 0.5)
    )

    return {
        "variance": var,
        "normalized_variance": round(normalized_var, 4),
        "repetition": rep,
        "bigram_repetition": round(bigram_rep, 4),
        "sentence_opener_repetition": round(opener_rep, 4),
        "predictability": pred,
        "average_token_length": round(avg_token_len, 4),
        "score": round(score, 4)
    }
