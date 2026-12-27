"""Plot baseline vs fine-tuned results and training curve from results/*.json."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

base = json.load(open("ml/results/baseline.json"))
ft = json.load(open("ml/results/finetuned.json"))

fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
names = ["TF-IDF +\nLogReg", "DistilBERT\nfine-tuned"]
accs = [base["accuracy"] * 100, ft["accuracy"] * 100]
bars = a.bar(names, accs, color=["#9aa0a6", "#1a73e8"])
a.set_ylim(80, 100); a.set_ylabel("Test accuracy (%)"); a.set_title("BANKING77 test set (3,080 messages)")
for r, v in zip(bars, accs):
    a.text(r.get_x() + r.get_width() / 2, v + 0.3, f"{v:.1f}%", ha="center", fontweight="bold")

h = ft["history"]
b.plot([x["epoch"] for x in h], [x["train_loss"] for x in h], marker="o", label="train loss")
b2 = b.twinx()
b2.plot([x["epoch"] for x in h], [x["val_accuracy"] * 100 for x in h], marker="s", color="#188038", label="val accuracy")
b.set_xlabel("Epoch"); b.set_ylabel("Train loss"); b2.set_ylabel("Validation accuracy (%)"); b.set_title("Fine-tuning curve")
b.set_xticks([x["epoch"] for x in h])
fig.tight_layout(); fig.savefig("ml/results/comparison.png", dpi=160)
print("saved results/comparison.png")
