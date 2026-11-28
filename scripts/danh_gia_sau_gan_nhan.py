import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import gzip
from hashlib import file_digest
from itertools import islice
import json
from pathlib import Path
from time import monotonic

import torch

from chuan_hoa_dia_chi.catalog import LEVELS, group_path
from chuan_hoa_dia_chi.khoi_phuc.cham_hanh_chinh.encoding import normalize
from chuan_hoa_dia_chi.khoi_phuc.chi_tiet import DETAIL_NAMES
from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.inference import DoanDiaChi
from chuan_hoa_dia_chi.khoi_phuc.pipeline import BoKhoiPhuc

from .danh_gia_khoi_phuc import add_metrics, report_counts, write_report
from .du_lieu.tach_kiem_thu_chinh_thuc import DEFAULT_SOURCE, RECOVERY


MODELS = ("char_cnn_crf", "phobert_viterbi")
MODES = (*MODELS, "nhan_chuan", "doan_dich_chuan")
BEAM_WIDTH = 4


def signature(span):
    return span.start, span.end, span.label


def paired_rows(args, shard):
    with ExitStack() as stack:
        paths = (args.data, *(args.predictions / name / "du_doan.jsonl.gz" for name in MODELS))
        streams = [stack.enter_context(gzip.open(path, "rt", encoding="utf-8")) for path in paths]
        for lines in islice(zip(*streams, strict=True), shard, args.limit or None, args.jobs):
            yield tuple(map(json.loads, lines))


def add_stage(row, result, gold, rejected, counts, by_detail):
    add_metrics(counts, row, result)
    chosen = set(map(signature, result.nhan_dich))
    counts["nhan_dich_tham_chieu"] += len(gold)
    counts["nhan_dich_du_doan"] += len(chosen)
    counts["nhan_dich_dung"] += len(gold & chosen)
    counts["co_doan_bi_loai"] += bool(rejected)
    counts["giu_nham_doan_bi_loai"] += bool(rejected & chosen)
    details = [span.label for span in result.nhan_dich if span.label in DETAIL_NAMES]
    pred = Counter(zip(details, result.chi_tiet, strict=True))
    reference = Counter((span["label"], span["text"]) for span in row["chi_tiet_duoi_xa_chuan"])
    counts["chi_tiet_duoi_xa_theo_nhan_khop"] += pred == reference
    for field, items in (("tham_chieu", reference), ("du_doan", pred), ("dung", pred & reference)):
        for (kind, _), count in items.items():
            by_detail[kind][field] += count
    if row["trang_thai"] == "xac_dinh":
        codes = {key: value for key, value in row["ma_hanh_chinh_goc"].items() if value is not None}
        era = row["moc_goc"]
        counts["hanh_chinh_top_4"] += any(route.moc == era and route.ma == codes for route in result.ung_vien[:4])
        counts["chon_dung_thoi_ky"] += result.tuyen is not None and result.tuyen.moc == era


def score_levels(beam, row, target, counts):
    era = row["moc_goc"]
    parent = None
    missing = None
    by_level = {span["cap_hanh_chinh"]: span for span in target if "cap_hanh_chinh" in span}
    for level in LEVELS[era]:
        span = by_level[level]
        code = row["ma_hanh_chinh_goc"][level]
        if code != span["ma"] or era != span["moc"]:
            raise ValueError(f"Mã hoặc thời kỳ tham chiếu sai {row['id']}")
        ranked = [unit.code for unit, _ in beam._local_rank(era, level, parent, normalize(span["text"]))]
        bucket = counts[era, level]
        bucket["so_doan"] += 1
        bucket["top_1"] += ranked[:1] == [code]
        bucket["top_4"] += code in ranked[:4]
        if missing is None and code not in ranked:
            missing = level
        parent = code
    return missing


def tagged_spans(row, prediction):
    if row["id"] != prediction["id"]:
        raise ValueError(f"Không khớp ID {row['id']} và {prediction['id']}")
    text = row["cau_dau_vao"]
    return tuple(DoanDiaChi(start, end, label, text[start:end])
                 for start, end, label in prediction["nhan"])


def evaluate(args, shard):
    torch.set_num_threads(args.cpu_threads)
    pipeline = BoKhoiPhuc.tu_thu_muc(args.catalogs, args.models, beam_width=BEAM_WIDTH)
    metrics, by_details, levels = defaultdict(Counter), defaultdict(lambda: defaultdict(Counter)), defaultdict(Counter)
    errors, beam_errors = defaultdict(list), Counter()
    started = monotonic()
    count = 0
    for row, *predictions in paired_rows(args, shard):
        spans = tuple(DoanDiaChi(s["start"], s["end"], s["label"], s["text"]) for s in row["nhan"])
        target_labels = [s for s in row["nhan"] if s.get("vai_tro") in (None, "dia_chi_dich")]
        target_spans = tuple(DoanDiaChi(s["start"], s["end"], s["label"], s["text"]) for s in target_labels)
        gold = set(map(signature, target_spans))
        rejected = set(map(signature, spans)) - gold
        # Reuse identical branches. No ground-truth field enters the ordinary predictions.
        labeled = {}
        accepted = {}
        model_spans = tuple(tagged_spans(row, prediction) for prediction in predictions)
        for mode, tagged in zip(MODES[:-1], (*model_spans, spans), strict=True):
            if tagged not in labeled:
                labeled[tagged] = pipeline.tu_nhan(row["cau_dau_vao"], tagged)
            accepted[mode] = labeled[tagged]
        direct = next((result for result in accepted.values() if result.nhan_dich == target_spans), None)
        accepted["doan_dich_chuan"] = direct if direct is not None else pipeline.tu_nhan_dich(target_spans)
        for mode, result in accepted.items():
            row_metrics = Counter()
            add_stage(row, result, gold, rejected, row_metrics, by_details[mode])
            metrics[mode, "tong", ""].update(row_metrics)
            metrics[mode, "theo_ca", row["ma_ca"]].update(row_metrics)
            metrics[mode, "theo_moc", row["moc_goc"]].update(row_metrics)
            if row["trang_thai"] == "xac_dinh" and not row_metrics["dia_chi_sach_khop"]:
                samples = errors[mode, row["ma_ca"]]
                if len(samples) < 2:
                    samples.append({"id": row["id"], "dau_vao": row["cau_dau_vao"],
                                    "tham_chieu": row["dia_chi_sach"], "du_doan": result.dia_chi_sach,
                                    "trang_thai": result.trang_thai,
                                    "doan_giu": [signature(s) for s in result.nhan_dich]})
            if mode == "doan_dich_chuan" and row["trang_thai"] == "xac_dinh":
                missing = score_levels(pipeline.beam, row, target_labels, levels)
                if not row_metrics["hanh_chinh_top_1"]:
                    if row_metrics["hanh_chinh_top_4"]:
                        beam_errors["tuyen_dung_trong_top_4"] += 1
                    elif missing is not None:
                        beam_errors["ngoai_top_4_tai_" + missing] += 1
                    else:
                        beam_errors["beam_cat_tuyen"] += 1
                elif not row_metrics["dia_chi_sach_khop"]:
                    beam_errors["dung_tuyen_sai_chuoi"] += 1
        count += 1
        if count % 5000 == 0:
            print(f"Phần {shard + 1}/{args.jobs} · {count:,} câu · {monotonic() - started:.1f} giây", flush=True)
    return dict(metrics), {mode: dict(value) for mode, value in by_details.items()}, dict(levels), dict(errors), beam_errors


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def extended_report(counts):
    report = report_counts(counts)
    for key, base in (("hanh_chinh_top_4", "tham_chieu_xac_dinh"), ("chon_dung_thoi_ky", "tham_chieu_xac_dinh"),
                      ("giu_nham_doan_bi_loai", "co_doan_bi_loai"), ("chi_tiet_duoi_xa_theo_nhan_khop", "so_cau")):
        report["ty_le"][key] = counts[key] / counts[base] if counts[base] else None
    denom = counts["nhan_dich_tham_chieu"] + counts["nhan_dich_du_doan"]
    report["ty_le"]["nhan_dich_f1"] = 2 * counts["nhan_dich_dung"] / denom if denom else None
    return report


def run(args):
    start = monotonic()
    prediction_hashes = {}
    tag_data_hashes = set()
    for model in MODELS:
        path = args.predictions / model
        source = json.loads((path / "bao_cao.json").read_text(encoding="utf-8"))
        checksum = digest(path / "du_doan.jsonl.gz")
        if source["mo_hinh"] != model or source["gioi_han"] or source["sha256_du_doan"] != checksum:
            raise ValueError(f"Tệp dự đoán không khớp báo cáo gán nhãn {model}")
        prediction_hashes[model] = checksum
        tag_data_hashes.add(source["sha256_du_lieu"])
    if len(tag_data_hashes) != 1:
        raise ValueError("Hai tệp dự đoán được tạo từ hai bộ gán nhãn khác nhau")
    if args.jobs == 1:
        parts = [evaluate(args, 0)]
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(evaluate, args, shard) for shard in range(args.jobs)]
            parts = [future.result() for future in futures]

    metrics, by_details, levels = defaultdict(Counter), defaultdict(lambda: defaultdict(Counter)), defaultdict(Counter)
    errors, beam_errors = defaultdict(list), Counter()
    for scoring, details, local, examples, failed in parts:
        for key, values in scoring.items():
            metrics[key].update(values)
        for mode, kinds in details.items():
            for kind, values in kinds.items():
                by_details[mode][kind].update(values)
        for key, values in local.items():
            levels[key].update(values)
        for key, rows in examples.items():
            errors[key].extend(rows[:2 - len(errors[key])])
        beam_errors.update(failed)
    source_sha = digest(args.data)
    checkpoint_root = args.models / "cham_hanh_chinh" / "char_cnn_3fold"
    result = {
        "sha256_du_lieu": source_sha, "sha256_du_doan": prediction_hashes, "gioi_han": args.limit,
        "sha256_bo_cham": {f"cham_{era}_{level}": digest(checkpoint_root / group_path(era, level) / "fold_3" / "best.pt")
                         for era, order in LEVELS.items() for level in order},
        "beam_width": BEAM_WIDTH, "giay": round(monotonic() - start, 2),
        "ket_qua": {mode: {"toan_bo": extended_report(metrics[mode, "tong", ""]),
                          **{section: {key: extended_report(values) for (name, scope, key), values in sorted(metrics.items())
                                       if name == mode and scope == section} for section in ("theo_ca", "theo_moc")},
                          "chi_tiet_duoi_xa_theo_nhan": dict(sorted(by_details[mode].items())),
                          "vi_du_sai": {case: rows for (name, case), rows in sorted(errors.items()) if name == mode}}
                   for mode in MODES},
        "bo_cham_voi_doan_dich_va_cha_chuan": {
            f"{era}_{level}": {**counts, "ty_le_top_1": counts["top_1"] / counts["so_doan"],
                              "ty_le_top_4": counts["top_4"] / counts["so_doan"]}
            for (era, level), counts in sorted(levels.items())
        },
        "loi_tuyen_voi_doan_dich_chuan": dict(beam_errors),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_report(args.out, result)
    for mode, section in result["ket_qua"].items():
        overall = section["toan_bo"]
        print(f"{mode} · {overall['dem']['so_cau']:,} câu · khớp địa chỉ "
              f"{overall['ty_le']['dia_chi_sach_khop']:.2%}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Chấm riêng các bước khôi phục sau gán nhãn")
    parser.add_argument("--data", type=Path, default=DEFAULT_SOURCE.parent / "theo_buoc" / RECOVERY)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--catalogs", type=Path, default=Path("data"))
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--cpu-threads", type=int, default=1)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if min(args.jobs, args.cpu_threads) < 1 or args.limit < 0:
        parser.error("Số tiến trình và luồng phải dương. Giới hạn có thể bằng 0")
    run(args)


if __name__ == "__main__":
    main()
