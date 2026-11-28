import argparse
from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path
from time import monotonic

import torch

from chuan_hoa_dia_chi.catalog import LEVELS, load_routes
from chuan_hoa_dia_chi.pipeline import ChuanHoaDiaChi

from .danh_gia_khoi_phuc import FOLDS, PARTS, read_chunks, write_report


def load_gold(data):
    targets = {}
    for file in sorted((data / "kiem_thu").glob("*.jsonl")):
        with file.open(encoding="utf-8-sig") as stream:
            for line in stream:
                row = json.loads(line)
                if "ma_xa_cu" not in row:
                    continue
                key = "cu", row["ma_xa_cu"]
                expected = row["mong_doi"]
                entries = expected.get("dich_co_the", (expected,))
                if key in targets:
                    raise ValueError(f"Mã tham chiếu lặp: {key}")
                targets[key] = tuple((item["ma_xa_moi"], item["dia_chi_moi"]) for item in entries)
    for key, route in load_routes(data).items():
        if route.era == "moi":
            names = [full[0].upper() + full[1:] for full in (route.ward.full, route.province.full)]
            targets[key] = ((route.ward.code, ", ".join(names)),)
        elif key not in targets:
            raise ValueError(f"Thiếu ca chuyển đổi cho {key}")
    return targets


def expected_result(row, clean, targets):
    era = row["moc_goc"]
    details = clean.split(", ")[:-len(LEVELS[era])]
    ambiguous = row["trang_thai"] == "mo_ho"
    wards = row["ma_xa_co_the"] if ambiguous else (row["ma_xa_goc"],)
    expected = frozenset(
        (code, ", ".join((*details, address))) for ward in wards for code, address in targets[era, ward]
    )
    if ambiguous:
        return "khoi_phuc_mo_ho", expected
    if len(expected) > 1:
        return "chua_xac_dinh_dich", expected
    return ("da_chuyen_doi" if era == "cu" else "da_chuan"), expected


def observed_targets(result):
    candidates = (result.dich,) if result.dich is not None else result.dich_co_the
    return frozenset((item.ma_xa_moi, item.dia_chi_moi) for item in candidates)


def compare(expected_status, expected, result):
    observed = observed_targets(result)
    right_status = result.trang_thai == expected_status
    right_address = observed == expected
    observed_codes = {code for code, _ in observed}
    expected_codes = {code for code, _ in expected}
    return {
        "so_cau": 1,
        "khop_end_to_end": int(right_status and right_address),
        "khop_trang_thai": int(right_status),
        "khop_dia_chi_hoac_tap_dich": int(right_address),
        "khop_ma_hoac_tap_ma": int(observed_codes == expected_codes),
        "co_ma_dich_dung": int(bool(observed_codes & expected_codes)),
        "chon_mot_dich_khi_nhieu_dich": int(len(expected_codes) > 1 and result.dich is not None),
    }


def metrics(counts):
    count = counts.get("so_cau", 0)
    return {"dem": dict(counts), "ty_le": {key: value / count if count else None
                                         for key, value in counts.items() if key != "so_cau"}}


def evaluate(args, part, device, targets):
    start = monotonic()
    fold = part if part in FOLDS else None
    system = ChuanHoaDiaChi.tu_thu_muc(args.data, args.models, device, fold=fold, beam_width=args.beam_width)
    source = args.data / "du_lieu_khoi_phuc" / "kfold" / "phat_trien" / f"{part}.jsonl.gz"
    counts = Counter()
    clean_by_root = {}
    groups = {name: defaultdict(Counter) for name in ("theo_ca", "theo_moc", "theo_trang_thai_chuan")}
    statuses = defaultdict(Counter)
    errors = defaultdict(list)
    next_progress = 5000

    for rows in read_chunks(source, args.limit, args.batch_size * 8):
        for row in rows:
            if row["ma_ca"] == "00":
                clean_by_root[row["id_goc"]] = row["dia_chi_sach"]
        rows.sort(key=lambda row: len(row["cau_dau_vao"]))
        for offset in range(0, len(rows), args.batch_size):
            batch = rows[offset:offset + args.batch_size]
            results = system.xu_ly_nhieu([row["cau_dau_vao"] for row in batch])
            for row, result in zip(batch, results, strict=True):
                status, expected = expected_result(row, clean_by_root[row["id_goc"]], targets)
                row_counts = compare(status, expected, result)
                counts.update(row_counts)
                statuses[status][result.trang_thai] += 1
                groups["theo_ca"][row["ma_ca"]].update(row_counts)
                groups["theo_moc"][row["moc_goc"]].update(row_counts)
                groups["theo_trang_thai_chuan"][status].update(row_counts)
                examples = errors[status]
                if not row_counts["khop_end_to_end"] and len(examples) < 8:
                    examples.append({
                        "id": row["id"], "dau_vao": row["cau_dau_vao"], "mong_doi": sorted(expected),
                        "du_doan": sorted(observed_targets(result)), "trang_thai_du_doan": result.trang_thai,
                    })
        if counts["so_cau"] >= next_progress:
            print(f"{part}: {counts['so_cau']:,} câu · {monotonic() - start:.1f} giây", flush=True)
            next_progress += 5000
    with source.open("rb") as stream:
        checksum = file_digest(stream, "sha256").hexdigest()
    return {
        "tap": part, "sha256_du_lieu": checksum, "thiet_bi": str(device),
        "checkpoint_gan_nhan": f"{fold}/best.pt" if fold else "dang_dung.pt",
        "checkpoint_cham_hanh_chinh": fold or "fold_3", "beam_width": args.beam_width,
        "mau_gioi_han": args.limit, "giay": round(monotonic() - start, 2),
        "toan_bo": metrics(counts),
        **{name: {key: metrics(value) for key, value in sorted(group.items())} for name, group in groups.items()},
        "trang_thai_tham_chieu_va_du_doan": dict(statuses),
        "vi_du_sai": {key: value for key, value in sorted(errors.items()) if value},
    }


def combine(reports):
    all_counts = Counter()
    groups = {name: defaultdict(Counter) for name in ("theo_ca", "theo_moc", "theo_trang_thai_chuan")}
    statuses = defaultdict(Counter)
    for report in reports:
        all_counts.update(report["toan_bo"]["dem"])
        for name, group in groups.items():
            for key, value in report[name].items():
                group[key].update(value["dem"])
        for status, seen in report["trang_thai_tham_chieu_va_du_doan"].items():
            statuses[status].update(seen)
    return {
        "toan_bo": metrics(all_counts),
        **{name: {key: metrics(value) for key, value in sorted(group.items())} for name, group in groups.items()},
        "trang_thai_tham_chieu_va_du_doan": dict(statuses),
    }


def write_suite(directory, reports):
    write_report(directory / "phat_trien.json", {
        "muc_tieu": "Chuỗi địa chỉ gốc → khôi phục → chuẩn hóa sau sáp nhập",
        "dap_an": "Sáu bộ chuyển đổi theo mã cũ, danh mục mới, chi tiết ca sạch 00 và trạng thái mơ hồ của bộ phát triển",
        "cv": combine([reports[part] for part in FOLDS]),
        "test": combine([reports["test"]]),
        "tong": combine([reports[part] for part in PARTS]),
        "phan_vung": {part: {"so_cau": reports[part]["toan_bo"]["dem"]["so_cau"], "tep": f"{part}.json"}
                      for part in PARTS},
    })


def main():
    parser = argparse.ArgumentParser(description="Đánh giá từ chuỗi gốc đến địa chỉ sau sáp nhập trên bộ phát triển")
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fold", choices=("all", *PARTS), default="all")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--batch-size", type=int, default=192)
    parser.add_argument("--beam-width", type=int, default=4)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if min(args.batch_size, args.beam_width, args.cpu_threads) <= 0 or args.limit < 0:
        parser.error("Batch, beam và số luồng phải dương. Giới hạn có thể bằng 0.")
    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    torch.set_num_threads(args.cpu_threads)
    args.out.mkdir(parents=True, exist_ok=True)
    targets = load_gold(args.data)
    reports = {}
    for part in PARTS if args.fold == "all" else (args.fold,):
        report = evaluate(args, part, device, targets)
        reports[part] = report
        write_report(args.out / f"{part}.json", report)
        total = report["toan_bo"]
        print(f"{part} · {total['dem']['so_cau']:,} câu · end-to-end "
              f"{total['ty_le']['khop_end_to_end']:.2%}", flush=True)
    if args.fold == "all":
        write_suite(args.out, reports)


if __name__ == "__main__":
    main()
