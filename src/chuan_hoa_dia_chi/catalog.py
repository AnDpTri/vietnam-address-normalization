from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import json
import unicodedata


LABELS = {
    "xã": "xa", "phường": "phuong", "thị trấn": "thi_tran", "đặc khu": "dac_khu",
    "quận": "quan", "huyện": "huyen", "thị xã": "thi_xa", "thành phố": "thanh_pho", "tỉnh": "tinh",
}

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


LEVELS = {"cu": ("tinh", "huyen", "xa"), "moi": ("tinh", "xa")}


def group_children(routes):
    """Index direct children by (era, child level, parent code)."""
    groups = defaultdict(dict)
    for route in routes.values():
        groups[route.era, "tinh", None][route.province.code] = route.province
        if route.parent:
            groups[route.era, "huyen", route.province.code][route.parent.code] = route.parent
        parent = route.parent or route.province
        groups[route.era, "xa", parent.code][route.ward.code] = route.ward
    return {key: tuple(units[code] for code in sorted(units)) for key, units in groups.items()}


def group_path(era, level):
    return Path(era) / level
