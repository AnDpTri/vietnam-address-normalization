from .conversion import BoChuanHoa
from .khoi_phuc.pipeline import BoKhoiPhuc


class ChuanHoaDiaChi:
    def __init__(self, khoi_phuc, chuan_hoa):
        self.khoi_phuc = khoi_phuc
        self.chuan_hoa = chuan_hoa

    @classmethod
    def tu_thu_muc(cls, data, models, device="cpu", *, fold=None, beam_width=4):
        recovery = BoKhoiPhuc.tu_thu_muc(data, models, fold=fold, device=device, beam_width=beam_width)
        return cls(recovery, BoChuanHoa.tu_thu_muc(data))

    def xu_ly(self, text):
        return self.chuan_hoa.tu_khoi_phuc(self.khoi_phuc.khoi_phuc(text))

    def xu_ly_nhieu(self, texts):
        labels = self.khoi_phuc.tagger.gan_nhan_nhieu(texts)
        return [
            self.chuan_hoa.tu_khoi_phuc(self.khoi_phuc.tu_nhan(text, spans))
            for text, spans in zip(texts, labels, strict=True)
        ]
