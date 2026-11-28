import torch

from chuan_hoa_dia_chi.catalog import LEVELS

from .encoding import encode_texts, normalize
from .model import CharMatcher


class BoChamHanhChinh:
    def __init__(self, model, alphabet, moc, cap, device):
        self.model = model
        self.alphabet = alphabet
        self.moc = moc
        self.cap = cap
        self.device = device
        self._names = {}

    @classmethod
    def tu_checkpoint(cls, path, device="cpu"):
        checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        config = checkpoint["config"]
        moc, cap = config["cay"], config["cap"]
        if cap not in LEVELS.get(moc, ()):
            raise ValueError(f"Cây hoặc cấp hành chính sai trong checkpoint {moc}/{cap}")
        alphabet = config["alphabet"]
        model = CharMatcher(len(alphabet) + 2)
        model.load_state_dict(checkpoint["weights"])
        return cls(model.to(device).eval(), alphabet, moc, cap, device)

    @torch.inference_mode()
    def cham(self, text, children):
        if not children:
            return []
        if not text or any(child.level != self.cap for child in children):
            raise ValueError("Cần một đoạn chữ có nội dung và danh sách con cùng cấp với bộ chấm")

        query = encode_texts([normalize(text)], self.alphabet).to(self.device)
        key = tuple(children)
        if key not in self._names:
            names = encode_texts([normalize(child.full) for child in key], self.alphabet).to(self.device)
            mask = torch.ones((1, len(key)), dtype=torch.bool, device=self.device)
            self._names[key] = self.model.encode(names).unsqueeze(0), mask
        vectors, mask = self._names[key]
        logits = self.model.score(self.model.encode(query), vectors, mask)
        return [(child.code, score) for child, score in zip(children, logits[0].tolist(), strict=True)]
