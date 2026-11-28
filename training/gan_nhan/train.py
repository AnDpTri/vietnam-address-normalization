import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import file_digest
import json
import math
from pathlib import Path
import random

import torch

from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.encoding import KINDS, TAGS, decode_bio, trim_span_edges
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.model import PHOBERT_DECODER, CharCNNCRF, PhoBERTTagger

from .data import FOLDS, SPLITS, batch_indices, collate, prepare, read_split, vocabulary


DEFAULTS = {"char_cnn_crf": (6, 64, 1, 0.001), "phobert": (3, 16, 2, 0.00002)}


@dataclass
class Score:
    examples: int = 0
    exact: int = 0
    gold: int = 0
    predicted: int = 0
    correct: int = 0

    def add(self, gold, predicted):
        self.examples += 1
        self.exact += gold == predicted
        self.gold += len(gold)
        self.predicted += len(predicted)
        self.correct += len(gold & predicted)

    def export(self):
        return {"so_cau": self.examples, "exact_match": self.exact / self.examples if self.examples else 0,
                **prf(self.correct, self.predicted, self.gold)}


def prf(correct, predicted, gold):
    return {"precision": correct / predicted if predicted else 0, "recall": correct / gold if gold else 0,
            "f1": (2 * correct) / (predicted + gold) if predicted + gold else 0,
            "so_doan_dung": correct, "so_doan_du_doan": predicted, "so_doan_tham_chieu": gold}


@torch.no_grad()
def evaluate(model, corpus, batch_size, device, trim_whitespace=False):
    model.eval()
    total = Score()
    difficulties, cases = defaultdict(Score), defaultdict(Score)
    gold_counts, pred_counts, correct_counts = Counter(), Counter(), Counter()
    sample = []
    for indices in batch_indices(corpus, batch_size, None):
        inputs, _ = collate(corpus, indices, device)
        tags = model.decode(model(**inputs), inputs["char_mask"]).cpu().tolist()
        for index, row in zip(indices, tags):
            example = corpus.examples[index]
            guessed = decode_bio(row[:len(example.text)])
            if trim_whitespace:
                guessed = trim_span_edges(example.text, guessed)
            gold, predicted = set(example.spans), set(guessed)
            total.add(gold, predicted)
            difficulties[example.difficulty].add(gold, predicted)
            cases[example.case].add(gold, predicted)
            gold_counts.update(span[2] for span in gold)
            pred_counts.update(span[2] for span in predicted)
            correct_counts.update(span[2] for span in gold & predicted)
            if len(sample) < 4:
                sample.append({"id": example.identifier, "cau_dau_vao": example.text,
                               "tham_chieu": example.spans, "du_doan": guessed})
    return {"toan_bo": total.export(), "theo_muc_do": {key: value.export() for key, value in sorted(difficulties.items())},
            "theo_ca": {key: value.export() for key, value in sorted(cases.items())},
            "theo_nhan": {kind: prf(correct_counts[kind], pred_counts[kind], gold_counts[kind]) for kind in KINDS},
            "vi_du": sample}


def json_file(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def save_weights(path, checkpoint):
    temp = path.with_suffix(path.suffix + ".tmp")
    torch.save(checkpoint, temp)
    temp.replace(path)


def optimizer_for(model, name, lr):
    if name == "char_cnn_crf":
        return torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    head = [parameter for name, parameter in model.named_parameters() if not name.startswith("backbone.")]
    return torch.optim.AdamW([{"params": model.backbone.parameters()}, {"params": head, "lr": lr * 10}],
                             lr=lr, weight_decay=0.01)


def train_epoch(model, corpus, optimizer, scheduler, scaler, args, device, epoch):
    model.train()
    optimizer.zero_grad(set_to_none=True)
    batches = math.ceil(len(corpus.examples) / args.batch_size)
    loss_sum = 0.0
    count = 0
    last_logged = 0
    for step, indices in enumerate(batch_indices(corpus, args.batch_size, args.seed + epoch)):
        inputs, tags = collate(corpus, indices, device)
        window_start = step - step % args.accumulate
        divisor = min(args.accumulate, batches - window_start)
        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=scaler.is_enabled()):
            emissions = model(**inputs)
            loss = model.loss(emissions, tags, inputs["char_mask"])
        scaler.scale(loss / divisor).backward()
        if (step + 1) % args.accumulate == 0 or step + 1 == batches:
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scale_before = scaler.get_scale()
            scaler.step(optimizer)
            scaler.update()
            if scaler.get_scale() >= scale_before:
                scheduler.step()
            optimizer.zero_grad(set_to_none=True)
        loss_sum += loss.detach().item() * len(indices)
        count += len(indices)
        if step + 1 - last_logged >= args.log_every or step + 1 == batches:
            print(json.dumps({"epoch": epoch, "batch": step + 1, "tong_batch": batches,
                              "loss": round(loss_sum / count, 5)}, ensure_ascii=False), flush=True)
            last_logged = step + 1
    return loss_sum / count


def data_fingerprints(directory, files):
    checksums = {}
    for split in files:
        with (directory / f"{split}.jsonl.gz").open("rb") as file:
            checksums[split] = file_digest(file, "sha256").hexdigest()
    return checksums


def choose_device(option):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if option == "auto" else torch.device(option)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA chưa khả dụng. Hãy bật GPU trước khi chạy.")
    return device


def training_parts(args):
    if args.validation_fold:
        return {"train": tuple(fold for fold in FOLDS if fold != args.validation_fold), "dev": (args.validation_fold,)}
    if args.final:
        return {"train": FOLDS, "test": ("test",)}
    return {split: (split,) for split in SPLITS}


def read_parts(directory, parts, limit):
    examples = []
    quota, remainder = divmod(limit, len(parts))
    for index, part in enumerate(parts):
        rows = quota + (index < remainder)
        if not limit or rows:
            examples.extend(read_split(directory, part, rows))
    return examples


def run(args):
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = choose_device(args.device)
    if device.type == "cpu" and args.cpu_threads:
        torch.set_num_threads(args.cpu_threads)
    output = args.out.resolve()
    best_path, last_path = output / "best.pt", output / "last.pt"
    restart_first_fold_epoch = bool(args.resume and args.validation_fold and best_path.is_file() and not last_path.is_file())
    if args.resume and not (last_path.is_file() and (args.final or best_path.is_file())) and not restart_first_fold_epoch:
        raise FileNotFoundError("Thiếu checkpoint cần thiết để tiếp tục huấn luyện")
    if not args.resume and (best_path.exists() or last_path.exists()):
        raise FileExistsError("Thư mục đã có checkpoint. Dùng --resume hoặc chọn thư mục kết quả mới.")
    output.mkdir(parents=True, exist_ok=True)
    print(f"Mô hình {args.model} · thiết bị {device}", flush=True)
    parts = training_parts(args)
    sources = {split: read_parts(args.data, files, args.limit_train if split == "train" else args.limit_eval)
               for split, files in parts.items() if not (args.final and split == "test")}
    char_vocab = vocabulary(sources["train"])
    pho_input = None
    pretrained = None
    if args.model == "phobert":
        from transformers import AutoModel
        from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.phobert_input import MODEL_ID, MODEL_REVISION, POSITIONS, VNCORE_REVISION, PhoInput, assets

        model_dir, seg_dir = assets((args.assets_dir or output.parent / "tai_nguyen").resolve(), args.pretrained_model, args.vncorenlp_dir)
        pho_input = PhoInput(model_dir, seg_dir)
        backbone = AutoModel.from_pretrained(model_dir, trust_remote_code=False, add_pooling_layer=False)
        if len(pho_input.tokenizer) != backbone.get_input_embeddings().num_embeddings:
            raise ValueError("Từ điển PhoBERT không khớp số hàng của bảng embedding")
        model = PhoBERTTagger(backbone, len(char_vocab) + 2, POSITIONS)
        pretrained = {"model": MODEL_ID, "revision": MODEL_REVISION, "vncorenlp_revision": VNCORE_REVISION,
                      "tokenizer": "PhobertTokenizer",
                      "tai_nguyen_chi_dinh": bool(args.pretrained_model or args.vncorenlp_dir)}
    else:
        model = CharCNNCRF(len(char_vocab) + 2)
    model.to(device)

    corpora, fallback_counts = {}, {}
    for split in sources:
        before = pho_input.fallbacks if pho_input else 0
        corpora[split] = prepare(sources[split], char_vocab, pho_input)
        fallback_counts[split] = pho_input.fallbacks - before if pho_input else 0
        print(f"Đã chuẩn bị {split} · {len(sources[split]):,} câu · {fallback_counts[split]:,} lượt dùng BPE trên chuỗi gốc", flush=True)

    settings = {"model": args.model, "seed": args.seed, "epochs": args.epochs, "batch_size": args.batch_size,
                "accumulate": args.accumulate, "lr": args.lr, "limit_train": args.limit_train,
                "limit_eval": args.limit_eval, "fp16": bool(args.fp16 and device.type == "cuda"),
                "pretrained": pretrained, "data_sha256": data_fingerprints(args.data, sorted({part for files in parts.values() for part in files})),
                "sample_counts": {split: len(examples) for split, examples in sources.items()}}
    if args.validation_fold or args.final:
        settings["parts"] = {split: list(files) for split, files in parts.items()}
        settings["eval_batch_size"] = args.eval_batch_size or args.batch_size
    if args.model == "phobert":
        settings["decoder"] = PHOBERT_DECODER
    if args.schedule_epochs is not None:
        settings["schedule_epochs"] = args.schedule_epochs
    optimizer = optimizer_for(model, args.model, args.lr)
    steps_per_epoch = math.ceil(math.ceil(len(sources["train"]) / args.batch_size) / args.accumulate)
    steps = steps_per_epoch * (args.schedule_epochs or args.epochs)
    warmup = min(500, max(1, steps // 20))

    def schedule(step):
        if step < warmup:
            return (step + 1) / warmup
        return max(0.0, (steps - step) / max(1, steps - warmup))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, schedule)
    scaler = torch.amp.GradScaler(device.type, enabled=settings["fp16"])
    first_epoch, best_score, history = 1, (-1.0, -1.0), []
    if restart_first_fold_epoch:
        first_checkpoint = torch.load(best_path, map_location="cpu", weights_only=True)
        if first_checkpoint["settings"] != settings or first_checkpoint["char_vocab"] != char_vocab:
            raise ValueError("Checkpoint dùng dữ liệu, thiết lập hoặc bảng ký tự khác")
        del first_checkpoint
        print("Khởi động lại epoch đầu vì last.pt chưa được ghi", flush=True)
    elif args.resume:
        checkpoint = torch.load(last_path, map_location="cpu", weights_only=True)
        if checkpoint["settings"] != settings or checkpoint["char_vocab"] != char_vocab:
            raise ValueError("Checkpoint dùng dữ liệu, thiết lập hoặc bảng ký tự khác")
        model.load_state_dict(checkpoint["state_dict"])
        optimizer.load_state_dict(checkpoint["optimizer"])
        scheduler.load_state_dict(checkpoint["scheduler"])
        scaler.load_state_dict(checkpoint["scaler"])
        first_epoch = checkpoint["epoch"] + 1
        history = checkpoint["history"]
        del checkpoint
        if "dev" in corpora:
            best_checkpoint = torch.load(best_path, map_location="cpu", weights_only=True)
            best_score = tuple(best_checkpoint["score"])
            del best_checkpoint

    json_file(output / "config.json", settings | {"tags": TAGS, "char_vocab": char_vocab,
                                                    "so_cau_dung_bpe_goc": fallback_counts})
    eval_size = args.eval_batch_size or args.batch_size
    common = {"settings": settings, "char_vocab": char_vocab, "tags": TAGS}
    for epoch in range(first_epoch, args.epochs + 1):
        # Khởi tạo ngẫu nhiên theo epoch để lần tiếp tục sau checkpoint dùng cùng thứ tự và dropout.
        torch.manual_seed(args.seed + epoch)
        train_loss = train_epoch(model, corpora["train"], optimizer, scheduler, scaler, args, device, epoch)
        state = common | {"epoch": epoch, "state_dict": model.state_dict()}
        entry = {"epoch": epoch, "train_loss": train_loss}
        if "dev" in corpora:
            dev = evaluate(model, corpora["dev"], eval_size, device, trim_whitespace=args.model == "phobert")
            metrics = dev["toan_bo"]
            entry["dev"] = dev
            score = metrics["f1"], metrics["exact_match"]
            if score > best_score:
                best_score = score
                save_weights(best_path, state | {"score": score, "dev": dev})
        history.append(entry)
        save_weights(last_path, state | {"optimizer": optimizer.state_dict(), "scheduler": scheduler.state_dict(),
                                        "scaler": scaler.state_dict(), "history": history})
        json_file(output / "history.json", history)
        print(json.dumps({key: value["toan_bo"] if key == "dev" else value for key, value in entry.items()},
                         ensure_ascii=False), flush=True)

    if args.final:
        best = common | {"epoch": args.epochs, "state_dict": model.state_dict()}
        save_weights(best_path, best)
        examples = read_parts(args.data, parts["test"], args.limit_eval)
        before = pho_input.fallbacks if pho_input else 0
        corpora["test"] = prepare(examples, char_vocab, pho_input)
        fallback_counts["test"] = pho_input.fallbacks - before if pho_input else 0
        del best["state_dict"]
    else:
        best = torch.load(best_path, map_location="cpu", weights_only=True)
        model.load_state_dict(best.pop("state_dict"))
    result = {"model": args.model, "epoch_tot_nhat": best["epoch"], "sample_counts": {k: len(v.examples) for k, v in corpora.items()},
              "so_cau_dung_bpe_goc": fallback_counts}
    if "dev" in corpora:
        result["dev"] = best["dev"]
    if args.model == "phobert":
        result["decoder"] = PHOBERT_DECODER
    if "test" in corpora:
        result["test"] = evaluate(model, corpora["test"], eval_size, device, trim_whitespace=args.model == "phobert")
    json_file(output / "ket_qua.json", result)
    print(json.dumps({"epoch_tot_nhat": best["epoch"], **{split: result[split]["toan_bo"] for split in ("dev", "test") if split in result}},
                     ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Huấn luyện gán nhãn địa chỉ trên bộ phát triển")
    parser.add_argument("--model", required=True, choices=DEFAULTS)
    parser.add_argument("--data", required=True, type=Path, help="Thư mục chứa train/dev/test của A")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--schedule-epochs", type=int, help="Số epoch dùng để tính lịch learning rate")
    parser.add_argument("--batch-size", type=int)
    parser.add_argument("--eval-batch-size", type=int)
    parser.add_argument("--accumulate", type=int)
    parser.add_argument("--lr", type=float)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    parser.add_argument("--cpu-threads", type=int, default=0)
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--limit-train", type=int, default=0)
    parser.add_argument("--limit-eval", type=int, default=0)
    parser.add_argument("--log-every", type=int, default=100)
    parser.add_argument("--assets-dir", type=Path)
    parser.add_argument("--pretrained-model", type=Path)
    parser.add_argument("--vncorenlp-dir", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validation-fold", choices=FOLDS)
    mode.add_argument("--final", action="store_true", help="Huấn luyện cả ba fold với số epoch cố định rồi chấm test")
    args = parser.parse_args()
    if args.final and args.epochs is None:
        parser.error("--final yêu cầu --epochs đã chọn từ các fold")
    for name, default in zip(("epochs", "batch_size", "accumulate", "lr"), DEFAULTS[args.model]):
        if getattr(args, name) is None:
            setattr(args, name, default)
    if args.schedule_epochs is not None and args.schedule_epochs < args.epochs:
        parser.error("--schedule-epochs phải lớn hơn hoặc bằng --epochs")
    if min(args.epochs, args.batch_size, args.accumulate, args.lr, args.log_every) <= 0 or (
        args.eval_batch_size is not None and args.eval_batch_size <= 0
    ) or min(args.limit_train, args.limit_eval, args.cpu_threads) < 0:
        parser.error("Thông số huấn luyện nằm ngoài phạm vi")
    run(args)


if __name__ == "__main__":
    main()
