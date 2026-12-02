from __future__ import annotations

from functools import cache

import pytest

from companion.platform.router import Router, train
from companion.world.conversations import training_examples


@cache
def _router() -> Router:
    x, y = training_examples(7, 1500, 0.0)
    return train(x, y)


@pytest.fixture(scope="session")
def router() -> Router:
    return _router()
