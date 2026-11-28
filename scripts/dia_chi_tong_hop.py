from collections import defaultdict
import csv
from dataclasses import dataclass, replace
from hashlib import blake2b
import json
from pathlib import Path
import random
import re
import unicodedata


LABELS = {
    "xã": "xa", "phường": "phuong", "thị trấn": "thi_tran", "đặc khu": "dac_khu",
    "quận": "quan", "huyện": "huyen", "thị xã": "thi_xa", "thành phố": "thanh_pho", "tỉnh": "tinh",
}
ABBREVIATIONS = {
    "xa": ("x. ", "x "), "phuong": ("p. ", "P."), "thi_tran": ("TT. ", "tt "),
    "dac_khu": ("ĐK. ", "đk "), "quan": ("q. ", "Q"), "huyen": ("h. ", "h "),
    "thi_xa": ("TX. ", "tx "), "thanh_pho": ("TP. ", "tp "), "tinh": ("tỉnh ", "tỉnh "),
}
CITY_ALIASES = {"01": ("HN", "Hà Nội"), "79": ("HCM", "TPHCM")}
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
SHAPES = {"\u0302": {"a": "aa", "e": "ee", "o": "oo"}, "\u0306": {"a": "aw"}, "\u031b": {"o": "ow", "u": "uw"}}
TONES = {"\u0301": "s", "\u0300": "f", "\u0309": "r", "\u0303": "x", "\u0323": "j"}


def stable_seed(*items):
    text = "|".join(map(str, items)).encode("utf-8")
    return int.from_bytes(blake2b(text, digest_size=8, person=b"dia-chi-v1").digest(), "big")


def folded(text):
    plain = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return plain.replace("đ", "d").replace("Đ", "D")


def initials(name):
    return "".join(match[0][0].upper() for match in WORD.finditer(folded(name)))


@dataclass(frozen=True)
class Unit:
    code: str
    name: str
    full: str
    kind: str
    level: str


@dataclass(frozen=True)
class Route:
    era: str
    ward: Unit
    parent: Unit | None
    province: Unit

    @property
    def key(self):
        return self.era, self.ward.code

    @property
    def scope(self):
        return self.era, self.parent.code if self.parent else self.province.code

    def units(self):
        result = {"W": self.ward}
        if self.parent:
            result["Q"] = self.parent
        result["P"] = self.province
        return result


@dataclass(frozen=True)
class Segment:
    text: str
    label: str | None = None
    unit: Unit | None = None
    era: str | None = None
    role: str | None = None


def unit(row, level):
    title = row["AdministrativeUnitShortName"].casefold()
    full = unicodedata.normalize("NFC", row["FullName"])
    return Unit(row["Code"], unicodedata.normalize("NFC", row["Name"]), full[:1].lower() + full[1:], LABELS[title], level)


def load_routes(data):
    source = data / "goc" / "danh_muc_hanh_chinh"
    routes = {}
    for era, marker in (("cu", "01-03-2025"), ("moi", "01-07-2025")):
        path, = source.glob(f"*{marker}*.json")
        provinces = json.loads(path.read_text(encoding="utf-8-sig"))
        for province_row in provinces:
            province = unit(province_row, "tinh")
            if era == "cu":
                groups = [(unit(row, "huyen"), row["Ward"] or []) for row in province_row["District"] or []]
            else:
                groups = [(None, province_row["Wards"] or [])]
            for parent, wards in groups:
                for ward in wards:
                    route = Route(era, unit(ward, "xa"), parent, province)
                    if route.key in routes:
                        raise ValueError(f"Mã địa chỉ trùng {route.key}")
                    routes[route.key] = route
    counts = {era: sum(route.era == era for route in routes.values()) for era in ("cu", "moi")}
    if counts != {"cu": 10035, "moi": 3321}:
        raise ValueError(f"Độ phủ danh mục khác mốc đã chốt {counts}")
    return routes


def load_links(data, routes):
    manifest = json.loads((data / "NGUON_DU_LIEU.json").read_text(encoding="utf-8-sig"))
    edges = defaultdict(set)
    for relative in manifest["active_conversion_dataset"]["files_from_data"]:
        with (data / relative).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["co_chuyen_dia_ban"] != "1" or not row["ma_xa_cu"]:
                    continue
                old, new = ("cu", row["ma_xa_cu"]), ("moi", row["ma_xa_moi"])
                if old not in routes or new not in routes:
                    raise ValueError(f"Mã đối chiếu thiếu trong danh mục {old}, {new}")
                edges[old].add(new)
                edges[new].add(old)
    return edges


def route_groups(routes, edges):
    visited = set()
    for seed in sorted(routes):
        if seed in visited:
            continue
        group = {seed}
        pending = [seed]
        while pending:
            for neighbor in edges.get(pending.pop(), ()):
                if neighbor not in group:
                    group.add(neighbor)
                    pending.append(neighbor)
        visited.update(group)
        yield seed, sorted(group)


def grouped_splits(routes, edges):
    partitions, group_keys = {}, {}
    for seed, group in route_groups(routes, edges):
        position = stable_seed("chiaA", *seed) % 1000
        partition = "train" if position < 800 else "dev" if position < 900 else "test"
        group_id = "-".join(seed)
        for key in group:
            partitions[key] = partition
            group_keys[key] = group_id
    return partitions, group_keys


def route_indexes(routes):
    by_scope = defaultdict(list)
    by_province = defaultdict(list)
    by_era = defaultdict(list)
    for key in sorted(routes):
        route = routes[key]
        by_scope[route.scope].append(route)
        by_province[(route.era, route.province.code)].append(route)
        by_era[route.era].append(route)
    return by_scope, by_province, by_era


def shortened_names(by_scope):
    short_names = {}
    for group in by_scope.values():
        by_initial = defaultdict(list)
        by_prefix = defaultdict(list)
        for route in group:
            name = route.ward.name
            short = initials(name)
            if len(short) >= 2:
                by_initial[short].append(route)
            words = name.split()
            if len(words) > 1 and WORD.fullmatch(words[-1]):
                key = folded(" ".join(words[:-1]) + " " + words[-1][0]).casefold()
                by_prefix[key].append(route)
        for short, matches in by_initial.items():
            if len(matches) == 1:
                short_names[matches[0].key] = short
        for matches in by_prefix.values():
            if len(matches) == 1:
                route = matches[0]
                words = route.ward.name.split()
                short_names.setdefault(route.key, " ".join(words[:-1]) + " " + words[-1][0] + ".")
    return short_names


def reference_routes(route, bank, routes, edges, indexes):
    by_scope, by_province, by_era = indexes
    neighbors = [item for item in by_scope[route.scope] if item.key != route.key and item.ward.kind == route.ward.kind]
    if not neighbors:
        neighbors = [item for item in by_province[(route.era, route.province.code)] if item.key != route.key]
    if not neighbors:
        neighbors = [item for item in by_era[route.era] if item.key != route.key]
    selector = stable_seed(bank, *route.key, "phu_dinh")
    wrong = neighbors[selector % len(neighbors)]

    linked = sorted(edges.get(route.key, ()))
    if linked:
        alt = routes[linked[selector % len(linked)]]
        old = route.key if route.era == "cu" else alt.key
        relation = "mot_dich_dia_ban" if len(edges[old]) == 1 else "chia_dia_ban"
    else:
        opposite = "moi" if route.era == "cu" else "cu"
        candidates = by_province.get((opposite, route.province.code)) or by_era[opposite]
        alt = candidates[selector % len(candidates)]
        relation = "tuyen_khac"
    return wrong, alt, relation


URBAN_NAMES = ("Bình Minh", "Hoa Mai", "Hòa Bình", "Thanh Bình", "Tân Hòa", "An Phú", "Vườn Xanh", "Đồng Tâm",
               "Bằng Lăng", "Hải Đường", "Hương Giang", "An Bình", "Thành Công", "Hạ Long", "Sông Xanh", "Hồng Hà",
               "Hoa Sữa", "Trúc Đào", "Ánh Dương", "Bạch Mai", "Thăng Long", "Bình An", "Hưng Phú", "Phong Lan")
RURAL_NAMES = ("Đồng Mới", "Đồng Tre", "Bình An", "Cửa Đình", "Tân Phú", "Hòa Lạc", "Đồng Tâm", "Suối Mơ", "Cầu Sen",
               "Đồng Tiến", "Vườn Trầu", "Ao Sen", "Đông Hòa", "Đồi Chè", "Cây Me", "Bờ Rạch", "An Lạc", "Đồng Bưng",
               "Tân Bình", "Bình Lợi", "Suối Đá", "Đồng Sậy", "Đồng Xanh", "Hòn Dừa", "Cầu Cát", "Bàu Sen")
DETAIL_NAMES = {
    "so_nha": "", "duong_pho": "đường", "ngo": "ngõ", "ngach": "ngách", "hem": "hẻm", "kiet": "kiệt", "thon": "thôn",
    "xom": "xóm", "lang": "làng", "ap": "ấp", "ban": "bản", "buon": "buôn", "phum": "phum", "soc": "sóc",
    "to_dan_pho": "tổ dân phố", "khu_pho": "khu phố", "khom": "khóm", "lo": "lô", "day_nha": "dãy nhà",
    "toa_nha": "tòa nhà", "tang": "tầng", "can_ho": "căn hộ", "phong": "phòng",
}


def detail_layout(route):
    province = int(route.province.code)
    if route.ward.kind in ("phuong", "thi_tran"):
        regional = ("so_nha", "ngo", "ngach", "duong_pho") if province < 38 else (
            ("so_nha", "kiet", "duong_pho") if province < 70 else ("so_nha", "hem", "duong_pho"))
        residential = "to_dan_pho" if province < 70 else "khom" if province in (87, 94, 95, 96) else "khu_pho"
        patterns = [("so_nha", "duong_pho"), regional, regional, (residential,),
                    ("can_ho", "tang", "toa_nha"), ("phong", "day_nha", "lo"), ("so_nha", "duong_pho")]
    elif province < 38:
        patterns = [("thon",), ("xom", "thon"), ("xom",), ("lang",), ("ban",) if province in (2, 4, 6, 8, 10, 11, 12, 14, 15, 17) else ("thon",)]
    elif province < 70:
        patterns = [("thon",), ("xom", "thon"), ("lang",), ("buon",) if province in (62, 64, 66, 67, 68) else ("thon",)]
    else:
        patterns = [("ap",), ("ap",), ("so_nha", "ap")]
        if province in (84, 86, 89, 91, 92, 94, 95, 96):
            patterns += [("phum",), ("soc",)]
    return patterns[stable_seed("bo-cuc", *route.key) % len(patterns)]


def make_details(route, layout, bank, retry):
    rng = random.Random(stable_seed("chi-tiet", bank, *route.key, retry))
    detail = []
    floor = rng.randint(2, 19)
    for label in layout:
        if label == "so_nha":
            number = rng.randint(2, 320)
            value = rng.choice((str(number), str(number) + rng.choice("ABCD"), f"{number}/{rng.randint(2, 27)}"))
        elif label == "duong_pho":
            value = route.ward.name if rng.randrange(5) == 0 else rng.choice(URBAN_NAMES)
        elif label in ("ngo", "ngach", "hem", "kiet", "to_dan_pho", "khu_pho", "khom", "lo"):
            value = str(rng.randint(1, 36 if label in ("ngo", "hem", "kiet") else 24))
        elif label in ("thon", "xom", "lang", "ap", "ban", "buon", "phum", "soc"):
            value = route.ward.name if rng.randrange(6) == 0 else rng.choice(RURAL_NAMES)
            if label in ("xom", "ap") and rng.randrange(2) == 0:
                value = str(rng.randint(1, 32))
        elif label == "tang":
            value = str(floor)
        elif label == "can_ho":
            value = f"{floor}{rng.randint(1, 12):02d}"
        elif label == "phong":
            value = f"{rng.randint(1, 5)}{rng.randint(1, 15):02d}"
        elif label == "toa_nha":
            value = f"{rng.choice('ABCDE')}{rng.randint(1, 8)}"
        else:
            value = rng.choice("ABCDEFG")
        prefix = DETAIL_NAMES[label]
        detail.append(Segment(f"{prefix} {value}" if prefix else value, label))
    return detail


def abbreviate(unit_value, style):
    return ABBREVIATIONS[unit_value.kind][style] + unit_value.name


def short_province(unit_value, style):
    choices = CITY_ALIASES.get(unit_value.code)
    return choices[style] if choices else unit_value.name


def adjacent_swap(text, style):
    words = list(WORD.finditer(text))
    choices = [i for word in words for i in range(word.start() + 1, word.end() - 1) if text[i] != text[i + 1]]
    if not choices:
        choices = [i for word in words for i in range(word.start(), word.end() - 1) if text[i] != text[i + 1]]
    if not choices:
        return text
    index = choices[-1 if style == 0 else 0]
    left, right = text[index:index + 2]
    return text[:index] + (right.upper() if left.isupper() else right.lower()) + (left.upper() if right.isupper() else left.lower()) + text[index + 2:]


def telex_word(word):
    segments, tone = [], ""
    for char in word:
        if char in "đĐ":
            segments.append("Dd" if char == "Đ" else "dd")
            continue
        cluster = unicodedata.normalize("NFD", char)
        plain = cluster[0]
        for mark in cluster[1:]:
            if mark in TONES:
                tone = TONES[mark]
            elif mark in SHAPES:
                shape = SHAPES[mark].get(plain.lower())
                if shape:
                    plain = shape.capitalize() if plain.isupper() else shape
        segments.append(plain)
    return "".join(segments) + tone


def replace_word(text, transform, style):
    choices = [(match, transform(match[0])) for match in WORD.finditer(text)]
    choices = [(match, changed) for match, changed in choices if changed != match[0]]
    if not choices:
        return text
    match, changed = choices[0 if style == 0 else -1]
    return text[:match.start()] + changed + text[match.end():]


def ocr_word(word):
    for index, character in enumerate(word):
        replacement = {"a": "4", "i": "1", "o": "0"}.get(folded(character).casefold())
        if replacement:
            return word[:index] + replacement + word[index + 1:]
    return word


def prefix(unit_value):
    return unit_value.full[:-len(unit_value.name)] if unit_value.full.casefold().endswith(unit_value.name.casefold()) else ""


def admin_text(route, case, bank, short_name):
    units = route.units()
    result = {key: value.full for key, value in units.items()}
    style = int(bank == "B")
    if case == 1:
        return {key: value.lower() for key, value in result.items()}
    if case == 2:
        return {key: value.upper() for key, value in result.items()}
    if case == 3:
        return {key: abbreviate(value, style) for key, value in units.items()}
    if case == 4:
        return {key: folded(value).lower() for key, value in result.items()}
    if case == 8:
        result.update(W=route.ward.name, P=route.province.name)
    if case == 9:
        return {key: f"{prefix(value).strip().capitalize()}: {value.name}" for key, value in units.items()}
    if case in (11, 12):
        for key in ("W", "Q", "P"):
            if key not in units:
                continue
            value = units[key]
            changed = adjacent_swap(value.name, style) if case == 11 else replace_word(value.name, telex_word, style)
            if changed != value.name:
                result[key] = prefix(value) + changed
                break
        else:
            if case == 12:
                result["W"] = replace_word(route.ward.full, telex_word, style)
    if case == 13:
        for key in ("Q", "P") if route.parent else ("W", "P"):
            result[key] = abbreviate(units[key], style)
    if case in (14, 18):
        dirty = folded(route.ward.name)
        dirty = adjacent_swap(dirty, style)
        result["W"] = dirty if case == 14 else ABBREVIATIONS[route.ward.kind][style] + dirty
        result["P"] = short_province(route.province, style)
        if route.parent:
            result["Q"] = folded(abbreviate(route.parent, style)).lower()
    if case == 15:
        telex = replace_word(route.ward.name, telex_word, style)
        result["W"] = telex if telex != route.ward.name else replace_word(route.ward.full, telex_word, style)
        result["P"] = short_province(route.province, style)
        if route.parent:
            result["Q"] = folded(route.parent.full).lower()
    if case == 16:
        result["W"] = short_name or folded(abbreviate(route.ward, style))
        result["P"] = short_province(route.province, style)
        if route.parent:
            result["Q"] = abbreviate(route.parent, style)
    if case == 17:
        name = replace_word(route.ward.name, ocr_word, style)
        if name == route.ward.name:
            name = adjacent_swap(folded(name), style)
        result["W"] = name
        result["P"] = replace_word(short_province(route.province, 1 - style), ocr_word, style)
        if route.parent:
            wrong = {"quan": "quán ", "huyen": "huyên ", "thi_xa": "thi xả ", "thanh_pho": "tp "}
            result["Q"] = wrong[route.parent.kind] + route.parent.name
    return result


def add_roles(route, texts, role=None):
    return {key: Segment(texts[key], value.kind, value, route.era, role) for key, value in route.units().items()}


def noise_details(details, case, bank):
    style = int(bank == "B")
    changed = []
    for segment in details:
        label, text = segment.label, segment.text
        if case not in (14, 15, 16, 17, 18):
            changed.append(segment)
            continue
        if label == "so_nha":
            marker = {14: ("so ", "so"), 15: ("so ", "số "), 16: ("", ""), 17: ("sio ", "sô "), 18: ("so", "số ")}[case][style]
            text = marker + text
        elif label in ("hem", "ngo", "ngach", "kiet", "thon", "xom", "ap", "to_dan_pho", "khu_pho", "khom"):
            prefix_text = DETAIL_NAMES[label]
            rest = text[len(prefix_text):].lstrip()
            marker = folded(prefix_text)
            if case == 15:
                marker = replace_word(prefix_text, telex_word, style)
            if case == 17:
                marker = ("hekmr" if style == 0 else "hekm") if label == "hem" else replace_word(prefix_text, ocr_word, style)
            separator = "" if case == 14 and label in ("hem", "ngo", "kiet") and not style else " "
            text = marker + separator + rest
        changed.append(replace(segment, text=text))
    return changed


def joined(parts, separator=", "):
    if not parts:
        return []
    result = [parts[0]]
    for part in parts[1:]:
        result.extend((Segment(separator), part))
    return result
