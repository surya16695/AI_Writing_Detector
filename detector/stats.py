import math
import re
from collections import Counter


TOKEN_RE = re.compile(r"\b[\w']+\b")


def tokenize(text):
    return TOKEN_RE.findall(text.lower())


def entropy(text):
    words = tokenize(text)
    freq = Counter(words)
    total = len(words)

    if total == 0:
        return 0

    probs = [c / total for c in freq.values()]
    return -sum(p * math.log2(p) for p in probs)


def burstiness(text):
    sentences = text.split('.')
    lengths = [len(s.split()) for s in sentences if s.strip()]
    if not lengths:
        return 0

    mean = sum(lengths) / len(lengths)
    variance = sum((l - mean) ** 2 for l in lengths) / len(lengths)

    return variance


def token_count(text):
    return len(tokenize(text))


def statistical_features(text):
    return {
        "entropy": entropy(text),
        "burstiness": burstiness(text),
        "token_count": token_count(text),
    }
