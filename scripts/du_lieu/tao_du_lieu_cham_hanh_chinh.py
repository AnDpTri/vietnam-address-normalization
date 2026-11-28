import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from chuan_hoa_dia_chi.catalog import group_path, load_routes

from . import PHAT_TRIEN
from .chia_tap_kfold import WEIGHTS, rows
from .kiem_tra_du_lieu_khoi_phuc import require
from .sinh_du_lieu_khoi_phuc import CASE_COUNT, gzip_writer


LEVELS = {"cu": ("tinh", "huyen", "xa"), "moi": ("tinh", "xa")}
CASES = {f"{number:02d}" for number in range(CASE_COUNT)}


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write_partition(source, stage, partition, routes, used_groups, used_cases):
    counts = {era: Counter() for era in LEVELS}
    ambiguous = Counter()
    with ExitStack() as stack:
        writers = {
            (era, level): gzip_writer(stage / group_path(era, level) / f"{partition}.jsonl.gz", stack)
            for era, levels in LEVELS.items()
            for level in levels
        }
        for row in rows(source):
            route = routes[row["moc_goc"], row["ma_xa_goc"]]
            era, case = route.era, row["ma_ca"]
            root_id = f"A-{era}-{route.ward.code}"
            require(row["bo"] == "A" and row["tap"] == partition, row, "sai bộ hoặc phân vùng nguồn")
            require(case in CASES and row["id_goc"] == root_id and row["id"] == f"{root_id}-{case}",
                    row, "sai mã gốc hoặc mã ca")
            require(used_groups.setdefault(row["nhom_chia"], partition) == partition, row, "nhóm bị tách")
            require(case not in used_cases[route.key], row, "trùng ca của một gốc")
            used_cases[route.key].add(case)

            units = {unit.level: unit for unit in route.units().values()}
            levels = LEVELS[era]
            role = "dia_chi_dich" if case in ("19", "20") else None
            spans = [span for span in row["nhan"] if "cap_hanh_chinh" in span and span.get("vai_tro") == role]
            targets = {span["cap_hanh_chinh"]: span for span in spans}
            require(len(spans) == len(levels) and targets.keys() == units.keys(), row, "thiếu hoặc trùng cấp đích")
            parents = [None, *(units[level].code for level in levels[:-1])]
            for level, parent_code in zip(levels, parents, strict=True):
                span = targets[level]
                value = span["text"]
                begin, end = span["start"], span["end"]
                require(span["moc"] == era and span["ma"] == units[level].code == row["ma_hanh_chinh_goc"][level]
                        and span["label"] == units[level].kind, row, f"sai nhãn hoặc mã cấp {level}")
                require(0 <= begin < end <= len(row["cau_dau_vao"]) and row["cau_dau_vao"][begin:end] == value,
                        row, f"sai đoạn chữ cấp {level}")
                sample = {
                    "id": row["id"], "ma_ca": case, "tap": partition, "moc": era, "cap_hanh_chinh": level,
                    "text": value, "ma_cha": parent_code, "ma": span["ma"], "trang_thai_nguon": row["trang_thai"],
                }
                writers[era, level].write(json.dumps(sample, ensure_ascii=False, separators=(",", ":")) + "\n")
            counts[era][case] += 1
            ambiguous[era] += row["trang_thai"] == "mo_ho"
    return counts, ambiguous


def create(data, output):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Đã có thư mục {output}")
    routes = load_routes(data)
    source_dir = data / "du_lieu_khoi_phuc" / "kfold"
    source_info = json.loads((source_dir / "THONG_KE.json").read_text(encoding="utf-8"))["phan_vung"]
    used_groups, used_cases = {}, {key: set() for key in routes}
    report = {"schema": 1, "nguon": {}, "tep": {}}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".dang-trich-nhan-", dir=output.parent) as scratch:
        stage = Path(scratch) / "dataset"
        for era, levels in LEVELS.items():
            for level in levels:
                (stage / group_path(era, level)).mkdir(parents=True)
        for partition in WEIGHTS:
            source = source_dir / PHAT_TRIEN / f"{partition}.jsonl.gz"
            info = source_info[partition]
            digest = sha256(source)
            if digest != info["sha256"]:
                raise ValueError(f"Sai SHA-256 của tệp nguồn {source}")
            report["nguon"][partition] = {"tep": source.relative_to(data).as_posix(), "sha256": digest}
            counts, ambiguous = write_partition(source, stage, partition, routes, used_groups, used_cases)
            for era, levels in LEVELS.items():
                if counts[era] != Counter({case: info[f"goc_{era}"] for case in CASES}):
                    raise ValueError(f"Sai số ca theo gốc và mốc ở {partition}/{era}")
                for level in levels:
                    path = stage / group_path(era, level) / source.name
                    report["tep"][path.relative_to(stage).as_posix()] = {
                        "dong": counts[era].total(),
                        "theo_ca": dict(sorted(counts[era].items())),
                        "dong_tu_dia_chi_mo_ho": ambiguous[era],
                        "bytes": path.stat().st_size,
                        "sha256": sha256(path),
                    }
            print(f"{partition}: {info['cau']:,} địa chỉ, {sum(counts[era].total() * len(levels) for era, levels in LEVELS.items()):,} mẫu", flush=True)
        if any(cases != CASES for cases in used_cases.values()):
            raise ValueError("Có gốc thiếu ca trong bộ phát triển")
        report["tong_dong"] = sum(info["dong"] for info in report["tep"].values())
        (stage / "THONG_KE.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    print(f"Tổng cộng {report['tong_dong']:,} mẫu trong {len(report['tep'])} tệp", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Trích dữ liệu chấm từng cấp hành chính từ bộ phát triển 3-fold")
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "data")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    create(args.data, args.out)


if __name__ == "__main__":
    main()
