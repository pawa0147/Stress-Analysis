from __future__ import annotations

import html
import re
from typing import Iterable

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

CONTRACTIONS = {
    "won't": "will not",
    "can't": "cannot",
    "shan't": "shall not",
    "n't": " not",
    "'re": " are",
    "'s": " is",
    "'m": " am",
    "'ll": " will",
    "'ve": " have",
    "'d": " would",
}

I_WORDS = {"i", "me", "my", "myself", "mine"}
WE_WORDS = {"we", "us", "our", "ours"}
OTHER_PRONOUNS = {"he", "she", "they", "them", "him", "her", "his", "their"}
NEGATION_WORDS = {"not", "no", "never", "nothing", "none", "neither", "nowhere", "hardly", "cannot"}

POS_LEX = {
    "good", "great", "happy", "love", "better", "best", "calm", "safe", "thank",
    "thankful", "grateful", "hope", "hopeful", "relief", "relieved", "amazing",
    "kind", "sweet", "enjoy", "joy", "proud", "peace", "win", "won", "helped",
    "support", "friend",
}

NEG_LEX = {
    "stress", "stressed", "anxious", "anxiety", "panic", "worry", "worried",
    "scared", "fear", "afraid", "nervous", "overwhelmed", "help", "hurt", "pain",
    "cry", "crying", "sad", "depressed", "depression", "tired", "exhausted",
    "angry", "hate", "die", "alone", "hopeless", "broke", "debt", "rent",
    "fired", "abuse", "abused", "hit", "traumatized", "ptsd", "nightmare",
    "terrified", "helpless", "guilty", "shame", "suffering", "struggling",
    "miserable", "suicide", "kill", "lost", "fail", "failed", "crisis",
    "emergency", "homeless", "evicted", "divorce", "cheated",
}


def clean_text(text: str) -> str:
    value = html.unescape(str(text or "")).lower()
    value = re.sub(r"http\S+|www\.\S+|r/\w+|u/\w+", " ", value)
    for k, v in CONTRACTIONS.items():
        value = value.replace(k, v)
    value = re.sub(r"[^a-z0-9\s!?.,-]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


class PsycholinguisticExtractor(BaseEstimator, TransformerMixin):
    """Extract interpretable stress, pronoun, negation, sentiment, and punctuation signals."""

    def fit(self, X: Iterable[str], y=None):
        return self

    def transform(self, X: Iterable[str]) -> np.ndarray:
        rows = []
        for raw in X:
            s = html.unescape(str(raw or ""))
            toks = re.findall(r"[a-z]+", s.lower())
            wc = max(len(toks), 1)
            pos_cnt = sum(1 for w in toks if w in POS_LEX)
            neg_cnt = sum(1 for w in toks if w in NEG_LEX)
            rows.append([
                float(np.log1p(wc)),
                sum(len(w) for w in toks) / wc,
                sum(1 for w in toks if w in I_WORDS) / wc,
                sum(1 for w in toks if w in WE_WORDS) / wc,
                sum(1 for w in toks if w in OTHER_PRONOUNS) / wc,
                sum(1 for w in toks if w in NEGATION_WORDS) / wc,
                pos_cnt / wc,
                neg_cnt / wc,
                (pos_cnt - neg_cnt) / wc,
                s.count("?") / max(len(s), 1) * 100.0,
                s.count("!") / max(len(s), 1) * 100.0,
                sum(1 for c in s if c.isupper()) / max(len(s), 1),
            ])
        return np.array(rows, dtype=float)
