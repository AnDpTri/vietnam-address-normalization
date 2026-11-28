import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
import gzip
from hashlib import file_digest
import io
import json
from pathlib import Path
import re
import tempfile

from chuan_hoa_dia_chi.conversion import load_links
from chuan_hoa_dia_chi.catalog import Route, load_routes

from . import TEN_THU_MUC
from .bien_the_dia_chi import (
    Segment, add_roles, admin_text, detail_layout, grouped_splits, joined,
    make_details, noise_details, reference_routes, route_indexes, shortened_names, stable_seed,
)
from .khuon_khoi_phuc import CASE_NAMES, CONTEXTUAL, DIFFICULTY, SLOT, signature, valid_template


CASE_COUNT = len(CASE_NAMES)
PARTITIONS = {"A": ("train", "dev", "test"), "B": ("danh_gia",)}
WORD_OR_NUMBER = re.compile(r"\w+", re.UNICODE)


@dataclass
class RootPlan:
    route: Route
    layout: tuple[str, ...]
    admin: list[dict[str, str]]
    wrong: Route
    alternate: Route
    relation: str


def load_bank(path):
    bank = json.loads(path.read_text(encoding="utf-8-sig"))
    contextual = {"A": set(), "B": set()}
    for name in "AB":
        for number in range(CASE_COUNT):
            for era in ("cu", "moi"):
                entries = bank["bo"][name][f"{number:02d}"][era]
                if not entries:
                    raise ValueError(f"Thiếu khuôn {name}/{era}/{number:02d}")
                for entry in entries:
                    template = entry["khuon"]
                    if not valid_template(template, era, number):
                        raise ValueError(f"Khuôn không hợp lệ {name}/{era}/{number:02d} {template}")
                    if number in CONTEXTUAL:
                        contextual[name].add(signature(template))
    if contextual["A"] & contextual["B"]:
        raise ValueError("Khuôn lời nhắn của A và B bị trùng")
    return bank


def transformed_key(route, texts):
    return route.era, tuple(tuple(WORD_OR_NUMBER.findall(text.casefold())) for text in texts.values())


def plans_for(routes, bank, edges, indexes, abbreviations, partitions=None):
    plans = {}
    signatures = [defaultdict(list) for _ in range(CASE_COUNT)]
    scoped_indexes = {}
    if partitions is not None:
        by_partition = defaultdict(dict)
        for key, route in routes.items():
            by_partition[partitions[key]][key] = route
        scoped_indexes = {partition: route_indexes(group_routes) for partition, group_routes in by_partition.items()}
    for key in sorted(routes):
        route = routes[key]
        short = abbreviations.get(key)
        edits = [admin_text(route, number, bank, short) for number in range(CASE_COUNT)]
        allowed = scoped_indexes[partitions[key]] if partitions is not None else indexes
        wrong, alt, relation = reference_routes(route, bank, routes, edges, allowed)
        plans[key] = RootPlan(route, detail_layout(route), edits, wrong, alt, relation)
        for number, texts in enumerate(edits):
            signatures[number][transformed_key(route, texts)].append(key)
    ambiguous = [
        {key: sorted(values) for key, values in signatures[number].items() if len(values) > 1}
        for number in range(CASE_COUNT)
    ]
    return plans, ambiguous


def select_pilot(routes, count):
    selected = []
    for era in ("cu", "moi"):
        candidates = sorted((key for key in routes if key[0] == era), key=lambda key: stable_seed("pilot", *key))
        layouts = set()
        chosen = []
        for key in candidates:
            layout = detail_layout(routes[key])
            if layout not in layouts:
                layouts.add(layout)
                chosen.append(key)
            if len(chosen) >= count:
                break
        remainder = [key for key in candidates if key not in chosen]
        selected.extend((chosen + remainder)[:count])
    return sorted(selected)


def offset_spans(template, values):
    components, labels = [], []
    offset = previous = 0
    for match in SLOT.finditer(template):
        before = template[previous:match.start()]
        components.append(before)
        offset += len(before)
        for segment in values[match[1]]:
            components.append(segment.text)
            end = offset + len(segment.text)
            if segment.label:
                label = {"start": offset, "end": end, "label": segment.label, "text": segment.text}
                if segment.unit:
                    label.update(ma=segment.unit.code, cap_hanh_chinh=segment.unit.level, moc=segment.era)
                if segment.role:
                    label["vai_tro"] = segment.role
                labels.append(label)
            offset = end
        previous = match.end()
    components.append(template[previous:])
    raw = "".join(components)
    if not labels or not all(raw[label["start"]:label["end"]] == label["text"] for label in labels):
        raise ValueError("Vị trí nhãn khác chuỗi đã ghép")
    return raw, labels


def compatible(template, layout):
    literal = SLOT.sub("", template).casefold()
    if ("tòa nhà" in literal or "bảo vệ" in literal or "chung cư" in literal) and not {"toa_nha", "can_ho"}.intersection(layout):
        return False
    if "tới hẻm" in literal and "hem" not in layout:
        return False
    if "tới ngõ" in literal and "ngo" not in layout:
        return False
    return True


def clean_values(plan, details):
    route = plan.route
    fields = add_roles(route, {key: value.full for key, value in route.units().items()})
    return ", ".join([part.text for part in details] + [part.text for part in fields.values()])


def render_values(plan, details, bank, number):
    route = plan.route
    role = "dia_chi_dich" if number in (19, 20) else None
    fields = add_roles(route, plan.admin[number], role)
    values = {key: [part] for key, part in fields.items()}
    detail_parts = noise_details(details, number, bank)
    compact = "so_nha" in plan.layout and bool({"duong_pho", "hem", "ngo", "kiet"}.intersection(plan.layout))
    separator = " " if compact and number in (1, 3, 5, 6, 7, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20) else ", "
    values["D"] = joined(detail_parts, separator)
    if number == 19:
        wrong = plan.wrong
        values["X"] = [Segment(wrong.ward.full, wrong.ward.kind, wrong.ward, wrong.era, "dia_danh_nham")]
    if number == 20:
        alternate = plan.alternate
        reference = add_roles(alternate, {key: value.full for key, value in alternate.units().items()}, "dia_chi_bi_phu_dinh")
        values["X"] = joined(list(reference.values()))
    return values


def build_rows(plan, bank, bank_lists, partition, group, ambiguous, occupied, short_name):
    route = plan.route
    root_id = f"{bank}-{route.era}-{route.ward.code}"
    codes = {"xa": route.ward.code, "huyen": route.parent.code if route.parent else None, "tinh": route.province.code}
    for retry in range(128):
        details = make_details(route, plan.layout, bank, retry)
        clean = clean_values(plan, details)
        candidates = set()
        rows = []
        for number in range(CASE_COUNT):
            case = f"{number:02d}"
            entries = bank_lists[case][route.era]
            selected_index = stable_seed(root_id, case, retry, "khuon") % len(entries)
            texts = render_values(plan, details, bank, number)
            chosen = None
            for step in range(len(entries)):
                index = (selected_index + step) % len(entries)
                entry = entries[index]
                template = entry["khuon"]
                if not compatible(template, plan.layout):
                    continue
                raw, labels = offset_spans(template, texts)
                if raw not in occupied and raw not in candidates:
                    chosen = (raw, labels, index, entry["nguon"])
                    break
            if chosen is None:
                break
            raw, labels, index, source = chosen
            candidates.add(raw)
            matches = ambiguous[number].get(transformed_key(route, plan.admin[number]))
            row = {"id": f"{root_id}-{case}", "bo": bank, "tap": partition, "id_goc": root_id,
                   "moc_goc": route.era, "ma_xa_goc": route.ward.code, "ma_hanh_chinh_goc": codes,
                   "bo_cuc_duoi_xa": list(plan.layout), "ma_ca": case, "muc_do": DIFFICULTY[number],
                   "cau_dau_vao": raw, "nhan": labels, "trang_thai": "mo_ho" if matches else "xac_dinh",
                   "dia_chi_sach": None if matches else clean, "khuon": f"{bank}-{route.era}-{case}-{index + 1}",
                   "nguon_khuon": source}
            if bank == "A":
                row["nhom_chia"] = group
            if matches:
                row["ma_xa_co_the"] = [code for _, code in matches]
            if number == 16:
                row["rut_gon_ten_rieng"] = bool(short_name)
            if number == 20:
                row["quan_he_tham_chieu"] = plan.relation
            if number == 0 and (raw != clean or matches):
                raise ValueError(f"Ca sạch lệch hoặc mơ hồ {route.key}")
            rows.append(row)
        if len(rows) == CASE_COUNT:
            occupied.update(candidates)
            return rows
        if retry == 127:
            raise ValueError(f"Không sinh đủ ca không trùng cho {bank}/{route.key}, dừng ở ca {len(rows):02d}")


def gzip_writer(path, stack):
    binary = stack.enter_context(path.open("wb"))
    compressed = stack.enter_context(gzip.GzipFile(fileobj=binary, mode="wb", filename="", compresslevel=3, mtime=0))
    return stack.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline="\n"))


def increment(stats, row):
    stats["dong"] += 1
    stats["ca"][row["ma_ca"]] += 1
    stats["thoi_ky"][row["moc_goc"]] += 1
    stats["do_kho"][row["muc_do"]] += 1
    stats["nguon_khuon"][row["nguon_khuon"]] += 1
    if row["trang_thai"] == "mo_ho":
        stats["mo_ho"][row["ma_ca"]] += 1
    if row["ma_ca"] == "16" and row["rut_gon_ten_rieng"]:
        stats["rut_gon_ten_rieng"] += 1
    if row["ma_ca"] == "20":
        stats["quan_he_tham_chieu"][row["quan_he_tham_chieu"]] += 1
    stats["nhan"].update(span["label"] for span in row["nhan"])
    if row["ma_ca"] == "00":
        stats["goc"] += 1
        stats["bo_cuc_duoi_xa"]["+".join(row["bo_cuc_duoi_xa"])] += 1


def create(data, templates, destination, pilot_per_era):
    routes = load_routes(data)
    edges = load_links(data, routes)
    partitions, groups = grouped_splits(routes, edges)
    indexes = route_indexes(routes)
    abbreviations = shortened_names(indexes[0])
    bank = load_bank(templates)
    selected = select_pilot(routes, pilot_per_era) if pilot_per_era else sorted(routes)

    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"Đã có thư mục kết quả {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".dang-sinh-", dir=destination.parent))
    if stage.resolve().parent != destination.parent:
        raise ValueError("Thư mục tạm nằm ngoài nơi xuất dữ liệu")
    paths, stats = {}, {}
    occupied = set()

    print(f"Số địa chỉ gốc mỗi bộ {len(selected):,}", flush=True)
    with ExitStack() as stack:
        writers = {}
        for dataset, splits in PARTITIONS.items():
            folder = TEN_THU_MUC[dataset]
            (stage / folder).mkdir()
            for split in splits:
                name = f"{folder}/{split}.jsonl.gz"
                paths[dataset, split] = stage / name
                writers[dataset, split] = gzip_writer(stage / name, stack)
                stats[name] = {"dong": 0, "goc": 0, "ca": Counter(), "thoi_ky": Counter(), "do_kho": Counter(),
                               "nguon_khuon": Counter(), "mo_ho": Counter(), "rut_gon_ten_rieng": 0,
                               "quan_he_tham_chieu": Counter(), "nhan": Counter(), "bo_cuc_duoi_xa": Counter()}
        for dataset in "AB":
            plans, ambiguous = plans_for(routes, dataset, edges, indexes, abbreviations)
            for index, key in enumerate(selected, 1):
                split = partitions[key] if dataset == "A" else "danh_gia"
                rows = build_rows(plans[key], dataset, bank["bo"][dataset], split, groups[key], ambiguous, occupied,
                                  abbreviations.get(key))
                buffer = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows]
                writers[dataset, split].write("\n".join(buffer) + "\n")
                summary = stats[paths[dataset, split].relative_to(stage).as_posix()]
                for row in rows:
                    increment(summary, row)
                if index % 2000 == 0 or index == len(selected):
                    print(f"{TEN_THU_MUC[dataset]} {index:,}/{len(selected):,} gốc", flush=True)
            del plans, ambiguous

    if len(occupied) != 2 * len(selected) * CASE_COUNT:
        raise ValueError("Tổng số câu duy nhất sai")
    for path in paths.values():
        with path.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        name = path.relative_to(stage).as_posix()
        stats[name].update(sha256=digest, bytes=path.stat().st_size)
    manifest = {"schema": 1, "pilot": bool(pilot_per_era), "goc_moi_bo": len(selected), "ca_moi_goc": CASE_COUNT,
                "dong": len(occupied), "khuon": bank["thong_ke"], "luot_agy": bank["luot_agy"],
                "loai_ca": {f"{number:02d}": name for number, name in enumerate(CASE_NAMES)}, "files": stats}
    (stage / "THONG_KE.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    stage.rename(destination)
    print(f"Đã ghi {len(occupied):,} dòng vào {destination}", flush=True)


def main():
    default_data = Path(__file__).resolve().parents[2] / "data"
    parser = argparse.ArgumentParser(description="Sinh bộ phát triển và bộ kiểm thử chính thức")
    parser.add_argument("--data", type=Path, default=default_data)
    parser.add_argument("--templates", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pilot-per-era", type=int, default=0)
    args = parser.parse_args()
    templates = args.templates or args.data / "du_lieu_khoi_phuc" / "kho_khuon.json"
    if args.pilot_per_era < 0:
        parser.error("--pilot-per-era cần là số không âm")
    create(args.data, templates, args.out, args.pilot_per_era)


if __name__ == "__main__":
    main()
