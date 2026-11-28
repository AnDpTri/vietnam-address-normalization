from dataclasses import dataclass

import torch
from torch.nn.utils.rnn import pad_sequence

from .encoding import TAGS, decode_bio, encode_chars
from .model import CharCNNCRF


@dataclass(frozen=True, slots=True)
class DoanDiaChi:
    start: int
    end: int
    label: str
    text: str


class GanNhan:
    def __init__(self, model, alphabet, device):
        self.model = model
        self.alphabet = alphabet
        self.device = device

    @classmethod
    def tu_checkpoint(cls, path, device="cpu"):
        checkpoint = torch.load(path, map_location="cpu", weights_only=True)
        if checkpoint["settings"]["model"] != "char_cnn_crf" or tuple(checkpoint["tags"]) != TAGS:
            raise ValueError("Checkpoint không khớp mô hình Char-CNN + CRF hoặc bộ nhãn")
        alphabet = checkpoint["char_vocab"]
        model = CharCNNCRF(len(alphabet) + 2)
        model.load_state_dict(checkpoint["state_dict"])
        return cls(model.to(device).eval(), alphabet, device)

    def gan_nhan(self, text):
        return self.gan_nhan_nhieu([text])[0]

    @torch.inference_mode()
    def gan_nhan_nhieu(self, texts):
        if not texts:
            return []
        chars = [torch.tensor(encode_chars(text, self.alphabet) or [0], dtype=torch.long) for text in texts]
        ids = pad_sequence(chars, batch_first=True, padding_value=0).to(self.device)
        mask = ids.ne(0)
        batch_tags = self.model.decode(self.model(ids, mask), mask).tolist()
        return [
            [DoanDiaChi(start, end, label, text[start:end])
             for start, end, label in decode_bio(tags[:len(text)])]
            for text, tags in zip(texts, batch_tags, strict=True)
        ]
