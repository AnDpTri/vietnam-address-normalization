import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
from hashlib import file_digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import KIEM_THU_CHINH_THUC
from .sinh_du_lieu_khoi_phuc import CASE_COUNT, gzip_writer


DEFAULT_SOURCE = (Path(__file__).resolve().parents[2] / "data" / "du_lieu_khoi_phuc" /
                  "bo_du_lieu" / KIEM_THU_CHINH_THUC / "danh_gia.jsonl.gz")
TAGGING = "gan_nhan.jsonl.gz"
RECOVERY = "danh_gia_sau_gan_nhan.jsonl.gz"
COMMON_FIELDS = ("id", "id_goc", "bo", "tap", "moc_goc", "ma_ca", "muc_do", "cau_dau_vao")
SPAN_FIELDS = ("start", "end", "label", "text")
RECOVERY_FIELDS = ("ma_hanh_chinh_goc", "trang_thai", "dia_chi_sach")


def file_info(path):
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size, "sha256": file_digest(stream, "sha256").hexdigest()}


def write_jsonl(writer, row):
    writer.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def split(source, destination):
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"Đã có thư mục kết quả {destination}")
    source_info = file_info(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".dang-tach-", dir=destination.parent) as tmp:
        stage = Path(tmp).resolve()
        if stage.parent != destination.parent:
            raise ValueError("Thư mục tạm nằm ngoài nơi xuất dữ liệu")
        output = stage / destination.name
        output.mkdir()
        cases, eras, labels, statuses = Counter(), Counter(), Counter(), Counter()
        roots = set()
        active_root = None
        clean_details = []
        next_case = 0
        with ExitStack() as stack:
            rows = stack.enter_context(gzip.open(source, "rt", encoding="utf-8"))
            tagging_writer = gzip_writer(output / TAGGING, stack)
            recovery_writer = gzip_writer(output / RECOVERY, stack)
            for line in rows:
                row = json.loads(line)
                root, case = row["id_goc"], row["ma_ca"]
                if (row["bo"] != "B" or row["tap"] != "danh_gia" or row["id"] != f"{root}-{case}"
                        or case != f"{next_case:02d}"):
                    raise ValueError(f"Định danh hoặc thứ tự ca không hợp lệ {row['id']}")
                spans = row["nhan"]
                if next_case == 0:
                    if root in roots or row["dia_chi_sach"] != row["cau_dau_vao"]:
                        raise ValueError(f"Ca sạch không hợp lệ {row['id']}")
                    roots.add(root)
                    active_root = root
                    clean_details = [{"label": span["label"], "text": span["text"]} for span in spans
                                     if "cap_hanh_chinh" not in span]
                if active_root != root or [detail["label"] for detail in clean_details] != row["bo_cuc_duoi_xa"]:
                    raise ValueError(f"Gốc hoặc bố cục dưới xã không khớp {row['id']}")
                next_case = (next_case + 1) % CASE_COUNT

                common = {field: row[field] for field in COMMON_FIELDS}
                tagging_spans = [{field: span[field] for field in SPAN_FIELDS} for span in spans]
                write_jsonl(tagging_writer, common | {"nhan": tagging_spans})

                answer = {field: row[field] for field in RECOVERY_FIELDS}
                if "ma_xa_co_the" in row:
                    answer["ma_xa_co_the"] = row["ma_xa_co_the"]
                write_jsonl(recovery_writer, common | {"nhan": spans, "chi_tiet_duoi_xa_chuan": clean_details} | answer)
                cases[case] += 1
                eras[row["moc_goc"]] += 1
                statuses[row["trang_thai"]] += 1
                labels.update(span["label"] for span in spans)

        if next_case or not roots:
            raise ValueError("Nguồn rỗng hoặc thiếu ca của địa chỉ gốc cuối")
        manifest = {
            "schema": 1,
            "nguon": {"tep": source.name, **source_info},
            "dong_moi_tep": cases.total(),
            "goc": len(roots),
            "theo_ca": dict(sorted(cases.items())),
            "theo_moc": dict(sorted(eras.items())),
            "theo_trang_thai": dict(sorted(statuses.items())),
            "theo_nhan": dict(sorted(labels.items())),
            "tep": {name: file_info(output / name) for name in (TAGGING, RECOVERY)},
        }
        (output / "THONG_KE.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
        output.rename(destination)
    return manifest


def main():
    parser = argparse.ArgumentParser(description="Tách hai bộ kiểm thử theo bước từ bộ kiểm thử chính thức")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    destination = args.out or args.source.parent / "theo_buoc"
    manifest = split(args.source, destination)
    print(f"Đã ghi {manifest['dong_moi_tep']:,} dòng mỗi tệp vào {destination}")


if __name__ == "__main__":
    main()
