"""Load the fine-tuned model and return the top-k intents for a message."""
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL_DIR = "ml/artifacts/distilbert-banking77"


class IntentClassifier:
    def __init__(self, model_dir: str = MODEL_DIR):
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).eval()

    def predict(self, text: str, top_k: int = 3) -> list[tuple[str, float]]:
        if not text or not text.strip():
            raise ValueError("text must be a non-empty string")
        enc = self.tok(text, return_tensors="pt", truncation=True, max_length=64)
        with torch.no_grad():
            probs = self.model(**enc).logits.softmax(-1)[0]
        top = probs.topk(top_k)
        return [(self.model.config.id2label[i.item()], round(p.item(), 4))
                for p, i in zip(top.values, top.indices)]
