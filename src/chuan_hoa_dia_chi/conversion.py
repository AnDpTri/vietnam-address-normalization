from collections import defaultdict
import csv
from dataclasses import dataclass
import json
from pathlib import Path

from .catalog import load_routes


def load_conversion_targets(data, routes):
    manifest = json.loads((data / "NGUON_DU_LIEU.json").read_text(encoding="utf-8-sig"))
    targets = defaultdict(set)
    district_provinces = {}
    for relative in manifest["active_conversion_dataset"]["files_from_data"]:
        with (data / relative).open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["co_chuyen_dia_ban"] != "1":
                    continue
                level = row["cap_don_vi_cu"]
                new_code = row["ma_xa_moi"]
                new_route = routes.get(("moi", new_code))
                if new_route is None or new_route.province.code != row["ma_tinh_moi"]:
                    raise ValueError(f"Mã đích không khớp danh mục mới: {new_code}")
                if level == "xa":
                    old_code = row["ma_xa_cu"]
                    old_route = routes.get(("cu", old_code))
                    if (old_route is None or old_route.province.code != row["ma_tinh_cu"]
                            or old_route.parent.code != row["ma_huyen_cu"]):
                        raise ValueError(f"Mã nguồn không khớp danh mục cũ: {old_code}")
                elif level == "huyen":
                    old_code = row["ma_huyen_cu"]
                    province = row["ma_tinh_cu"]
                    if not old_code or new_route.ward.kind != "dac_khu":
                        raise ValueError(f"Quan hệ chuyển huyện thành đặc khu không hợp lệ: {old_code}")
                    if district_provinces.setdefault(old_code, province) != province:
                        raise ValueError(f"Một mã huyện cũ có nhiều tỉnh: {old_code}")
                else:
                    raise ValueError(f"Cấp nguồn không hợp lệ: {level}")
                targets[level, old_code].add(new_code)
    return {key: tuple(sorted(values)) for key, values in targets.items()}, district_provinces


def load_links(data, routes):
    # Chia tập theo quan hệ địa bàn giữa các đơn vị cấp xã ở hai mốc.
    targets, _ = load_conversion_targets(data, routes)
    edges = defaultdict(set)
    for (level, old_code), new_codes in targets.items():
        if level == "xa":
            old = "cu", old_code
            for new_code in new_codes:
                new = "moi", new_code
                edges[old].add(new)
                edges[new].add(old)
    return edges


@dataclass(frozen=True, slots=True)
class DichChuanHoa:
    ma_tinh_moi: str
    ma_xa_moi: str
    dia_chi_moi: str


@dataclass(frozen=True, slots=True)
class KetQuaChuanHoa:
    trang_thai: str
    dich: DichChuanHoa | None = None
    dich_co_the: tuple[DichChuanHoa, ...] = ()

    @property
    def dia_chi_moi(self):
        return self.dich.dia_chi_moi if self.dich else None

    @property
    def ma_xa_moi(self):
        return self.dich.ma_xa_moi if self.dich else None

    @property
    def ma_tinh_moi(self):
        return self.dich.ma_tinh_moi if self.dich else None


def _destination(route, details):
    names = (unit.full[:1].upper() + unit.full[1:] for unit in (route.ward, route.province))
    return DichChuanHoa(route.province.code, route.ward.code, ", ".join((*details, *names)))


class BoChuanHoa:
    def __init__(self, routes, targets, district_provinces):
        self.routes = routes
        self.targets = targets
        self.district_provinces = district_provinces

    @classmethod
    def tu_thu_muc(cls, data):
        directory = Path(data)
        routes = load_routes(directory)
        targets, district_provinces = load_conversion_targets(directory, routes)
        return cls(routes, targets, district_provinces)

    def theo_ma(self, moc, ma, chi_tiet=()):
        """Chuẩn hóa một tuyến hành chính đã biết; các mã đầu vào là chuỗi."""
        if moc not in ("cu", "moi"):
            raise ValueError(f"Mốc địa chỉ không hợp lệ: {moc}")
        details = (chi_tiet,) if isinstance(chi_tiet, str) else tuple(chi_tiet)
        ward, district, province = ma.get("xa"), ma.get("huyen"), ma.get("tinh")

        if ward:
            route = self.routes.get((moc, ward))
            if route is None:
                return KetQuaChuanHoa("khong_co_doi_chieu")
            expected_district = route.parent.code if route.parent else None
            if (province and province != route.province.code) or (district and district != expected_district):
                return KetQuaChuanHoa("ma_khong_nhat_quan")
            if moc == "moi":
                return KetQuaChuanHoa("da_chuan", _destination(route, details))
            targets = self.targets.get(("xa", ward), ())
        elif moc == "cu" and district:
            expected_province = self.district_provinces.get(district)
            if province and expected_province and province != expected_province:
                return KetQuaChuanHoa("ma_khong_nhat_quan")
            targets = self.targets.get(("huyen", district), ())
        else:
            targets = ()

        if not targets:
            return KetQuaChuanHoa("khong_co_doi_chieu")
        candidates = tuple(_destination(self.routes["moi", code], details) for code in targets)
        if len(candidates) == 1:
            return KetQuaChuanHoa("da_chuyen_doi", candidates[0])
        return KetQuaChuanHoa("chua_xac_dinh_dich", dich_co_the=candidates)

    def tu_khoi_phuc(self, result):
        if result.tuyen is not None:
            return self.theo_ma(result.tuyen.moc, result.tuyen.ma, result.chi_tiet)
        if result.trang_thai != "mo_ho":
            return KetQuaChuanHoa("khong_khoi_phuc_duoc")
        candidates = set()
        for route in result.ung_vien:
            converted = self.theo_ma(route.moc, route.ma, result.chi_tiet)
            if converted.dich:
                candidates.add(converted.dich)
            candidates.update(converted.dich_co_the)
        return KetQuaChuanHoa(
            "khoi_phuc_mo_ho", dich_co_the=tuple(sorted(candidates, key=lambda item: item.ma_xa_moi))
        )
