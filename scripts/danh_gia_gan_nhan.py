import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import gzip
from hashlib import file_digest
from itertools import zip_longest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import torch

from chuan_hoa_dia_chi.khoi_phuc.beam_search import ADMIN_LABELS
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.encoding import KINDS
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.inference import GanNhan
from training.gan_nhan.train import Score, json_file, prf

from .danh_gia_khoi_phuc import read_chunks
from .du_lieu.sinh_du_lieu_khoi_phuc import gzip_writer
from .du_lieu.tach_kiem_thu_chinh_thuc import DEFAULT_SOURCE, TAGGING


def export(score):
    return score.export() | {
        "so_cau_khop": score.exact,
        "so_doan_thua": score.predicted - score.correct,
        "so_doan_thieu": score.gold - score.correct,
    }


def evaluate(args, shard, predictions):
    torch.set_num_threads(args.cpu_threads)
    if args.model == "phobert_viterbi":
        from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.phobert_inference import PhoBERTGanNhan

        tagger = PhoBERTGanNhan.tu_checkpoint(args.checkpoint, args.assets, args.device, fp16=args.fp16)
    else:
        tagger = GanNhan.tu_checkpoint(args.checkpoint, args.device)
    measures = defaultdict(Score)
    labels_gold, labels_pred, labels_correct = Counter(), Counter(), Counter()
    examples = defaultdict(list)
    next_log = 5000
    started = monotonic()
    with ExitStack() as stack:
        writer = gzip_writer(predictions, stack)
        for rows in read_chunks(args.data, args.limit, args.batch_size * 8, shard=shard, shards=args.jobs):
            indices = sorted(range(len(rows)), key=lambda index: len(rows[index]["cau_dau_vao"]))
            output = [None] * len(rows)
            for start in range(0, len(indices), args.batch_size):
                batch = indices[start:start + args.batch_size]
                guesses = tagger.gan_nhan_nhieu([rows[index]["cau_dau_vao"] for index in batch])
                for index, guess in zip(batch, guesses, strict=True):
                    output[index] = [(span.start, span.end, span.label) for span in guess]
            for row, guess in zip(rows, output, strict=True):
                case = row["ma_ca"]
                gold = {(s["start"], s["end"], s["label"]) for s in row["nhan"]}
                pred = set(guess)
                for key in (("toan_bo", ""), ("theo_ca", case), ("theo_moc", row["moc_goc"]),
                            ("theo_muc_do", row["muc_do"])):
                    measures[key].add(gold, pred)
                gold_admin = {span for span in gold if span[2] in ADMIN_LABELS}
                pred_admin = {span for span in pred if span[2] in ADMIN_LABELS}
                measures["theo_nhom_nhan", "hanh_chinh"].add(gold_admin, pred_admin)
                measures["theo_nhom_nhan", "duoi_xa"].add(gold - gold_admin, pred - pred_admin)
                labels_gold.update(span[2] for span in gold)
                labels_pred.update(span[2] for span in pred)
                labels_correct.update(span[2] for span in gold & pred)
                if gold != pred and len(examples[case]) < 3:
                    examples[case].append({"id": row["id"], "cau_dau_vao": row["cau_dau_vao"],
                                           "tham_chieu": sorted(gold), "du_doan": guess})
                writer.write(json.dumps({"id": row["id"], "nhan": guess}, separators=(",", ":")) + "\n")
            seen = measures["toan_bo", ""].examples
            if seen >= next_log:
                print(f"{args.model} · phần {shard + 1}/{args.jobs} · {seen:,} câu · "
                      f"{monotonic() - started:.1f} giây", flush=True)
                next_log += 5000
    return measures, labels_gold, labels_pred, labels_correct, dict(examples)


def merge_predictions(paths, output):
    temporary = output.with_suffix(".tmp")
    with ExitStack() as stack:
        parts = [stack.enter_context(gzip.open(path, "rt", encoding="utf-8")) for path in paths]
        writer = gzip_writer(temporary, stack)
        for lines in zip_longest(*parts):
            writer.writelines(line for line in lines if line is not None)
    temporary.replace(output)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(args):
    started = monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out, prefix=".dang-cham-") as scratch:
        paths = [Path(scratch) / f"{i}.jsonl.gz" for i in range(args.jobs)]
        if args.jobs == 1:
            parts = [evaluate(args, 0, paths[0])]
        else:
            with ProcessPoolExecutor(max_workers=args.jobs) as pool:
                futures = [pool.submit(evaluate, args, i, path) for i, path in enumerate(paths)]
                parts = [future.result() for future in futures]
        predictions = args.out / "du_doan.jsonl.gz"
        merge_predictions(paths, predictions)

    measures = defaultdict(Score)
    gold, pred, correct = Counter(), Counter(), Counter()
    examples = defaultdict(list)
    for raw, part_gold, part_pred, part_correct, part_examples in parts:
        for key, score in raw.items():
            acc = measures[key]
            acc.examples += score.examples
            acc.exact += score.exact
            acc.gold += score.gold
            acc.predicted += score.predicted
            acc.correct += score.correct
        gold.update(part_gold)
        pred.update(part_pred)
        correct.update(part_correct)
        for case, rows in part_examples.items():
            examples[case].extend(rows[:3 - len(examples[case])])

    overall = export(measures["toan_bo", ""])
    report = {
        "mo_hinh": args.model, "thiet_bi": args.device, "fp16": args.fp16, "gioi_han": args.limit,
        "sha256_du_lieu": digest(args.data), "sha256_checkpoint": digest(args.checkpoint),
        "sha256_du_doan": digest(predictions), "giay": round(monotonic() - started, 2),
        "toan_bo": overall,
        **{section: {key: export(score) for (name, key), score in sorted(measures.items()) if name == section}
           for section in ("theo_ca", "theo_moc", "theo_muc_do", "theo_nhom_nhan")},
        "theo_nhan": {kind: prf(correct[kind], pred[kind], gold[kind]) for kind in KINDS},
        "vi_du_sai": dict(sorted(examples.items())),
    }
    json_file(args.out / "bao_cao.json", report)
    print(f"{args.model} · {overall['so_cau']:,} câu · F1 {overall['f1']:.2%} · "
          f"khớp toàn câu {overall['exact_match']:.2%}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Chấm riêng khả năng gán nhãn trên bộ kiểm thử chính thức")
    parser.add_argument("--data", type=Path, default=DEFAULT_SOURCE.parent / "theo_buoc" / TAGGING)
    parser.add_argument("--model", choices=("char_cnn_crf", "phobert_viterbi"), required=True)
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--assets", type=Path, default=Path(".cache/phobert-assets"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--batch-size", type=int, default=192)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--cpu-threads", type=int, default=2)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if min(args.batch_size, args.jobs, args.cpu_threads) < 1 or args.limit < 0:
        parser.error("Batch, tiến trình và luồng phải dương. Giới hạn có thể bằng 0")
    if args.jobs > 1 and (args.model != "char_cnn_crf" or args.device != "cpu"):
        parser.error("Nhiều tiến trình chỉ dùng với Char-CNN trên CPU")
    if args.fp16 and (args.model != "phobert_viterbi" or args.device != "cuda"):
        parser.error("FP16 chỉ dùng với PhoBERT trên CUDA")
    run(args)


if __name__ == "__main__":
    main()
