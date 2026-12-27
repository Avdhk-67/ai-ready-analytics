"""Find the intent pairs the fine-tuned model confuses most on the test set."""
from collections import Counter

from datasets import load_dataset

from ml.predict import IntentClassifier

clf = IntentClassifier()
ds = load_dataset("PolyAI/banking77")["test"]
names = ds.features["label"].names
pairs, wrong = Counter(), []
for text, y in zip(ds["text"], ds["label"]):
    pred = clf.predict(text, top_k=1)[0][0]
    if pred != names[y]:
        pairs[(names[y], pred)] += 1
        wrong.append((text, names[y], pred))
print(f"{len(wrong)} wrong of {len(ds)}")
with open("ml/results/top_confusions.md", "w") as f:
    f.write("| true intent | predicted | count |\n|---|---|---|\n")
    for (t, p), c in pairs.most_common(8):
        f.write(f"| {t} | {p} | {c} |\n")
    f.write("\nExample mistakes:\n\n")
    for text, t, p in wrong[:5]:
        f.write(f"- \"{text}\" (true: {t}, predicted: {p})\n")
print(open("ml/results/top_confusions.md").read())
