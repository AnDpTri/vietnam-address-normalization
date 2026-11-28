import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import file_digest
from itertools import islice
import json
from pathlib import Path
from time import monotonic

import torch

from chuan_hoa_dia_chi.catalog import LEVELS, group_path
from chuan_hoa_dia_chi.khoi_phuc.pipeline import BoKhoiPhuc

from .du_lieu import KIEM_THU_CHINH_THUC, PHAT_TRIEN


FOLDS = ("fold_1", "fold_2", "fold_3")
PARTS = (*FOLDS, "test")
OFFICIAL = "danh_gia"


def add_metrics(counts, row, result):
    counts["so_cau"] += 1
    counts[result.trang_thai] += 1
    expected_era = row["moc_goc"]
    expected_codes = {key: code for key, code in row["ma_hanh_chinh_goc"].items() if code is not None}
    expected_spans = [(span["start"], span["end"], span["label"]) for span in row["nhan"]
                      if span.get("vai_tro") in (None, "dia_chi_dich")]
    got_spans = [(span.start, span.end, span.label) for span in result.nhan_dich]
    counts["nhan_dich_khop"] += got_spans == expected_spans

    if row["trang_thai"] == "mo_ho":
        counts["tham_chieu_mo_ho"] += 1
        counts["mo_ho_bao_dung"] += result.trang_thai == "mo_ho"
        reference = set(row["ma_xa_co_the"])
        ranked = {route.ma["xa"] for route in result.ung_vien if route.moc == expected_era}
        counts["mo_ho_co_ung_vien_dung"] += bool(reference.intersection(ranked))
        counts["mo_ho_du_ung_vien"] += reference <= ranked
        return

    counts["tham_chieu_xac_dinh"] += 1
    correct_route = result.tuyen is not None and result.tuyen.moc == expected_era and result.tuyen.ma == expected_codes
    counts["hanh_chinh_top_1"] += correct_route
    counts["hanh_chinh_top_3"] += any(route.moc == expected_era and route.ma == expected_codes
                                      for route in result.ung_vien[:3])
    details = row["dia_chi_sach"].split(", ")[:-len(expected_codes)]
    counts["chi_tiet_duoi_xa_khop"] += tuple(details) == result.chi_tiet
    counts["dia_chi_sach_khop"] += result.dia_chi_sach == row["dia_chi_sach"]


def report_counts(counts):
    pairs = {
        "nhan_dich_khop": "so_cau",
        "hanh_chinh_top_1": "tham_chieu_xac_dinh",
        "hanh_chinh_top_3": "tham_chieu_xac_dinh",
        "chi_tiet_duoi_xa_khop": "tham_chieu_xac_dinh",
        "dia_chi_sach_khop": "tham_chieu_xac_dinh",
        "mo_ho_bao_dung": "tham_chieu_mo_ho",
        "mo_ho_co_ung_vien_dung": "tham_chieu_mo_ho",
        "mo_ho_du_ung_vien": "tham_chieu_mo_ho",
        "khong_khop": "so_cau",
    }
    rates = {key: counts[key] / counts[base] if counts[base] else None for key, base in pairs.items()}
    return {"dem": dict(counts), "ty_le": rates}


def read_chunks(path, limit, chunk_size, *, shard=0, shards=1):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        source = islice(stream, shard, limit or None, shards)
        while chunk := list(islice(source, chunk_size)):
            yield [json.loads(line) for line in chunk]


def evaluate(args, part, device, shard=0, shards=1):
    start = monotonic()
    torch.set_num_threads(args.cpu_threads)
    fold = part if part in FOLDS else None
    tagger = None
    if args.phobert_checkpoint:
        from chuan_hoa_dia_chi.khoi_phuc.gan_nhan.phobert_inference import PhoBERTGanNhan

        tagger = PhoBERTGanNhan.tu_checkpoint(args.phobert_checkpoint, args.phobert_assets, device,
                                             fp16=args.phobert_fp16)
    scorer_device = "cpu" if tagger is not None else device
    pipeline = BoKhoiPhuc.tu_thu_muc(args.data, args.models, fold, scorer_device, args.beam_width, tagger=tagger)
    recovery_data = args.data / "du_lieu_khoi_phuc"
    if part == OFFICIAL:
        source = recovery_data / "bo_du_lieu" / KIEM_THU_CHINH_THUC / "danh_gia.jsonl.gz"
    else:
        source = recovery_data / "kfold" / PHAT_TRIEN / f"{part}.jsonl.gz"
    progress_label = part if shards == 1 else f"{part} phần {shard + 1}/{shards}"
    counts, cases, eras = Counter(), defaultdict(Counter), defaultdict(Counter)
    errors = defaultdict(list)
    next_progress = 5000
    for rows in read_chunks(source, args.limit, args.batch_size * 8, shard=shard, shards=shards):
        rows.sort(key=lambda row: len(row["cau_dau_vao"]))
        for offset in range(0, len(rows), args.batch_size):
            batch = rows[offset:offset + args.batch_size]
            texts = [row["cau_dau_vao"] for row in batch]
            tags = pipeline.tagger.gan_nhan_nhieu(texts)
            for row, spans in zip(batch, tags, strict=True):
                result = pipeline.tu_nhan(row["cau_dau_vao"], spans)
                row_counts = Counter()
                add_metrics(row_counts, row, result)
                counts.update(row_counts)
                cases[row["ma_ca"]].update(row_counts)
                eras[row["moc_goc"]].update(row_counts)
                if row_counts["tham_chieu_xac_dinh"] and not row_counts["dia_chi_sach_khop"]:
                    bucket = errors[row["ma_ca"]]
                    if len(bucket) < 4:
                        bucket.append({
                            "id": row["id"], "dau_vao": row["cau_dau_vao"],
                            "tham_chieu": row["dia_chi_sach"], "du_doan": result.dia_chi_sach,
                            "trang_thai": result.trang_thai,
                            "tuyen": result.tuyen.ma if result.tuyen else None,
                        })
        if counts["so_cau"] >= next_progress:
            print(f"{progress_label}: {counts['so_cau']:,} câu · {monotonic() - start:.1f} giây", flush=True)
            next_progress += 5000
    with source.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    return {
        "tap": part, "sha256_du_lieu": digest, "thiet_bi": str(device),
        "thiet_bi_cham_hanh_chinh": str(scorer_device),
        "mo_hinh_gan_nhan": "phobert_viterbi" if args.phobert_checkpoint else "char_cnn_crf",
        "checkpoint_gan_nhan": (str(args.phobert_checkpoint) if args.phobert_checkpoint
                                else f"{fold}/best.pt" if fold else "dang_dung.pt"),
        "phobert_fp16": args.phobert_fp16,
        "checkpoint_cham_hanh_chinh": fold or "fold_3", "beam_width": args.beam_width,
        "mau_gioi_han": args.limit, "giay": round(monotonic() - start, 2),
        "toan_bo": report_counts(counts),
        "theo_ca": {case: report_counts(value) for case, value in sorted(cases.items())},
        "theo_moc": {era: report_counts(value) for era, value in sorted(eras.items())},
        "vi_du_sai": dict(sorted(errors.items())),
    }


def write_report(path, result):
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def write_suite(directory, output):
    counts = Counter()
    cases, eras = defaultdict(Counter), defaultdict(Counter)
    for part in FOLDS:
        fold = output[part]
        counts.update(fold["toan_bo"]["dem"])
        for case, metrics in fold["theo_ca"].items():
            cases[case].update(metrics["dem"])
        for era, metrics in fold["theo_moc"].items():
            eras[era].update(metrics["dem"])
    write_report(directory / "phat_trien.json", {
        "cv": report_counts(counts), "test": output["test"]["toan_bo"],
        "cv_theo_ca": {case: report_counts(value) for case, value in sorted(cases.items())},
        "cv_theo_moc": {era: report_counts(value) for era, value in sorted(eras.items())},
        "phan_vung": {part: {"so_cau": result["toan_bo"]["dem"]["so_cau"], "tep": f"{part}.json"}
                      for part, result in output.items()},
    })


def run_official(args, device):
    start = monotonic()
    checkpoint = args.phobert_checkpoint or (args.models / "gan_nhan" / "char_cnn_crf_3fold" / "dang_dung.pt")
    model_paths = {"gan_nhan": checkpoint}
    scoring = args.models / "cham_hanh_chinh" / "char_cnn_3fold"
    for era, levels in LEVELS.items():
        for level in levels:
            model_paths[f"cham_{era}_{level}"] = scoring / group_path(era, level) / "fold_3" / "best.pt"
    hashes = {}
    for key, path in model_paths.items():
        with path.open("rb") as stream:
            hashes[key] = file_digest(stream, "sha256").hexdigest()

    if args.jobs == 1:
        reports = [evaluate(args, OFFICIAL, device)]
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(evaluate, args, OFFICIAL, device, shard, args.jobs) for shard in range(args.jobs)]
            reports = [future.result() for future in futures]

    counts, cases, eras = Counter(), defaultdict(Counter), defaultdict(Counter)
    errors = defaultdict(list)
    for report in reports:
        if report["sha256_du_lieu"] != reports[0]["sha256_du_lieu"]:
            raise ValueError("Hai phần không dùng cùng dữ liệu kiểm thử")
        counts.update(report["toan_bo"]["dem"])
        for case, record in report["theo_ca"].items():
            cases[case].update(record["dem"])
        for era, record in report["theo_moc"].items():
            eras[era].update(record["dem"])
        for case, examples in report["vi_du_sai"].items():
            errors[case].extend(examples[:4 - len(errors[case])])

    output = reports[0] | {
        "bo_du_lieu": KIEM_THU_CHINH_THUC, "so_tien_trinh": args.jobs, "sha256_checkpoint": hashes,
        "giay": round(monotonic() - start, 2), "toan_bo": report_counts(counts),
        "theo_ca": {case: report_counts(value) for case, value in sorted(cases.items())},
        "theo_moc": {era: report_counts(value) for era, value in sorted(eras.items())},
        "vi_du_sai": dict(sorted(errors.items())),
    }
    write_report(args.out / "kiem_thu_chinh_thuc.json", output)
    print(f"Bộ kiểm thử chính thức · {counts['so_cau']:,} câu · "
          f"khớp toàn địa chỉ {output['toan_bo']['ty_le']['dia_chi_sach_khop']:.2%}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Đánh giá module khôi phục địa chỉ từ chuỗi gốc")
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fold", choices=("all", *PARTS, OFFICIAL), default="all")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--batch-size", type=int, default=192)
    parser.add_argument("--beam-width", type=int, default=4)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--jobs", type=int, default=1, help="Số tiến trình CPU cho bộ kiểm thử chính thức")
    parser.add_argument("--phobert-checkpoint", type=Path)
    parser.add_argument("--phobert-assets", type=Path, default=Path(".cache/phobert-assets"))
    parser.add_argument("--phobert-fp16", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if min(args.batch_size, args.beam_width, args.cpu_threads, args.jobs) <= 0 or args.limit < 0:
        parser.error("Batch, beam và số luồng phải dương. Giới hạn có thể bằng 0.")
    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    if args.phobert_checkpoint and (args.fold not in (OFFICIAL, "test") or args.jobs != 1):
        parser.error("Checkpoint PhoBERT dùng cho một lượt danh_gia hoặc test")
    if args.phobert_fp16 and (not args.phobert_checkpoint or device.type != "cuda"):
        parser.error("--phobert-fp16 cần checkpoint PhoBERT và GPU CUDA")
    if args.jobs > 1 and (args.fold != OFFICIAL or device.type != "cpu"):
        parser.error("--jobs > 1 dùng với --fold danh_gia --device cpu")
    args.out.mkdir(parents=True, exist_ok=True)
    if args.fold == OFFICIAL:
        run_official(args, device)
        return
    output = {}
    for part in PARTS if args.fold == "all" else (args.fold,):
        output[part] = evaluate(args, part, device)
        write_report(args.out / f"{part}.json", output[part])
        rates = output[part]["toan_bo"]["ty_le"]
        print(f"{part} · {output[part]['toan_bo']['dem']['so_cau']:,} câu · hành chính {rates['hanh_chinh_top_1']:.2%} "
              f"· khớp toàn địa chỉ {rates['dia_chi_sach_khop']:.2%}", flush=True)
    if args.fold == "all":
        write_suite(args.out, output)


if __name__ == "__main__":
    main()
