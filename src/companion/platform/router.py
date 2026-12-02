"""Routes a member message to one or more skills. A multilingual character n-gram classifier, trained on what
members write (part of it passed through speech-to-text), one score per intent so a message can carry two."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer

from companion.core.settings import settings
from companion.platform.entities import fold


@dataclass
class Router:
    vectorizer: TfidfVectorizer
    model: OneVsRestClassifier
    labels: list[str]
    threshold: float

    def scores(self, texts: Sequence[str]) -> np.ndarray:
        p: np.ndarray = self.model.predict_proba(self.vectorizer.transform([fold(t) for t in texts]))
        return p

    def route(self, texts: Sequence[str]) -> list[tuple[str, ...]]:
        out = []
        for row in self.scores(texts):
            picked = [self.labels[i] for i in np.argsort(-row) if row[i] >= self.threshold][:2]
            out.append(tuple(picked) if picked else (self.labels[int(np.argmax(row))],))
        return out

    def score_of(self, texts: Sequence[str], label: str) -> np.ndarray:
        return self.scores(texts)[:, self.labels.index(label)]


def train(texts: Sequence[str], labels: Sequence[tuple[str, ...]]) -> Router:
    cfg = settings().platform["router"]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=tuple(cfg["ngram"]), max_features=int(cfg["max_features"]), sublinear_tf=True)
    x = vec.fit_transform([fold(t) for t in texts])
    mlb = MultiLabelBinarizer()
    y = mlb.fit_transform(labels)
    model = OneVsRestClassifier(LogisticRegression(C=float(cfg["c"]), max_iter=2000))
    model.fit(x, y)
    return Router(vec, model, [str(c) for c in mlb.classes_], float(cfg["intent_threshold"]))
