import argparse
import json
import random
from collections import Counter
from pathlib import Path

import torch
from sklearn.model_selection import GroupShuffleSplit
from torch import nn
from torch.utils.data import DataLoader
from transformers import AutoModel, AutoTokenizer


ROOT = Path(__file__).resolve().parent
BASE = "intfloat/multilingual-e5-small"
SEED = 42

ACTIONS = [
    "research_board",
    "project_planner",
    "data_explorer",
    "none",
    "ask:data_explorer+project_planner",
    "ask:data_explorer+research_board",
    "ask:project_planner+research_board",
]


def read_corpus(paths=None):
    rows = []
    if paths is None:
        paths = sorted((ROOT.parents[1] / "corpus" / "synthetic_raw").glob("batch_*.jsonl"))
    for path in paths:
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            action = row["label"]
            if action == "ask":
                action = "ask:" + "+".join(sorted(row["pair"]))
            rows.append({
                "id": f"{path.stem}:{i}",
                "text": row["text"],
                "group": row["scenario_id"],
                "target": ACTIONS.index(action),
            })
    if not rows:
        raise ValueError("В corpus/synthetic_raw нет записей")
    return rows


class Router(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = AutoModel.from_pretrained(BASE)
        self.head = nn.Linear(self.encoder.config.hidden_size, len(ACTIONS))

    def forward(self, tokens):
        vectors = self.encoder(**tokens).last_hidden_state
        mask = tokens["attention_mask"].unsqueeze(-1)
        pooled = (vectors * mask).sum(dim=1) / mask.sum(dim=1)
        return self.head(pooled)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--supplement", type=Path, help="Дополнительный JSONL только для train")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    random.seed(SEED)
    torch.manual_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    rows = read_corpus()
    if args.limit:
        rows = random.Random(SEED).sample(rows, min(args.limit, len(rows)))

    split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    train_idx, val_idx = next(split.split(rows, groups=[r["group"] for r in rows]))
    train = [rows[i] for i in train_idx]
    val = [rows[i] for i in val_idx]
    if args.supplement:
        extra = read_corpus([args.supplement])
        known = {" ".join(row["text"].casefold().split()) for row in rows}
        held_out = {row["group"] for row in val}
        for row in extra:
            key = " ".join(row["text"].casefold().split())
            if key in known or row["group"] in held_out:
                raise ValueError(f"Пересечение данных: {row['id']}")
            known.add(key)
        train.extend(extra)
    print(f"Устройство: {device}. Train: {len(train)}, validation: {len(val)}", flush=True)

    # Сохраняем ID, чтобы на тех же строках оценить TF-IDF и следующие модели.
    split_ids = {
        "train": [row["id"] for row in train],
        "validation": [row["id"] for row in val],
    }
    (args.out / "split.json").write_text(json.dumps(split_ids), encoding="utf-8")

    tokenizer = AutoTokenizer.from_pretrained(BASE)
    model = Router().to(device)

    def collate(batch):
        tokens = tokenizer(
            ["query: " + r["text"] for r in batch],
            padding=True, truncation=True, max_length=128, return_tensors="pt",
        ).to(device)
        targets = torch.tensor([r["target"] for r in batch], device=device)
        return tokens, targets

    train_loader = DataLoader(
        train, batch_size=args.batch_size, shuffle=True, collate_fn=collate,
    )
    val_loader = DataLoader(val, batch_size=args.batch_size, collate_fn=collate)

    optimizer = torch.optim.AdamW([
        {"params": model.encoder.parameters(), "lr": 2e-5},
        {"params": model.head.parameters(), "lr": 5e-4},
    ])
    loss_fn = nn.CrossEntropyLoss()
    best = -1.0

    for epoch in range(1, args.epochs + 1):
        model.train()
        for step, (tokens, targets) in enumerate(train_loader, 1):
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(tokens), targets)
            loss.backward()
            optimizer.step()
            if step == 1 or step % 25 == 0:
                print(f"Эпоха {epoch}, шаг {step}/{len(train_loader)}, "
                      f"loss={loss.item():.3f}", flush=True)

        model.eval()
        predicted = []
        with torch.inference_mode():
            for tokens, _ in val_loader:
                predicted.extend(model(tokens).argmax(dim=1).tolist())

        gold = [r["target"] for r in val]
        correct = sum(p == g for p, g in zip(predicted, gold))
        accuracy = correct / len(gold)
        print(f"Эпоха {epoch}: {correct}/{len(gold)} = {accuracy:.2%}", flush=True)

        if accuracy > best:
            best = accuracy
            model.encoder.save_pretrained(args.out / "encoder")
            tokenizer.save_pretrained(args.out / "encoder")
            torch.save(model.head.state_dict(), args.out / "head.pt")
            meta = {"actions": ACTIONS, "prefix": "query: ", "max_length": 128,
                    "pooling": "masked_mean", "best_epoch": epoch, "accuracy": accuracy}
            (args.out / "router.json").write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8",
            )
            with (args.out / "predictions.jsonl").open("w", encoding="utf-8") as f:
                for r, p in zip(val, predicted):
                    result = {"id": r["id"], "text": r["text"],
                              "expected": ACTIONS[r["target"]], "predicted": ACTIONS[p]}
                    f.write(json.dumps(result, ensure_ascii=False) + "\n")
            totals = Counter(gold)
            hits = Counter(g for g, p in zip(gold, predicted) if g == p)
            for i, action in enumerate(ACTIONS):
                print(f"  {action}: {hits[i]}/{totals[i]}")
    print(f"Лучшая validation accuracy: {best:.2%}. Модель: {args.out.resolve()}")


if __name__ == "__main__":
    main()
