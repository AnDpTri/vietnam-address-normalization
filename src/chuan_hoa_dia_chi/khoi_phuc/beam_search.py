from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations
from math import exp, log

from chuan_hoa_dia_chi.catalog import LEVELS, Unit

from .cham_hanh_chinh.encoding import normalize


LABELS_BY_LEVEL = {
    "tinh": {"tinh", "thanh_pho"},
    "huyen": {"huyen", "quan", "thi_xa", "thanh_pho"},
    "xa": {"xa", "phuong", "thi_tran", "dac_khu"},
}
ADMIN_LABELS = set().union(*LABELS_BY_LEVEL.values())


@dataclass(frozen=True, slots=True)
class TuyenHanhChinh:
    moc: str
    don_vi: tuple[Unit, ...]
    diem: float

    @property
    def ma(self):
        return {unit.level: unit.code for unit in self.don_vi}


class BeamSearch:
    def __init__(self, children, scorers, width=4):
        if width < 1:
            raise ValueError("Độ rộng beam phải dương")
        allowed = {(era, level) for era, levels in LEVELS.items() for level in levels}
        if set(scorers) != allowed or any(key != (scorer.moc, scorer.cap) for key, scorer in scorers.items()):
            raise ValueError("Cần đúng năm bộ chấm theo từng cây và cấp")
        self.children = children
        self.scorers = scorers
        self.width = width
        self._local_rank = lru_cache(maxsize=100_000)(self._rank_children)

    def _rank_children(self, era, level, parent, text):
        children = self.children.get((era, level, parent), ())
        logits = self.scorers[era, level].cham(text, children)
        if not logits:
            return ()
        best = max(score for _, score in logits)
        scale = best + log(sum(exp(score - best) for _, score in logits))
        ranked = sorted(zip(children, logits, strict=True), key=lambda item: (-item[1][1], item[0].code))
        return tuple((unit, score - scale) for unit, (_, score) in ranked[:self.width])

    def _follow(self, era, levels, spans):
        beam = [(0.0, ())]
        for level, span in zip(levels, spans, strict=True):
            expanded = []
            text = normalize(span.text)
            for score, units in beam:
                parent = units[-1].code if units else None
                expanded.extend((score + step, (*units, child))
                                for child, step in self._local_rank(era, level, parent, text))
            beam = sorted(expanded, key=lambda item: -item[0])[:self.width]
        return [TuyenHanhChinh(era, units, score / len(levels)) for score, units in beam]

    def search(self, spans):
        admin = [span for span in spans if span.label in ADMIN_LABELS]
        distinct = {}
        for era, levels in LEVELS.items():
            if len(admin) != len(levels):
                continue
            for sequence in permutations(admin):
                if not all(span.label in LABELS_BY_LEVEL[level] for level, span in zip(levels, sequence, strict=True)):
                    continue
                for route in self._follow(era, levels, sequence):
                    key = route.moc, tuple(unit.code for unit in route.don_vi)
                    if key not in distinct or route.diem > distinct[key].diem:
                        distinct[key] = route
        return tuple(sorted(distinct.values(), key=lambda route: -route.diem)[:self.width])
