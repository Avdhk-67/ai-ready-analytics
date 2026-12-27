"""Fine-tune DistilBERT on BANKING77 (77 customer-support intents) with a plain PyTorch loop."""
import json
import random
import time

import numpy as np
import torch
from datasets import load_dataset
from sklearn.metrics import accuracy_score, f1_score
from torch.utils.data import DataLoader
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    get_linear_schedule_with_warmup,
)

MODEL = "distilbert-base-uncased"
EPOCHS, BATCH, LR, MAX_LEN, SEED = 4, 32, 5e-5, 64, 42
OUT_DIR = "ml/artifacts/distilbert-banking77"


def set_seed(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s)


def evaluate(model, loader, device):
    model.eval()
    preds, labels = [], []
    with torch.no_grad():
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            logits = model(**{k: v for k, v in batch.items() if k != "labels"}).logits
            preds += logits.argmax(-1).cpu().tolist()
            labels += batch["labels"].cpu().tolist()
    return accuracy_score(labels, preds), f1_score(labels, preds, average="macro")


def main():
    set_seed(SEED)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    ds = load_dataset("PolyAI/banking77")
    names = ds["train"].features["label"].names
    split = ds["train"].train_test_split(test_size=0.1, seed=SEED, stratify_by_column="label")
    tok = AutoTokenizer.from_pretrained(MODEL)

    def prep(d):
        d = d.map(lambda b: tok(b["text"], truncation=True, max_length=MAX_LEN), batched=True)
        return d.rename_column("label", "labels").remove_columns(["text"])

    train, val, test = prep(split["train"]), prep(split["test"]), prep(ds["test"])
    coll = DataCollatorWithPadding(tok)
    tl = DataLoader(train, batch_size=BATCH, shuffle=True, collate_fn=coll)
    vl = DataLoader(val, batch_size=64, collate_fn=coll)
    sl = DataLoader(test, batch_size=64, collate_fn=coll)

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL, num_labels=len(names),
        id2label=dict(enumerate(names)), label2id={n: i for i, n in enumerate(names)},
    ).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    total = EPOCHS * len(tl)
    sched = get_linear_schedule_with_warmup(opt, int(0.06 * total), total)

    history, t0 = [], time.time()
    for epoch in range(1, EPOCHS + 1):
        model.train()
        run = 0.0
        for i, batch in enumerate(tl, 1):
            batch = {k: v.to(device) for k, v in batch.items()}
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad()
            run += loss.item()
            if i % 50 == 0:
                print(f"epoch {epoch} step {i}/{len(tl)} loss {run / i:.4f}", flush=True)
        acc, f1 = evaluate(model, vl, device)
        history.append({"epoch": epoch, "train_loss": run / len(tl), "val_accuracy": acc, "val_macro_f1": f1})
        print(history[-1], flush=True)

    acc, f1 = evaluate(model, sl, device)
    result = {"model": MODEL + " (fine-tuned)", "accuracy": acc, "macro_f1": f1,
              "train_seconds": round(time.time() - t0, 1), "device": device,
              "epochs": EPOCHS, "batch_size": BATCH, "lr": LR, "history": history}
    print({k: v for k, v in result.items() if k != "history"}, flush=True)
    json.dump(result, open("ml/results/finetuned.json", "w"), indent=2)
    model.save_pretrained(OUT_DIR); tok.save_pretrained(OUT_DIR)


if __name__ == "__main__":
    main()
