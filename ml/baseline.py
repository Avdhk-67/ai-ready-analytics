"""TF-IDF + logistic regression baseline: the bar the fine-tuned model must beat."""
import json
import time

from datasets import load_dataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline


def main():
    ds = load_dataset("PolyAI/banking77")
    t0 = time.time()
    clf = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        LogisticRegression(max_iter=1000, C=20),
    )
    clf.fit(ds["train"]["text"], ds["train"]["label"])
    pred = clf.predict(ds["test"]["text"])
    out = {
        "model": "TF-IDF + LogisticRegression",
        "accuracy": accuracy_score(ds["test"]["label"], pred),
        "macro_f1": f1_score(ds["test"]["label"], pred, average="macro"),
        "train_seconds": round(time.time() - t0, 1),
    }
    print(out)
    json.dump(out, open("ml/results/baseline.json", "w"), indent=2)


if __name__ == "__main__":
    main()
