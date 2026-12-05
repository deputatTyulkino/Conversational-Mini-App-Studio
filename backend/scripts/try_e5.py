import argparse
import json
from pathlib import Path

import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "data/router/models/e5-aug-v1")
    folder = parser.parse_args().model_dir.resolve()
    print(f"Модель: {folder}", flush=True)
    meta = json.loads((folder / "router.json").read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(folder / "encoder")
    encoder = AutoModel.from_pretrained(folder / "encoder").eval()
    head = nn.Linear(encoder.config.hidden_size, len(meta["actions"]))
    head.load_state_dict(torch.load(folder / "head.pt", map_location="cpu", weights_only=True))
    with torch.inference_mode():
        while True:
            try:
                text = input("Запрос (Enter — выход): ").strip()
            except EOFError:
                break
            if not text:
                break
            tokens = tokenizer(meta["prefix"] + text, return_tensors="pt",
                               truncation=True, max_length=meta["max_length"])
            vectors = encoder(**tokens).last_hidden_state
            mask = tokens["attention_mask"].unsqueeze(-1)
            pooled = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
            scores = head(pooled)[0].softmax(dim=0)
            for rank, index in enumerate(scores.argsort(descending=True)[:3], start=1):
                print(f"{rank}. {meta['actions'][index]}  {scores[index]:.1%}")


if __name__ == "__main__":
    main()
