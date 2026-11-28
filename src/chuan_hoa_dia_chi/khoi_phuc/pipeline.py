from dataclasses import dataclass
from pathlib import Path

from chuan_hoa_dia_chi.catalog import LEVELS, group_children, group_path, load_routes

from .beam_search import BeamSearch, TuyenHanhChinh
from .cham_hanh_chinh.inference import BoChamHanhChinh
from .chi_tiet import DETAIL_NAMES, normalize_detail
from .dia_chi_dich import target_spans
from .gan_nhan.inference import DoanDiaChi, GanNhan


@dataclass(frozen=True, slots=True)
class KetQuaKhoiPhuc:
    trang_thai: str
    dia_chi_sach: str | None
    tuyen: TuyenHanhChinh | None
    ung_vien: tuple[TuyenHanhChinh, ...]
    chi_tiet: tuple[str, ...]
    nhan_dich: tuple[DoanDiaChi, ...]


class BoKhoiPhuc:
    def __init__(self, tagger, beam):
        self.tagger = tagger
        self.beam = beam

    @classmethod
    def tu_thu_muc(cls, data, models, fold=None, device="cpu", beam_width=4, *, tagger=None):
        model_root = Path(models)
        if tagger is None:
            tagging = model_root / "gan_nhan" / "char_cnn_crf_3fold"
            checkpoint = tagging / fold / "best.pt" if fold else tagging / "dang_dung.pt"
            tagger = GanNhan.tu_checkpoint(checkpoint, device)
        group_root = model_root / "cham_hanh_chinh" / "char_cnn_3fold"
        scorer_fold = fold or "fold_3"
        scorers = {
            (era, level): BoChamHanhChinh.tu_checkpoint(
                group_root / group_path(era, level) / scorer_fold / "best.pt", device
            )
            for era, levels in LEVELS.items() for level in levels
        }
        children = group_children(load_routes(Path(data)))
        return cls(tagger, BeamSearch(children, scorers, beam_width))

    def khoi_phuc(self, text):
        return self.tu_nhan(text, self.tagger.gan_nhan(text))

    def tu_nhan(self, text, spans):
        return self.tu_nhan_dich(target_spans(text, spans))

    def tu_nhan_dich(self, spans):
        accepted = tuple(spans)
        details = tuple(normalize_detail(span) for span in accepted if span.label in DETAIL_NAMES)
        routes = self.beam.search(accepted)
        if not routes:
            return KetQuaKhoiPhuc("khong_khop", None, None, (), details, accepted)
        first = routes[0]
        if len(routes) > 1 and abs(first.diem - routes[1].diem) <= 1e-6:
            return KetQuaKhoiPhuc("mo_ho", None, None, routes, details, accepted)
        address = ", ".join((*details, *(unit.full for unit in reversed(first.don_vi))))
        return KetQuaKhoiPhuc("xac_dinh", address, first, routes, details, accepted)
