import argparse
from collections import defaultdict
from hashlib import file_digest, sha256
import json
from pathlib import Path
from statistics import mean

import torch
from torch.nn import functional as F

from chuan_hoa_dia_chi import catalog as catalog_module
from chuan_hoa_dia_chi.catalog import group_path
from chuan_hoa_dia_chi.khoi_phuc.cham_hanh_chinh import encoding, model as matcher_model
from chuan_hoa_dia_chi.khoi_phuc.cham_hanh_chinh.encoding import encode_texts
from chuan_hoa_dia_chi.khoi_phuc.cham_hanh_chinh.model import CharMatcher

from .data import FOLDS, MODELS, encode_fold, load_catalogs, read_fold


# Source hashes stored by the Colab run before the code was split into packages.
LEGACY_CODE_HASHES = {
    "__init__.py": "631d5bf7519244b9d4c86cd34cb1a2a489ddde2f6fc826c41ff67e12031b8d97",
    "data.py": "332628ea0f3812f9652d851216ab444634e6aa9a9a544379f276e93fc8eca0c9",
    "network.py": "46363e303b8b337eec9e63ff30d4d67480754143c035e33922e3d2a0c4c5d1a6",
    "train.py": "e471aad699d54aca4357f125622d4cd000174b8537d3d9ffe6505eff97cdaf86",
}


def compatible_config(saved, current):
    legacy = current | {"schema": 1, "fingerprints": current["fingerprints"] | {"ma_nguon": LEGACY_CODE_HASHES}}
    return saved == current or saved == legacy


def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def checkpoint(path, value):
    temp = path.with_suffix(".pt.tmp")
    torch.save(value, temp)
    temp.replace(path)


def candidates_tensor(catalog, device):
    width = max(map(len, catalog.children))
    rows = [group + [-1] * (width - len(group)) for group in catalog.children]
    return torch.tensor(rows, device=device)


def fit_epoch(model, corpus, names, children, optimizer, batch_size, generator):
    model.train()
    order = torch.randperm(len(corpus.targets), generator=generator, device=corpus.targets.device)
    # Keep siblings together to encode fewer candidate names per optimizer step.
    order = order[torch.argsort(corpus.parents[order], stable=True)]
    batches = order.split(batch_size)
    batch_order = torch.randperm(len(batches), generator=generator, device=corpus.targets.device).tolist()
    train_loss = torch.zeros((), device=corpus.targets.device)
    for batch_number in batch_order:
        indices = batches[batch_number]
        optimizer.zero_grad(set_to_none=True)
        candidates = children[corpus.parents[indices]]
        unique, inverse = torch.unique(candidates.clamp_min(0), return_inverse=True)
        query_vectors = model.encode(corpus.queries[indices])
        name_vectors = model.encode(names[unique])[inverse]
        logits = model.score(query_vectors, name_vectors, candidates.ge(0))
        loss = F.cross_entropy(logits, corpus.targets[indices])
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
        optimizer.step()
        train_loss += loss.detach() * len(indices)
    return train_loss.item() / len(corpus.targets)


def summarize(correct1, correct3, mask):
    count = int(mask.sum())
    if count == 0:
        return {"mau": 0, "top_1": None, "top_3": None}
    return {"mau": count, "top_1": float(correct1[mask].float().mean()),
            "top_3": float(correct3[mask].float().mean())}


@torch.inference_mode()
def evaluate(model, corpus, names, children, batch_size, groups):
    model.eval()
    name_vectors = torch.cat([model.encode(batch) for batch in names.split(512)])
    first, third = [], []
    loss = torch.zeros((), device=names.device)
    for start in range(0, len(corpus.targets), batch_size):
        index = slice(start, start + batch_size)
        candidates = children[corpus.parents[index]]
        logits = model.score(model.encode(corpus.queries[index]), name_vectors[candidates.clamp_min(0)],
                             candidates.ge(0))
        truth = corpus.targets[index]
        loss += F.cross_entropy(logits, truth, reduction="sum")
        most_likely = logits.topk(min(3, logits.shape[1]), dim=1).indices
        correct = most_likely.eq(truth.unsqueeze(1))
        first.append(correct[:, 0].cpu())
        third.append(correct.any(dim=1).cpu())
    first, third = torch.cat(first), torch.cat(third)
    return {
        "loss": loss.item() / len(corpus.targets),
        **{key: summarize(first, third, mask) for key, mask in groups.items()},
    }


def validation_groups(train, validation):
    labels = defaultdict(set)
    for sample in train:
        labels[sample.key].add(sample.target)
    seen = torch.tensor([sample.key in labels for sample in validation])
    for sample in validation:
        labels[sample.key].add(sample.target)
    ambiguous = torch.tensor([len(labels[sample.key]) > 1 for sample in validation])
    cases = torch.tensor([sample.case for sample in validation])
    return {
        "toan_bo": torch.ones(len(validation), dtype=torch.bool),
        "doan_da_gap": seen,
        "doan_chua_gap": ~seen,
        "nhieu_ma_tham_chieu": ambiguous,
        "mot_ma_tham_chieu": ~ambiguous,
        **{f"ca_{case:02d}": cases == case for case in range(21)},
    }


def run_fold(args, model_key, catalog, folds, fold, fingerprints, device):
    era, level = model_key
    train = [sample for part in FOLDS if part != fold for sample in folds[part]]
    validation = folds[fold]
    groups = validation_groups(train, validation)
    alphabet_chars = set("".join(catalog.names))
    for sample in train:
        alphabet_chars.update(sample.text)
    alphabet = {char: index for index, char in enumerate(sorted(alphabet_chars), 2)}
    directory = (args.out / group_path(era, level)) / fold
    directory.mkdir(parents=True, exist_ok=True)
    config = {"schema": 2, "cay": era, "cap": level, "fold": fold, "epochs": args.epochs,
              "batch": args.batch_size, "lr": args.lr, "seed": args.seed, "limit": args.limit,
              "fingerprints": fingerprints, "alphabet": alphabet}

    torch.manual_seed(args.seed)
    model = CharMatcher(len(alphabet) + 2).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    last = directory / "last.pt"
    history, best_weights, best_epoch = [], None, 0
    saved_config = config
    if last.is_file():
        state = torch.load(last, weights_only=True, map_location="cpu")
        if not compatible_config(state["config"], config):
            raise ValueError(f"Cấu hình và checkpoint khác nhau: {last}")
        history, best_weights, best_epoch = state["history"], state["best_weights"], state["best_epoch"]
        model.load_state_dict(state["weights"])
        optimizer.load_state_dict(state["optimizer"])
        if len(history) == args.epochs:
            saved_config = state["config"]

    if len(history) < args.epochs:
        training = encode_fold(train, alphabet, device)
        valid = encode_fold(validation, alphabet, device)
        names = encode_texts(catalog.names, alphabet).to(device)
        children = candidates_tensor(catalog, device)
        for epoch in range(len(history) + 1, args.epochs + 1):
            generator = torch.Generator(device=device).manual_seed(args.seed + epoch)
            loss = fit_epoch(model, training, names, children, optimizer, args.batch_size, generator)
            metrics = evaluate(model, valid, names, children, args.batch_size, groups)
            history.append({"epoch": epoch, "train_loss": loss, "validation": metrics})
            previous = history[best_epoch - 1]["validation"] if best_epoch else None
            if previous is None or (metrics["toan_bo"]["top_1"], -metrics["loss"]) > (
                previous["toan_bo"]["top_1"], -previous["loss"]
            ):
                best_epoch = epoch
                best_weights = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}
            checkpoint(last, {"config": config, "weights": model.state_dict(), "optimizer": optimizer.state_dict(),
                              "history": history, "best_weights": best_weights, "best_epoch": best_epoch})
            print(f"{era}/{level}/{fold} epoch {epoch}/{args.epochs} loss {loss:.4f} "
                  f"val top1 {metrics['toan_bo']['top_1']:.2%} top3 {metrics['toan_bo']['top_3']:.2%}",
                  flush=True)

    summary = {"cay": era, "cap": level, "fold": fold, "mau_train": len(train), "mau_validation": len(validation),
               "epoch_tot_nhat": best_epoch, "tot_nhat": history[best_epoch - 1]["validation"], "lich_su": history}
    checkpoint(directory / "best.pt", {"config": saved_config, "weights": best_weights})
    write_json(directory / "ket_qua.json", summary)
    return summary


def run(args):
    device = torch.device(args.device)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("Runtime hiện tại chưa cấp GPU CUDA.")
    if device.type == "cpu":
        torch.set_num_threads(min(4, torch.get_num_threads()))
    paths = sorted((args.data / "goc" / "danh_muc_hanh_chinh").glob("*.json"))
    catalog_hashes = {path.name: file_hash(path) for path in paths}
    code_paths = (Path(__file__), Path(__file__).with_name("data.py"), Path(catalog_module.__file__),
                  Path(encoding.__file__), Path(matcher_model.__file__))
    code_hashes = {
        path.name: sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest() for path in code_paths
    }
    catalogs = load_catalogs(args.data)
    dataset = args.data / "du_lieu_khoi_phuc" / "cham_hanh_chinh"
    args.out.mkdir(parents=True, exist_ok=True)
    targets = list(catalogs) if args.model == "all" else [tuple(args.model.split("/"))]
    report = {}
    for era, level in targets:
        print(f"Đọc dữ liệu {era}/{level}", flush=True)
        catalog = catalogs[era, level]
        folds = {fold: read_fold(dataset, era, level, fold, catalog, args.limit) for fold in FOLDS}
        hashes = {fold: file_hash(dataset / group_path(era, level) / f"{fold}.jsonl.gz") for fold in FOLDS}
        results = [run_fold(args, (era, level), catalog, folds, fold,
                            {"danh_muc": catalog_hashes, "du_lieu": hashes, "ma_nguon": code_hashes}, device)
                   for fold in FOLDS if args.fold in ("all", fold)]
        report[f"{era}/{level}"] = {
            "fold": [item["fold"] for item in results],
            "top_1_trung_binh": mean(item["tot_nhat"]["toan_bo"]["top_1"] for item in results),
            "top_3_trung_binh": mean(item["tot_nhat"]["toan_bo"]["top_3"] for item in results),
            "epoch_tot_nhat": [item["epoch_tot_nhat"] for item in results],
        }
        write_json((args.out / group_path(era, level)) / ("cv.json" if args.fold == "all" else f"cv-{args.fold}.json"), report[f"{era}/{level}"])
    name = f"cv-{args.model.replace('/', '-')}-{args.fold}.json"
    write_json(args.out / name, report)


def main():
    parser = argparse.ArgumentParser(description="Huấn luyện bộ chấm riêng theo cây và cấp")
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", choices=["all"] + [f"{era}/{level}" for era in MODELS for level in MODELS[era]], default="all")
    parser.add_argument("--fold", choices=["all", *FOLDS], default="all")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--lr", type=float, default=0.003)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn mỗi fold khi chạy thử")
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1 or args.lr <= 0 or args.limit < 0:
        parser.error("Số epoch, batch và learning rate phải dương. Giới hạn fold có thể bằng 0.")
    run(args)


if __name__ == "__main__":
    main()
