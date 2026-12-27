import os

import pytest

from ml.predict import MODEL_DIR, IntentClassifier

pytestmark = pytest.mark.skipif(not os.path.isdir(MODEL_DIR), reason="train the model first")


@pytest.fixture(scope="module")
def clf():
    return IntentClassifier()


def test_returns_top_k_sorted_probabilities(clf):
    out = clf.predict("I lost my card", top_k=3)
    assert len(out) == 3
    probs = [p for _, p in out]
    assert probs == sorted(probs, reverse=True)
    assert all(0 <= p <= 1 for p in probs)


def test_known_intent(clf):
    label, _ = clf.predict("My card has not arrived yet, where is it?")[0]
    assert label in {"card_arrival", "card_delivery_estimate", "lost_or_stolen_card"}


def test_empty_input_rejected(clf):
    with pytest.raises(ValueError):
        clf.predict("   ")
