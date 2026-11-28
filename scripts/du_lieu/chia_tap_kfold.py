import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
from hashlib import file_digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from chuan_hoa_dia_chi.conversion import load_links
from chuan_hoa_dia_chi.catalog import load_routes

from . import KIEM_THU_CHINH_THUC, PHAT_TRIEN
from .bien_the_dia_chi import detail_layout, route_groups, route_indexes, shortened_names, stable_seed
from .kiem_tra_du_lieu_khoi_phuc import require, verify_roles
from .sinh_du_lieu_khoi_phuc import CASE_COUNT, build_rows, gzip_writer, load_bank, plans_for


WEIGHTS = {"test": 10, "fold_1": 30, "fold_2": 30, "fold_3": 30}
SPECIAL_GROUPS = {"test": 2, "fold_1": 4, "fold_2": 4, "fold_3": 3}


def assign_partitions(routes, edges):
    groups = {}
    features = {}
    for seed, members in route_groups(routes, edges):
        group_id = "-".join(seed)
        counts = Counter({"goc": 6 * len(members)})
        for key in members:
            route = routes[key]
            counts.update((route.era, route.ward.kind, *detail_layout(route)))
        counts["nhom_dac_khu"] = int(counts["dac_khu"] > 0)
        groups[group_id], features[group_id] = members, counts

    totals = sum(features.values(), Counter())
    if totals["nhom_dac_khu"] != sum(SPECIAL_GROUPS.values()):
        raise ValueError("Số nhóm đặc khu khác với cấu hình chia")
    counts = {name: Counter() for name in WEIGHTS}
    targets = {name: {field: total * weight / 100 for field, total in totals.items()} for name, weight in WEIGHTS.items()}

    def placement_cost(partition, group):
        cost = 0
        for field, delta in features[group].items():
            if field == "nhom_dac_khu" or not delta:
                continue
            target = targets[partition][field]
            prior = counts[partition][field] - target
            cost += delta * (2 * prior + delta) / max(target, 1)
        return cost, stable_seed("fold", group, partition)

    partitions, group_ids = {}, {}
    order = sorted(groups, key=lambda group: (-features[group]["nhom_dac_khu"], -len(groups[group]), stable_seed("fold", group)))
    for group in order:
        special = features[group]["nhom_dac_khu"]
        eligible = [name for name in WEIGHTS if not special or counts[name]["nhom_dac_khu"] < SPECIAL_GROUPS[name]]
        name = min(eligible, key=lambda partition: placement_cost(partition, group))
        counts[name].update(features[group])
        for key in groups[group]:
            partitions[key], group_ids[key] = name, group
    return partitions, group_ids


def rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def audit(directory, routes, edges, partitions, groups, occupied):
    files, used_roots = {}, set()
    for partition in WEIGHTS:
        path = directory / PHAT_TRIEN / f"{partition}.jsonl.gz"
        count, replaced, special_roots = 0, 0, 0
        labels, eras = Counter(), Counter()
        used_groups = set()
        root = None
        for row in rows(path):
            key = row["moc_goc"], row["ma_xa_goc"]
            case = count % CASE_COUNT
            expected_id = f"A-{key[0]}-{key[1]}"
            require(row["bo"] == "A" and row["tap"] == partition == partitions[key] and row["nhom_chia"] == groups[key],
                    row, "phân vùng sai")
            require(row["id"] == f"{expected_id}-{case:02d}" and row["ma_ca"] == f"{case:02d}" and row["id_goc"] == expected_id,
                    row, "định danh hoặc số ca sai")
            if case == 0:
                require(key not in used_roots, row, "gốc bị lặp")
                used_roots.add(key)
                used_groups.add(groups[key])
                eras[key[0]] += 1
                special_roots += routes[key].ward.kind == "dac_khu"
                root = key
            require(key == root, row, "các ca của một gốc nằm rời")
            require(row["cau_dau_vao"] not in occupied, row, "trùng câu trong A hoặc với B")
            occupied.add(row["cau_dau_vao"])
            verify_roles(row, routes[key], routes, edges)
            for span in row["nhan"]:
                labels[span["label"]] += 1
                if span.get("cap_hanh_chinh") == "xa":
                    ref = span["moc"], span["ma"]
                    require(partitions[ref] == partition, row, "địa danh cấp xã nằm ngoài phân vùng")
                    if ref != key:
                        replaced += 1
            count += 1
        if not count or count % CASE_COUNT or not special_roots:
            raise ValueError(f"Phân vùng thiếu ca hoặc đặc khu {partition}")
        with path.open("rb") as stream:
            checksum = file_digest(stream, "sha256").hexdigest()
        files[partition] = {"cau": count, "goc": sum(eras.values()), "goc_cu": eras["cu"], "goc_moi": eras["moi"],
                            "nhom": len(used_groups), "goc_dac_khu": special_roots, "nhan": dict(sorted(labels.items())),
                            "dia_danh_phu_dinh": replaced, "sha256": checksum}
    if used_roots != set(routes):
        raise ValueError("Phân vùng gốc thiếu")
    all_labels = set().union(*(info["nhan"] for info in files.values()))
    if any(set(info["nhan"]) != all_labels for info in files.values()):
        raise ValueError("Có nhãn vắng mặt ở ít nhất một phân vùng")
    return files


def create(data, output):
    routes = load_routes(data)
    edges = load_links(data, routes)
    partitions, groups = assign_partitions(routes, edges)
    if any(partitions[key] != partitions[other] for key, neighbors in edges.items() for other in neighbors):
        raise ValueError("Liên kết cũ–mới bị tách")
    root = data / "du_lieu_khoi_phuc"
    templates = load_bank(root / "kho_khuon.json")["bo"]["A"]
    indexes = route_indexes(routes)
    abbreviations = shortened_names(indexes[0])
    plans, ambiguities = plans_for(routes, "A", edges, indexes, abbreviations, partitions)
    frozen = {row["cau_dau_vao"] for row in rows(root / "bo_du_lieu" / KIEM_THU_CHINH_THUC / "danh_gia.jsonl.gz")}
    occupied = frozen.copy()

    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Đã có thư mục {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".dang-chia-", dir=output.parent) as scratch:
        stage = Path(scratch) / "dataset"
        (stage / PHAT_TRIEN).mkdir(parents=True)
        with ExitStack() as stack:
            writers = {name: gzip_writer(stage / PHAT_TRIEN / f"{name}.jsonl.gz", stack) for name in WEIGHTS}
            for index, key in enumerate(sorted(routes), 1):
                partition = partitions[key]
                samples = build_rows(plans[key], "A", templates, partition, groups[key], ambiguities,
                                     occupied, abbreviations.get(key))
                writers[partition].write("".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                                                 for row in samples))
                if index % 4000 == 0:
                    print(f"Đã sinh {index:,} gốc", flush=True)
        del occupied
        report = {"schema": 1, "k": 3, "phan_vung": audit(stage, routes, edges, partitions, groups, frozen)}
        (stage / "THONG_KE.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    for name, info in report["phan_vung"].items():
        print(name, info["cau"], "câu,", info["goc"], "gốc,", info["goc_dac_khu"], "gốc đặc khu", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Chia bộ phát triển thành 3 fold theo nhóm địa bàn")
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "data")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    create(args.data, args.out)


if __name__ == "__main__":
    main()
