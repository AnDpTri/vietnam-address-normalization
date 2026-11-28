import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path

from chuan_hoa_dia_chi.conversion import load_links
from chuan_hoa_dia_chi.catalog import load_routes

from . import TEN_THU_MUC
from .bien_the_dia_chi import DETAIL_NAMES, detail_layout, grouped_splits
from .khuon_khoi_phuc import CASE_NAMES, DIFFICULTY


ROLES = {"dia_chi_dich", "dia_danh_nham", "dia_chi_bi_phu_dinh"}


def require(value, row, description):
    if not value:
        raise ValueError(f"{row.get('id', '?')} · {description}")


def verify_roles(row, route, routes, edges):
    main, wrong, reference = [], [], []
    details = {}
    raw = row["cau_dau_vao"]
    end = 0
    for span in row["nhan"]:
        begin, stop = span["start"], span["end"]
        require(end <= begin < stop <= len(raw) and raw[begin:stop] == span["text"], row, "vị trí nhãn sai")
        end = stop
        if "cap_hanh_chinh" not in span:
            require(span["label"] in DETAIL_NAMES and span["label"] not in details and "vai_tro" not in span, row, "nhãn dưới xã sai")
            details[span["label"]] = span["text"]
            continue
        role = span.get("vai_tro")
        require(role in ROLES or role is None, row, "vai trò hành chính sai")
        if role == "dia_danh_nham":
            wrong.append(span)
        elif role == "dia_chi_bi_phu_dinh":
            reference.append(span)
        else:
            main.append(span)
    require(tuple(details) == tuple(row["bo_cuc_duoi_xa"]), row, "bố cục dưới xã khác nhãn")
    expected = {item.level: (item.code, item.kind, route.era) for item in route.units().values()}
    actual = {item["cap_hanh_chinh"]: (item["ma"], item["label"], item["moc"]) for item in main}
    require(len(main) == len(expected) and actual == expected, row, "tuyến đích sai mã hoặc nhãn")
    number = row["ma_ca"]
    if number in ("19", "20"):
        require(all(span.get("vai_tro") == "dia_chi_dich" for span in main), row, "thiếu vai trò đích")
    else:
        require(all("vai_tro" not in span for span in main), row, "gắn nhầm vai trò đích")
    if number == "19":
        require(len(wrong) == 1 and not reference, row, "phần ghi nhầm không hợp lệ")
        span = wrong[0]
        rejected = routes.get((span["moc"], span["ma"]))
        require(rejected and rejected.era == route.era and rejected.key != route.key and span["label"] == rejected.ward.kind
                and span["text"] == rejected.ward.full, row, "địa danh bị phủ định sai")
    elif number == "20":
        wards = [span for span in reference if span["cap_hanh_chinh"] == "xa"]
        require(len(wards) == 1 and wards[0]["moc"] != route.era and not wrong, row, "thiếu tuyến thời kỳ đối chiếu")
        alternate = routes[(wards[0]["moc"], wards[0]["ma"])]
        require([(span["ma"], span["label"], span["text"]) for span in reference] ==
                [(item.code, item.kind, item.full) for item in alternate.units().values()], row, "tuyến tham chiếu sai")
        old = route.key if route.era == "cu" else alternate.key
        kind = ("mot_dich_dia_ban" if len(edges[old]) == 1 else "chia_dia_ban") if alternate.key in edges.get(route.key, ()) else "tuyen_khac"
        require(row["quan_he_tham_chieu"] == kind, row, "quan hệ cũ–mới sai")
    else:
        require(not wrong and not reference, row, "thừa địa danh ngoài đích")
    return details


def verify(data, directory):
    manifest = json.loads((directory / "THONG_KE.json").read_text(encoding="utf-8"))
    routes = load_routes(data)
    edges = load_links(data, routes)
    partitions, groups = grouped_splits(routes, edges)
    summaries = {}
    seen_texts = set()
    by_bank = {bank: set() for bank in "AB"}
    ma_bo = {folder: bank for bank, folder in TEN_THU_MUC.items()}
    cases = {f"{index:02d}": index for index in range(len(CASE_NAMES))}
    layouts = defaultdict(Counter)
    span_count = 0
    for relative, known in manifest["files"].items():
        file = directory / relative
        bank = ma_bo.get(file.parent.name, file.parent.name)
        if bank not in by_bank:
            raise ValueError(f"Thư mục bộ dữ liệu không hợp lệ: {file.parent.name}")
        split = file.name.removesuffix(".jsonl.gz")
        if file.stat().st_size != known["bytes"]:
            raise ValueError(f"Sai kích thước {file}")
        with file.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != known["sha256"]:
                raise ValueError(f"Sai SHA-256 {file}")
        file_cases, ambiguous, labels = Counter(), Counter(), Counter()
        active_root, active_clean, active_details = None, None, None
        file_roots, count = 0, 0
        with gzip.open(file, "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                key = row["moc_goc"], row["ma_xa_goc"]
                route = routes[key]
                root = f"{bank}-{key[0]}-{key[1]}"
                case = row["ma_ca"]
                number = cases[case]
                require(row["id"] == f"{root}-{case}" and row["id_goc"] == root and row["bo"] == bank and row["tap"] == split,
                        row, "định danh hoặc tập bị lệch")
                require(row["muc_do"] == DIFFICULTY[number] and row["ma_hanh_chinh_goc"] ==
                        {"xa": key[1], "huyen": route.parent.code if route.parent else None, "tinh": route.province.code},
                        row, "metadata gốc sai")
                require(case == f"{count % len(cases):02d}", row, "thiếu ca hoặc sai thứ tự")
                require(split == partitions[key] and row["nhom_chia"] == groups[key] if bank == "A" else split == "danh_gia" and "nhom_chia" not in row,
                        row, "chia tập sai")
                require(row["cau_dau_vao"] not in seen_texts, row, "trùng câu trong hoặc giữa hai bộ")
                seen_texts.add(row["cau_dau_vao"])
                details = verify_roles(row, route, routes, edges)
                require(tuple(details) == detail_layout(route), row, "bố cục sai định mức")
                if case == "00":
                    require(key not in by_bank[bank] and row["trang_thai"] == "xac_dinh", row, "gốc lặp hoặc ca sạch mơ hồ")
                    by_bank[bank].add(key)
                    active_root = root
                    active_clean = ", ".join([*details.values(), *(item.full for item in route.units().values())])
                    require(row["cau_dau_vao"] == active_clean, row, "ca sạch không trùng đáp án")
                    active_details = {label: text.removeprefix(DETAIL_NAMES[label]).lstrip() for label, text in details.items()}
                    layouts[bank].update((tuple(details),))
                    file_roots += 1
                require(root == active_root and all(details[label].endswith(value) for label, value in active_details.items()),
                        row, "thay giá trị chi tiết dưới xã")
                if row["trang_thai"] == "mo_ho":
                    codes = row["ma_xa_co_the"]
                    require(row["dia_chi_sach"] is None and key[1] in codes and len(set(codes)) > 1 and
                            all((key[0], code) in routes for code in codes), row, "đáp án mơ hồ sai")
                    ambiguous[case] += 1
                else:
                    require(row["trang_thai"] == "xac_dinh" and row["dia_chi_sach"] == active_clean, row, "đáp án sạch sai")
                file_cases[case] += 1
                labels.update(span["label"] for span in row["nhan"])
                span_count += len(row["nhan"])
                count += 1
        if (count, file_roots, file_cases, ambiguous, labels) != (known["dong"], known["goc"], known["ca"], known["mo_ho"], known["nhan"]):
            raise ValueError(f"Thống kê sai {relative}")
        summaries[relative] = {"dong": count, "goc": file_roots, "mo_ho": sum(ambiguous.values())}
        print(f"Đã kiểm {relative} {count:,} dòng", flush=True)

    if by_bank["A"] != by_bank["B"] or len(seen_texts) != manifest["dong"] or layouts["A"] != layouts["B"]:
        raise ValueError("Hai bộ dữ liệu khác phạm vi, phân bố hoặc số lượng")
    if not manifest["pilot"] and by_bank["A"] != set(routes):
        raise ValueError("Còn thiếu địa chỉ hành chính gốc")
    print(json.dumps({"so_dong": len(seen_texts), "so_nhan": span_count, "so_goc_moi_bo": len(by_bank["A"]),
                      "files": summaries}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    default_data = Path(__file__).resolve().parents[2] / "data"
    parser = argparse.ArgumentParser(description="Kiểm tra toàn bộ dữ liệu khôi phục đã sinh")
    parser.add_argument("--data", type=Path, default=default_data)
    parser.add_argument("--out", type=Path)
    options = parser.parse_args()
    verify(options.data, options.out or options.data / "du_lieu_khoi_phuc" / "bo_du_lieu")
